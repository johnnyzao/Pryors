"""The approved sounds of the thirteen firearms: files, table, packages, timing and code (Docs/Identity/Weapon-Sound.md)."""
import csv
import hashlib
import re
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
WEAPONS = "MK4A PX9S R880 AWX KA47 MX7 GR12 VX9 DesertHawk R38 T45 LB6 G200".split()
CUES = "Shot Silenced Dry Last Reload ReloadEmpty Cycle Case ShotWorld SilencedWorld ReloadWorld CycleWorld".split()
# Main contacts of the reload, in seconds from the start of the cycle.
CONTACTS = {"MK4A": (.529, 1.633), "VX9": (.529, 1.633), "MX7": (.598, 1.846), "T45": (.552, 1.704), "LB6": (.552, 1.704),
            "KA47": (.552, 1.752), "PX9S": (.506, 1.606), "DesertHawk": (.529, 1.679), "GR12": (.667, 1.633),
            "AWX": (.672, 1.960, 2.450, 2.688), "R38": (1.825,), "R880": (.407,), "G200": (3.6,)}
# The empty GR-12 also closes its handle.
EMPTY_CONTACTS = (.612, 1.454, 1.934)
# Seconds of the cycle each take was made for: PryorsFps::ReloadTimes.
MADE = dict(zip(WEAPONS, (2.3, 2.2, .55, 2.8, 2.4, 2.6, 2.3, 2.3, 2.3, 2.5, 2.4, 2.4, 5.)))


def weapon_bank():
    """{weapon: ({cue: takes}, {cue: playback level})}, from the table the game compiles."""
    text = (ROOT / "Source/Pryors/Audio/PryorsWeaponBank.inl").read_text(encoding="utf-8")
    rows = re.findall(r"\{\{([\d,]+)\},\{([\d.f,]+)\}\},? // (\w+)", text)
    return {name: (dict(zip(CUES, map(int, takes.split(",")))), dict(zip(CUES, (float(g.rstrip("f")) for g in gains.split(",")))))
            for takes, gains, name in rows}


def take(weapon, cue, number):
    return ROOT / f"Assets/Equipment/Weapons/{weapon}/Audio/Bank/{weapon}_{cue}_{number}.flac"


def package(weapon, cue, number):
    folder = "Sound" if cue.endswith("World") else "Sound/Own"
    return f"Content/Pryors/Equipment/Weapons/{weapon}/{folder}/Weapon_{weapon}_{cue.removesuffix('World')}_{number}.uasset"


class WeaponBank(unittest.TestCase):
    bank = weapon_bank()

    def each(self):
        for weapon, (takes, gains) in self.bank.items():
            for cue in CUES:
                for number in range(1, takes[cue] + 1):
                    yield weapon, cue, number

    def test_table(self):
        self.assertEqual(list(self.bank), WEAPONS)
        designs = (ROOT / "Source/Pryors/Gameplay/Equipment/PryorsWeaponDesigns.h").read_text(encoding="utf-8-sig")
        self.assertEqual(re.findall(r'\{TEXT\("(\w+)"\),TEXT\("[^"]+"\),TEXT\("[^"]+"\),TEXT\("\w+"\)', designs), WEAPONS)
        for weapon, (takes, gains) in self.bank.items():
            for cue in CUES:
                self.assertEqual(takes[cue] > 0, gains[cue] > 0, (weapon, cue))
                self.assertLessEqual(gains[cue], 1, (weapon, cue))
            self.assertEqual([takes[c] for c in ("Shot", "Silenced", "Dry", "Last", "Case")], [5, 5, 3, 3, 3], weapon)

    def test_files(self):
        wanted = {take(*key).relative_to(ROOT) for key in self.each()}
        found = {p.relative_to(ROOT) for p in (ROOT / "Assets/Equipment/Weapons").glob("*/Audio/Bank/*")}
        self.assertEqual(found, wanted)
        for key in self.each():
            data, rate = sf.read(take(*key), always_2d=True)
            self.assertEqual((rate, data.shape[1], sf.info(take(*key)).subtype), (48000, 1 if "World" in key[1] else 2, "PCM_16"), key)
            self.assertLess(abs(data).max(), .9, key)
            self.assertLess(abs(data[-48:]).max(), .002, key)

    def test_takes_differ(self):
        for weapon, (takes, _) in self.bank.items():
            for cue in CUES:
                files = [hashlib.sha256(take(weapon, cue, n).read_bytes()).digest() for n in range(1, takes[cue] + 1)]
                self.assertEqual(len(set(files)), len(files), (weapon, cue))

    def test_shot_starts_with_the_trigger(self):
        for weapon in WEAPONS:
            for number in range(1, 6):
                data, rate = sf.read(take(weapon, "Shot", number))
                level = np.sqrt(np.convolve((data ** 2).mean(1), np.ones(48) / 48, "same"))
                self.assertLess(np.flatnonzero(level > .3 * level.max())[0] / rate, .008, (weapon, number))
                self.assertLess(level.argmax() / rate, .065, (weapon, number))

    def test_reload_contacts(self):
        """Every take has a tick within 45 ms of each contact of the hand. Some takes land a contact softly."""
        for weapon, contacts in CONTACTS.items():
            for number in range(1, self.bank[weapon][0]["Reload"] + 1):
                self.contacts(weapon, "Reload", number, contacts)
        for number in range(1, 4):
            self.contacts("GR12", "ReloadEmpty", number, EMPTY_CONTACTS)

    def contacts(self, weapon, cue, number, contacts):
        data, rate = sf.read(take(weapon, cue, number))
        level = np.sqrt(np.convolve((data ** 2).mean(1), np.ones(240) / 240, "same"))
        for at in contacts:
            near = level[int((at - .045) * rate):int((at + .045) * rate)].max()
            self.assertGreater(near, .06 * level.max(), (weapon, number, at))

    def test_packages(self):
        with (ROOT / "Docs/Identity/Audio-Inventory.csv").open(encoding="utf-8-sig") as file:
            rows = {r["Pacote Unreal"]: r for r in csv.DictReader(file, delimiter=";")}
        for key in self.each():
            path = package(*key)
            self.assertTrue((ROOT / path).is_file(), path)
            self.assertEqual(rows[path]["SHA256 do pacote"], hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), path)
            self.assertEqual(rows[path]["Fonte WAV"], take(*key).relative_to(ROOT).as_posix(), path)

    def test_code(self):
        source = lambda p: (ROOT / "Source/Pryors" / p).read_text(encoding="utf-8-sig")
        rig, character = source("Visuals/Characters/PryorsRig.cpp"), source("Gameplay/PryorsCharacter.cpp")
        # The owner's shot plays flat, everybody else's comes from the weapon.
        own = rig[rig.index("void APryorsCharacter::EmitPulse()"):]
        self.assertIn("PlaySound2D(this,Cue,PryorsWeaponBank::Gain(Index,Kind)", own[:own.index("\n}\n")])
        world = rig[rig.index("::RemotePulse"):]
        world = world[:world.index("\n}\n")]
        self.assertIn("ECue::SilencedWorld : PryorsWeaponBank::ECue::ShotWorld", world)
        self.assertIn("PryorsSfx::Direction(true)", world)
        self.assertIn("ECue::Dry", character)
        for name in ("SnapTake", "OwnerLevels", "ReloadContacts"):
            self.assertNotIn(name, rig + character)


if __name__ == "__main__":
    unittest.main()

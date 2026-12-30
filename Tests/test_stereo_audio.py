"""The stereo bank: files, packages, the mono sum of the player's own version and the code that chooses it."""
import csv, hashlib, json, re, unittest, wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BANK = ROOT / "Assets/Shared/Audio/Stereo"
bank = json.loads((BANK / "bank.json").read_text(encoding="utf-8"))


def read(path):
    with wave.open(str(path)) as f:
        return np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, f.getnchannels()) / 32768, f.getframerate()


class Stereo(unittest.TestCase):
    def test_files(self):
        self.assertEqual({p.name for p in BANK.glob("*.wav")}, set(bank))
        self.assertEqual(len({e["package"] for e in bank.values()}), len(bank))
        for name in bank:
            data, _ = read(BANK / name)
            self.assertGreater(abs(data).max(), .001, name)
            self.assertLess(abs(data).max(), .99, name)

    def test_own_version_adds_up_to_the_mono_one(self):
        for floor, folder in (("Hard", 13), ("Stone", 14)):
            for cue in ("Run", "Sprint", "Crouch", "Jump", "Land", "Stop"):
                for take in range(1, 11):
                    stem = f"M{folder}_{cue}_{floor}_{take}"
                    own, rate = read(BANK / f"Movement{folder}_{stem}_Own.wav")
                    mono, same = read(ROOT / f"Assets/Shared/Audio/Movement{folder}/{stem}.wav")
                    self.assertEqual((own.shape[1], rate), (2, same), stem)
                    # Half the level for each side, the way the engine plays the mono file.
                    self.assertLess(abs(own.mean(1) - mono[:, 0] / 2).max(), 3 / 32768, stem)
                    if cue not in ("Jump",):
                        left, right = (own ** 2).sum(0)
                        self.assertEqual(left > right, take % 2 == 1, stem)

    def test_the_approved_recording_is_the_centre(self):
        # The rest are the corrected defects and the new recordings.
        kept = {f: e["mono"] for f, e in bank.items() if "mono" in e}
        self.assertGreater(len(kept), 400)
        for file, source in kept.items():
            new, _ = read(BANK / file)
            old, _ = read(ROOT / source)
            new, old = new.mean(1), old.mean(1)
            rest = new - old * (new @ old) / (old @ old)
            self.assertLess((rest ** 2).sum() / (new ** 2).sum(), 10 ** -3.5, file)

    def test_packages(self):
        rows = {r["Pacote Unreal"]: r for r in csv.DictReader((ROOT / "Docs/Identity/Audio-Inventory.csv").open(encoding="utf-8-sig"), delimiter=";")}
        for file, entry in bank.items():
            path = "Content/" + entry["package"].removeprefix("/Game/") + ".uasset"
            self.assertTrue((ROOT / path).is_file(), path)
            self.assertIn(path, rows)
            self.assertEqual(rows[path]["SHA256 do pacote"], hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), path)
            self.assertEqual(rows[path]["Fonte WAV"], f"Assets/Shared/Audio/Stereo/{file}")

    def test_code(self):
        source = lambda p: (ROOT / "Source/Pryors" / p).read_text(encoding="utf-8")
        own = {e["package"].rsplit("/", 1)[1] for e in bank.values() if "/Own/" in e["package"]}
        self.assertTrue({"Door_Open", "Loot_Land", "LootDrag_Notes_Close", "HelicopterRotor", "Road", "Slip"} <= own)
        for engine in ("Tartan_Mulligan", "Spark_600"):
            self.assertTrue({f"{engine}_{layer}" for layer in ("Idle", "Torque", "Exhaust", "Intake")} <= own)
        self.assertIn('LoadOwn(TEXT("Door_Open"))', source("Gameplay/Modes/Gallery/PryorsGalleryCave.cpp"))
        self.assertIn('Cave_Store%s%d_World', source("Core/PryorsLobbyMode.cpp"))
        self.assertIn('HomeWave(TEXT("Doors")', source("Audio/PryorsHomeAudio.cpp"))
        self.assertEqual(len(re.findall(r"PryorsSfx::SetInside\(", source("Gameplay/Vehicles/PryorsCar.cpp"))), 3)
        # Mono PCM16, one second and half a second.
        for name, seconds in (("open", 1.), ("close", .4865)):
            self.assertAlmostEqual((ROOT / f"Content/Pryors/Fleet/hood-{name}.pcm").stat().st_size / 96000, seconds, 2)


if __name__ == "__main__":
    unittest.main()

"""Regression checks for the consumable sounds: source WAVs, packages, inventory and code table."""
import csv
import hashlib
from pathlib import Path
import re
import unittest
import wave

from stereo_bank import MOVED

ROOT = Path(__file__).resolve().parents[1]


class SliceBank(unittest.TestCase):
    def test_slice_bank_retired(self):
        """Recorte 09 is only an archive of WAVs. Every consumable has its own bank."""
        self.assertNotIn('Recorte 09;', (ROOT / 'Docs/Identity/Audio-Inventory.csv').read_text(encoding='utf-8-sig'))
        self.bank_in_table('Slice09', 0)
        for folder in ('Slice09', 'PlateKit'):
            self.assertEqual(list((ROOT / 'Content/Pryors/Audio' / folder).glob('*.uasset')), [])

    def test_plate_and_medkit(self):
        """Clean takes for plate, medkit, pills, the ADREX/ORVEX vial and the syringe: exact length, main actions only, digital silence between them."""
        with (ROOT / 'Docs/Identity/Audio-Inventory.csv').open(encoding='utf-8-sig') as file:
            rows = [r for r in csv.DictReader(file, delimiter=';') if r['Estado'] == 'Consumíveis limpos']
        expected = {f'{name}_{t}_{take}': t * 4800 for name, t in (('Plate', 20), ('Kit', 50), ('Kit', 55), ('Pills', 20), ('Pills', 25), ('Drink', 25), ('Syringe', 40))
                    for take in 'ABC'}
        self.assertEqual({Path(r['Fonte WAV']).stem for r in rows}, set(expected) - MOVED)
        for row in rows:
            package = ROOT / row['Pacote Unreal']
            self.assertEqual(hashlib.sha256(package.read_bytes()).hexdigest(), row['SHA256 do pacote'])
            with wave.open(str(ROOT / row['Fonte WAV'])) as clip:
                self.assertEqual(clip.getparams()[:3], (1, 2, 48000))
                self.assertEqual(clip.getnframes(), expected[package.stem])
                pcm = clip.readframes(clip.getnframes())
                self.assertEqual(pcm[:2] + pcm[-2:], bytes(4))
                self.assertEqual(self.sounds(pcm), {'Plate': 2, 'Kit': 4, 'Pills': 3, 'Drink': 2, 'Syringe': 2}[package.stem.split('_')[0]], package.stem)
        self.bank_in_table('Consumables', 8)
        self.bank_in_table('PlateKit', 0)

    def test_monstro_direto(self):
        audio = ROOT / 'Assets/Shared/Audio'
        table = (ROOT / 'Source/Pryors/Audio/PryorsConsumeAudio.cpp').read_text(encoding='utf-8')
        self.assertIn('PryorsTrade::Monstro,32,8,TEXT("Monstro"),TEXT("Consumables")', table)
        for take in 'ABC':
            name = f'Monstro_32_{take}.wav'
            with wave.open(str(audio / 'Consumables/Monstro' / name)) as centre:
                self.assertEqual(centre.getparams()[:4], (1, 2, 48000, 153600))
                pcm = centre.readframes(153600)
                self.assertEqual(self.sounds(pcm), 3)
            with wave.open(str(audio / 'Stereo' / ('Consumables_' + name))) as clip:
                self.assertEqual(clip.getparams()[:4], (2, 2, 48000, 153600))
                stereo = memoryview(clip.readframes(153600)).cast('h')
                self.assertTrue(all(l + r == c for l, r, c in zip(stereo[::2], stereo[1::2], memoryview(pcm).cast('h'))))
                self.assertNotEqual(stereo[::2], stereo[1::2])

    def test_gestures_with_the_weapon(self):
        """Repair, cocaine and vests, with the stow and the draw inside the same time."""
        with (ROOT / 'Docs/Identity/Audio-Inventory.csv').open(encoding='utf-8-sig') as file:
            rows = [r for r in csv.DictReader(file, delimiter=';') if r['Estado'] == 'Gesto e arma']
        expected = {f'{name}_{t}_{take}': t * 4800 for name, t, takes in (('RepairKit', 60, 'ABC'), ('RepairKit', 65, 'ABC'),
                    ('Vest', 20, 'ABC'), ('Cocaine', 32, 'AB')) for take in takes}
        self.assertEqual({Path(r['Fonte WAV']).stem for r in rows}, set(expected) - MOVED)
        for row in rows:
            package = ROOT / row['Pacote Unreal']
            self.assertEqual(hashlib.sha256(package.read_bytes()).hexdigest(), row['SHA256 do pacote'])
            with wave.open(str(ROOT / row['Fonte WAV'])) as clip:
                self.assertEqual(clip.getparams()[:3], (1, 2, 48000))
                self.assertEqual(clip.getnframes(), expected[package.stem])
        self.bank_in_table('WeaponGesture', 4)

    def test_drawer_opening(self):
        """One slide per take, plus the file in the police archive, matching their packages and reachable from the code."""
        with (ROOT / 'Docs/Identity/Audio-Inventory.csv').open(encoding='utf-8-sig') as file:
            rows = [r for r in csv.DictReader(file, delimiter=';') if r['Estado'] == 'Mobiliário']
        takes = {'Drawer_A': (38400, 1), 'Drawer_B': (38400, 1), 'Drawer_Records': (57600, 2)}
        self.assertEqual({Path(r['Fonte WAV']).stem for r in rows}, set(takes))
        for row in rows:
            package = ROOT / row['Pacote Unreal']
            frames, sounds = takes[package.stem]
            self.assertEqual(hashlib.sha256(package.read_bytes()).hexdigest(), row['SHA256 do pacote'])
            with wave.open(str(ROOT / row['Fonte WAV'])) as clip:
                self.assertEqual(clip.getparams()[:3], (1, 2, 48000))
                self.assertEqual(clip.getnframes(), frames)
                self.assertEqual(self.sounds(clip.readframes(frames)), sounds)
        self.assertIn('Audio/Furniture/', (ROOT / 'Source/Pryors/Audio/PryorsSfx.cpp').read_text(encoding='utf-8'))

    def test_house_siren(self):
        """The siren of a house under raid: one loop without a step where it repeats, matching its package."""
        with (ROOT / 'Docs/Identity/Audio-Inventory.csv').open(encoding='utf-8-sig') as file:
            row, = [r for r in csv.DictReader(file, delimiter=';') if r['Estado'] == 'Assalto à casa']
        self.assertEqual(hashlib.sha256((ROOT / row['Pacote Unreal']).read_bytes()).hexdigest(), row['SHA256 do pacote'])
        with wave.open(str(ROOT / row['Fonte WAV'])) as clip:
            self.assertEqual(clip.getparams()[:3], (1, 2, 48000))
            data = memoryview(clip.readframes(clip.getnframes())).cast('h')
        self.assertLessEqual(abs(data[0] - data[-1]), max(abs(a - b) for a, b in zip(data, data[1:])))
        self.assertIn('Audio/House/', (ROOT / 'Source/Pryors/Audio/PryorsSfx.cpp').read_text(encoding='utf-8'))

    def test_hacking_screen(self):
        """Two takes for a hit, a mistake and a destroyed firewall, short, matching their packages and reachable from the code."""
        with (ROOT / 'Docs/Identity/Audio-Inventory.csv').open(encoding='utf-8-sig') as file:
            rows = [r for r in csv.DictReader(file, delimiter=';') if r['Estado'] == 'Ecrã do hacking']
        self.assertEqual({Path(r['Fonte WAV']).stem for r in rows}, {f'Hack_{cue}_{i}' for cue in ('Hit', 'Miss', 'Break') for i in (1, 2)})
        for row in rows:
            self.assertEqual(hashlib.sha256((ROOT / row['Pacote Unreal']).read_bytes()).hexdigest(), row['SHA256 do pacote'])
            with wave.open(str(ROOT / row['Fonte WAV'])) as clip:
                self.assertEqual(clip.getparams()[:3], (1, 2, 48000))
                self.assertLessEqual(clip.getnframes(), 24000)
        self.assertIn('Audio/Hack/', (ROOT / 'Source/Pryors/Audio/PryorsHackAudio.cpp').read_text(encoding='utf-8'))

    def test_street_and_lift(self):
        """The lift, the doors and the ambience of My Base: every take matches its package, only the three loops are stereo, and the code names the banks."""
        with (ROOT / 'Docs/Identity/Audio-Inventory.csv').open(encoding='utf-8-sig') as file:
            rows = [r for r in csv.DictReader(file, delimiter=';') if r['Estado'] in ('Elevador da plantação', 'Portas da casa', 'Som de ambiente do bairro')]
        self.assertEqual(len(rows), 5 + 2 + 27)
        code = (ROOT / 'Source/Pryors/Audio/PryorsHomeAudio.cpp').read_text(encoding='utf-8')
        for row in rows:
            name, loop = Path(row['Fonte WAV']).stem, row['Ciclo'] == 'Sim'
            self.assertEqual(hashlib.sha256((ROOT / row['Pacote Unreal']).read_bytes()).hexdigest(), row['SHA256 do pacote'])
            with wave.open(str(ROOT / row['Fonte WAV'])) as clip:
                self.assertEqual(clip.getparams()[:3], (2 if loop else 1, 2, 48000))
            self.assertIn(f'TEXT("{name.split("_")[1] if name[-1].isdigit() else name}")', code)

    def test_gate(self):
        """The gate of a plot and its box: ten mono takes matching their packages, all named by the code."""
        with (ROOT / 'Docs/Identity/Audio-Inventory.csv').open(encoding='utf-8-sig') as file:
            rows = [r for r in csv.DictReader(file, delimiter=';') if r['Estado'] == 'Portão do lote']
        self.assertEqual(len(rows), 10)
        code = ''.join((ROOT / f'Source/Pryors/Audio/Pryors{name}Audio.cpp').read_text(encoding='utf-8') for name in ('Home', 'Hack'))
        for row in rows:
            name = Path(row['Fonte WAV']).stem
            self.assertEqual(hashlib.sha256((ROOT / row['Pacote Unreal']).read_bytes()).hexdigest(), row['SHA256 do pacote'])
            with wave.open(str(ROOT / row['Fonte WAV'])) as clip:
                self.assertEqual(clip.getparams()[:3], (1, 2, 48000))
            self.assertIn(f'TEXT("{name[:-2] if name[-2] == "_" else name}")', code)

    def test_kill_cue(self):
        """Two stereo takes of the knock and of the kill, matching their packages and reachable from the code."""
        with (ROOT / 'Docs/Identity/Audio-Inventory.csv').open(encoding='utf-8-sig') as file:
            rows = [r for r in csv.DictReader(file, delimiter=';') if r['Estado'] == 'Kill cue']
        names = {f'Series13_{cue}_{take}' for cue in ('Knock', 'Kill') for take in 'AB'}
        self.assertEqual({Path(r['Fonte WAV']).stem for r in rows}, names)
        for row in rows:
            package = ROOT / row['Pacote Unreal']
            self.assertEqual(hashlib.sha256(package.read_bytes()).hexdigest(), row['SHA256 do pacote'])
            with wave.open(str(ROOT / row['Fonte WAV'])) as clip:
                self.assertEqual(clip.getparams()[:3], (2, 2, 48000))
                self.assertEqual(clip.getnframes(), 62400)
                pcm = clip.readframes(clip.getnframes())
                self.assertEqual(pcm[:4] + pcm[-4:], bytes(8))
                self.assertLess(max(abs(v) for v in memoryview(pcm).cast('h')), 32000)
                self.assertNotEqual(pcm[0::4], pcm[2::4], 'both sides are the same')
        feedback = (ROOT / 'Source/Pryors/UI/PryorsHitFeedback.cpp').read_text(encoding='utf-8')
        for name in names:
            self.assertIn(f'TEXT("{name}")', feedback)
        self.assertIn('Audio/KnockKill/', (ROOT / 'Source/Pryors/Audio/PryorsSfx.cpp').read_text(encoding='utf-8'))

    def test_knock_cinema(self):
        """Check the approved bank, package integrity and victim damage cues."""
        with (ROOT / 'Docs/Identity/Audio-Inventory.csv').open(encoding='utf-8-sig') as file:
            rows = [r for r in csv.DictReader(file, delimiter=';') if r['Estado'] == 'Knock Cinema']
        frames = {'Damage': 11520, 'Crawl': 20640, 'Fall': 43200}
        self.assertEqual({Path(r['Fonte WAV']).stem for r in rows},
                         {f'Knock_{action}_{take}' for action in frames for take in 'ABC'} - MOVED)
        rig = (ROOT / 'Source/Pryors/Visuals/Characters/PryorsRig.cpp').read_text(encoding='utf-8')
        for row in rows:
            package = ROOT / row['Pacote Unreal']
            self.assertEqual(hashlib.sha256(package.read_bytes()).hexdigest(), row['SHA256 do pacote'])
            self.assertEqual(package.stem, Path(row['Fonte WAV']).stem)
            action = package.stem.split('_')[1]
            if action == 'Damage':
                self.assertIn(f'TEXT("{package.stem}")', rig)
            with wave.open(str(ROOT / row['Fonte WAV'])) as clip:
                self.assertEqual(clip.getparams()[:3], (1, 2, 48000))
                self.assertEqual(clip.getnframes(), frames[action])
                if action == 'Damage':
                    self.assertEqual(self.sounds(clip.readframes(clip.getnframes())), 1)
        self.assertIn('Audio/Knock/', (ROOT / 'Source/Pryors/Audio/PryorsSfx.cpp').read_text(encoding='utf-8'))


    def test_glass(self):
        """The glass that cracks and the glass that breaks: one sound per take, matching their packages."""
        with (ROOT / 'Docs/Identity/Audio-Inventory.csv').open(encoding='utf-8-sig') as file:
            rows = [r for r in csv.DictReader(file, delimiter=';') if r['Estado'] == 'Partir vidro']
        self.assertEqual({Path(r['Fonte WAV']).stem for r in rows}, {f'Glass_{name}_{take}' for name in ('Crack', 'Break') for take in range(1, 4)} - MOVED)
        for row in rows:
            package = ROOT / row['Pacote Unreal']
            self.assertEqual(hashlib.sha256(package.read_bytes()).hexdigest(), row['SHA256 do pacote'])
            with wave.open(str(ROOT / row['Fonte WAV'])) as clip:
                self.assertEqual(clip.getparams()[:3], (1, 2, 48000))
                self.assertEqual(self.sounds(clip.readframes(clip.getnframes())), 1)

    def test_unlock(self):
        """Lock pins, the pick that breaks and the lock that gives: one sound per take, matching their packages."""
        with (ROOT / 'Docs/Identity/Audio-Inventory.csv').open(encoding='utf-8-sig') as file:
            rows = [r for r in csv.DictReader(file, delimiter=';') if r['Estado'] == 'Destrancar loot']
        names = {f'Unlock_{name}_{take}' for name, takes in (('Pin', 4), ('Snap', 3), ('Open', 3)) for take in range(1, takes + 1)}
        self.assertEqual({Path(r['Fonte WAV']).stem for r in rows}, names - MOVED)
        for row in rows:
            package = ROOT / row['Pacote Unreal']
            self.assertEqual(hashlib.sha256(package.read_bytes()).hexdigest(), row['SHA256 do pacote'])
            with wave.open(str(ROOT / row['Fonte WAV'])) as clip:
                self.assertEqual(clip.getparams()[:3], (1, 2, 48000))
                self.assertEqual(self.sounds(clip.readframes(clip.getnframes())), 1)

    def test_loot_drag(self):
        """One bed and one close for the notes and for the gold, matching their packages."""
        with (ROOT / 'Docs/Identity/Audio-Inventory.csv').open(encoding='utf-8-sig') as file:
            rows = [r for r in csv.DictReader(file, delimiter=';') if r['Estado'] == 'Arrastar loot']
        self.assertEqual({Path(r['Fonte WAV']).stem for r in rows},
                         {'LootDrag_Notes', 'LootDrag_Notes_Close', 'LootDrag_Gold', 'LootDrag_Gold_Close'} - MOVED)
        for row in rows:
            package = ROOT / row['Pacote Unreal']
            self.assertEqual(hashlib.sha256(package.read_bytes()).hexdigest(), row['SHA256 do pacote'])
            with wave.open(str(ROOT / row['Fonte WAV'])) as clip:
                self.assertEqual(clip.getparams()[:3], (1, 2, 48000))
                # The longest drag is heard for 3.35 s.
                self.assertGreater(clip.getnframes(), 0 if row['Fonte WAV'].endswith('_Close.wav') else 3.35 * 48000)

    def test_loot_take(self):
        """Every take of the hand on an object matches its package, and the game asks for the same takes."""
        with (ROOT / 'Docs/Identity/Audio-Inventory.csv').open(encoding='utf-8-sig') as file:
            rows = [r for r in csv.DictReader(file, delimiter=';') if r['Estado'] == 'Apanhar loot']
        code = (ROOT / 'Source/Pryors/Visuals/Characters/PryorsLootGesture.cpp').read_text(encoding='utf-8')
        table = re.search(r'constexpr FTakes Takes\[\]=(.*);', code)[1]
        takes = {f'LootTake_{name}_{i + 1}' for name, count in re.findall(r'TEXT\("(\w+)"\),(\d)', table) for i in range(int(count))}
        self.assertEqual(len(takes), 21)
        self.assertEqual({Path(r['Fonte WAV']).stem for r in rows}, takes - MOVED)
        for row in rows:
            package = ROOT / row['Pacote Unreal']
            self.assertEqual(hashlib.sha256(package.read_bytes()).hexdigest(), row['SHA256 do pacote'])
            with wave.open(str(ROOT / row['Fonte WAV'])) as clip:
                self.assertEqual(clip.getparams()[:3], (1, 2, 48000))
                self.assertLess(clip.getnframes(), 1.6 * 48000)

    @staticmethod
    def sounds(pcm, gap=1440):
        """Separate sounds, split wherever at least 30 ms are true zeros."""
        found, quiet = 0, gap
        for sample in memoryview(pcm).cast('h'):
            if sample:
                found += quiet >= gap
                quiet = 0
            else:
                quiet += 1
        return found

    def bank_in_table(self, bank, count):
        table = (ROOT / 'Source/Pryors/Audio/PryorsConsumeAudio.cpp').read_text(encoding='utf-8')
        self.assertEqual(table.count(f'TEXT("{bank}")'), count)


if __name__ == '__main__':
    unittest.main()

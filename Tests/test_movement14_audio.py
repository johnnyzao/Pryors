"""Movement 14 footsteps on stone, crushed stone and earth."""
from pathlib import Path
import csv
import hashlib
import itertools
import re
import unittest
import wave
from array import array

ROOT = Path(__file__).resolve().parents[1]
CUES = 'Run Sprint Crouch Jump Land Stop'.split()
FLOORS = ('Stone', 'Gravel', 'Earth')
BANK = ROOT / 'Assets/Shared/Audio/Movement14'


class Footsteps(unittest.TestCase):
    def test_inventory(self):
        with (ROOT / 'Docs/Identity/Audio-Inventory.csv').open(encoding='utf-8-sig') as file:
            rows = [r for r in csv.DictReader(file, delimiter=';') if r['Estado'] == 'Movimento 14']
        expected = {f'M14_{c}_{f}_{i}' for c, f, i in itertools.product(CUES, FLOORS, range(1, 11))}
        self.assertEqual({p.stem for p in BANK.glob('*.wav')}, expected)
        self.assertEqual(len(rows), len(expected))
        self.assertEqual({Path(r['Fonte WAV']).stem for r in rows}, expected)
        for row in rows:
            source, asset = ROOT / row['Fonte WAV'], ROOT / row['Pacote Unreal']
            self.assertEqual(asset.stem, source.stem)
            self.assertEqual(hashlib.sha256(asset.read_bytes()).hexdigest(), row['SHA256 do pacote'])
            with wave.open(str(source)) as clip:
                self.assertEqual(clip.getparams()[:3], (1, 2, 48000))
                self.assertLess(clip.getnframes(), 48000 * .82)
                pcm = array('h', clip.readframes(clip.getnframes()))
                self.assertEqual((pcm[0], pcm[-1]), (0, 0))
                self.assertGreater(max(map(abs, pcm)), 3000)

    def test_takes_differ(self):
        for cue, floor in itertools.product(CUES, FLOORS):
            files = [BANK / f'M14_{cue}_{floor}_{i}.wav' for i in range(1, 11)]
            self.assertEqual(len({hashlib.sha256(f.read_bytes()).digest() for f in files}), 10, (cue, floor))

    def test_code_floors(self):
        """The names in the bank follow the order of the floor enum."""
        folder = ROOT / 'Source/Pryors/Audio'
        enum = re.search(r'enum class EPryorsFloor : uint8 \{(.*?)\};', (folder / 'PryorsFootAudio.h').read_text(encoding='utf-8'))[1]
        names = re.search(r'Floors\[\]=\{(.*?)\};', (folder / 'PryorsFootAudio.cpp').read_text(encoding='utf-8'), re.S)[1]
        self.assertEqual(re.findall(r'\w+', enum), re.findall(r'"(\w+)"', names))
        self.assertEqual(re.findall(r'\w+', enum), ['Hard', 'Sand', *FLOORS])


if __name__ == '__main__':
    unittest.main()

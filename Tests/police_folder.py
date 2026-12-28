"""The portrait on the police file: the artwork, the numbers in the code and the installed files agree."""
import json
import re
from pathlib import Path
import numpy as np
from PIL import Image

R = Path(__file__).resolve().parents[1]
A = R / 'Assets/Equipment/PoliceFile'
S = R / 'Source/Pryors'
read = lambda p: (S / p).read_text(encoding='utf-8')
code = read('UI/PryorsMugshot.cpp')
place = json.loads((A / 'place.json').read_text())
corners = [float(v) for v in re.findall(r'[\d.]+', re.search(r'Corners\[4\]\[2\]=(\{\{.*?\}\});', code)[1])]
assert np.allclose(corners, np.ravel(place['corners'])), corners
number = lambda n: float(re.search(rf'\b{n}=([\d.]+)', code)[1])
# The photograph in the sheet, from the measures of pictures.py: 550 x 680 with a border of 22, printed 256 x 316 at 688.
for name, want in dict(PhotoX=22 / 550 * 256, PhotoY=688 + 22 / 680 * 316, PhotoW=506 / 550 * 256, PhotoH=636 / 680 * 316).items():
    assert abs(number(name) - want) < .01, (name, want)
sheet = np.asarray(Image.open(A / 'T_PoliceFile_Cover.png').convert('L')).astype(float)
x, y, w = number('NameX'), number('NameY'), number('NameW')
line = sheet[int(y - 26):int(y + 26), int(x - w / 2):int(x + w / 2)]
assert line.shape == (52, int(w)) and np.percentile(line, 1) > 90, 'something printed under the name'
# What goes over the portrait: the clip, and nothing in the middle of the face.
top = np.asarray(Image.open(A / 'T_PoliceFile_Top.png'))
middle = np.mean(place['corners'], axis=0).astype(int)
assert not top[middle[1] - 15:middle[1] + 15, middle[0] - 15:middle[0] + 15, 3].any()
report = json.loads((A / 'report.json').read_text())
assert report['triangles'] <= 400 and list(report['slots']) == ['File', 'Cover'], report
C = R / 'Content/Pryors'
for f in ('SM_PoliceFile', 'M_PoliceFile', 'MI_PoliceFile_Cover', 'T_PoliceFile', 'T_PoliceFile_Cover', 'T_PoliceFile_Plate', 'T_PoliceFile_Top'):
    assert (C / f'Equipment/PoliceFile/{f}.uasset').is_file(), f
assert (C / 'Art/Clay/HUD/Inventory/T_Field_138.uasset').is_file()
for path in re.findall(r'/Game/Pryors/([\w/]+)\.', code):
    assert (C / f'{path}.uasset').is_file(), path
# The list reaches everybody, and the bag and the hand both use it.
assert 'DOREPLIFETIME(APryorsGameState,Folders)' in read('Core/PryorsGame.cpp')
cache = read('Gameplay/PryorsFieldCache.cpp')
assert 'DOREPLIFETIME(APryorsFieldCache,Folder)' in cache and cache.index('Box->ShowFolder()') < cache.index('Box->FinishSpawning')
assert 'State->Folders.Add' in read('Gameplay/PryorsFieldInventory.cpp') and 'State->Folders.RemoveAll' in read('Online/PryorsProgress.cpp')
print('POLICE_FOLDER PASS')

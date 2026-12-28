"""The phone of the menu: what the code copies from its sources must still match.

python Tests/phone_page.py
"""
import json
import re
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'Assets/Interface/Menu/Basement/Phone'
read = lambda path: (ROOT / path).read_text(encoding='utf-8')
pose = json.loads((ART / 'pose.json').read_text())
scene, page = read('Source/Pryors/UI/PryorsMenuScene.cpp'), read('Source/Pryors/UI/PryorsPhone.cpp')
numbers = lambda name: [float(v) for v in re.search(name + r'\(([-\d.,]+)\)', scene)[1].split(',')]
errors = []


def same(what, a, b, slack=.002):
    if len(a) != len(b) or any(abs(x - y) > slack for x, y in zip(a, b)):
        errors.append(f'{what}: {a} is not {b}')


same('Hook', numbers('Hook'), pose['hook'])
same('HookWay', numbers('HookWay'), [c - a - b for a, b, c in zip(pose['handset'], pose['hook'], pose['hook_lifted'])], .003)
same('Press', numbers('Press'), pose['press'])
same('Turned', numbers('Turned'), pose['turn_xyzw'])
ink = json.loads((ART / 'ink.json').read_text())
if 'if (V>=512) Words(37.6f,Y+53.7f' not in page:
    errors.append('The old quest payout row must stay hidden')
heat = re.search(r'Steps\[\]=\{(.+)\};', read('Source/Pryors/Online/PryorsHeatRules.h'))[1]
same('Share of the wharf written on the page', ink['wharf'], [int(v) for v in re.findall(r',(\d+)\}', heat)][1:])
# Ksum's recorded calls: when each line starts, and the length of the file.
calls = json.loads((ART.parent / 'Audio/ksum.json').read_text())
coded = {name: [float(v) for v in re.findall(r'[\d.]+', times)] for name, times in re.findall(r'TEXT\("(Cave_Ksum\w+)"\),\{([\d.,f}]+)', page)}
for name, call in calls.items():
    same(name, coded.get(name, []), call['at'] + [call['len']])
    with wave.open(str(ART.parent / f'Audio/{name}.wav')) as sound:
        same(f'{name} length', [sound.getnframes() / sound.getframerate()], [call['len']], .02)
# The recipe of a light page: Docs/Identity/Menu.md.
if pose['total'] > 15000 or max(pose['triangles'].values()) > 5000:
    errors.append(f"too many triangles: {pose['triangles']}")
CONTENT = ROOT / 'Content/Pryors'
for name in [*pose['triangles'], *(f.stem for f in ART.glob('T_*.png'))]:
    if not (CONTENT / f'Art/Menu/Basement/{name}.uasset').exists():
        errors.append(f'not imported and saved: {name}')
for file in (ART.parent / 'Audio').glob('Cave_*.wav'):
    if not (CONTENT / f'Audio/Menu/{file.stem}.uasset').exists():
        errors.append(f'not imported and saved: {file.stem}')
imports = read('Tools/Menu/import_menu_sounds.py')
for name in set(re.findall(r'"(Cave_\w+)"', page)):
    if f'"{name}"' not in imports or not (ART.parent / 'Audio' / f'{name}.wav').exists():
        errors.append(f'sound without a file or an import: {name}')
print('\n'.join(errors) if errors else f"PHONE_PAGE ok, {pose['total']} triangles")
raise SystemExit(bool(errors))

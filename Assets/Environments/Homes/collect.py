"""Working copies of the approved kitchen and living room, read from the study in output/bairro/interiores, then FBX with
the decor exporter. python -B collect.py [blender.exe]. Writes pieces/, sheets/, light/ and placement.json here only."""
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
STUDY = ROOT / 'output/bairro/interiores/cozinha'
EXPORT = ROOT / '.agents/skills/pryors-decor/scripts/export_prop.py'
BLENDER = sys.argv[1] if len(sys.argv) > 1 else os.path.expandvars(r'%LOCALAPPDATA%\Programs\Blender\4.5.15\blender.exe')
ROOMS = {'kitchen': ('cena.json', 'quarto', 'ar'), 'living': ('cena_sala.json', 'sala', 'sala_ar')}

scenes = {room: json.loads((STUDY / files[0]).read_text(encoding='utf-8')) for room, files in ROOMS.items()}
ids = sorted({q['id'] for scene in scenes.values() for phase in scene.values() for q in phase['items']})


def export(name):
    source, to = STUDY / 'pecas' / name, HERE / 'pieces' / name
    to.mkdir(parents=True, exist_ok=True)
    for file in (f'{name}.blend', 'regions.json', f'SM_{name}_LOD0.glb'):
        shutil.copy2(source / file, to / file)
    prop = json.loads((source / 'prop.json').read_text(encoding='utf-8')) | {'sheet': '.', 'content': 'Homes'}
    (to / 'prop.json').write_text(json.dumps(prop, indent=1), encoding='utf-8')
    run = subprocess.run([BLENDER, '-b', str(to / f'{name}.blend'), '--python-exit-code', '1', '-P', str(EXPORT)],
                         capture_output=True, text=True, errors='replace')
    assert run.returncode == 0 and 'TRIANGLES' in run.stdout, f'{name}\n{run.stdout[-2000:]}\n{run.stderr[-2000:]}'
    (to / f'{name}.blend1').unlink(missing_ok=True)
    return name


(HERE / 'sheets').mkdir(exist_ok=True)
(HERE / 'light').mkdir(exist_ok=True)
for family in ('HomeShell', 'HomeKitchen', 'HomeLiving'):
    for tag in ('BaseColor', 'Normal', 'ORM'):
        shutil.copy2(STUDY / f'T_{family}_{tag}.png', HERE / 'sheets' / f'T_{family}_{tag}.png')
for room, (_, walls, air) in ROOMS.items():
    for phase in (1, 2, 3):
        shutil.copy2(STUDY / 'luz' / f'{walls}_{phase}.png', HERE / 'light' / f'T_Home_{room}_walls_{phase}.png')
        shutil.copy2(STUDY / 'luz' / f'{air}_{phase}.png', HERE / 'light' / f'T_Home_{room}_air_{phase}.png')
(HERE / 'placement.json').write_text(json.dumps(scenes, indent=0), encoding='utf-8')
with ThreadPoolExecutor(3) as pool:
    for done in pool.map(export, ids):
        print('EXPORTED', done, flush=True)
print('PIECES', len(ids))

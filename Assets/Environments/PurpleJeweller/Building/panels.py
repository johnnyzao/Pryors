"""High resolution repeating surfaces. Run in Blender, then record with height.py."""
from pathlib import Path
import bpy
import random
import sys

ROOT = Path(__file__).resolve().parents[4]
WORK = ROOT / 'output/PurpleJeweller/Building'
sys.path.insert(0, str(ROOT / '.agents/skills/pryors-3d-assets/scripts'))
import relief

relief.start(84)
(WORK / 'heights').mkdir(parents=True, exist_ok=True)
for name, n, pitch, bevel in [('Faience', 8, .15, .0019), ('Limestone', 6, .34, .0028)]:
    w = n * pitch
    relief.panel(name, w, w, 1024)
    relief.base()
    for i in range(n):
        for j in range(n):
            x, y = (i - n / 2) * pitch, (j - n / 2) * pitch
            lip = .0015 + random.uniform(-.0002, .0002)
            relief.box(x + lip, x + pitch - lip, y + lip, y + pitch - lip,
                       -.004, .0037 + random.uniform(-.0004, .0004), bevel)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(WORK / 'panels.blend'))

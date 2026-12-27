"""Model repeating tiles for the height bake. These high-detail panels stay out of the game."""
from pathlib import Path
import sys, random
import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '.agents/skills/pryors-3d-assets/scripts'))
import relief

relief.start(235)
(HERE / 'heights').mkdir(exist_ok=True)
for name, count, pitch, joint, bevel, depth in (
    ('azulejo', 8, .15, .0028, .0021, .0031),
    ('floor', 6, .40, .004, .003, .0037),
):
    length = pitch * count
    relief.panel(name, length, length, 1024)
    relief.base(0)
    for i in range(count):
        for j in range(count):
            x, y = (i - count / 2.) * pitch, (j - count / 2.) * pitch
            edge = joint * .5 + random.uniform(-.00016, .00016)
            relief.box(x + edge, x + pitch - edge, y + edge, y + pitch - edge,
                       -.006, depth + random.uniform(-.00025, .00025), bevel)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / 'panels.blend'))

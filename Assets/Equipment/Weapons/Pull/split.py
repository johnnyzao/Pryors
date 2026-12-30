"""The charging handle, or the slide of a pistol, as a part of its own, so the reload can pull it. The model, its UV and its sheets stay as approved.

    blender -b <weapon>/final.blend -P split.py -- <NAME> <weapon>/levels.npz <output folder>

Writes SM_<NAME>_Open, the body without it, and SM_<NAME>_Handle at the four levels, on the axes of the approved import. The farthest level of
the handle is the one before it when the weapon has none.
"""
import bpy, os, sys
import numpy as np
from mathutils import Vector, kdtree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import BARREL, CHARTS, barrel, cut, spot, write

NAME, LEVELS, OUT = sys.argv[sys.argv.index('--') + 1:][:3]
os.makedirs(OUT, exist_ok=True)
data = np.load(LEVELS, allow_pickle=True)


last = None
for level in range(4):
    body = next(o for n in (NAME, NAME.upper()) if (o := bpy.data.objects.get(f'{n}_body_L{level}')))
    own = data[f'obj{level}'] == 'body'
    parts = np.array([str(c).split('/')[0] in CHARTS[NAME] for c in data[f'chart{level}'][own]])
    centres = data[f'p{level}'][own].mean(1)[parts]
    tree = kdtree.KDTree(len(centres))
    for i, c in enumerate(centres): tree.insert(Vector(c), i)
    tree.balance()
    near = [tree.find(p.center * 100) if len(centres) else (None, None, 1.) for p in body.data.polygons]
    moving = np.array([far < .003 for _, _, far in near])
    assert len({i for _, i, far in near if far < .003}) == len(centres) == moving.sum(), (level, len(centres), moving.sum())
    rest = cut(body, ~moving, f'open{level}')
    if NAME in BARREL: barrel(rest, NAME, spot(data, level))
    write(rest, OUT, f'SM_{NAME}_Open_LOD{level}')
    if moving.any(): last = cut(body, moving, f'handle{level}')
    write(last, OUT, f'SM_{NAME}_Handle_LOD{level}')
    print('SPLIT', NAME, level, len(moving) - moving.sum(), len(last.data.polygons))

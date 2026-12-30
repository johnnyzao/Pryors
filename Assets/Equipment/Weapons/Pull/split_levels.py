"""The bodies of the levels without the charging handle or the slide, found by the triangles split.py takes from the base.

    blender -b <weapon>/Levels/levels.blend -P split_levels.py -- <NAME> <weapon>/Base/levels.npz <output folder>

Writes SM_<NAME>_L0..2_Open at the four levels of detail. A sight that sits on a slide goes with it, in SM_<NAME>_L<n>_Handle.
"""
import bpy, os, sys
import numpy as np
from mathutils import Vector, kdtree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import BARREL, CHARTS, barrel, cut, spot, write

NAME, LEVELS, OUT = sys.argv[sys.argv.index('--') + 1:][:3]
SIGHT = {'PX9S': (6., 18.5)}  # above this height and behind this place, in centimetres, the parts of a level ride on the slide
os.makedirs(OUT, exist_ok=True)
data = np.load(LEVELS, allow_pickle=True)
for detail in range(4):
    own = data[f'obj{detail}'] == 'body'
    moving = np.array([str(c).split('/')[0] in CHARTS[NAME] for c in data[f'chart{detail}'][own]])
    centres = data[f'p{detail}'][own].mean(1)[moving]
    tree = kdtree.KDTree(len(centres))
    for i, c in enumerate(centres): tree.insert(Vector(c), i)
    tree.balance()
    for level in range(3):
        o = bpy.data.objects[f'SM_{NAME}_L{level}_Fixed_LOD{detail}']
        me, slots = o.data, [m.name for m in o.data.materials]
        taken, handle, found = [], [], set()
        for p in me.polygons:
            c = sum((me.vertices[v].co for v in p.vertices), Vector()) / 3 * 100
            _, i, far = tree.find(c) if len(centres) else (None, None, 1.)
            base = slots[p.material_index] == f'M_{NAME}'
            hit = base and far < .003
            if hit: found.add(i)
            low, front = SIGHT.get(NAME, (1e9, 0.))
            rides = not base and min(me.vertices[v].co.z for v in p.vertices) * 100 > low and c.x < front
            taken.append(hit or rides)
            handle.append(rides)
        assert len(found) == len(centres), (NAME, level, detail, len(found), len(centres))
        rest = cut(o, [not t for t in taken], f'open{level}{detail}')
        if NAME in BARREL: barrel(rest, NAME, spot(data, detail))
        write(rest, OUT, f'SM_{NAME}_L{level}_Open_LOD{detail}')
        if any(handle): write(cut(o, taken, f'handle{level}{detail}'), OUT, f'SM_{NAME}_L{level}_Handle_LOD{detail}')
        print('SPLIT', NAME, f'L{level}', detail, len(taken) - sum(taken), sum(taken), 'riding', sum(handle), slots)

"""Light of the two lamps on the goods, and again on the room with the shadow of the goods. Blender: -P light.py -- goods | room, then python light.py"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path[:0] = [str(ROOT/'.agents/skills/pryors-3d-assets/scripts'), str(HERE)]
import importlib.util  # noqa: E402
import numpy as np  # noqa: E402
from roomlight import WARM, bake, box, join, mat  # noqa: E402
import lightmap as L  # noqa: E402
f = importlib.util.spec_from_file_location('roommap', HERE.parent/'interior/lightmap.py'); M = importlib.util.module_from_spec(f); f.loader.exec_module(M)
ROOM = {n: (r, None, None) if n in ('full', 'dim') else (r, U, V) for n, (r, U, V) in M.SPOT.items()}
try: import bpy
except ImportError:
    base = np.load(HERE.parent/'interior/maps/light.npz'); ref = np.median(np.concatenate([base[n][:, 75:240].max(2).ravel() for n in ('wall', 'floor')]))      # the level of the empty room, so both pictures agree
    whole = lambda d: np.array([ref])
    join(HERE/'T_ContainerGoodsLight.png', L.SIZE, L.SPOTS, [(HERE/'maps/goods.npz', .34, whole)], L.PLAIN)
    join(HERE/'T_ContainerInsideLight.png', M.SIZE, ROOM, [(HERE/'maps/room.npz', .34, whole)], {'full': 1, 'dim': .08})
else:
    bpy.ops.wm.open_mainfile(filepath=str(HERE/'ContainerGoods.blend'))
    for o in bpy.context.scene.objects: o.hide_render = not o.name.endswith('LOD0')
    for m in bpy.data.materials:
        for n in m.node_tree.nodes if m.node_tree else ():
            if n.type == 'BSDF_PRINCIPLED':
                for l in list(n.inputs['Metallic'].links) + list(n.inputs['Normal'].links): m.node_tree.links.remove(l)
                n.inputs['Metallic'].default_value = 0
    wall, wood, teal, lit = mat('wall', (.38, .37, .32)), mat('wood', (.11, .065, .035)), mat('teal', (.035, .085, .085)), mat('lit', WARM, 12)
    for lo, hi, m in (((-610, 238.7, 0), (610, 245, 285), wall), ((-610, -245, 0), (610, -238.7, 285), wall), ((-612, -245, 0), (-603.7, 245, 285), wall), ((-610, -245, 277.6), (610, 245, 285), wall), ((-610, -245, 8), (610, 245, 16), wood),
                      ((-273, -235, 16), (-265, -100, 277.6), teal), ((-273, 100, 16), (-265, 235, 277.6), teal), ((-273, -100, 236), (-265, 100, 277.6), teal), ((-588, -151, 16), (-295, 151, 100), wall), ((-588, -151, 248), (-295, 151, 256), wall)): box(lo, hi, m)
    for x in (20, 390): box((x - 5.5, -56, 270.4), (x + 5.5, 56, 270.8), lit)
    for y0, y1 in ((-130, -26), (26, 130)): box((-265, y0, 266), (-262, y1, 270), lit)
    for y in (-130, 130): box((-560, y - 3, 247), (-330, y + 3, 247.6), lit)
    if sys.argv[-1] == 'goods': bake(HERE/'maps/goods.npz', L.SPOTS, {'rack': (185.8, -1), 'stack': (-143, 1), 'stacktop': (166, 1)}, 160)
    else: bake(HERE/'maps/room.npz', ROOM, {'wall': (237.2, -1), 'ceil': (269.5, -1), 'floor': (16.6, 1), 'end': (-602.8, 1)}, 160)

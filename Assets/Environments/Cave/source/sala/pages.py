"""Light of the page lamps alone, added to maps/light.npz at the same scale: the rest of the room keeps its picture.
blender -b --factory-startup --python-exit-code 1 -P pages.py    then    python pages.py"""
import math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path[:0] = [str(HERE), str(HERE.parent), str(ROOT/'.agents/skills/pryors-3d-assets/scripts')]
from roomlight import bake, box, join, mat  # noqa: E402
from lightmap import BEAMS, CARDS, COLS, SIZE, SPOTS  # noqa: E402
from candeeiros import LAMPS, TONE  # noqa: E402
MIDDLE = .115
try: import bpy; from mathutils import Vector
except ImportError:
    import numpy as np
    old, new = (dict(np.load(HERE/f'maps/{n}.npz')) for n in ('light', 'pages')); np.savez(HERE/'maps/all.npz', **{n: old[n] + new[n] for n in old})
    level = np.concatenate([v.max(2).ravel() for n, v in old.items() if n in ('front', 'right', 'left', 'back')])
    join(HERE/'T_CaveRoomLight.png', SIZE, SPOTS, [(HERE/'maps/all.npz', MIDDLE, lambda d: level)], {'full': 1, 'dim': .03}, (.80, .92, 1))
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    con, flo, roof, wood, steel = mat('con', (.125, .150, .180)), mat('flo', (.165, .160, .152)), mat('roof', (.05, .052, .057)), mat('wood', (.16, .09, .05)), mat('steel', (.03, .05, .06)); orange, red = mat('orange', (.20, .05, .017)), mat('red', (.05, .015, .015)); warm, cool, stair = mat('warm', (1, .66, .36)), mat('cool', (.55, .76, 1)), mat('stair', (1, .62, .32))
    F, B, L, R, H = 410, -575, -535, 450, 330
    for lo, hi, m in (((B - 20, L - 20, -20), (F + 20, R + 20, 0), flo), ((B - 20, L - 20, H), (F + 20, R + 20, H + 20), roof), ((F, L - 20, 0), (F + 20, R + 20, H), con), ((B - 20, L - 20, 0), (B, R + 20, H), con), ((B, L - 20, 0), (F, L, H), con), ((-425, R, 0), (F, R + 20, H), con), ((B, R, 0), (-549, R + 20, H), con), ((-549, R, 215), (-425, R + 20, H), con),
                      ((-569, R + 20, 0), (-549, 740, 430), con), ((-425, R + 20, 0), (-405, 740, 430), con), ((-549, 720, 0), (-425, 740, 430), con), ((-569, R + 20, 430), (-405, 740, 450), roof)): box(lo, hi, m)
    for i in range(9): box((-549, R + 30 + i*28, 0), (-425, R + 58 + i*28, 17*(i + 1)), con)
    for y in COLS: box((387, y - 19, 0), (F, y + 19, H), con)
    for x in BEAMS: box((x - 10, L, 306), (x + 10, R, H), steel)
    box((391, L, 262), (401, R, 293), steel)
    for x, y, z, k in ((330, 15, 235, 1), (330, -160, 235, 1), (90, 195, 205, 1), (-48, -365, 210, 1)):                    # green shades: light only below them
        for lo, hi in (((x - 20, y - 20, z + 5), (x + 20, y + 20, z + 7)), ((x - 20, y - 20, z), (x - 19, y + 20, z + 5)), ((x + 19, y - 20, z), (x + 20, y + 20, z + 5)), ((x - 20, y - 20, z), (x + 20, y - 19, z + 5)), ((x - 20, y + 19, z), (x + 20, y + 20, z + 5))): box(lo, hi, steel)
        box((x - 5, y - 5, z - 1), (x + 5, y + 5, z + 2), warm)
    for x, y in ((-420, 250), (-400, -330)): box((x - 11, y - 11, 306), (x + 11, y + 11, 318), cool)
    box((-520, 560, 424), (-454, 640, 427), stair)
    for lo, hi, m in (((316, -91, 73), (374, 63, 78), wood), ((316, -247, 73), (374, -93, 78), wood), ((106, 91, 73), (164, 245, 78), wood), ((186, 337, 73), (244, 443, 78), wood), ((-137, 385, 73), (17, 443, 78), wood), ((-345, 425, 72), (-155, R, 76), wood), ((-345, 425, 120), (-155, R, 124), wood), *[((361, 122, z - 2), (409, 338, z), wood) for z in (18, 68, 118, 168)], ((365, 130, 168), (405, 330, 200), wood), ((365, 130, 18), (405, 330, 45), steel), ((365, 130, 68), (405, 330, 92), steel), ((365, 200, 118), (405, 330, 143), steel),
                      ((175, L + 3, 0), (297, L + 61, 197), wood), ((60, L + 3, 8), (155, L + 53, 186), steel), ((-148, L + 6, 8), (52, L + 96, 42), wood), ((-140, L + 4, 10), (44, L + 28, 80), wood), ((-96, -393, 13), (0, -331, 33), wood), ((-175, -437, 0), (95, -7, 1), red), ((-326, L + 6, 8), (-254, L + 18, 72), steel), ((B + 5, -516, 4), (B + 69, -454, 158), steel),
                      ((B + 6, -238, 31), (B + 98, -42, 51), mat('cloth', (.12, .125, .08))), ((B + 5, -297, 0), (B + 49, -251, 50), wood), ((B + 4, -9, 3), (B + 52, 39, 50), steel), ((B + 18, 212, 0), (B + 112, 314, 88), wood), ((-446, -534, 20), (-404, -462, 81), steel), *[((-425 + k*6.4, 444 - 12*(k + 1), 2), (-418 + k*6.4, 444 - 12*k, 208), orange) for k in range(8)]): box(lo, hi, m)
    for _, p, q, k, half in LAMPS.values():
        l = bpy.data.lights.new('l', 'SPOT'); l.energy = 48*k; l.color = (1, .74, .47); l.spot_size = math.radians(2*half); l.spot_blend = 1; l.shadow_soft_size = .04; o = bpy.data.objects.new('l', l); bpy.context.scene.collection.objects.link(o)
        u, v = (Vector((-c[0]/100, c[1]/100, c[2]/100)) for c in (p, q)); o.location = u; o.rotation_euler = (v - u).to_track_quat('-Z', 'Y').to_euler()
    bake(HERE/'maps/pages.npz', SPOTS, CARDS, 160)

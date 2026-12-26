"""Detail of the plantation room, for height.py. Never sent to the game. blender -b --factory-startup -P panels.py
The long strips are 6 m and repeat along X."""
import sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
from relief import *  # noqa: E402,F403
start(23); T = 6.0; R = random


def slab(V, F, x0, x1, y0, y1, z, b, tilt=.0008):
    """Brick or tile with a soft edge, all of them in one mesh."""
    s = len(V); q = [z + R.uniform(-tilt, tilt) for _ in range(4)]; c = ((x0, y0), (x1, y0), (x1, y1), (x0, y1)); d = ((1, 1), (-1, 1), (-1, -1), (1, -1))
    V += [(x, y, -.012) for x, y in c] + [(x, y, k - b*.6) for (x, y), k in zip(c, q)] + [(x + u*b, y + v*b, k) for (x, y), (u, v), k in zip(c, d, q)]
    F += [(s + 8, s + 9, s + 10, s + 11)] + [(s + a + i, s + a + (i + 1) % 4, s + a + 4 + (i + 1) % 4, s + a + 4 + i) for a in (0, 4) for i in range(4)]


panel('wall', T, 3.5, 2048); base(-.0055); V, F = [], []; N, C = 25, 47; w, h = T/N, 3.5/C      # stretcher bond, 24 x 7.4 cm; joints half filled by old paint
for j in range(C):
    row = [(R.uniform(-.0016, .0016) - (.004 if R.random() < .03 else 0), R.uniform(-.0012, .0012)) for _ in range(N)]
    for i in range(-1, N + 1):
        z, k = row[i % N]; x = -T/2 + (i + .5*(j % 2))*w; y = -1.75 + j*h; slab(V, F, x + .005 + k, x + w - .005 + k, y + .005, y + h - .005, z, .0045)
put('bricks', V, F)

panel('floor', T, 1.8, 2048); base(-.0032); V, F = [], []; S = .30
for j in range(-1, 7):
    for i in range(-1, 21): R.seed(900 + (i % 20)*7 + (j % 6)); slab(V, F, -T/2 + i*S + .0035, -T/2 + (i + 1)*S - .0035, -.9 + j*S + .0035, -.9 + (j + 1)*S - .0035, R.uniform(-.0012, .0004) - (.0022 if R.random() < .03 else 0), .003, .0004)
put('tiles', V, F); R.seed(5)

panel('ceil', T, 1.2, 2048); base(-.004)                      # print of the sheets it was poured on, 2 x 1.2 m, and their ties
for i, z in ((-2, 0), (-1, -.0005), (0, .0004), (1, 0), (2, -.0005)): box(i*2 - 1 + .003, i*2 + 1 - .003, -.597, .597, -.01, z, .003); [disc(i*2 + x, y, .020, z - .003, z + .0012, 20, -.004) for x in (-.6, .6) for y in (-.35, .35)]
for y in (-.6, .6): box(-4, 4, y - .003, y + .003, -.01, .0022, .001)

panel('pipe', T, .57, 2048); base()                          # cast iron, joints every 2 m
for x in (-3, -1, 1, 3): box(x - .055, x + .055, -.4, .4, -.01, .006, .003); [weld(x + s*.057, -.28, x + s*.057, .28, 0, .005) for s in (-1, 1)]
panel('galv', T, .19, 2048); base()
for i in range(-5, 6): box(i*.6 - .03, i*.6 + .03, -.2, .2, -.01, .003, .001)
panel('drain', T, .15, 2048); base(-.03); [box(-4, 4, a, b, -.04, 0, .002) for a, b in ((-.09, -.058), (.058, .09))]
for i in range(-122, 123): box(i*.025 - .006, i*.025 + .006, -.06, .06, -.02, -.002, .0015)
for x in (-3, -2, -1, 0, 1, 2, 3): box(x - .004, x + .004, -.09, .09, -.03, -.0015, 0); [disc(x + .05, y, .007, 0, .003, 6, .001) for y in (-.068, .068)]

panel('case', .20, .28, 420); base(-.006); box(-.092, .092, -.132, .132, -.01, 0, .006); box(-.045, .045, -.02, .07, 0, .006, .004); box(-.012, .012, .005, .045, .005, .016, .003); [disc(x, y, .007, 0, .003, 6, .001) for x in (-.075, .075) for y in (-.115, .115)]
panel('hatch', .62, .80, 700); base(-.004); box(-.31, .31, -.40, .40, -.02, 0, .003); box(-.262, .262, -.352, .352, -.02, -.008, .002); box(-.255, .255, -.345, .345, -.02, .004, .004)
for y in (-.22, .22): box(-.30, -.20, y - .03, y + .03, 0, .008, .002); sweep([(-.262, .004), (-.258, .013), (-.250, .016), (-.242, .013), (-.238, .004)], y - .04, y + .04)
box(.17, .23, -.04, .04, 0, .008, .003); box(.19, .21, -.028, .028, .006, .018, .004); [box(-.12, .12, .10 + k*.035, .112 + k*.035, 0, .012, .003) for k in range(5)]; [disc(x, y, .008, 0, .004, 6, .001) for x in (-.286, .286) for y in (-.375, 0, .375)]
for n in ('plate1', 'plate2'): panel(n, .70, .46, 620); base(-.0012); box(-.345, .345, -.225, .225, -.002, 0, .001); box(-.322, .322, -.202, .202, -.001, .0009, .0008); [disc(x, y, .008, 0, .003, 14, .001) for x in (-.31, .31) for y in (-.19, .19)]
panel('bottle', .50, .44, 620); base(); box(-.3, .3, -.20, -.18, -.01, .002, .001); box(-.3, .3, .06, .085, -.01, .003, .001)
bpy.ops.wm.save_as_mainfile(filepath='panels.blend')

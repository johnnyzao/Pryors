"""Detail of the inside of the large container, for height.py. Never sent to the game. blender -b --factory-startup -P panels.py
Everything 2.61 m long repeats along X: ten waves of the wall outside."""
import sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
from relief import *  # noqa: E402,F403
start(11); W, D = .261, .036; T = 2.61
p = []
for i in range(-7, 8): a = i*W; p += [(a, -D), (a + .072, -D), (a + .1305, 0), (a + .2025, 0)]
panel('wall', T, 2.40, 1536); sweep(p, -1.4, 1.4, 'x', .009)
for i in (-3, 2): weld(i*W + .166, -1.3, i*W + .166, 1.3, 0, .005)
for x in (-1.305, 0, 1.305): box(x - .034, x + .034, -1.2, -1.13, -.04, .004, .003)          # feet of the sheet
for i in range(-6, 6): disc(i*W + .166, 1.165, .011, 0, .005, 6, .001)

panel('ceil', T, 2.39, 1536); q = []                         # shallow waves between bows that cross the roof
for i in range(-12, 13): a = i*T/20; q += [(a, 0), (a + .045, 0), (a + .065, -.012), (a + .110, -.012)]
sweep(q, -1.4, 1.4, 'x', .006)
for x in (-1.305, -.435, .435, 1.305):
    box(x - .040, x + .040, -1.4, 1.4, -.02, .020, .005)
    for s in (-1, 1): weld(x + s*.042, -1.3, x + s*.042, 1.3, .001, .004)
    for i in range(8): disc(x, -1.05 + i*.30, .010, .02, .025, 6, .001)

panel('floor', T, .60, 2048); base(-.009)
for i, cut in enumerate((-.35, .85, -.95, .30)):
    y = -.30 + i*.15
    for a, b in ((-1.7, cut), (cut, 1.7)): box(a + .002, b - .002, y + .0025, y + .1475, -.009, random.uniform(-.0022, 0), .003)
    for x in (cut - .05, cut + .05, cut + .62, cut - .62, cut + 1.25):
        for k in (.04, .11): disc((x + 1.305) % T - 1.305, y + k, .008, -.005, -.0032, 16)
for _ in range(26):                                          # gouges of dragged loads
    x, y, g = random.uniform(-1.2, 1.2), random.uniform(-.29, .29), random.uniform(.05, .3); box(x, x + g, y, y + .0012, -.004, .0006, 0)

panel('kick', T, .22, 2048); base(-.006); box(-2, 2, .094, .12, -.02, .003, .003)
for x in (-1.305, 0, 1.305): box(x - 1.300 if x < 0 else x + .005, x - .005 if x < 0 else x + 1.30, -.107, .088, -.01, 0, .003)
for x in [k*T/12 for k in range(-7, 8)]:
    for y in (-.085, .068): disc(x, y, .0085, 0, .004, 6, .001)

panel('tread', T, .28, 2048); base(0)                        # checker plate, a flat painted edge at the top
for i in range(-46, 47):
    for j in range(-5, 4):
        x, y, s = i*T/90, j*.029 - .012, 1 if (i + j) % 2 else -1; c = .7071; l, w = .011, .0032
        put('bar', [(x + u*c - v*s*c, y + u*s*c + v*c, z) for z, k in ((0, 1), (.0022, .55)) for u, v in ((-l*k, -w*k), (l*k, -w*k), (l*k, w*k), (-l*k, w*k))], [(4, 5, 6, 7)] + [(a, (a + 1) % 4, 4 + (a + 1) % 4, 4 + a) for a in range(4)])
for x in [k*T/6 for k in range(-3, 4)]:
    for y in (-.122, .122): disc(x, y, .010, 0, .003, 16, .001)

panel('track', T, .11, 2048); base(-.004); box(-2, 2, .034, .06, -.02, .004, .003); box(-2, 2, -.06, -.034, -.02, .004, .003)   # rail for load straps
for i in range(-14, 14):
    x = (i + .5)*T/26; box(x - .032, x + .032, -.027, .027, -.004, .0005, .004); disc(x, 0, .017, .0005, .002, 24)
for x in [(k + .5)*T/6 for k in range(-4, 4)]: disc(x, .046, .006, .004, .007, 6, .001); disc(x, -.046, .006, .004, .007, 6, .001)

panel('case', .20, .28, 420); base(-.006); box(-.092, .092, -.132, .132, -.01, 0, .006); box(-.045, .045, -.02, .07, 0, .006, .004); box(-.012, .012, .005, .045, .005, .016, .003); [disc(x, y, .007, 0, .003, 6, .001) for x in (-.075, .075) for y in (-.115, .115)]
panel('galv', .60, .12, 700); base(); [box(x, x + .02, -.1, .1, -.01, .0025, .001) for x in (-.2, .08, .24)]
for n, w, h, px in (('notice', .40, .52, 420), ('way', .90, .30, 800)): panel(n, w, h, px); base(-.0008); box(-w/2 + .005, w/2 - .005, -h/2 + .005, h/2 - .005, -.001, 0, .0004); [disc(x, y, .006, 0, .002, 12, .001) for x in (-w/2 + .022, w/2 - .022) for y in (-h/2 + .022, h/2 - .022)]
panel('bottle', .50, .44, 620); base(); box(-.3, .3, -.20, -.18, -.01, .002, .001); box(-.3, .3, .06, .085, -.01, .003, .001)
bpy.ops.wm.save_as_mainfile(filepath='panels.blend')

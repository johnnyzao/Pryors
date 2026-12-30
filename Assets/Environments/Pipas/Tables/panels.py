"""Detail for the textures of the betting table, metres. None of this goes to the game. blender -b --factory-startup -P panels.py"""
import sys, math, random
from pathlib import Path
import bpy
ROOT = next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
from relief import *  # noqa: E402,F403
start(23)
H = .62                                                              # height of a body panel


def ring(x0, x1, y0, y1, t, z0, z1, b=.002):
    for q in ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0, y1), (x1 - t, x1, y0, y1)): box(*q, z0, z1, b)


def bolts(P, r=.006, z=0., up=.004):
    for x, y in P: disc(x, y, r*1.5, z, z + .0012, 18); disc(x, y, r, z, z + up, 14, up*.6)


def torus(x, y, r, t, z, up, n=64):
    V, F = [], []
    for i in range(n):
        a = 6.28319*i/n
        for k in range(7): q = 3.14159*k/6; rr = r + t*math.cos(q); V.append((x + rr*math.cos(a), y + rr*math.sin(a), z + up*math.sin(q)))
    F = [(i*7 + k, ((i + 1) % n)*7 + k, ((i + 1) % n)*7 + k + 1, i*7 + k + 1) for i in range(n) for k in range(6)]
    put('torus', V, F)


def body(w):
    """Riveted plate: folded rim above and below, welds down both sides."""
    base(-.004)
    for s in (-1, 1):
        box(-w/2 - .1, w/2 + .1, s*(H/2 - .022) - .022, s*(H/2 - .022) + .022, -.02, .002, .002)
        n = max(3, round(w/.09)); bolts([(-w/2 + (i + .5)*w/n, s*(H/2 - .022)) for i in range(n)], .0055, .002)
        weld(s*(w/2 - .006), -H/2 + .05, s*(w/2 - .006), H/2 - .05, -.004, .003)


def louvres(x, y0, n, w, step=.042):
    ring(x - w/2 - .022, x + w/2 + .022, y0 - .022, y0 + n*step + .012, .008, -.004, .001, .002)
    for i in range(n):
        y = y0 + i*step; P = [(y, -.004), (y + .003, .013), (y + .008, .016), (y + .020, .009), (y + .030, -.004)]
        sweep(P, x - w/2, x + w/2, 'y', .0015); box(x - w/2, x + w/2, y - .009, y - .0005, -.016, -.012, 0)


def hinge(x, y, side):
    box(min(x, x + side*.075), max(x, x + side*.075), y - .017, y + .017, 0, .007, .002)
    for i in range(3): box(x - .011, x + .011, y - .030 + i*.021, y - .030 + i*.021 + .018, 0, .016, .005)
    bolts([(x + side*.030, y), (x + side*.060, y)], .005, .007, .003)


panel('louvre', .44, H, 900); body(.44); louvres(0, -.03, 6, .25); louvres(0, -.22, 3, .25)
panel('hatch', .52, H, 1050); body(.52)
ring(-.215, .215, -.245, .245, .020, -.004, .005, .002); box(-.188, .188, -.218, .218, -.02, .004, .004); ring(-.172, .172, -.202, .202, .009, .003, .0085, .003)
bolts([(sx*.205, y) for sx in (-1, 1) for y in (-.16, -.05, .05, .16)] + [(x, sy*.235) for sy in (-1, 1) for x in (-.15, -.05, .05, .15)], .0042, .005, .0022)
for y in (-.150, .150): hinge(-.196, y, 1)
box(.150, .222, -.030, .030, 0, .008, .002); box(.140, .236, -.010, .010, .006, .018, .004); disc(.182, 0, .013, .008, .024, 24, .003); bolts([(.160, -.021), (.160, .021), (.212, -.021), (.212, .021)], .0035, .008, .002)
panel('cashback', .72, H, 1200); body(.72); ring(-.33, .33, -.25, .25, .024, -.004, .003, .002); bolts([(sx*.318, y) for sx in (-1, 1) for y in (-.2, -.1, 0, .1, .2)] + [(x, sy*.238) for sy in (-1, 1) for x in (-.24, -.12, 0, .12, .24)], .005, .003)
panel('cash', .56, .40, 1000); base(0); ring(-.275, .275, -.195, .195, .018, -.01, .005, .003); ring(-.20, .20, .062, .132, .014, 0, .006, .003); box(-.183, .183, .080, .114, -.03, -.026, 0)
box(-.186, .186, .079, .115, -.001, .0008, 0)
weld(-.255, -.17, -.255, .17, 0, .003); weld(.255, -.17, .255, .17, 0, .003); bolts([(sx*.262, sy*.182) for sx in (-1, 1) for sy in (-1, 1)] + [(sx*.262, 0) for sx in (-1, 1)] + [(x, sy*.186) for sy in (-1, 1) for x in (-.13, 0, .13)], .006, .005)
box(-.05, .05, .012, .05, 0, .008, .002); bolts([(-.036, .031), (.036, .031)], .005, .008)
panel('side', .72, .40, 1000); base(0); ring(-.355, .355, -.195, .195, .012, -.01, .004, .002); weld(-.33, -.16, .33, -.16, 0, .003); bolts([(sx*.34, sy*.18) for sx in (-1, 1) for sy in (-1, 1)], .006, .004)

# end of the body with a film reel bolted on
panel('reel', .98, H, 1500); body(.98); R = .272
torus(0, 0, R, .010, .022, .012); V, F_ = [], []
hole = lambda x, y: any(math.hypot(x - .158*math.cos(a), y - .158*math.sin(a)) < .061 for a in [6.28319*i/6 + .5236 for i in range(6)])
N = 260; g = .56/N; idx = {}
for i in range(N):
    for j in range(N):
        x, y = -.28 + (i + .5)*g, -.28 + (j + .5)*g
        if math.hypot(x, y) < R and not hole(x, y): k = len(V); V += [(x - g/2, y - g/2, .024), (x + g/2, y - g/2, .024), (x + g/2, y + g/2, .024), (x - g/2, y + g/2, .024)]; F_.append((k, k + 1, k + 2, k + 3))
put('plate', V, F_)
for i in range(6): a = 6.28319*i/6 + .5236; torus(.158*math.cos(a), .158*math.sin(a), .061, .005, .022, .008, 48)
torus(0, 0, .058, .006, .023, .009, 40); disc(0, 0, .040, .020, .034, 36, .004); disc(0, 0, .016, .030, .050, 6, .002); bolts([(.049*math.cos(k*1.0472), .049*math.sin(k*1.0472)) for k in range(6)], .0038, .024, .004)
for k in range(24): bolts([(.243*math.cos(k*.2618), .243*math.sin(k*.2618))], .003, .024, .003)
for s in (-1, 1): bolts([(s*.40, y) for y in (-.20, -.07, .07, .20)], .006, -.004); box(s*.40 - .022, s*.40 + .022, -.25, .25, -.02, -.001, .002)

panel('band', 3.0, .09, 2048); base(0)                               # tile along X: steel edge of the top
box(-1.7, 1.7, .036, .06, -.01, .003, .002); box(-1.7, 1.7, -.06, -.036, -.01, .003, .002); bolts([(-1.5 + (i + .5)*.1875, 0) for i in range(16)], .009, 0, .006)
for x in (-.75, .75): weld(x, -.036, x, .036, 0, .003)
panel('post', .62, .11, 900); base(0); box(-.4, .4, .038, .06, -.01, .003, .002); box(-.4, .4, -.06, -.038, -.01, .003, .002); bolts([(-.27 + i*.135, 0) for i in range(5)], .008); weld(-.31, 0, -.292, 0, 0, .003)
panel('hood', 1.70, .30, 1900); base(0); ring(-.85, .85, -.15, .15, .016, -.01, .004, .002)
for c in (-.60, -.20, .20, .60):
    for i in range(4): y = -.075 + i*.040; sweep([(y, 0), (y + .003, .012), (y + .008, .014), (y + .022, .006), (y + .028, 0)], c - .115, c + .115, 'y', .001); box(c - .115, c + .115, y - .008, y - .0005, -.001, .0005, 0)
for x in (-.40, 0, .40): box(x - .014, x + .014, -.135, .135, 0, .006, .003)
bolts([(x, y) for x in (-.80, -.40, 0, .40, .80) for y in (-.12, .12)], .0055, .005)
panel('hoodend', .34, .16, 420); base(0); ring(-.17, .17, -.08, .08, .010, -.01, .004, .002); bolts([(-.12, 0), (.12, 0), (0, 0)], .006, 0)
panel('tray', .34, .13, 700); base(-.002); ring(-.17, .17, -.065, .065, .013, -.01, .004, .003); bolts([(sx*.1635, sy*.0585) for sx in (-1, 1) for sy in (-1, 1)], .0035, .004, .0015)
for i in range(4):
    x = -.1155 + i*.077; sweep([(x + .038*k/6, -.013*math.sqrt(max(0, 1 - (k/6)**2)) - .001) for k in range(-6, 7)], -.053, .053, 'x')
panel('foot', .20, .20, 400); base(0); ring(-.1, .1, -.1, .1, .006, -.01, .003, .003); bolts([(sx*.068, sy*.068) for sx in (-1, 1) for sy in (-1, 1)], .011, 0, .009)
panel('rim', 1.0, .10, 1024); base(0); box(-.6, .6, .042, .06, -.01, .003, .003); box(-.6, .6, -.06, -.042, -.01, .003, .003); bolts([(-.5 + (i + .5)*.25, 0) for i in range(4)], .010, 0, .006)
panel('lockplate', .10, .11, 300); base(0); ring(-.05, .05, -.055, .055, .008, -.01, .002, .003); disc(0, -.008, .014, 0, .003, 28, .001); box(-.003, .003, -.026, -.008, .001, .0045, 0); bolts([(sx*.037, sy*.042) for sx in (-1, 1) for sy in (-1, 1)], .003, .002, .0015)
panel('number', .11, .11, 300); base(0); box(-.05, .05, -.05, .05, -.004, .004, .004); bolts([(sx*.041, sy*.041) for sx in (-1, 1) for sy in (-1, 1)], .0032, .004, .0015)
panel('bar', .80, .06, 900); base(0); [box(-.5, .5, -.03 + i*.002, -.0292 + i*.002, -.001, .0001 + .0002*random.random(), 0) for i in range(30)]
panel('plain', .50, .30, 600); base(0); weld(-.24, 0, .24, 0, 0, .0028); [disc(random.uniform(-.24, .24), random.uniform(-.14, .14), random.uniform(.004, .012), -.001, .0003, 18) for _ in range(9)]
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).resolve().parent/'panels.blend'))

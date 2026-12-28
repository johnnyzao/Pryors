"""Pieces of the CaveWork sheet. blender -b --factory-startup --python-exit-code 1 -P build.py"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pecas import Make, piece, run  # noqa: E402
S, C, PI = math.sin, math.cos, math.pi


def frame(k, m, lod, low):
    """Top 154 x 58 at 78, the height of the things that stand on it."""
    k.bx(m, (-29, -77, 73), (29, 77, 78), {'t': ('top', (0, 0, 1, .955)), 'fk': ('top', (0, .955, 1, 1)), 'lr': ('top', (0, .955, .37, 1)), **({'b': ('top', (0, .1, 1, .2))} if lod == 0 else {})}, .35 if lod == 0 else 0)
    for x in (-26, 20):
        for y in (-74, 68): k.strip(m, (x, y, 1), (x + 6, y + 6, 73), 2, 'green', 'fklr', .1 + (x + y + 100)/500, run=120); k.bx(m, (x - 1, y - 1, 0), (x + 7, y + 7, 1), {'fklrt': 'black'}) if lod == 0 else None
    for x in (-26, 23): k.bx(m, (x, -68, 65), (x + 3, 68, 73), {'fk': 'beam', **({'b': 'beam'} if lod < 2 else {})})
    for y in (-73, 69): k.strip(m, (-20, y, 65), (20, y + 4, 73), 0, 'green', 'lr', .3, run=120); k.strip(m, (-20, y, 12 if low else 16), (20, y + 4, 16 if low else 20), 0, 'green', 'lrt', .5, run=120) if lod < 2 or low else None


def ammo(k, m, x, y, z, a=0., n=1):
    w, d, h = 22, 13, 24
    P = lambda p: (x + p[0]*C(a) - p[1]*S(a), y + p[0]*S(a) + p[1]*C(a), z + p[2]); T = lambda p: (p[0]*C(a) - p[1]*S(a), p[0]*S(a) + p[1]*C(a), p[2])
    for q, nn, t in (([(d, w, h), (d, -w, h), (d, -w, 0), (d, w, 0)], (1, 0, 0), (0, 0, 1, 1)), ([(-d, w, h), (d, w, h), (d, w, 0), (-d, w, 0)], (0, 1, 0), (0, 0, .35, 1)), ([(d, -w, h), (-d, -w, h), (-d, -w, 0), (d, -w, 0)], (0, -1, 0), (.75, 0, .3, 1)), ([(-d, w, h), (-d, -w, h), (d, -w, h), (d, w, h)], (0, 0, 1), (.25, .3, .98, .5))): k.face(m, [P(p) for p in q], T(nn), 'ammo', [(t[0], t[1]), (t[2], t[1]), (t[2], t[3]), (t[0], t[3])])
    if k.lod == 0: k.wire(m, [P(p) for p in ((0, 6, h), (0, 5, h + 3), (0, -5, h + 3), (0, -6, h))], .6, 5, 'dark')


def carton(k, m, x, y, z, w, d, h, a):
    P = lambda p: (x + p[0]*C(a) - p[1]*S(a), y + p[0]*S(a) + p[1]*C(a), z + p[2]); T = lambda p: (p[0]*C(a) - p[1]*S(a), p[0]*S(a) + p[1]*C(a), p[2]); w, d = w/2, d/2
    for q, nn, t in (([(d, w, h), (d, -w, h), (d, -w, 0), (d, w, 0)], (1, 0, 0), (0, 0, 1, 1)), ([(-d, w, h), (d, w, h), (d, w, 0), (-d, w, 0)], (0, 1, 0), (0, .05, .42, .7)), ([(d, -w, h), (-d, -w, h), (-d, -w, 0), (d, -w, 0)], (0, -1, 0), (0, .05, .42, .7)), ([(-d, w, h), (-d, -w, h), (d, -w, h), (d, w, h)], (0, 0, 1), (0, 0, 1, .55))): k.face(m, [P(p) for p in q], T(nn), 'box', [(t[0], t[1]), (t[2], t[1]), (t[2], t[3]), (t[0], t[3])])


def jerry(k, m, x, y, z):
    k.bx(m, (x - 8, y - 17, z), (x + 8, y + 17, z + 43), {'fk': 'jerry', 'lrt': ('jerry', (.0, .02, .1, .98))}, 1.6 if k.lod == 0 else 0)
    if k.lod < 2: [k.wire(m, [(x + q, y - 9, z + 43), (x + q, y - 8, z + 48), (x + q, y + 6, z + 48), (x + q, y + 7, z + 43)], .8, 5, 'dark') for q in ((-4, 0, 4) if k.lod == 0 else (0,))]; k.tube(m, (x, y + 12.5), 2, 2.8, z + 43, z + 47, k.n(10), 'dark', 'dark')


def bag(k, m, x, y, z, w=30, h=26, d=15): k.puff(m, (x - d, y - w, z), (x + d, y + w, z + h), min(h, d*2)*.40, 'bag', 'bag', dome=1.5); k.lod < 2 and k.wire(m, [(x + d - 1, y - 14, z + h*.72), (x + d - 3, y - 11, z + h + 6), (x + d - 4, y + 11, z + h + 6), (x + d - 1, y + 14, z + h*.72)], .9, 5, 'black')


@piece
def CaveBench(k, m, lod):
    """Workbench with three drawers at its -Y end, 154 x 58 x 78."""
    frame(k, m, lod, False); k.bx(m, (-22, -67, 24), (25, -26, 65), {'lrkb': ('green', (0, 0, .4, 1)), 'f': 'drawers'})
    if lod < 2: [k.wire(m, [(25, -39, z), (28.4, -40.5, z), (28.4, -52.5, z), (25, -54, z)], .7, 5, 'steel') for z in (59.5, 47.7, 33.4)]


@piece
def CaveBenchLow(k, m, lod):
    """The same bench with a board below and its load."""
    frame(k, m, lod, True); k.bx(m, (-24, -70, 14), (24, 70, 16), {'t': 'deck', 'fk': ('deck', (0, 0, 1, .1))}); ammo(k, m, 4, 42, 16, .06); ammo(k, m, 2, -4, 16, -.05); bag(k, m, 2, -44, 16, 24, 25, 17)


@piece
def CaveVice(k, m, lod):
    k.tube(m, (0, 0), 2, 7, 0, 3, k.n(12), 'dark', 'dark'); k.bx(m, (-9, -4, 3), (6, 4, 13), {'fklrt': 'green'}); k.bx(m, (4, -7.5, 9), (8, 7.5, 19), {'fklrt': 'green'}); k.bx(m, (14, -7.5, 9), (18, 7.5, 19), {'fklrt': 'green'})
    if lod < 2: k.bx(m, (8, -7, 15), (9, 7, 19.4), {'flrt': 'chrome'}); k.bx(m, (13, -7, 15), (14, 7, 19.4), {'klrt': 'chrome'}); k.wire(m, [(6, 0, 11), (26, 0, 11)], 1.5, 8, 'chrome', ends=True); k.wire(m, [(24.5, -8, 6), (24.5, 8, 16)], .7, 6, 'chrome', ends=True)


@piece
def CavePencils(k, m, lod):
    """Tin of pencils and a coil of cable."""
    k.tube(m, (0, 0), 2, 4.2, 0, 11, k.n(14), 'steel', None); k.tube(m, (0, 0), 2, 4, 7, 8, k.n(12), 'steel', 'black'); [k.wire(m, [(0, 0, 2), (4.4*C(a), 4.4*S(a), 12), (6.6*C(a), 6.6*S(a), 17 + 1.5*S(a*5))], .4, 4, r, ends=True) for a, r in ((.3, 'pencil'), (1.5, 'red'), (2.6, 'pencil'), (3.9, 'black'), (5.2, 'pencil'))] if lod < 2 else None
    n = k.n(20, 6); [k.wire(m, [(r*C(t) + dx, 30 + r*S(t), z) for t in [2*PI*j/n for j in range(n + 1)]], 1., 5, 'cable', run=400, sub_=(0, 0, 1, .1), closed=True) for r, z, dx in ((13, 1, 0), (11, 1, .5), (12.2, 2.8, -.6), (12.6, 4.4, .3))[:(4, 3, 1)[lod]]]


@piece
def CaveTools(k, m, lod):
    """Tool board, 130 x 80, centre at 0. The empty outline stays for the hammer that is out."""
    k.bx(m, (0, -65, -40), (2, 65, 40), {'f': 'board', 'lrtb': ('deck', (0, 0, 1, .1))})
    if lod == 0: sx = lambda v: 65 - v/8; sz = lambda v: 40 - v/8; [k.wire(m, [(2, sx(x), sz(110)), (4.4, sx(x), sz(110)), (4.4, sx(x), sz(330))], 1.1, 6, 'deck', ends=True) for x in (70, 170)]; [k.bx(m, (2, sx(x + 36), sz(100)), (5.4, sx(x - 40), sz(62)), {'flrtb': r}) for x, r in ((70, 'chrome'), (170, 'black'))]; [k.wire(m, [(3.4, sx(620 + i*52), sz(228)), (3.4, sx(620 + i*52), sz(312))], 1.4, 6, r, ends=True) for i, r in enumerate(('red', 'pencil', 'black', 'red', 'black'))]


@piece
def CaveShelf(k, m, lod):
    """Heavy steel shelf, 216 x 48 x 205, four boards and their load. Origin at the wall."""
    Z = (18, 68, 118, 168)
    for y in (-108, 103):
        for x in (2, 43): k.bx(m, (x, y, 0), (x + 5, y + 5, 205), {'fk': 'post', 'lr': ('post', (.1, 0, .9, 1))})
        if lod < 2: [k.wire(m, [(5, y + 2.5, a), (45, y + 2.5, a + 45)], .7, 4, 'dark') for a in (20, 120)]
    for z in Z: k.bx(m, (3, -103, z - 6), (47, 103, z - 2), {'fk': ('dark', (0, 0, 1, 1)), **({'b': 'deck'} if lod < 2 else {})}); k.strip(m, (1, -107, z - 2), (49, 107, z), 1, 'deck', 'fkt', 0, (0, 1), 216)
    if lod == 0: [k.wire(m, [(4, -104, a), (4, 104, b)], .5, 4, 'dark') for a, b in ((20, 165), (165, 20))]
    ammo(k, m, 26, 78, 168, .05); ammo(k, m, 25, 30, 168, -.08); carton(k, m, 25, -30, 168, 44, 36, 26, .07); carton(k, m, 24, -78, 168, 46, 36, 34, -.06); carton(k, m, 24, -76, 202, 38, 30, 20, .22)
    bag(k, m, 25, 68, 118, 32, 25, 16); [carton(k, m, 25, y, 118 + z, 40, 34, 22, a) for y, z, a in ((-20, 0, .04), (-66, 0, -.05), (-42, 22, .12))]
    [jerry(k, m, 26, y, 68) for y in (84, 46)]; k.puff(m, (6, -30, 68), (44, 24, 86), 3, 'tarp', 'tarp', cuv=lambda x, y: (.5 - y/80, .10), dome=1); k.puff(m, (7, -92, 68), (43, -38, 80), 3, 'tarp', 'tarp', cuv=lambda x, y: (.5 + y/200, .5), dome=1, suv=(.25, .8))
    jerry(k, m, 27, 84, 18); bag(k, m, 25, 22, 18, 34, 27, 17); ammo(k, m, 26, -44, 18, .1); ammo(k, m, 24, -84, 18)


@piece
def CaveStool(k, m, lod):
    n = k.n(20, 6); k.tube(m, (0, 0), 2, 18, 60, 63.5, n, ('deck'), 'stool', 'black', 18.6); k.tube(m, (0, 0), 2, 2.4, 22, 60, k.n(10, 4), 'chrome'); k.tube(m, (0, 0), 2, 4, 18, 26, k.n(10, 4), 'dark', 'dark', 'dark')
    for a in (.78, 2.35, 3.93, 5.5): k.wire(m, [(3*C(a), 3*S(a), 24), (14*C(a), 14*S(a), 20), (21*C(a), 21*S(a), 1)], 1.3, 6, 'dark')
    k.wire(m, [(17.4*C(2*PI*i/n), 17.4*S(2*PI*i/n), 13) for i in range(n + 1)], 1, 6, 'chrome', closed=True) if lod < 2 else None
    k.wire(m, [(-14, 0, 59), (-21, 0, 62), (-22, 0, 88)], 1.1, 5, 'dark'); f = lambda u, v: (-22.5 + 5*(2*u - 1)**2, 16 - 32*u, 96 - 14*v); k.grid(m, f, 6, 1, 'stool', -1, both=True, lo=(2, 1))


@piece
def CaveBin(k, m, lod):
    n = k.n(18, 6); q = [2*PI*i/n for i in range(n + 1)]
    for s, r in ((1, 0), (-1, .3)): k.grid(m, lambda u, v: ((11 + 4*v - r)*C(2*PI*u), (11 + 4*v - r)*S(2*PI*u), 33*v), 18, 1, 'wire', s, lambda u, v: ((u*4) % 1 if u < 1 else 1, 1 - v), lo=(6, 1)) if lod < 2 or s > 0 else None
    k.wire(m, [(15.2*C(t), 15.2*S(t), 33) for t in q], .7, 5, 'chrome', closed=True); k.tube(m, (0, 0), 2, 14, 24, 25, n, 'black', 'black')
    for x, y, z, r in ((-3, 4, 29, 6.5), (5, -4, 30, 6), (2, 6, 34, 5), (24, 12, 4, 4.6), (-20, 20, 3.6, 4))[:(5, 5, 2)[lod]]: k.puff(m, (x - r, y - r, z - r), (x + r, y + r*.9, z + r), r*.75, 'paper', 'paper', dome=.5, bend=2, low=True)


@piece
def CaveReel(k, m, lod):
    n = k.n(20, 7)
    for y0, y1 in ((-14, -12.5), (12.5, 14)): k.tube(m, (0, 23), 1, 20, y0, y1, n, 'dark', 'disc', 'disc')
    k.tube(m, (0, 23), 1, 14.5, -12.5, 12.5, n, 'cable'); k.tube(m, (0, 23), 1, 3, -19, 19, 8, 'chrome', 'black', 'black')
    if lod < 2: [k.wire(m, [(-17, y, 1), (-17, y, 1.2), (0, y, 23), (17, y, 1.2)], 1.2, 6, 'dark') for y in (-17, 17)]; k.wire(m, [(-10, -17, 14), (-14, -17, 46), (-14, 17, 46), (-10, 17, 14)], 1.1, 6, 'dark'); k.wire(m, [(14, 5, 23), (17, 6, 8), (26, 10, 1), (40, 2, 1), (46, -14, 1), (36, -24, 1)], 1, 6, 'cable', run=300, sub_=(0, 0, 1, .1))


@piece
def CaveTrolley(k, m, lod):
    """Tool trolley, 72 x 42 x 86."""
    for z in (20, 72): k.tray(m, -21, 21, -36, 36, z, z + 9, 'dark', 'dark', lod, .8) if lod < 2 else k.bx(m, (-21, -36, z), (21, 36, z + 9), {'flrkt': 'dark'})
    if lod < 2: k.bx(m, (20.4, -36, 20), (21, 36, 29), {'fkt': 'dark'}); k.bx(m, (20.4, -36, 72), (21, 36, 81), {'fkt': 'dark'}); [k.bx(m, (-21, -36, z), (21, 36, z + .3), {'b': 'dark'}) for z in (20, 72)]
    for x in (-19.5, 19.5):
        for y in (-34.5, 34.5): k.wire(m, [(x, y, 9), (x, y, 80)], 1.2, 6, 'steel'); k.tube(m, (x, 5), 1, 5, y - 1.5, y + 1.5, k.n(12), 'black', 'black', 'black') if lod < 2 else None
    k.wire(m, [(-19.5, 34.5, 80), (-19.5, 42, 90), (19.5, 42, 90), (19.5, 34.5, 80)], 1.2, 6, 'steel'); ammo(k, m, -4, -10, 73, .1); jerry(k, m, 0, 12, 21); carton(k, m, 0, -20, 21, 24, 24, 16, .1)
    if lod == 0: k.wire(m, [(10, 14, 74), (4, 32, 74)], 1, 6, 'red', ends=True); k.wire(m, [(-8, 18, 74), (-12, 32, 74)], .8, 6, 'chrome', ends=True); bag


run(__file__, 'CaveWork', [1024, 2048])

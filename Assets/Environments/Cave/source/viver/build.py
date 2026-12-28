"""Pieces of the CaveHome sheet. blender -b --factory-startup --python-exit-code 1 -P build.py"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pecas import W, Make, add, piece, run, tilt  # noqa: E402
S, C, PI = math.sin, math.cos, math.pi


@piece
def CaveBed(k, m, lod):
    """Old iron bed, 95 x 200, its back along the wall. Head at -Y."""
    def arch(y, h, bars):
        r = 12; a = [(r - r*C(t), h - r + r*S(t)) for t in [PI/2*i/k.n(4) for i in range(k.n(4) + 1)]]; pts = [(4, y, 0)] + [(4 + x, y, z) for x, z in a] + [(91 - x, y, z) for x, z in a[::-1]] + [(91, y, 0)]; k.wire(m, pts, 1.9, 8, 'green', .02*bars)
        for z in (30, h*.62): k.wire(m, [(4, y, z), (91, y, z)], 1.2, 6, 'green', .5)
        for i in range(bars if lod < 2 else 3): x = 4 + 87*(i + 1)/((bars if lod < 2 else 3) + 1); k.wire(m, [(x, y, 30), (x, y, h - .5)], .9, 6, 'green', .1*i)
        if lod == 0: [k.tube(m, (x, y), 2, 2.6, 0, 3, 8, 'black', 'black') for x in (4, 91)]
    arch(-99, 98, 6); arch(99, 70, 5)
    for x in (4, 90): k.strip(m, (x - 1, -98, 26), (x + 2, 98, 32), 1, 'green', 'fktb', .1)
    k.bx(m, (6, -97, 28), (90, 97, 30), {'b': 'dull'}) if lod == 0 else None
    k.puff(m, (5, -95, 31), (92, 95, 47), 5, 'ticking', 'mattress', lambda x, y: (.5 - y/192, .5 - (x - 48)/88), 1.5)
    # blanket thrown across, hanging in front, turned down near the pillow
    prof = [(5, 48), (11, 51), (30, 52.4), (62, 52.6), (84, 51.8), (92.5, 48.8), (95.5, 40), (96, 30), (96.8, 18)]; L = [0]
    for a, b in zip(prof, prof[1:]): L.append(L[-1] + math.dist(a, b))
    def f(u, v):
        t = u*L[-1]; i = next(q for q in range(len(prof) - 1) if t <= L[q + 1] + 1e-6); g = (t - L[i])/(L[i + 1] - L[i]); x, z = [prof[i][q] + g*(prof[i + 1][q] - prof[i][q]) for q in (0, 1)]; h = max(0, (47 - z)/30); w = S(v*2*PI*4.2 + 1.1*S(u*4)); y = 90 - 118*v - 9*S(u*2.6) + 7*h*(.5 - v)
        return x + h*(2.6*w + 1.4), y, z + (1 - h)*(1.1*w + .9*S(v*9 + u*7)) + 1.8*max(0, 1 - abs(v - .93)/.07)*(1 - h) - h*3*S(v*3 + 1)
    k.grid(m, f, 14, 16, 'blanket', -1, lambda u, v: (1 - v, u), both=lod < 2, lo=(4, 3))
    k.pillow(m, 62, 42, 15, (7, 8), tilt(49, -73, 53.5, -.12, 1.50), 'pillow')


@piece
def CaveNight(k, m, lod):
    """Crate for a night table, lamp, mug and alarm clock. 46 x 44 x 48."""
    k.bx(m, (0, -23, 0), (44, 23, 48), {'fklr': 'crate'}); k.strip(m, (-1, -24, 48), (45, 24, 50), 1, 'plank', 'fklrt', .3)
    if lod == 2: k.tube(m, (15, -12), 2, 5, 50, 84, 3, 'black', 'black'); return
    k.tube(m, (14, -11), 2, 7.5, 50, 52, k.n(12), 'black', 'black'); k.wire(m, [(14, -11, 52), (11, -11, 70), (17, -9, 83), (24, -6, 84)], .7, 5, 'black'); d = [(23, -6.5, 86.5), (27, -4.5, 82), (31, -2.5, 77.5)]; k.wire(m, d, [2.4, 5.5, 8.5], 12, 'green', .4); k.wire(m, d[::-1], [8.3, 5.3, .3], 12, 'glow')
    k.tube(m, (30, 12), 2, 4, 50, 59, k.n(12), 'mug', 'dkcloth'); k.wire(m, [(30, 16, 57.5), (30, 19, 57), (30, 19, 53), (30, 16, 52)], .6, 5, 'mug')
    k.tube(m, (6, 56.5), 0, 6, 25, 29, k.n(14), 'black', 'alarm', 'black')
    if lod == 0: [k.tube(m, (27, y), 2, 2, 62, 64, 8, 'brass', 'brass') for y in (3, 9)]; [k.wire(m, [(27, 6 + s*3, 51.5), (27, 6 + s*5, 50)], .5, 4, 'black') for s in (1, -1)]


@piece
def CaveSafe(k, m, lod):
    k.bx(m, (0, -24, 3), (48, 24, 50), {'f': 'safe', 'klrt': ('safe', (.15, .60, .46, .84))}, .8 if lod == 0 else 0)
    for x in (4, 38):
        for y in (-22, 16): k.bx(m, (x, y, 0), (x + 6, y + 6, 3), {'fklr': 'black'}) if lod < 2 else None
    k.tube(m, (-3.2, 29.5), 0, 4.4, 48, 51, k.n(14), 'steel', 'steel'); k.tube(m, (-3.2, 29.5), 0, 2.6, 51, 53, k.n(10), 'black', 'black')
    if lod < 2: k.wire(m, [(48, -3.2, 17.5), (51.5, -3.2, 17.5)], 1.6, 8, 'steel', ends=True); k.wire(m, [(51.5, -8, 20), (51.5, 1.5, 15)], .8, 6, 'steel', ends=True)


@piece
def CaveCrate(k, m, lod):
    """Shipping crate used as a table, canvas folded on top. 104 x 84 x 85."""
    k.bx(m, (-42, -52, 0), (42, 52, 85), {'fk': 'crate', 'lr': 'crate'}, 0); k.strip(m, (-42.5, -52.5, 85), (42.5, 52.5, 87), 1, 'plank', 'fklr', .1); [k.strip(m, (-42.5 + i*17, -52.5, 85), (-25.8 + i*17, 52.5, 87.2), 1, 'plank', 't', .02 + .13*(i % 4), (.5*(i % 2), .5 + .5*(i % 2))) for i in range(5)]
    for s in (1, -1):
        if lod < 2: x = s*42; k.wire(m, [(x, 16, 58), (x + s*3, 13, 52), (x + s*3.4, 0, 47), (x + s*3, -13, 52), (x, -16, 58)], 1.2, 6, 'fringe')
    for i, (a, b) in enumerate(((0, 0), (1.5, 2))): k.puff(m, (-16 + a, -30 + b, 87 + i*6), (24 - a, 26 - b, 93.5 + i*6), 3, 'canvas', 'blanket', dome=1.2)


@piece
def CaveBoard(k, m, lod):
    """Cork board on the wall, 110 x 70, centre at 0."""
    k.label(m, -53, 53, -33, 33, 1.4, 'cork')
    for lo, hi, a in (((0, -56, 33), (3, 56, 36), 1), ((0, -56, -36), (3, 56, -33), 1), ((0, 53, -33), (3, 56, 33), 2), ((0, -56, -33), (3, -53, 33), 2)): k.strip(m, lo, hi, a, 'plank', 'flrtb' if lod < 2 else 'f', .2, (.05, .3))


@piece
def CaveCoat(k, m, lod):
    """Board with hooks and a work jacket, 62 wide. Origin at the board."""
    k.strip(m, (0, -31, -4), (2, 31, 4), 1, 'plank', 'flrtb', .4, (.5, 1))
    if lod < 2: [k.wire(m, [(2, y, 1), (6, y, .5), (6.5, y, 4)], .6, 5, 'steel') for y in (-22, 0, 22)]
    def f(u, v): h = 7 + 17*min(1, (v/.22)**.8) - 2*v; y = (.5 - u)*2*h; t = S(PI*u); return 2 + (5 + 5*v)*t**.55 + 1.3*S(u*17 + 2*v)*min(1, v*3)*t, y + 1.5*S(v*4), 1 - 76*v - 2.5*S(u*9)*(v > .97) - 5*(1 - t)*(1 - v)
    k.grid(m, f, 10, 9, 'jacket', 1, lo=(3, 2))
    for s in (1, -1): k.wire(m, [(5, s*15, -13), (5.5, s*22, -26), (6.5, s*23.5, -44), (7.5, s*21.5, -64)], [4.5, 6, 5.6, 4.8], 8, 'jacket', sub_=(.05, .1, .45, .5), ends=lod < 2)


@piece
def CaveBucket(k, m, lod):
    n = k.n(16, 5); k.tube(m, (0, 0), 2, 12, 0, 28, n, 'zinc', None, None, 15.5); k.wire(m, [(15.6*C(2*PI*i/n), 15.6*S(2*PI*i/n), 28) for i in range(n + 1)], .7, 5, 'zinc', closed=True) if lod < 2 else None; k.tube(m, (0, 0), 2, 14.6, 23, 24, n, 'black', 'dkcloth')
    k.wire(m, [(-4, 3, 6), (-24, 16, 138)], 1.2, 6, 'plank', .3, sub_=(0, .1, 1, .4), ends=True)
    if lod < 2: k.wire(m, [(0, -15.5, 27), (13, -9, 22), (17.4, 0, 20), (13, 9, 22), (0, 15.5, 27)], .45, 4, 'steel'); [k.wire(m, [(-4, 3, 22), (4 + 11*C(a), 11*S(a), 27), (4 + 16.5*C(a), 16.5*S(a), 24), (4 + 17.5*C(a), 17.5*S(a), 15)], [2.6, 2, 1.7, 1], 5, 'fringe', .1*a) for a in (-1.2, -.7, -.2, .3, .8, 1.3)]


@piece
def CaveHose(k, m, lod):
    """Coiled hose leaning on the wall."""
    n = k.n(26, 8)
    for i, (r, x) in enumerate(((27, 5), (24.5, 8.6), (22.5, 4.6), (28, 11.5))[:(4, 3, 2)[lod]]): k.wire(m, [(x + 5*(1 - S(t)) + .8*S(3*t + i), r*C(t) + i*.7, 29 + r*S(t)) for t in [2*PI*j/n for j in range(n + 1)]], 1.75, 7, 'hose', .1*i, 120, (0, 0, 1, .2), closed=True)
    if lod < 2: k.wire(m, [(12, 27, 27), (20, 36, 6), (30, 40, 1.8), (44, 30, 1.8)], 1.75, 7, 'hose', .3, 120, (0, 0, 1, .2)); k.wire(m, [(44, 30, 1.8), (52, 24, 1.8)], [2.2, 1.4], 7, 'brass', ends=True)


@piece
def CaveMat(k, m, lod): k.bx(m, (-28, -46, 0), (28, 46, 1.4), {'t': 'mat', 'fklr': ('mat', (0, 0, 1, .04))})


@piece
def CaveBoots(k, m, lod):
    for y, a in ((-9, .12), (8, -.35)):
        P = lambda p, y=y, a=a: (p[0]*C(a) - p[1]*S(a), y + p[0]*S(a) + p[1]*C(a), p[2]); T = lambda p, a=a: (p[0]*C(a) - p[1]*S(a), p[0]*S(a) + p[1]*C(a), p[2])
        k.puff(m, (-14, -5.2, 1.6), (15, 5.2, 11.5), 4.6, 'boot', 'boot', dome=1.5, put=P, turn=T, suv=(.45, 1)); k.puff(m, (-15, -5.6, 0), (16, 5.6, 2.2), .8, 'black', 'black', put=P, turn=T)
        q = [P(p) for p in ((-6, 0, 8), (-7, 0, 16), (-7.5, .6, 24), (-6.6, 1.2, 28))]; k.wire(m, q, [6.2, 5.6, 6, 6.3], 10, 'boot', run=40, sub_=(.1, 0, .9, .7)); k.wire(m, [q[3], add(q[3], (0, 0, -6))], [6, 5.4], 10, 'dkcloth', ends=True)


@piece
def CaveFridge(k, m, lod): k.bx(m, (0, -31, 4), (64, 31, 158), {'f': 'fridge', 'lrkt': ('fridge', (.3, .5, .85, .95))}, 1.5 if lod < 2 else 0); k.bx(m, (4, -29, 0), (60, 29, 4), {'flr': 'black'}); [k.wire(m, [(64, 22.5, a), (67, 22.5, a + 1.5), (67, 22.5, b - 1.5), (64, 22.5, b)], 1, 6, 'steel') for a, b in ((88, 110), (122, 132))] if lod < 2 else None


@piece
def CaveSofa(k, m, lod):
    """Three seats, 200 x 96 x 84, worn leather with a patched arm and a blanket on the other."""
    k.puff(m, (6, -92, 8), (88, 92, 27), 3, 'front', 'front', suv=(0, 1)); [k.bx(m, (x, y, 0), (x + 6, y + 6, 8), {'fklr': 'dark'}) for x in (8, 80) for y in (-90, 84)] if lod < 2 else None
    for i in range(3): y = 57 - i*57; k.puff(m, (20, y - 28.2, 26), (92, y + 28.2, 42), 6, 'front', 'seat', dome=2.4 - .9*(i == 1), suv=(0, .7))
    for i in range(3):
        y = 57 - i*57; g = tilt(24 + (i == 2)*1.5, y, 40, -.20 - .03*i); P = lambda p, g=g: g((p[2], p[1], -p[0])); T = lambda p, g=g: g((p[2], p[1], -p[0]), True); k.puff(m, (-45, -28, -10), (0, 28, 8), 7, 'front', 'back', dome=3.5, put=P, turn=T, suv=(0, .8))
    k.puff(m, (0, -84, 10), (17, 84, 73), 6, 'front', 'front')
    for s in (1, -1):
        r, cy, cz = 10.5, s*91, 52; pr = [(s*80, 14), (s*80.6, 48)] + [(cy - s*r*C(t), cz + r*S(t)) for t in [PI*1.28*j/7 for j in range(8)]] + [(s*98, 40), (s*98.5, 9)]; L = [0]
        for a, b in zip(pr, pr[1:]): L.append(L[-1] + math.dist(a, b))
        def f(u, v): t = v*(len(pr) - 1); i = min(int(t), len(pr) - 2); g = t - i; return 2 + 90*u, pr[i][0] + g*(pr[i + 1][0] - pr[i][0]), pr[i][1] + g*(pr[i + 1][1] - pr[i][1]) + 1.2*S(PI*u)*(v < .7)*-1
        k.grid(m, f, 2, len(pr) - 1, 'arm', s, lambda u, v: ((.02 + .60*u) if s > 0 else (.40 + .58*u), min(1, L[min(round(v*(len(pr) - 1)), len(pr) - 1)]/L[-1])), lo=(1, 4))
        k.tube(m, (cy, cz), 0, 10.5, 91, 91.9, k.n(16, 6), 'front', 'front'); a, b = sorted((s*80, s*98.5)); k.bx(m, (91, a, 9), (91.8, b, 50), {'f': ('front', (.55, .1, .7, .95)), 'lr': ('front', (.5, .1, .52, .9))})
        if lod == 0: k.tube(m, (cy, cz), 0, 3, 92, 92.8, 10, 'brass', 'brass')
    q = [(98.8, 20), (100.5, 44), (100, 58), (92, 64.4), (82, 62), (79.5, 53), (70, 47.6), (50, 47.4)]
    def b(u, v): t = v*(len(q) - 1); i = min(int(t), len(q) - 2); g = t - i; y, z = [q[i][j] + g*(q[i + 1][j] - q[i][j]) for j in (0, 1)]; w = S(u*13 + v*2); return 34 + 42*u + 5*S(v*3) + 3*v, -(y + .9 + .7*w), z + .9 + .7*w
    k.grid(m, b, 7, 14, 'blanket', 1, lambda u, v: (.02 + .5*v, .1 + .5*u), both=lod < 2, lo=(2, 4))


@piece
def CavePallets(k, m, lod):
    """Two pallets for a table. 96 along Y, 62 deep, 36 high."""
    for z in (0, 17):
        for i in range(5): x = -31 + i*13; k.strip(m, (x, -48, z + 13.4), (x + 10, 48, z + 15.6), 1, 'plank', 'fkt' + ('blr' if lod == 0 else ''), .02 + (.17*i + z*.02) % .55, (.5*(i % 2), .5 + .5*(i % 2)))
        for y in (-48, -5, 38): k.strip(m, (-31, y, z + 2), (31, y + 10, z + 13.4), 0, 'plank', 'fklr', .1 + (y + 48)/200, (0, .5)) if lod == 2 else [k.strip(m, (x, y, z + 2), (x + 12, y + 10, z + 11.4), 1, 'plank', 'fklr', .5 + .1*(x % 3), (0, .5)) for x in (-31, -6, 19)] + [k.strip(m, (-31, y, z + 11.4), (31, y + 10, z + 13.4), 0, 'plank', 'fklr', .2, (.5, .7))]
        [k.strip(m, (x, -48, z), (x + 12, 48, z + 2), 1, 'plank', 'fklr', .3, (.5, .7)) for x in (-31, -6, 19)] if lod == 0 else None


@piece
def CaveTable(k, m, lod):
    """On the pallets: tray with cards and mug, and the radio."""
    k.bx(m, (-13, 2, 0), (13, 42, 1.4), {'t': 'tray', 'fklr': 'black'})
    if lod < 2: k.tube(m, (4, 34), 2, 4.1, 1.2, 10.4, k.n(14), 'mug', None); k.tube(m, (4, 34), 2, 3.7, 9, 9.4, k.n(14), 'mug', 'dkcloth'); k.wire(m, [(8, 34, 9), (11, 34, 8), (11, 34, 4), (8, 34, 3)], .6, 5, 'mug')
    k.puff(m, (-12, -42, 0), (0, -8, 21), 1.5, 'dark', 'dark', suv=(.1, .9)); k.label(m, -41, -9, 1, 20.5, .3, 'radio')
    if lod < 2: k.wire(m, [(-6, -40, 20), (-6, -39, 26), (-6, -11, 26), (-6, -10, 20)], .7, 5, 'black'); k.wire(m, [(-10, -12, 20), (-14, 6, 52)], .25, 4, 'steel'); k.tube(m, (-16.5 - 17.2 + 17, 11), 0, 2.6, .3, 2, 10, 'brass', 'brass')


@piece
def CaveRug(k, m, lod):
    """430 along Y, 270 deep, one corner turned up."""
    def f(u, v): x, y = 135 - 270*v, 215 - 430*u; d = max(0, (abs(x) + abs(y) - 318)/32) if x > 0 and y > 0 else 0; d = min(d, 1); return x - 4*d*d, y - 4*d*d, .7 + .5*S(u*11 + v*4)*S(v*8 + 1) + .5 + 3.2*d**1.6
    k.grid(m, f, 14, 9, 'rug', -1, both=False, lo=(3, 2))
    for s in (1, -1):
        for i in range(k.n(4)): n = k.n(4); a, b = 135 - 270*i/n, 135 - 270*(i + 1)/n; g = 24 if s > 0 and i == 0 else 0; a -= g*1.3; k.face(m, [(a, s*214.5, 1), (b, s*214.5, 1), (b, s*222, .35), (a, s*222, .35)], (0, 0, 1), 'fringe', [((i % 2), 0), (1 - i % 2, 0), (1 - i % 2, 1), ((i % 2), 1)])


@piece
def CaveLockers(k, m, lod):
    """Two dented lockers of 47, a bag on top. Origin between them."""
    for y0, t in ((1.2, 0), (-47.2, .6)):
        k.bx(m, (0, y0, 8), (48 + t, y0 + 46, 186), {'lr': 'lside', 'tk': ('lside', (0, .4, 1, .6)), 'f': ('lside', (0, .8, 1, 1))}); k.bx(m, (48 + t, y0 + 2, 10), (49.4 + t, y0 + 44, 184), {'f': 'locker', 'lrt': ('lside', (.1, .1, .2, .9))}); [k.bx(m, (x, y0 + q, 0), (x + 5, y0 + q + 5, 8), {'fklr': 'lside'}) for x in (2, 41) for q in (1, 40)] if lod < 2 else None
        if lod < 2: k.bx(m, (50, y0 + 5.5, 88), (52, y0 + 9.5, 93), {'fklrt': 'brass'}); k.wire(m, [(51, y0 + 6.2, 93), (51, y0 + 6.4, 97), (51, y0 + 8.6, 97), (51, y0 + 8.8, 93)], .35, 4, 'steel')
    k.face(m, [(49.8, -3, 126), (49.8, -33, 119), (49.8, -33, 114), (49.8, -3, 121)], (1, 0, 0), 'fringe', [(0, .4), (.3, .4), (.3, .6), (0, .6)])
    P = lambda p: (24 + p[2]*.0 + p[0], -4 + p[1], 186 + p[2]); k.puff(m, (-15, -30, 0), (16, 30, 25), 11, 'canvas', 'canvas', dome=2, put=P)
    if lod < 2: k.wire(m, [(36, -14, 206), (32, -13, 215), (30, 0, 218), (32, 5, 215), (36, 6, 206)], .9, 5, 'dark')


@piece
def CaveWardrobe(k, m, lod):
    """Old wardrobe, 120 x 58 x 198, cases on top."""
    k.bx(m, (2, -57, 8), (54, 57, 190), {'lr': 'wside', 'k': 'dull'}); k.strip(m, (0, -59, 0), (56, 59, 9), 1, 'dark', 'flr', .1); k.strip(m, (-0, -61, 190), (59, 61, 194), 1, 'dark', 'flrtb', .2); k.strip(m, (0, -59.5, 194), (57, 59.5, 198), 1, 'dark', 'flrt', .4)
    for s in (1, -1): a, b = sorted((s*.4, s*56.5)); k.bx(m, (54, a, 9.5), (56.4, b, 189), {'f': ('wdoor', (0, 0, 1, 1) if s < 0 else (1, 0, 0, 1)), 'lrt': 'dkcloth'}); k.wire(m, [(56.4, s*5, 104), (59.4, s*5, 102), (59.4, s*5, 88), (56.4, s*5, 86)], .8, 6, 'brass') if lod < 2 else None
    for lo, hi, a in (((8, -44, 0), (48, 20, 17), .06), ((10, -36, 17), (44, 16, 31), -.10), ((12, 26, 0), (42, 54, 14), .2)):
        cx, cy = (lo[0] + hi[0])/2, (lo[1] + hi[1])/2; P = lambda p: (cx + (p[0] - cx)*C(a) - (p[1] - cy)*S(a), cy + (p[0] - cx)*S(a) + (p[1] - cy)*C(a), p[2] + 198); T = lambda p: (p[0]*C(a) - p[1]*S(a), p[0]*S(a) + p[1]*C(a), p[2]); e = [(hi[0] + .15, hi[1] - 1, hi[2] - 1), (hi[0] + .15, lo[1] + 1, hi[2] - 1), (hi[0] + .15, lo[1] + 1, lo[2] + 1), (hi[0] + .15, hi[1] - 1, lo[2] + 1)]
        k.puff(m, lo, hi, 1.6, 'case', 'case', put=P, turn=T, bend=2, suv=(.05, .2)); k.face(m, [P(p) for p in e], T((1, 0, 0)), 'case', [(0, 0), (1, 0), (1, 1), (0, 1)])
        if lod < 2: k.wire(m, [P(p) for p in ((hi[0], cy + 7, hi[2] - 5), (hi[0] + 3, cy + 6, hi[2] - 6), (hi[0] + 3, cy - 6, hi[2] - 6), (hi[0], cy - 7, hi[2] - 5))], .8, 5, 'dark')


@piece
def CaveMap(k, m, lod):
    """Cloth map hanging from three nails, 150 x 100, centre at 0."""
    f = lambda u, v: (1 + 1.8*(1 - C(u*4*PI))*(.3 + .7*v) + .8*S(v*9 + u*5)*v, 75 - 150*u, 50 - 3.4*S(PI*((2*u) % 1))*(1 - v)**2 - 100*v - 1.5*S(u*7)*v); k.grid(m, f, 14, 6, 'map', 1, lo=(3, 1)); [k.tube(m, (y, 49), 0, .9, 1, 3.2, 6, 'brass', 'brass') for y in (74, 0, -74)] if lod < 2 else None


@piece
def CaveClock(k, m, lod): k.tube(m, (0, 0), 0, 17, 0, 5, k.n(24, 6), 'black', None); k.tube(m, (0, 0), 0, 17, 4.3, 4.4, k.n(24, 6), 'black', 'clock')


@piece
def CaveFloorLamp(k, m, lod):
    k.tube(m, (0, 0), 2, 14, 0, 2, k.n(18, 5), 'steel', 'steel', None, 13); k.wire(m, [(0, 0, 2), (0, 0, 118), (2, -3, 132), (10, -14, 146)], .9, 7, 'steel', run=300); d = [(7, -10, 147), (12, -17, 143), (17, -24, 137)]; k.wire(m, d, [3, 7, 11], 14, 'steel', run=60); k.wire(m, d[::-1], [10.8, 6.8, .3], 14, 'glow')


@piece
def CaveRadiator(k, m, lod):
    if lod == 2: k.bx(m, (6, -32, 8), (18, 32, 72), {'f': 'rad', 'lrt': ('rad', (.05, .2, .1, .8))})
    else: [k.puff(m, (6, y - 2.9, 8), (18, y + 2.9, 72), 2.8, 'rad', 'rad', bend=2, suv=(0, 1), cuv=lambda x, y: (.05, .5)) for y in [-28.8 + i*6.4 for i in range(10)]]; [k.wire(m, [(12, -30, z), (12, 30, z)], 2.4, 6, 'rad', sub_=(.05, .2, .1, .8)) for z in (14, 66)]; k.wire(m, [(12, 31, 14), (12, 38, 14), (12, 38, 0)], 1.3, 6, 'steel'); k.tube(m, (12, 38), 2, 2.6, 10, 18, 8, 'brass', 'brass')
    [k.bx(m, (9, y - 2, 0), (15, y + 2, 9), {'fklr': ('rad', (.05, .4, .1, .6))}) for y in (-26, 26)] if lod < 2 else None


@piece
def CavePendant(k, m, lod):
    """Green shade on a wire: 0 is the bulb, the wire goes up 95."""
    n = k.n(20, 6); k.wire(m, [(0, 0, 14), (0, 0, 125)], .35, 4, 'black'); k.wire(m, [(0, 0, 9), (0, 0, 16)], [3.4, 2.4], 10, 'black', ends=True); k.wire(m, [(0, 0, 12), (0, 0, 8), (0, 0, -1), (0, 0, -2.6)], [3.6, 6.5, 20.5, 21], n, 'green', .02); k.wire(m, [(0, 0, -2.6), (0, 0, -1), (0, 0, 8)], [20.8, 20.2, 3], n, 'mug'); k.puff(m, (-3.6, -3.6, -3.5), (3.6, 3.6, 4.5), 3.5, 'glow', 'glow', low=True)


def shade(k, m, c, d, r, back):
    """Enamel shade round the line d, with its bulb at c."""
    p = lambda t: add(c, d, t); n = k.n(18, 6)
    k.wire(m, [p(-back - 3), p(-back)], [2.6, 3.4], k.n(10, 5), 'black', ends=True); k.wire(m, [p(-back), p(-back*.55), p(3.5), p(5)], [3.4, r*.62, r*.97, r], n, 'green', .02); k.wire(m, [p(5), p(3.5), p(-back*.5)], [r*.97, r*.93, 2.6], n, 'inside'); k.wire(m, [p(2.5), p(1.6), p(-1), p(-3.5)], [.3, 2.4, 3, 1.6], k.n(10, 5), 'glow')


@piece
def CaveWallLamp(k, m, lod):
    """Short bent arm on a wall plate; the bulb stands 14 from the wall and looks down along +Y."""
    d = (.18, .55, -.815); c = (14, 0, 0); a = add(c, d, -12); k.puff(m, (0, -4.5, 9), (1.6, 4.5, 24), .7, 'steel', 'steel', low=True)
    k.wire(m, [(1, 0, 17), (6, -1.5, 21), (11, -5, 21), (a[0], a[1], a[2] + 3), a], .8, 7, 'steel', run=60)
    if lod == 0: [k.wire(m, [(1.4, 0, z), (2.1, 0, z)], .9, 6, 'black', ends=True) for z in (11, 22)]; k.wire(m, [(1, 0, 9.5), (1, 0, -33), (-1, 0, -36)], .35, 4, 'black')
    shade(k, m, c, d, 9, 8)


@piece
def CaveSpot(k, m, lod):
    """Workshop lamp on a pipe: 0 is the bulb, it looks along +X and down; the pipe goes up through the ceiling."""
    d = (.80, 0, -.60); e = add((0, 0, 0), d, -10); k.wire(m, [(e[0], 0, 9), (e[0], 0, 100)], 1.1, 7, 'steel', run=200)
    k.wire(m, [(e[0] - .5, 0, 13), (e[0] - .5, 0, 8), e], [1.9, 1.9, 1.5], 8, 'black', ends=True)
    if lod == 0: k.wire(m, [(e[0], -3.4, 9.6), (e[0], 3.4, 9.6)], .7, 6, 'brass', ends=True); k.wire(m, [(e[0] - 1.7, 0, 100), (e[0] - 1.7, 0, 22), (e[0] - 5, 0, 12), add((0, 0, 0), d, -13)], .35, 4, 'black')
    shade(k, m, (0, 0, 0), d, 11.5, 10)


run(__file__, 'CaveHome', [2048, 2048])

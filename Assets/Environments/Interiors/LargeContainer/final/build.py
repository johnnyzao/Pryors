"""Large container of the plots, 490 x 1220 x 290 cm, with its detail in the textures: flat walls with a repeated sheet, triangles spent on locks,
hinges and castings. Same size, parts, pivots, lift shaft and collision as the first version.
Walls, ceiling and floor seen from inside are a piece of their own, LargeContainerInside. Unreal axes in cm: leaves +X, viewer's left +Y, ground z 0."""
import sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'Assets/Environments/Shared/SteelProps'))
from steel import Steel  # noqa: E402
kit = Steel(__file__)
L, W, H, FL = 610, 245, 290, 16      # half length, half width, height, floor
PIT = (-595, -285, -160, 160)         # lift shaft: x0, x1, y0, y1
HX, HY, X1 = 604, 229, 608.5         # leaf back, hinge line, leaf face
TILE = 261                           # cm along one repeat of the strips
E1 = .35                             # labels and pockets stand this far off their surface


def quad(m, p, n, region, t): kit.face(m, p, n, region, t)


def strip(m, lo, hi, faces, c=0, at=0, region='rail', flip=False):
    """Box whose long side runs along a repeated strip."""
    k = max(range(3), key=lambda i: hi[i] - lo[i]); x, y, w, h = kit.regions[region]; uv = {}
    for f in faces:
        a = {'f': 0, 'k': 0, 'l': 1, 'r': 1, 't': 2, 'b': 2}[f]; o = next(i for i in ((2, 1, 0) if a != 2 else (1, 0)) if i not in (a, k))
        def g(q, o=o):
            q = (-q[0]*100, q[1]*100, q[2]*100); v = (hi[o] - q[o])/(hi[o] - lo[o]); return x + w*(at + (q[k] - lo[k])/TILE), y + h*min(max(v, 0), 1)
        uv[{'f': '-x', 'k': '+x', 'l': '+y', 'r': '-y', 't': '+z', 'b': '-z'}[f]] = g
    kit.box(m, (-hi[0]/100, lo[1]/100, lo[2]/100), (-lo[0]/100, hi[1]/100, hi[2]/100), c/100, uv)


def wall(m, p, q, z0, z1, n, region, at=0):
    """Flat sheet from p to q on the ground plan; the waves are in the texture."""
    g = ((q[0] - p[0])**2 + (q[1] - p[1])**2)**.5/TILE
    quad(m, [(*p, z0), (*q, z0), (*q, z1), (*p, z1)], n, region, [(at, 1), (at + g, 1), (at + g, 0), (at, 0)])


def tag(m, y1, y0, z1, z0, region, x=X1 + E1): quad(m, [(x, y1, z1), (x, y0, z1), (x, y0, z0), (x, y1, z0)], (1, 0, 0), region, [(0, 0), (1, 0), (1, 1), (0, 1)])


def leaf(m, lod, s):
    y0, y1 = sorted((s*.6, s*HY)); z0, z1 = 17, 275; F = X1
    u = (0, 1) if s > 0 else (1, 0)   # mirrored, so the two leaves do not carry the same marks side by side
    quad(m, [(F, y1, z1), (F, y0, z1), (F, y0, z0), (F, y1, z0)], (1, 0, 0), 'door', [(u[0], 0), (u[1], 0), (u[1], 1), (u[0], 1)])
    quad(m, [(HX, y0, z1), (HX, y1, z1), (HX, y1, z0), (HX, y0, z0)], (-1, 0, 0), 'door', [(u[1], 0), (u[0], 0), (u[0], 1), (u[1], 1)])   # the pressed sheet seen from behind
    a0, a1 = sorted((s*60, s*170)); quad(m, [(HX - E1, a0, 124), (HX - E1, a1, 124), (HX - E1, a1, 114.8), (HX - E1, a0, 114.8)], (-1, 0, 0), 'hazard', [(0, 0), (1, 0), (1, 1), (0, 1)]) if lod < 2 else None
    kit.bx(m, (HX, y0, z0), (X1, y1, z1), {'lr': ('seal', (0, 0, .3, 1)), 'tb': ('seal', (0, 0, 1, .4))})
    a = lambda p, q: tuple(sorted((s*p, s*q)))
    if s < 0: tag(m, -90 + 55, -90 - 55, 259, 229, 'id'); tag(m, -90 + 40, -90 - 40, 214, 147.5, 'data')
    else: tag(m, 90 + 55, 90 - 55, 260, 227.3, 'name'); tag(m, 204, 174, 150, 120, 'sign') if lod < 2 else None
    for y in (30, 150):
        c = s*y; xc = X1 + 2.7
        if lod == 2: kit.bx(m, (X1, c - 1.7, 8), (X1 + 4.6, c + 1.7, 284), {'f': ('galv', (0, 0, 1, 1), True)}); continue
        n = 7 if lod == 0 else 4; cut = (6, 100, 194, 286) if lod == 0 else (6, 286)
        for i in range(len(cut) - 1): kit.tube(m, (xc, c), 2, 1.55, cut[i], cut[i + 1], n, 'galv')
        if lod:
            for z in (36, 96, 190, 267): kit.bx(m, (X1, c - 3.4, z - 3), (X1 + 4.6, c + 3.4, z + 3), {'f': ('steel', (.2, .2, .6, .5))})
            h0, h1 = a(y + (2.4 if y == 30 else -2.4), y + (44 if y == 30 else -44)); kit.bx(m, (X1 + 2.0, h0, 113.6), (X1 + 3.4, h1, 117.2), {'ft': 'galv'}); continue
        # guides bolted on the leaf, a cam at each end, a handle with its hub and catch
        for z in (36, 96, 190, 267): kit.bx(m, (X1, c - 4.6, z - 3.6), (X1 + 1.0, c + 4.6, z + 3.6), {'f': 'bracket', 'lrtb': ('steel', (.1, .3, .2, .5))}); kit.bx(m, (X1 + 1.0, c - 2.5, z - 2), (X1 + 4.6, c + 2.5, z + 2), {'flrtb': ('steel', (.2, .2, .6, .5))})
        for z in (7, 279): kit.bx(m, (X1 + .2, c - 2.4, z), (X1 + 4.6, c + 2.4, z + 4), {'flrtb': ('steel', (.3, .6, .7, .9))})
        kit.bx(m, (X1 + .9, c - 2.6, 112), (X1 + 4.5, c + 2.6, 119), {'flrtb': ('galv', (.35, 0, .5, 1))}, .4)
        k = 1 if y == 30 else -1; h0, h1 = a(y + k*2.4, y + k*44); kit.bx(m, (X1 + 2.0, h0, 113.6), (X1 + 3.4, h1, 117.2), {'flrtb': 'galv'}, .3)
        t0, t1 = a(y + k*36, y + k*42); kit.bx(m, (X1, t0, 111), (X1 + 1.9, t1, 120), {'flrtb': ('steel', (.1, .2, .5, .6))})
    if lod == 0:
        b = a(94, 108); kit.bx(m, (X1, b[0], 126), (X1 + 3.2, b[1], 138), {'f': 'lockbox', 'lrtb': ('galv', (0, 0, .2, 1))}, .5)
    if lod < 2:
        for z in (36, 104, 176, 246):   # hinge: strap on the leaf and knuckle round the pivot
            b = a(HY - 17, HY - 1.4); kit.bx(m, (X1, b[0], z), (X1 + 1.0, b[1], z + 10), {'f': ('hinge', (0, 0, 1, 1) if s < 0 else (1, 0, 0, 1)), 'tb' + ('r' if s > 0 else 'l'): ('steel', (.1, .3, .4, .4))})
            if lod == 0: kit.tube(m, (X1, s*HY), 2, 1.5, z - 1, z + 11, 7, 'steel', 'steel')


def frame(b, lod):
    c = .8 if lod == 0 else 0
    for s in (1, -1):
        side, inn = ('l', 'r') if s > 0 else ('r', 'l'); a = lambda p, q: tuple(sorted((s*p, s*q)))
        y0, y1 = a(W, W - 16)
        strip(b, (-L, y0, 0), (-L + 16, y1, H), 'k' + side + ('f' + inn if lod < 2 else ''), c, .37)
        strip(b, (L - 26, y0, 0), (L - 6.5, y1, H), 'f' + side + ('k' + inn if lod < 2 else ''), c, .12 + .2*(s > 0))
        y0, y1 = a(W, W - 9)
        strip(b, (-L + 16, y0, 0), (L - 26, y1, 15), side + 't', c, .1); strip(b, (-L + 16, y0, H - 14), (L - 26, y1, H), side + inn + 'tb' if lod < 2 else side + 't', c, .55)
        y = s*(W + E1 - .05)   # fork pockets
        if lod < 2:
            for x in (-104, 104): p = [(x + 18*s, y, 13), (x - 18*s, y, 13), (x - 18*s, y, 1.6), (x + 18*s, y, 1.6)]; quad(b, p, (0, s, 0), 'pocket', [(0, 0), (1, 0), (1, 1), (0, 1)])
    y = W - 16
    for z0, z1, at in ((0, 15.8, .2), (H - 14, H, .7)): strip(b, (L - 26, -y, z0), (L - 6.5, y, z1), 'fktb', c, at); strip(b, (-L, -y, z0), (-L + 12, y, z1), 'fktb', c, at + .1)
    if lod < 2:
        for y1, y0 in ((226, 172), (-172, -226)): tag(b, y1, y0, 286, 281.4, 'hazard', L - 6.5 + E1)
        for y1, y0 in ((112, 76), (-76, -112)): tag(b, y1, y0, 13, 1.6, 'pocket', L - 6.5 + E1)
    for sx in (1, -1):   # castings reach the full size
        for sy in (1, -1):
            for z0, z1 in ((0, 12), (H - 12, H + .4)):
                (x0, x1), (y0, y1) = sorted((sx*(L + .4), sx*(L - 18))), sorted((sy*(W + .4), sy*(W - 17)))
                kit.bx(b, (x0, y0, z0), (x1, y1, z1), {('f' if sx > 0 else 'k') + ('l' if sy > 0 else 'r') + ('t' if z0 else ''): 'cast', **({('b' if z0 else 't') + ('k' if sx > 0 else 'f'): ('steel', (.1, .3, .7, .7))} if lod == 0 else {})}, c)
    if lod: return
    for s in (1, -1):
        for z in (36, 104, 176, 246):   # hinge halves on the posts, clear of the knuckle
            y0, y1 = sorted((s*(HY + 2.2), s*(HY + 13))); kit.bx(b, (L - 6.5, y0, z), (L - 3, y1, z + 10), {'f': ('hinge', (1, 0, 0, 1) if s < 0 else (0, 0, 1, 1)), 'lrtb': ('steel', (.1, .3, .4, .4))})
        for y in (30, 150):              # keepers: two cheeks round each cam
            for z in (4.6, 278.6):
                for k in (-1, 1): y0, y1 = sorted((s*y + k*3.1, s*y + k*5)); kit.bx(b, (L - 6.5, y0, z), (X1 + 3.6, y1, z + 6), {'flrtb': ('steel', (.5, .2, .8, .5))})


def build(lod):
    b, le, ri = kit.mesh(), kit.mesh(), kit.mesh(); d = 2.6; Z0, Z1 = 13, H - 12
    for s in (1, -1):
        y = s*(W - d); wall(b, (s*(L - 26), y), (s*(-L + 16), y), Z0, Z1, (0, s, 0), 'wall', .15 + .4*(s > 0))
    q = W - 16; wall(b, (-L + d, q), (-L + d, -q), Z0, Z1, (-1, 0, 0), 'wall', .6)
    frame(b, lod)
    y, x0, x1 = W - 8, -L + 10, L - 24                    # roof: two halves of the same sheet, its clean part along the ridge
    for s in (1, -1): g = (x1 - x0)/TILE; quad(b, [(x0, 0, H - 2.2), (x1, 0, H - 2.2), (x1, s*y, H - 2.2), (x0, s*y, H - 2.2)], (0, 0, 1), 'wall', [(.3*s, .86), (.3*s + g, .86), (.3*s + g, .02), (.3*s, .02)])
    if lod == 0:                                           # seal the leaves close on
        y = W - 16; F = L - 6.3
        for lo, hi in (((F - .2, -y, 270), (F, y, 277)), ((F - .2, -y, 15), (F, y, 19)), ((F - .2, -y, 19), (F, -y + 5, 270)), ((F - .2, y - 5, 19), (F, y, 270))): kit.bx(b, lo, hi, {'f': ('seal', (0, .1, 1, .9), hi[2] - lo[2] > 100)})
    leaf(le, lod, 1); leaf(ri, lod, -1)
    return {'Body': b, 'Left': le, 'Right': ri}


kit.done(build)

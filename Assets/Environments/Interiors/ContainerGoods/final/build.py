"""Loaded rack and crates of the container, in the axes and with the pivot of the container: they only fit there.
Rack against the left wall (+Y) seen from the doors, crates against the right one. The way to the lift stays free between y -140 and 178."""
import math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path += [str(ROOT/'Assets/Environments/Shared/SteelProps'), str(ROOT/'.agents/skills/pryors-3d-assets/scripts'), str(HERE)]
from steel import Steel  # noqa: E402
from roomlight import second  # noqa: E402
from lightmap import SIZE, SPOTS, choose  # noqa: E402


class Goods(Steel):
    def _object(self, mesh, name, pivot): o = super()._object(mesh, name, pivot); second(o, SIZE, SPOTS, choose); return o


kit = Goods(__file__); FL = 16; Q = [(0, 0), (1, 0), (1, 1), (0, 1)]


def block(m, x, y, z, w, d, h, side, yaw, front, end, top, ends=(1, 1), back=0):
    """Box standing at z, middle at x, y, turned by yaw degrees. side: 1 looks to +Y. ends: which of its left and right are drawn."""
    a = math.radians(yaw); n = (-side*math.sin(a), side*math.cos(a)); r = (n[1], -n[0]); P = lambda u, v, k: (x + r[0]*u*w/2 + n[0]*v*d/2, y + r[1]*u*w/2 + n[1]*v*d/2, z + k*h)
    kit.face(m, [P(-1, 1, 1), P(1, 1, 1), P(1, 1, 0), P(-1, 1, 0)], (*n, 0), front, Q)
    if ends[1]: kit.face(m, [P(1, 1, 1), P(1, -1, 1), P(1, -1, 0), P(1, 1, 0)], (*r, 0), end, Q)
    if ends[0]: kit.face(m, [P(-1, -1, 1), P(-1, 1, 1), P(-1, 1, 0), P(-1, -1, 0)], (-r[0], -r[1], 0), end, Q)
    if top: kit.face(m, [P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1)], (0, 0, 1), top, Q)


BAYS, BACK, FRONT, DECKS = (120, 248, 376), 235, 181, (36, 88, 140, 192)
# rack goods: middle x, deck, kind, turn
LOAD = [(343, 0, 'tote', 0), (281, 0, 'tote', 0), (210, 0, 'can', 3), (172, 0, 'can', -4), (140, 0, 'can', 2),
        (345, 1, 'carton', 2), (288, 1, 'plain', -5), (218, 1, 'tote', -2), (152, 1, 'plain', 5),
        (335, 2, 'chest', 0), (272, 2, 'can', 5), (212, 2, 'plain', -3), (155, 2, 'carton', 1),
        (346, 3, 'plain', -2), (289, 3, 'carton', 4), (185, 3, 'roll', 0)]
KIND = {'tote': (60, 42, 32, 'tote', 'toteend', 'lid'), 'can': (30, 16, 40, 'can', 'canend', 'canend'), 'carton': (52, 42, 36, 'carton', 'cend', 'ctop'), 'plain': (42, 44, 34, 'cend', 'carton', 'ctop'), 'chest': (74, 46, 38, 'chest', 'chestend', 'chesttop'),
        'crate': (120, 80, 80, 'crate', 'crateend', 'cratetop')}


def rack(lod):
    m = kit.mesh()
    for x in BAYS:
        for y, seen in ((FRONT, ('rfkl', 'rf', 'rf')), (BACK - 5, ('fkr', 'f', ''))):
            if seen[lod]: kit.bx(m, (x - 3, y, FL), (x + 3, y + 5, FL + 205), {seen[lod]: 'post'})
    for a, b in zip(BAYS, BAYS[1:]) if lod < 2 else ((BAYS[0], BAYS[-1]),):
        for z in DECKS:
            kit.bx(m, (a + 3, FRONT + .5, z - 9), (b - 3, FRONT + 4, z), {'rb' if lod == 0 else 'r': 'beam'}); kit.bx(m, (a + 1, FRONT + 4, z - 2), (b - 1, BACK, z - .4), {'tb' if lod < 2 else 't': 'board'})
    if lod == 0:                                             # crossed braces on both ends
        for x in (BAYS[0], BAYS[-1]):
            for z0, z1 in ((44, 128), (128, 44), (132, 212), (212, 132)):
                k = .4 if z1 > z0 else 1.2; p, q = (FRONT + 4, z0), (BACK - 4, z1); kit.face(m, [(x + k, p[0], p[1] + 1.6), (x + k, q[0], q[1] + 1.6), (x + k, q[0], q[1] - 1.6), (x + k, p[0], p[1] - 1.6)], (1, 0, 0), 'beam', [(.12, .1), (.88, .1), (.88, .3), (.12, .3)])
    return m


def handle(m, x, y, z, yaw):
    a = math.radians(yaw); c, s = math.cos(a), math.sin(a); block(m, x, y, z, 20, 2.4, 1.6, -1, yaw, 'canend', 'canend', 'canend')
    for k in (-8.5, 8.5): block(m, x + k*c, y + k*s, z - 4, 2.2, 2.2, 4, -1, yaw, 'canend', 'canend', None)


def goods(lod):
    m = kit.mesh()
    for x, deck, kind, yaw in LOAD:
        z = DECKS[deck]
        if kind == 'roll':                                   # rolled tarp, along the shelf
            n = (12, 7, 4)[lod]; y, r = 206, 13; w = 92
            for i in range(n):
                p, q = [2*math.pi*(k + .5)/n for k in (i, i + 1)]; R = r/math.cos(math.pi/n) if lod == 2 else r; pt = lambda k, e: (x + e*w/2, y + R*math.cos(k), z + r + R*math.sin(k)); nm = lambda k: (0, math.cos(k), math.sin(k))
                kit.face(m, [pt(p, 1), pt(p, -1), pt(q, -1), pt(q, 1)], [nm(p), nm(p), nm(q), nm(q)], 'cloth', [(0, 1 - i/n), (1, 1 - i/n), (1, 1 - (i + 1)/n), (0, 1 - (i + 1)/n)])
            for e in ((1, -1) if lod < 2 else (1,)):
                c = [2*math.pi*(k + .5)/n for k in range(n)]; f = .5*(r/13)*.94; kit.face(m, [(x + e*w/2, y + r*math.cos(k), z + r + r*math.sin(k)) for k in c], (e, 0, 0), 'clothend', [(.5 + f*math.cos(k), .5 - f*math.sin(k)) for k in c])
            continue
        w, d, h, *R = KIND[kind]; y = FRONT + 7 + d/2 + (3 if kind in ('carton', 'plain') else 0); block(m, x, y, z, w, d, h, -1, yaw, *R, ends=(1, 1) if lod < 2 else (int(x > 330), 0))
        if kind == 'can' and lod == 0: handle(m, x, y, z + h + 3.4, yaw)
    return m


def crates(lod):
    """Pallet with a big crate, a case and a carton on it; two smaller crates; cases on the floor."""
    m = kit.mesh(); E = (1, 1) if lod < 2 else (0, 1)        # its right as you face it is the side of the doors
    def put(kind, x, y, z, yaw, k=1.): w, d, h, *R = KIND[kind]; block(m, x, y, z, w*k, d*k, h*k, 1, yaw, *R, ends=E)
    block(m, 118, -192, FL, 130, 90, 14, 1, 1, 'pallet', 'pallet', 'board', ends=E)
    put('crate', 118, -193, FL + 14, 1); put('chest', 98, -198, FL + 94, -5); put('plain', 156, -200, FL + 94, 9)
    if lod == 0:                                             # runners lift the crates from the floor
        for dx in (-38, 38): kit.bx(m, (250 + dx - 5, -232, FL), (250 + dx + 5, -166, FL + 7), {'fkl': ('pallet', (0, .55, .3, 1))})
    put('crate', 250, -199, FL + 7, -2, .82); put('carton', 226, -203, FL + 72.6, 4); put('carton', 282, -201, FL + 72.6, -7)
    put('chest', 362, -208, FL, 3, 1.05); put('chest', 358, -210, FL + 39.9, -4)
    for x, y, t in ((422, -224, 6), (424, -200, -5)): put('can', x, y, FL, t); handle(m, x, y, FL + 43.4, t) if lod == 0 else None
    return m


def build(lod): return {'Rack': rack(lod), 'Goods': goods(lod), 'Crates': crates(lod)}


kit.done(build)

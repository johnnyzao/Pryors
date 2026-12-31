"""Plantation room: walls, floor, ceiling, columns, beams, pipes and lamps, one mesh. The detail is in the textures; triangles only on what stands out.
Pivot at the middle of the floor, same sizes and places as PryorsPlantationFloor.cpp. Not here: ladder, lift, furniture, plants."""
import math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path[:0] = [str(HERE), str(ROOT/'.agents/skills/pryors-3d-assets/scripts')]; sys.path.append(str(ROOT/'Assets/Environments/Shared/SteelProps'))
from steel import Steel  # noqa: E402
from roomlight import second  # noqa: E402
from lightmap import SIZE, SPOTS, chooser  # noqa: E402


class Room(Steel):
    def _object(self, mesh, name, pivot): o = super()._object(mesh, name, pivot); second(o, SIZE, SPOTS, chooser(self.regions, 2048)); return o


kit = Room(__file__); T, X, Y, H = 600, 900, 600, 350; COL, CX, CY = 27, 560, 546; LIFT, HEAD = 235, 262


def quad(m, p, n, region, t): kit.face(m, p, n, region, t)


def upright(m, p, q, n, z0, z1, region='wall', at=0, v=None):
    """Upright strip from p to q, left to right seen from inside, at its real scale."""
    g = math.dist(p, q)/T; v = v or (1 - z1/H, 1 - z0/H); quad(m, [(*p, z1), (*q, z1), (*q, z0), (*p, z0)], n, region, [(at, v[0]), (at + g, v[0]), (at + g, v[1]), (at, v[1])])


def pipe(m, a, b, r, n, region, at=0, arc=None):
    """Round pipe with its length along the strip. arc: only the sides seen, as angles."""
    k = next(i for i in range(3) if a[i] != b[i]); u, v = [i for i in range(3) if i != k]; g = abs(b[k] - a[k])/T; A0, A1 = arc or (0, 2*math.pi)
    def at_(p, w): q = list(p); q[u] += r*math.cos(w); q[v] += r*math.sin(w); return tuple(q)
    def out(w): q = [0, 0, 0]; q[u], q[v] = math.cos(w), math.sin(w); return tuple(q)
    for i in range(n): c, d = [A0 + (A1 - A0)*j/n for j in (i, i + 1)]; quad(m, [at_(a, c), at_(b, c), at_(b, d), at_(a, d)], [out(c), out(c), out(d), out(d)], region, [(at, i/n), (at + g, i/n), (at + g, (i + 1)/n), (at, (i + 1)/n)])


def tag(m, s, x, z1, w, h, region, off=.4, y=Y):
    """Plate on a long wall, x its middle, read from inside."""
    y = s*(y - off); a, b = (x + w/2, x - w/2) if s > 0 else (x - w/2, x + w/2); quad(m, [(a, y, z1), (b, y, z1), (b, y, z1 - h), (a, y, z1 - h)], (0, -s, 0), region, [(0, 0), (1, 0), (1, 1), (0, 1)])


def lamp(m, x, y, lod):
    """Round lamp with its cage, whose wires are in the picture."""
    n = (16, 10, 6)[lod]; ang = [2*math.pi*i/n for i in range(n + 1)]; P = lambda k, r, z: (x + r*math.cos(k), y + r*math.sin(k), z); D = lambda k, r: (.5 + r/36*math.cos(k), .5 + r/36*math.sin(k)); N = lambda k, d: (math.cos(k)*math.cos(d), math.sin(k)*math.cos(d), -math.sin(d))
    rings = ((17, 343), (14.5, 335.5), (8, 331)) if lod == 0 else ((17, 343), (11, 332))
    for p, q in zip(ang, ang[1:]):
        quad(m, [P(p, 20, H), P(q, 20, H), P(q, 20, 343), P(p, 20, 343)], [N(p, 0), N(q, 0), N(q, 0), N(p, 0)], 'iron', [(0, 0), (1, 0), (1, 1), (0, 1)])
        if lod < 2: quad(m, [P(p, 20, 343), P(q, 20, 343), P(q, 17, 343), P(p, 17, 343)], (0, 0, -1), 'iron', [(0, 0), (1, 0), (1, 1), (0, 1)])
        for (r, z), (r2, z2), d in zip(rings, rings[1:], (.6, 1.1)): quad(m, [P(p, r, z), P(q, r, z), P(q, r2, z2), P(p, r2, z2)], [N(p, d), N(q, d), N(q, d + .3), N(p, d + .3)], 'lamp', [D(p, r), D(q, r), D(q, r2), D(p, r2)])
    r, z = rings[-1]; kit.face(m, [P(k, r, z) for k in ang[:-1]], (0, 0, -1), 'lamp', [D(k, r) for k in ang[:-1]])


def bottle(m, x, y, s, lod):
    n = 12 if lod == 0 else 6; P = lambda k, r, z: (x + r*math.cos(k), y + r*math.sin(k), z); N = lambda k: (math.cos(k), math.sin(k), 0); turn = .75 if s > 0 else .25
    for i in range(n):
        p, q = [2*math.pi*k/n for k in (i, i + 1)]; u0 = 1 - ((i/n + turn) % 1); u1 = u0 - 1/n                        # the label looks into the room
        quad(m, [P(p, 7.5, 92), P(q, 7.5, 92), P(q, 7.5, 138), P(p, 7.5, 138)], [N(p), N(q), N(q), N(p)], 'bottle', [(u0, 1), (u1, 1), (u1, 0), (u0, 0)])
        quad(m, [P(p, 7.5, 138), P(q, 7.5, 138), P(q, 2.4, 144), P(p, 2.4, 144)], [N(p), N(q), N(q), N(p)], 'bottle', [(u0, .02), (u1, .02), (u1, .001), (u0, .001)])
    if lod == 0: kit.bx(m, (x - 2.2, y - 2.2, 144), (x + 2.2, y + 2.2, 149), {'fklrt': 'black'}); a, b = sorted((y - s*3, y + s*11)); kit.bx(m, (x - 1.2, a, 149), (x + 1.2, b, 150.6), {'fklrtb': 'black'}); a, b = sorted((y, s*Y)); kit.bx(m, (x - 8, a, 104), (x + 8, b, 107), {'fktb': ('galv', (0, .1, .02, .9))})


def build(lod):
    m = kit.mesh(); bays = ((-X, -CX - COL), (-CX + COL, CX - COL), (CX + COL, X))
    # walls: the change of place in the strip hides behind the columns
    for s, starts in ((1, (.55, .10, .72)), (-1, (.20, .43, .02))):
        for (a, b), at in zip(bays, starts): p, q = ((b, a) if s > 0 else (a, b)); upright(m, (p, s*Y), (q, s*Y), (0, -s, 0), 0, H, at=at)
        for i, c in enumerate((-CX, CX)):
            y = s*CY; at = .31*i + .17*(s > 0) + .04
            if lod == 0:                                                                   # edges broken by use
                e = 1.5; k = .7071
                a, b = (c + COL - e, c - COL + e) if s > 0 else (c - COL + e, c + COL - e); upright(m, (a, y), (b, y), (0, -s, 0), 0, H, at=at)
                for t in (-1, 1): a, b = ((c + t*(COL - e), y), (c + t*COL, y + s*e)); a, b = (a, b) if t*s < 0 else (b, a); upright(m, a, b, (t*k, -s*k, 0), 0, H, at=at + .3)
            else: e = 0; a, b = (c + COL, c - COL) if s > 0 else (c - COL, c + COL); upright(m, (a, y), (b, y), (0, -s, 0), 0, H, at=at)
            for t in (-1, 1): a, b = (c + t*COL, y + s*e), (c + t*COL, s*Y); a, b = (a, b) if t*s < 0 else (b, a); upright(m, a, b, (t, 0, 0), 0, H, at=at + .5 + .1*t)
    upright(m, (X, -Y), (X, Y), (-1, 0, 0), 0, H, at=.61)
    upright(m, (-X, Y), (-X, LIFT), (1, 0, 0), 0, H, at=.12); upright(m, (-X, -LIFT), (-X, -Y), (1, 0, 0), 0, H, at=.66); upright(m, (-X, LIFT), (-X, -LIFT), (1, 0, 0), HEAD, H, at=.35)
    # floor and ceiling: rows along the room, each at another place of its strip
    for i in range(7): y0 = -Y + 180*i; y1 = min(y0 + 180, Y); u = ((i*7) % 20)/20; quad(m, [(-X, y0, 0), (X, y0, 0), (X, y1, 0), (-X, y1, 0)], (0, 0, 1), 'floor', [(u, 0), (u + 3, 0), (u + 3, (y1 - y0)/180), (u, (y1 - y0)/180)])
    for i in range(10):
        y0 = -Y + 120*i; y1 = y0 + 120
        for a, b in ((-X, -CX - 26), (-CX + 26, CX - 26), (CX + 26, X)): u = (i*.37 + (a + X)/T) % 1; g = (b - a)/T; quad(m, [(a, y0, H), (b, y0, H), (b, y1, H), (a, y1, H)], (0, 0, -1), 'ceil', [(u, 0), (u + g, 0), (u + g, 1), (u, 1)])
    for i, c in enumerate((-CX, CX)):
        e = 2 if lod == 0 else 0; z = 314; u = .2 + .4*i; row = lambda P, n, v: quad(m, [(P[0][0], -Y, P[0][1]), (P[0][0], Y, P[0][1]), (P[1][0], Y, P[1][1]), (P[1][0], -Y, P[1][1])], n, 'ceil', [(u, v[0]), (u + 2, v[0]), (u + 2, v[1]), (u, v[1])])
        row(((c - 26 + e, z), (c + 26 - e, z)), (0, 0, -1), (.17, .60))
        for t in (-1, 1):
            row(((c + t*26, z + e), (c + t*26, H)), (t, 0, 0), (.67, .97) if t > 0 else (.3, 0))
            if e: row(((c + t*26, z + e), (c + t*(26 - e), z)), (t*.7071, 0, -.7071), (.64, .67))
    for s in (-1, 1): y = s*250; quad(m, [(-750, y - 7.5, .4), (750, y - 7.5, .4), (750, y + 7.5, .4), (-750, y + 7.5, .4)], (0, 0, 1), 'drain', [(.1, 0), (2.6, 0), (2.6, 1), (.1, 1)])
    # pipes under the ceiling, where they were; at a distance only the thick one keeps its round shape
    for s in (-1, 1):
        for y, r, n, region in ((470, 9, (12, 7, 4)[lod], 'pipe'), (493, 5, (8, 5, 3)[lod], 'galv'), (516, 5, (8, 5, 3)[lod], 'pipe')): pipe(m, (-X, s*y, 298), (X, s*y, 298), r, n, region, .3*(s > 0) + r*.03)
    for x in (-740, -150, 440):
        for s in (-1, 1): lamp(m, x, s*330, lod)
    for y in (205, -205): kit.bx(m, (795, y - 61, 336), (815, y + 61, H), {'fklr' if lod == 0 else 'fk': 'iron'}, 0); quad(m, [(795, y - 61, 336), (815, y - 61, 336), (815, y + 61, 336), (795, y + 61, 336)], (0, 0, -1), 'strip', [(0, 0), (0, 1), (1, 1), (1, 0)])
    if lod == 2: return {'Room': m}
    tag(m, 1, -340, 213, 70, 46, 'plate1'); tag(m, -1, 340, 213, 70, 46, 'plate2'); tag(m, -1, -330, 100, 62, 80, 'hatch', 1.2); tag(m, 1, 690, 100, 62, 80, 'hatch', 1.2)
    bottle(m, 500, -587, -1, lod)
    sides = 'frltb'
    for s in (-1, 1):
        for x in (-750, -375, -90, 230, 375, 750):                                                     # hangers of the pipes
            y0, y1 = sorted((s*456, s*526)); kit.bx(m, (x - 2, y0, 284.5), (x + 2, y1, 288.5), {'fkbt' if lod == 0 else 'fkb': ('galv', (0, .05, .12, .95))})
            for y in (456, 522) if lod == 0 else (): a, b = sorted((s*y, s*(y + 4))); kit.bx(m, (x - 1, a + 1, 288.5), (x + 1, b - 1, H), {'fklr': ('galv', (0, .05, .10, .3), True)})
        arc = (math.pi, 2*math.pi) if s > 0 else (0, math.pi); arc = (math.pi/2 + .2, 1.5*math.pi + .2) if s > 0 else (-math.pi/2 - .2, math.pi/2 - .2)
        for z in (239, 259):                                                                            # cables along the walls, from column to column
            for a, b in bays: pipe(m, (a, s*596, z), (b, s*596, z), 2.4, 5 if lod == 0 else 3, 'galv', .2 + z*.01, arc)
        if lod == 0:
            for x in (-780, -480, -240, 0, 240, 480, 780): y0, y1 = sorted((s*592.6, s*Y)); kit.bx(m, (x - 3, y0, 232), (x + 3, y1, 266), {('r' if s > 0 else 'l') + 'fk': ('galv', (.3, .05, .31, .95))})
        for a, b in ((-740, CX - 26), (CX - 26, CX - 26)):                                             # line of the lamps on the ceiling and down the column
            if a != b: [kit.bx(m, (p, s*330 - 1.2, H - 2.4), (q, s*330 + 1.2, H), {'lrb' if lod == 0 else 'b': ('galv', (0, .1, .9, .4))}) for p, q in ((-720, -586), (-534, -170), (-130, 420), (460, 534))]
        y = s*CY; y0, y1 = sorted((y, y - s*2.4)); near = 'r' if s > 0 else 'l'; c = CX + 8
        kit.bx(m, (c - 1.2, y0, 158), (c + 1.2, y1, 314), {'fk' + near if lod == 0 else near: ('galv', (.1, .1, .36, .4), True)}); y0, y1 = sorted((y, y - s*7)); kit.bx(m, (c - 9, y0, 132), (c + 9, y1, 158), {near: 'case', 'fktb': ('case', (.02, .1, .1, .9))}, .5 if lod == 0 else 0)
        # guards on the corners people walk round
        for i, cx in enumerate((-CX, CX)):
            for t in (-1, 1):
                x = cx + t*(COL + .4); yy = s*(CY - .4); d = 5; at = .15*i + .3*(t > 0)
                quad(m, [(x, yy, 128), (x - t*d, yy, 128), (x - t*d, yy, 0), (x, yy, 0)], (0, -s, 0), 'galv', [(at, .1), (at, .45), (at + .21, .45), (at + .21, .1)])
                quad(m, [(x, yy, 128), (x, yy + s*d, 128), (x, yy + s*d, 0), (x, yy, 0)], (t, 0, 0), 'galv', [(at, .1), (at, .45), (at + .21, .45), (at + .21, .1)])
    kit.bx(m, (-X, -309, 132), (-X + 7, -291, 158), {'f': 'case', 'lrtb': ('case', (.02, .1, .1, .9))}, .5 if lod == 0 else 0); kit.bx(m, (-X, -301.2, 158), (-X + 2.4, -298.8, H), {'flr' if lod == 0 else 'f': ('galv', (.1, .1, .42, .4), True)})
    return {'Room': m}


kit.done(build)

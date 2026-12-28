"""The cave: walls, columns, floor, ceiling, beams, pipes, stairs and what hangs on the walls, one mesh. The detail is in the textures.
Pivot at the origin of MenuBasement, Unreal axes: X to the wall with the benches, Y to the right of the seated picture. Same planes as PryorsCave.cpp.
Not here: door leaf, sign, green lamps, furniture, objects of the pages."""
import math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path[:0] = [str(HERE), str(ROOT/'.agents/skills/pryors-3d-assets/scripts')]; sys.path.append(str(ROOT/'Assets/Environments/Shared/SteelProps'))
from steel import Steel  # noqa: E402
from roomlight import second  # noqa: E402
from lightmap import BEAMS, COLS, SIZE, SPOTS, chooser  # noqa: E402


class Room(Steel):
    def _object(self, mesh, name, pivot): o = super()._object(mesh, name, pivot); second(o, SIZE, SPOTS, chooser(self.regions, 2048)); return o


kit = Room(__file__); T = 600; F, B, L, R, H = 410, -575, -535, 450, 330; D0, D1, DH, END = -549, -425, 215, 720
quad = kit.face; ALL = [(0, 0), (1, 0), (1, 1), (0, 1)]


def upright(m, p, q, n, z0, z1, at=0, region='wall'):
    """Strip of wall from p to q, left to right seen from inside, at its real scale. Above the strip it starts again."""
    g = math.dist(p, q)/T; v = [(1 - z1/H), (1 - z0/H)]; quad(m, [(*p, z1), (*q, z1), (*q, z0), (*p, z0)], n, region, [(at, v[0]), (at + g, v[0]), (at + g, v[1]), (at, v[1])])


def run(m, pts, r, n, region, at=0, flat=None):
    """Pipe along points, with mitred corners. flat: direction whose back faces are left out, for a pipe on a wall."""
    P = [tuple(map(float, p)) for p in pts]; sub = lambda a, b: [x - y for x, y in zip(a, b)]; unit = lambda v: [x/math.sqrt(sum(k*k for k in v)) for x in v]; dot = lambda a, b: sum(x*y for x, y in zip(a, b)); cross = lambda a, b: [a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0]]
    d = [unit(sub(b, a)) for a, b in zip(P, P[1:])]; side = [0, 0, 1] if abs(d[0][2]) < .9 else [1, 0, 0]; u = unit(cross(d[0], side)); rings = []
    for i, p in enumerate(P):
        a, b = d[max(i - 1, 0)], d[min(i, len(d) - 1)]
        if i > 0 and i < len(P) - 1 or i == 0:
            pass
        t = unit([x + y for x, y in zip(a, b)]); v = unit(cross(a, u)); ring = []
        for k in range(n + 1):
            w = 2*math.pi*k/n; o = [r*(math.cos(w)*x + math.sin(w)*y) for x, y in zip(u, v)]; s = -dot(o, t)/dot(a, t); ring.append([q + x + s*y for q, x, y in zip(p, o, a)])
        rings.append((ring, u, v))
        if i < len(d) and i > 0: u = unit([x - dot(u, b)*y for x, y in zip(u, b)]) if abs(dot(u, b)) < .9 else unit(cross(cross(a, u), b))
    for i in range(len(d)):
        (A, u0, v0), (C, _, _) = rings[i], rings[i + 1]; g = math.dist(P[i], P[i + 1])/T
        # the ring at a corner is shared: the next stretch starts from the same points, in the order that turns least
        if i: A = start
        for k in range(n):
            mid = [sum(q[j] for q in (A[k], A[k + 1], C[k + 1], C[k]))/4 for j in range(3)]; ax = [P[i][j] + d[i][j]*dot(sub(mid, P[i]), d[i]) for j in range(3)]; no = unit(sub(mid, ax))
            if flat and dot(no, flat) < -.55: continue
            N = []
            for q in (A[k], C[k], C[k + 1], A[k + 1]): c = [P[i][j] + d[i][j]*dot(sub(q, P[i]), d[i]) for j in range(3)]; N.append(tuple(unit(sub(q, c))))
            quad(m, [tuple(A[k]), tuple(C[k]), tuple(C[k + 1]), tuple(A[k + 1])], N, region, [(at, k/n), (at + g, k/n), (at + g, (k + 1)/n), (at, (k + 1)/n)])
        start = C; at += g


def disc(m, at, axis, r, w, n, region='pipe'):
    """Flange of a pipe: a short thick ring."""
    u, v = [(1, 2), (0, 2), (0, 1)][axis]; kit.tube(m, (at[u], at[v]), axis, r, at[axis] - w/2, at[axis] + w/2, n, region)
    for s in (-1, 1):
        no = [0, 0, 0]; no[axis] = s; pts = []
        for k in range(n): q = [0, 0, 0]; q[axis] = at[axis] + s*w/2; q[u] = at[u] + r*math.cos(2*math.pi*k/n); q[v] = at[v] + r*math.sin(2*math.pi*k/n); pts.append(tuple(q))
        kit.face(m, pts, tuple(no), region, [(.02 + .01*math.cos(2*math.pi*k/n), .5 + .45*math.sin(2*math.pi*k/n)) for k in range(n)])


WALLS = {'front': (1, F, -1), 'back': (1, B, 1), 'right': (0, R, -1), 'left': (0, L, 1)}


def on(wall, a, off):
    """Point of a wall: a along it, off from it."""
    k, w, s = WALLS[wall]; return (w + s*off, a) if k == 1 else (a, w + s*off)


def tag(m, wall, a, z1, w, h, region, off=.4, deep=0):
    """Plate or lid on a wall. deep: thickness of its sides."""
    k, _, s = WALLS[wall]; t = 1 if (k == 1) == (s < 0) else -1; p, q = on(wall, a - t*w/2, off + deep), on(wall, a + t*w/2, off + deep); n = (s, 0, 0) if k == 1 else (0, s, 0); quad(m, [(*p, z1), (*q, z1), (*q, z1 - h), (*p, z1 - h)], n, region, ALL)
    if not deep: return
    p0, q0 = on(wall, a - t*w/2, 0), on(wall, a + t*w/2, 0); e = (t, 0) if k == 0 else (0, t); thin = [(.02, .1), (.05, .1), (.05, .9), (.02, .9)]
    quad(m, [(*p0, z1), (*p, z1), (*p, z1 - h), (*p0, z1 - h)], (-e[0], -e[1], 0), region, thin); quad(m, [(*q, z1), (*q0, z1), (*q0, z1 - h), (*q, z1 - h)], (*e, 0), region, thin)
    quad(m, [(*p0, z1), (*q0, z1), (*q, z1), (*p, z1)], (0, 0, 1), region, [(.1, .02), (.9, .02), (.9, .05), (.1, .05)]); quad(m, [(*p0, z1 - h), (*q0, z1 - h), (*q, z1 - h), (*p, z1 - h)], (0, 0, -1), region, [(.1, .95), (.9, .95), (.9, .98), (.1, .98)])


def lamp(m, x, y, lod):
    """Round lamp with its cage, whose wires are in the picture."""
    n = (14, 8, 6)[lod]; ang = [2*math.pi*i/n for i in range(n + 1)]; P = lambda k, r, z: (x + r*math.cos(k), y + r*math.sin(k), z); Q = lambda k, r: (.5 + r/30*math.cos(k), .5 + r/30*math.sin(k)); N = lambda k, d: (math.cos(k)*math.cos(d), math.sin(k)*math.cos(d), -math.sin(d)); rings = ((13, 322), (11.5, 309), (6, 303.5)) if lod == 0 else ((13, 322), (9, 304))
    for p, q in zip(ang, ang[1:]):
        quad(m, [P(p, 15, H), P(q, 15, H), P(q, 15, 322), P(p, 15, 322)], [N(p, 0), N(q, 0), N(q, 0), N(p, 0)], 'iron', ALL)
        if lod < 2: quad(m, [P(p, 15, 322), P(q, 15, 322), P(q, 13, 322), P(p, 13, 322)], (0, 0, -1), 'iron', ALL)
        for (r, z), (r2, z2), d in zip(rings, rings[1:], (.25, 1.0)): quad(m, [P(p, r, z), P(q, r, z), P(q, r2, z2), P(p, r2, z2)], [N(p, d), N(q, d), N(q, d + .3), N(p, d + .3)], 'lamp', [Q(p, r), Q(q, r), Q(q, r2), Q(p, r2)])
    r, z = rings[-1]; kit.face(m, [P(k, r, z) for k in ang[:-1]], (0, 0, -1), 'lamp', [Q(k, r) for k in ang[:-1]])


def wheel(m, x, y, z, lod):
    """Red wheel of the valve, facing the room."""
    n = (14, 8, 6)[lod]; ang = [2*math.pi*i/n for i in range(n + 1)]; r, t = 13, 1.3
    for p, q in zip(ang, ang[1:]):
        for (r0, x0), (r1, x1), (nr, nx) in (((r + t, 0), (r, t), (.7, .7)), ((r, t), (r - t, 0), (-.7, .7)), ((r + t, 0), (r, -t), (.7, -.7)), ((r - t, 0), (r, -t), (-.7, -.7))):
            f = lambda k, a, b: (x + b, y + a*math.cos(k), z + a*math.sin(k)); g = lambda k: (nx, nr*math.cos(k), nr*math.sin(k)); quad(m, [f(p, r0, x0), f(q, r0, x0), f(q, r1, x1), f(p, r1, x1)], [g(p), g(q), g(q), g(p)], 'red', ALL)
    for k in range(3):
        a = math.pi*k/3 + .4; c, s = math.cos(a), math.sin(a); quad(m, [(x + .6 + .15*k, y + r*c - 1.1*s, z + r*s + 1.1*c), (x + .6 + .15*k, y - r*c - 1.1*s, z - r*s + 1.1*c), (x + .6 + .15*k, y - r*c + 1.1*s, z - r*s - 1.1*c), (x + .6 + .15*k, y + r*c + 1.1*s, z + r*s - 1.1*c)], (1, 0, 0), 'red', ALL)
    kit.tube(m, (y, z), 0, 2.4, x - 13, x + 2, 6 if lod else 8, 'iron', 'iron')


def build(lod):
    m = kit.mesh(); near = lod == 0
    # front wall between the columns, then the other three
    edges = [L] + [v for y in COLS for v in (y - 19, y + 19)] + [R]
    for (a, b), at in zip(zip(edges[::2], edges[1::2]), (.05, .37, .62, .14)): upright(m, (F, a), (F, b), (-1, 0, 0), 0, H, at)
    upright(m, (F, R), (D1, R), (0, -1, 0), 0, H, .03); upright(m, (D1, R), (D0, R), (0, -1, 0), DH, H, .03 + (F - D1)/T); upright(m, (D0, R), (B, R), (0, -1, 0), 0, H, .03 + (F - D0)/T)
    upright(m, (B, L), (F, L), (0, 1, 0), 0, H, .21); upright(m, (B, R), (B, L), (1, 0, 0), 0, H, .44)
    for i, y in enumerate(COLS):
        e = 1.5 if near else 0; at = .06 + .2*i; k = .7071
        upright(m, (387, y - 19 + e), (387, y + 19 - e), (-1, 0, 0), 0, H, at)
        for t in (-1, 1):
            a, b = (387 + e, y + t*19), (F, y + t*19); a, b = (b, a) if t < 0 else (a, b); upright(m, a, b, (0, t, 0), 0, H, at + .11 + .03*t)
            if e: a, b = (387, y + t*(19 - e)), (387 + e, y + t*19); a, b = (b, a) if t < 0 else (a, b); upright(m, a, b, (-k, t*k, 0), 0, H, at + .15)
            if near:                                                                                          # steel guards on the corners, up to the pipes
                g = .4; at2 = .07*i + .3*(t > 0); X0, Y0 = 387 - g, y + t*(19 + g)
                quad(m, [(X0, Y0, 190), (X0, Y0 - t*5, 190), (X0, Y0 - t*5, 0), (X0, Y0, 0)], (-1, 0, 0), 'galv', [(at2, .1), (at2, .45), (at2 + .32, .45), (at2 + .32, .1)]); quad(m, [(X0, Y0, 190), (X0 + 5, Y0, 190), (X0 + 5, Y0, 0), (X0, Y0, 0)], (0, t, 0), 'galv', [(at2, .1), (at2, .45), (at2 + .32, .45), (at2 + .32, .1)])
    # floor and ceiling in rows of 1.2 m, each at another slab of the strip; the drain has its place
    for i in range(9):
        y0 = L + 120*i; y1 = min(y0 + 120, R); f = (y1 - y0)/120
        if f <= 0: break
        for a, b in ((B, -310), (-290, F)): u = ((i*2) % 5)/5 + .125 + (a + 600)/T; g = (b - a)/T; quad(m, [(a, y0, 0), (b, y0, 0), (b, y1, 0), (a, y1, 0)], (0, 0, 1), 'floor', [(u, 0), (u + g, 0), (u + g, f), (u, f)])
        u = (i*.37) % 1; g = (F - B)/T; quad(m, [(B, y0, H), (F, y0, H), (F, y1, H), (B, y1, H)], (0, 0, -1), 'ceil', [(u, 0), (u + g, 0), (u + g, f), (u, f)])
    g = (R - L)/T; quad(m, [(-310, L, 0), (-290, L, 0), (-290, R, 0), (-310, R, 0)], (0, 0, 1), 'drain', [(.1, 0), (.1, 1), (.1 + g, 1), (.1 + g, 0)])
    for i, x in enumerate(BEAMS):                                                                             # steel beams, an I on its side seen from below
        u = .13 + .4*i; row = lambda p, q, n, v: quad(m, [(p[0], L, p[1]), (p[0], R, p[1]), (q[0], R, q[1]), (q[0], L, q[1])], n, 'beam', [(u, v[0]), (u + g, v[0]), (u + g, v[1]), (u, v[1])])
        row((x - 10, 306), (x + 10, 306), (0, 0, -1), (0, .333))
        for t in (-1, 1):
            if lod < 2: row((x + t*10, 306), (x + t*10, 308), (t, 0, 0), (.34, .36)); row((x + t*10, 308), (x + t*1.2, 308), (0, 0, 1), (.34, .36)); row((x + t*1.2, 330), (x + t*1.2, 308), (t, 0, 0), (.40, .98))
            else: row((x + t*10, 330), (x + t*10, 306), (t, 0, 0), (.40, .98))
    n = (10, 6, 4)[lod]
    for z, at in ((267, .1), (288, .43)):                                                                       # the two pipes of the menu, where they were
        run(m, [(396, L, z), (396, R, z)], 5, n, 'pipe', at)
        if lod < 2:
            for y in (-430, -210, -20, 235): disc(m, (396, y + (8 if z > 270 else 0), z), 1, 7.6, 3.4, n)
    big = [(B + 17, 155, 0), (B + 17, 155, 262), (B + 17, 130, 283), (B + 17, L + 40, 283), (B + 40, L + 17, 283), (F - 24, L + 17, 283)]; run(m, big if lod < 2 else [big[0], (B + 17, 155, 283), (B + 17, L + 17, 283), big[-1]], 8.5, (12, 7, 4)[lod], 'pipe', .2)      # main water
    if lod == 2: wheel(m, B + 36, 155, 122, 2)
    # way out: walls, steps, frame
    q = [(0, 1), (1, 1), (1, 0), (0, 0)]
    for x, s, at in ((D0, 1, .3), (D1, -1, .7)):
        for z0, z1 in ((0, 330), (330, 430)):
            a, b = ((x, R), (x, END)) if s < 0 else ((x, END), (x, R)); g_ = (END - R)/T; v0, v1 = (1 - (z1 % 330 or 330)/H, 1 - (z0 % 330)/H) if z0 == 0 else (1 - 100/H, 1.); quad(m, [(*a, z1), (*b, z1), (*b, z0), (*a, z0)], (s, 0, 0), 'wall', [(at, v0), (at + g_, v0), (at + g_, min(v1, .905) if z0 else v1), (at, min(v1, .905) if z0 else v1)])
    quad(m, [(D1, END, 430), (D0, END, 430), (D0, END, 100), (D1, END, 100)], (0, -1, 0), 'wall', [(.5, 0), (.707, 0), (.707, .9), (.5, .9)]); quad(m, [(D0, R, 430), (D1, R, 430), (D1, END, 430), (D0, END, 430)], (0, 0, -1), 'ceil', [(.1, 0), (.307, 0), (.307, 1), (.1, 1)])
    quad(m, [(D0, R, 0), (D1, R, 0), (D1, R + 30, 0), (D0, R + 30, 0)], (0, 0, 1), 'floor', [(.21, .5), (.41, .5), (.41, .75), (.21, .75)])
    for i in range(9):
        y0, z = R + 30 + i*28, 17*(i + 1); u = .01 + .2*(i % 5); quad(m, [(D0, y0, z), (D1, y0, z), (D1, y0, z - 17), (D0, y0, z - 17)], (0, -1, 0), 'floor', [(u, .2), (u + .19, .2), (u + .19, .34), (u, .34)]); quad(m, [(D0, y0, z), (D1, y0, z), (D1, y0 + 28, z), (D0, y0 + 28, z)], (0, 0, 1), 'floor', [(u, .5), (u + .19, .5), (u + .19, .73), (u, .73)])
        if near: quad(m, [(D0, y0 - .3, z + .3), (D1, y0 - .3, z + .3), (D1, y0 + 4, z + .3), (D0, y0 + 4, z + .3)], (0, 0, 1), 'galv', [(u, .1), (u + .2, .1), (u + .2, .9), (u, .9)]); quad(m, [(D0, y0 - .3, z + .3), (D1, y0 - .3, z + .3), (D1, y0 - .3, z - 3), (D0, y0 - .3, z - 3)], (0, -1, 0), 'galv', [(u, .1), (u + .2, .1), (u + .2, .9), (u, .9)])
    fr = {'f': ('frame', (0, 0, 1, 1), True), 'k': ('frame', (0, 0, 1, 1), True), 'r': ('frame', (0, .1, 1, .9), True), 'l': ('frame', (0, .1, 1, .9), True)}
    for x0, x1 in ((D0 - 7, D0 + 5), (D1 - 5, D1 + 7)): kit.bx(m, (x0, R - 5, 0), (x1, R + 22, DH + 7), fr, .4 if near else 0)
    kit.bx(m, (D0 + 5, R - 5, DH - 5), (D1 - 5, R + 22, DH + 7), {'r': 'frame', 'b': ('frame', (0, .1, 1, .9)), 't': ('frame', (0, .1, 1, .9))}, .4 if near else 0)
    for x, y in ((-420, 250), (-400, -330)): lamp(m, x, y, lod)
    if lod == 2: return {'Room': m}
    # ---- things with a use ----
    k = (7, 4)[lod]; wire = lambda pts, wall, r=1.5: run(m, pts, r, k, 'galv', .1, {'front': (-1, 0, 0), 'back': (1, 0, 0), 'right': (0, -1, 0), 'left': (0, 1, 0)}[wall])
    clip = lambda wall, a, z, up: tag(m, wall, a, z + (2 if up else 5), 9 if up else 3.5, 4 if up else 10, 'galv', .2, 3.4) if near else None
    wheel(m, B + 36, 155, 122, lod)
    for z in (6, 100, 144, 235): disc(m, (B + 17, 155, z), 2, 13, 4, (12, 7)[lod])
    kit.tube(m, (B + 17, 155), 2, 11, 110, 134, (10, 6)[lod], 'pipe')
    for y in (60, -190, -420): disc(m, (B + 17, y, 283), 1, 12.5, 4, (12, 7)[lod])
    for x in (-420, -160, 90, 330): disc(m, (x, L + 17, 283), 0, 12.5, 4, (12, 7)[lod])
    if near:                                                                                                       # brackets of the pipes
        for x in (-300, -30, 215): kit.bx(m, (x - 2, L, 268), (x + 2, L + 28, 272), {'fklbt': ('galv', (0, .05, .1, .95))})
        for y in (0, -300): kit.bx(m, (B, y - 2, 268), (B + 28, y + 2, 272), {'flrbt': ('galv', (0, .05, .1, .95))})
        for y in (-480, -250, 30, 150, 420): kit.bx(m, (388.5, y - 2, 257), (F, y + 2, 261), {'klrbt': ('galv', (0, .05, .1, .95))}); kit.bx(m, (388.5, y - 1.5, 261), (390.2, y + 1.5, 294), {'klr': ('galv', (0, .05, .1, .4), True)})
    tag(m, 'back', 62, 188, 60, 36, 'plate')
    tag(m, 'back', -345, 150, 62, 80, 'hatch', 0, 1.5); tag(m, 'left', -350, 118, 62, 80, 'hatch', 0, 1.5)
    tag(m, 'back', -140, 258, 60, 44, 'vent', 0, 1.5); tag(m, 'right', 300, 262, 60, 44, 'vent', 0, 1.5); tag(m, 'front', -462, 236, 60, 44, 'vent', 0, 1.5); tag(m, 'left', -420, 60, 60, 44, 'vent', 0, 1.5)
    # electricity: from the box beside the sign to the switch by the door, the switch between the benches and the lamps
    tag(m, 'right', -375, 300, 26, 26, 'box', 0, 9); tag(m, 'right', -385, 150, 22, 30, 'switch', 0, 8); tag(m, 'right', 78, 150, 22, 30, 'switch', 0, 8); tag(m, 'left', -210, 150, 22, 30, 'switch', 0, 8); tag(m, 'back', -290, 235, 26, 26, 'box', 0, 9)
    wire([(-385, R - 2.6, 150), (-385, R - 2.6, 274)], 'right'); wire([(-362, R - 2.6, 291), (F, R - 2.6, 291)], 'right'); wire([(-362, R - 2.6, 283), (78, R - 2.6, 283), (78, R - 2.6, 150)], 'right'); wire([(-388, R - 2.6, 293), (-420, R - 2.6, 293), (-420, R - 2.6, 326)], 'right')
    wire([(-210, L + 2.6, 150), (-210, L + 2.6, 222), (B + 2.6, L + 2.6, 222)], 'left'); wire([(B + 2.6, L, 222), (B + 2.6, -303, 222)], 'back'); wire([(B + 2.6, -290, 235), (B + 2.6, -290, 330)], 'back')
    for x in (-250, -80, 20, 230): clip('right', x, 284.5, False)
    for a, z in ((-385, 205), (78, 190), (78, 245)): clip('right', a, z, True)
    clip('left', -210, 190, True); clip('left', -330, 219.5, False); clip('left', -480, 219.5, False); clip('back', -400, 219.5, False); clip('back', -290, 290, True)
    if near: kit.bx(m, (-420 - 1.2, 265, H - 2.4), (-420 + 1.2, R, H), {'fkb': ('galv', (0, .1, .3, .4))}); kit.bx(m, (B, -331.2, H - 2.4), (-415, -328.8, H), {'lrb': ('galv', (0, .1, .3, .4))})
    # handrail of the stairs
    top = R + 30 + 8*28; run(m, [(D1 - 7, R + 26, 95), (D1 - 7, R + 40, 103), (D1 - 7, top, 95 + 153 - 8)], 2.2, k + 1, 'pipe', .3)
    for y in (R + 60, R + 200) if near else (): z = 103 + (y - R - 40)*(17/28); kit.bx(m, (D1 - 7, y - 1, z - 5), (D1, y + 1, z - 3), {'lrbt': 'iron'})
    return {'Room': m}


kit.done(build)

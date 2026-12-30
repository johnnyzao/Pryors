"""Fight ring of the drive-in: sixteen half buried lorry tyres, one chain on each half, four oil drums with lamps, raked floor.
Unreal axes in cm, floor at z 0, the ways in face +X and -X. blender -b --factory-startup -P build.py"""
import json, math, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'Assets/Environments/Shared/SteelProps'))
from steel import Steel  # noqa: E402
import bpy  # noqa: E402
RING, SIDE, WAY = 388, 470, 17.5                                     # middle of the tyres, edge of the floor, half a way in (degrees)
kit = Steel(HERE/'build.py'); kit.regions['b_w'] = kit.regions['bevel']; F = kit.face
rng = random.Random(41); C, S = math.cos, math.sin


class Local:
    """A mesh seen from a place of its own: origin, yaw, lean and size."""
    def __init__(self, m, at, yaw, lean=0, size=1): self.m, self.at, self.yaw, self.lean, self.k = m, at, yaw, lean, size
    def turn(self, q):
        x, y, z = q; x, z = x*C(self.lean) + z*S(self.lean), -x*S(self.lean) + z*C(self.lean)
        return x*C(self.yaw) - y*S(self.yaw), x*S(self.yaw) + y*C(self.yaw), z
    def pt(self, q): x, y, z = self.turn([v*self.k for v in q]); return x + self.at[0], y + self.at[1], z + self.at[2]
    def face(self, p, n, region, t): n = n if isinstance(n, list) else [n]*len(p); F(self.m, [self.pt(q) for q in p], [self.turn(q) for q in n], region, t)
    @property
    def faces(self): return self.m.faces
    def poly(self, p, n, uv):                                              # what the shared box and tube send, in metres with X turned
        a = lambda q: (-q[0]*100, q[1]*100, q[2]*100); self.m.poly([kit.pt(self.pt(a(q))) for q in p], [(lambda w: (-w[0], w[1], w[2]))(self.turn((-q[0], q[1], q[2]))) for q in n], uv)


def smooth(prof):
    """Outward normal of each point of an open profile (axle, radius)."""
    out = []
    for i in range(len(prof)):
        a, b = prof[max(i - 1, 0)], prof[min(i + 1, len(prof) - 1)]; d = (b[1] - a[1], a[0] - b[0]); s = math.hypot(*d) or 1; out.append((-d[0]/s, -d[1]/s))
    return out


# Local axes of a tyre: X is the axle and points out of the ring, Y runs along the ring, Z up.
SIDEWALL = [(-9.5, 27, 0), (-13.2, 33, .30), (-14.2, 39.5, .62), (-13.4, 45.2, .90), (-12.6, 47, 1)]
CROWN = [(-12.6, 47, .06), (-10.6, 49.6, .155), (0, 50.6, .5), (10.6, 49.6, .845), (12.6, 47, .94)]
CUT = {0: ([0, 1, 2, 3, 4], [0, 1, 2, 3, 4], 14), 1: ([0, 2, 4], [0, 1, 3, 4], 11), 2: ([0, 4], [0, 1, 3, 4], 6)}


def tyre(m, lod, off):
    ws, cr, n = CUT[lod]; low = -.10; ang = [low + (math.pi - 2*low)*i/n for i in range(n + 1)]; n2 = n*2 if lod == 0 else n
    def strip(prof, region, u0, u1, flip=1, k=None, lugs=False):
        N = smooth(prof); k = k or n; A = [low + (math.pi - 2*low)*i/k for i in range(k + 1)]
        for i in range(k):
            for (p, q), (a, b) in zip(zip(prof, prof[1:]), zip(N, N[1:])):
                def at(w, no, j):
                    t = A[j]; r = w[1] + (-.9 if lugs and j % 2 and abs(w[0]) > 9 else 0); return (w[0]*flip, r*C(t), r*S(t)), (no[0]*flip, no[1]*C(t), no[1]*S(t)), ((u0 + (u1 - u0)*j/k)*1., w[2])
                P = [at(p, a, i), at(p, a, i + 1), at(q, b, i + 1), at(q, b, i)]; m.face([v[0] for v in P], [v[1] for v in P], region, [v[2] for v in P])
    out = [SIDEWALL[i] for i in ws]; top = [CROWN[i] for i in cr]
    # the wall goes round the whole wheel: a half shows half of the letters
    strip(out, 'wall', off, off + 1, 1); strip([SIDEWALL[i] for i in ((0, 2, 4), (0, 2, 4), (0, 4))[lod]], 'wall', off + .4, off + 1.4, -1); strip(top, 'tread', off*.7, off*.7 + 1, 1, n2, lod == 0)
    if lod < 2:                                                      # inside of the casing
        k = (7, 4)[lod]; A = [math.pi*i/k for i in range(k + 1)]; prof = [(-9.5, 27), (-8.5, 31), (8.5, 31), (9.5, 27)]
        for a, b in zip(A, A[1:]):
            for p, q in zip(prof, prof[1:]): m.face([(p[0], p[1]*C(a), p[1]*S(a)), (p[0], p[1]*C(b), p[1]*S(b)), (q[0], q[1]*C(b), q[1]*S(b)), (q[0], q[1]*C(a), q[1]*S(a))], [(0, -C(a), -S(a)), (0, -C(b), -S(b)), (0, -C(b), -S(b)), (0, -C(a), -S(a))], 'inner', [(.2, .2), (.8, .2), (.8, .8), (.2, .8)])


EYE = (18.3, 0, 42.5)                                                # where the chain is bolted, out of the ring


def strap(m, lod):
    """Steel strap driven into the ground, folded over the tread, with the bolt of the chain."""
    e = 'w' if lod == 0 else None; c = .3 if lod == 0 else 0; w = 5.6
    kit.bx(m, (14.4, -w, -17), (15.7, w, 51.9), {'f': ('plate', (0, 0, 1, 1), True), **({'lr': ('plate', (0, .1, 1, .2), True), 'k': ('plate', (0, 0, 1, 1), True)} if lod < 2 else {}), 't': ('plate', (.05, .1, .2, .9))}, c, e)
    if lod < 2: kit.bx(m, (-8, -w + .1, 50.2), (14.4, w - .1, 51.6), {'t': ('plate', (.45, 0, .8, 1), True), 'lr': ('plate', (.4, .1, .8, .2)), 'k': ('plate', (.05, .1, .2, .3))}, c, e)
    if lod == 2: return
    kit.tube(m, (0, EYE[2]), 0, 1.5, 15.6, 20.6, (8, 5)[lod], 'pipe'); kit.tube(m, (0, EYE[2]), 0, 2.9, 19.6, 21.2, 6, 'pipe', 'plate')


def chain(m, a, b, sag, lod, seed):
    """Links between two places in the world. Close: real links. Middle: solid ones. Far: one flat band."""
    sub = lambda p, q: tuple(x - y for x, y in zip(p, q)); add = lambda p, q, k=1: tuple(x + y*k for x, y in zip(p, q)); dot = lambda p, q: sum(x*y for x, y in zip(p, q))
    cross = lambda p, q: (p[1]*q[2] - p[2]*q[1], p[2]*q[0] - p[0]*q[2], p[0]*q[1] - p[1]*q[0]); unit = lambda p: (lambda s: tuple(x/s for x in p))(math.sqrt(dot(p, p)) or 1)
    mid = math.hypot((a[0] + b[0])/2, (a[1] + b[1])/2); need = 17.5 + RING*1.0 - mid + 3; nx, ny = (a[0] + b[0])/2/mid, (a[1] + b[1])/2/mid     # the chain lies on the outside of the next tyre
    at = lambda t: (a[0] + (b[0] - a[0])*t + nx*max(need, 0)*4*t*(1 - t), a[1] + (b[1] - a[1])*t + ny*max(need, 0)*4*t*(1 - t), a[2] + (b[2] - a[2])*t - sag*4*t*(1 - t))
    pts = [at(i/80) for i in range(81)]; run = [0]
    for p, q in zip(pts, pts[1:]): run.append(run[-1] + math.dist(p, q))
    def place(s):
        i = next(k for k in range(1, 81) if run[k] >= s - 1e-6); f = (s - run[i - 1])/(run[i] - run[i - 1]); return add(pts[i - 1], sub(pts[i], pts[i - 1]), f), unit(sub(pts[i], pts[i - 1]))
    if lod == 2:
        for i in range(4):
            (p, d), (q, d2) = place(run[-1]*i/4), place(run[-1]*(i + 1)/4); o = unit((p[0], p[1], 0)); u = (0, 0, 1)
            for n, k in ((o, u), (tuple(-v for v in o), u)): F(m, [add(p, k, 2.3), add(q, k, 2.3), add(q, k, -2.3), add(p, k, -2.3)], n, 'link', [(i/4, 0), (i/4 + .25, 0), (i/4 + .25, 1), (i/4, 1)])
        return
    n = round(run[-1]/8.9); g = random.Random(seed)
    for i in range(n):
        o, d = place(run[-1]*(i + .5)/n); u = unit(cross(d, (0, 0, 1))); v = cross(u, d); t = (math.pi/2 if i % 2 else 0) + .5 + g.uniform(-.2, .2); u, v = [add(tuple(x*C(q) for x in u), v, S(q)) for q in (t, t + math.pi/2)]
        L, W, T = 6.9, 4.0, 1.2; f = lambda x, y, z: add(add(add(o, d, x), u, y), v, z); no = lambda x, y, z: add(add(tuple(q*x for q in d), u, y), v, z); s = g.random()*.6
        if lod == 1:
            P = [(-L, 0), (0, W), (L, 0), (0, -W)]
            for z in (1, -1): F(m, [f(x, y, z*T*.8) for x, y in P], no(0, 0, z), 'link', [(s, 0), (s + .2, 0), (s + .2, 1), (s, 1)])
            continue
        # centre line of the link: two half circles and two straight sides
        k = 3; half = [math.pi*(-.5 + j/k) for j in range(k + 1)]; line = [((L - W) + (W - T)*C(q), (W - T)*S(q), C(q), S(q)) for q in half] + [(-(L - W) - (W - T)*C(q), -(W - T)*S(q), -C(q), -S(q)) for q in half]
        A = [2*math.pi*j/3 + .5 for j in range(3)]
        for j, p in enumerate(line):
            q = line[(j + 1) % len(line)]
            for h, a0 in enumerate(A):
                a1 = a0 + 2*math.pi/3; ring = lambda w, a: (f(w[0] + w[2]*T*C(a), w[1] + w[3]*T*C(a), T*S(a)), no(w[2]*C(a), w[3]*C(a), S(a)))
                P = [ring(p, a0), ring(p, a1), ring(q, a1), ring(q, a0)]; F(m, [w[0] for w in P], [w[1] for w in P], 'link', [(s + j*.05, h/3), (s + j*.05, h/3 + .33), (s + j*.05 + .05, h/3 + .33), (s + j*.05 + .05, h/3)])


def lathe(m, prof, n, region, turns=1., off=0., centre=(0, 0)):
    """prof: (radius, z, v), from the bottom up for a surface that looks outwards."""
    N = [(lambda a, b: (lambda d, s: (d[1]/s, -d[0]/s))((b[0] - a[0], b[1] - a[1]), math.dist(a[:2], b[:2]) or 1))(prof[max(i - 1, 0)], prof[min(i + 1, len(prof) - 1)]) for i in range(len(prof))]
    for i in range(n):
        A = [2*math.pi*(i + k)/n for k in (0, 1)]
        for (p, q), (a, b) in zip(zip(prof, prof[1:]), zip(N, N[1:])):
            P = [(p, a, 0), (p, a, 1), (q, b, 1), (q, b, 0)]; m.face([(centre[0] + w[0]*C(A[k]), centre[1] + w[0]*S(A[k]), w[1]) for w, _, k in P], [(o[0]*C(A[k]), o[0]*S(A[k]), o[1]) for _, o, k in P], region, [(off + turns*(i + k)/n, w[2]) for w, _, k in P])


def drum(m, glow, lod, off):
    n = (24, 14, 9)[lod]; h = 88; v = lambda z: 1 - z/h
    prof = [(29.6, 0), (29.6, 1.6), (29, 2.2)] if lod == 0 else [(29, 0)]
    for z in (29.5, 58.5):
        if lod < 2: prof += [(29, z - 2.4), (30.5, z), (29, z + 2.4)]
    prof += [(29, 85.8), (29.6, 86.4), (29.6, h)] if lod == 0 else [(29, h)]
    lathe(m, [(r, z, v(z)) for r, z in prof], n, 'drum', 1, off)
    r0 = 28.4 if lod == 0 else 29; ring = [2*math.pi*i/n for i in range(n)]; lid = h - (1.6 if lod == 0 else 0)
    if lod == 0:
        for a, b in zip(ring, ring[1:] + [2*math.pi]):
            m.face([(29.6*C(a), 29.6*S(a), h), (29.6*C(b), 29.6*S(b), h), (28.4*C(b), 28.4*S(b), h), (28.4*C(a), 28.4*S(a), h)], (0, 0, 1), 'bevel', [(a/7, .1), (b/7, .1), (b/7, .9), (a/7, .9)])
            m.face([(28.4*C(a), 28.4*S(a), h), (28.4*C(b), 28.4*S(b), h), (28.4*C(b), 28.4*S(b), lid), (28.4*C(a), 28.4*S(a), lid)], [(-C(a), -S(a), 0), (-C(b), -S(b), 0)]*2, 'plate', [(.1, .1), (.12, .1), (.12, .2), (.1, .2)])
    m.face([(r0*C(a), r0*S(a), lid) for a in ring], (0, 0, 1), 'lid', [(.5 + .49*S(a)*r0/29, .5 - .49*C(a)*r0/29) for a in ring])
    # pipe: flange, upright, elbow and a lamp that looks into the ring (-X)
    k = (8, 6, 4)[lod]; x0 = 6; top = 152; bend = 7
    if lod < 2: lathe(m, [(6.6, lid, .1), (6.6, lid + 1.6, .2), (3.2, lid + 1.8, .4), (3.1, lid + 6, .6)], k + 2, 'pipe', .3, 0, (x0, 0))
    path = [((x0, 0, lid), (0, 0, 1)), ((x0, 0, top), (0, 0, 1))]; E = (3, 2, 1)[lod]
    path += [((x0 - bend + bend*C(q), 0, top + bend*S(q)), (-S(q), 0, C(q))) for q in [math.pi/2*(i + 1)/E*1.18 for i in range(E)]]; end, d = path[-1]; path.append((tuple(p + w*7 for p, w in zip(end, d)), d))
    def round_(r): return [[(tuple(p[j] + r*((C(a)*(0, 1, 0)[j]) + S(a)*(-w[2], 0, w[0])[j]) for j in range(3)), tuple(C(a)*(0, 1, 0)[j] + S(a)*(-w[2], 0, w[0])[j] for j in range(3))) for a in [2*math.pi*i/k for i in range(k + 1)]] for p, w in path]
    R = round_(2.3); run = 0
    for i, (a, b) in enumerate(zip(R, R[1:])):
        g = math.dist(path[i][0], path[i + 1][0]); u0, u1 = run/82, min((run + g)/82, 1); run += g
        for j in range(k): P = [a[j], a[j + 1], b[j + 1], b[j]]; m.face([q[0] for q in P], [q[1] for q in P], 'pipe', [(u0, j/k), (u0, (j + 1)/k), (u1, (j + 1)/k), (u1, j/k)])
    # lamp head, turned with the end of the pipe
    o, d = path[-1]; side = (0, 1, 0); up = (-d[2], 0, d[0]); n = (12, 8, 6)[lod]
    def head(to, prof, region, turns=1, step=1):
        N = [(lambda a, b: (lambda q, s: (q[1]/s, -q[0]/s))((b[0] - a[0], b[1] - a[1]), math.dist(a[:2], b[:2]) or 1))(prof[max(i - 1, 0)], prof[min(i + 1, len(prof) - 1)]) for i in range(len(prof))]
        f = lambda r, z, a: tuple(o[j] + d[j]*z + r*(C(a)*side[j] + S(a)*up[j]) for j in range(3))
        for i in range(0, n, step):
            A = [2*math.pi*(i + q)/n for q in (0, 1)]
            for (p, q), (g, h_) in zip(zip(prof, prof[1:]), zip(N, N[1:])):
                P = [(p, g, 0), (p, g, 1), (q, h_, 1), (q, h_, 0)]; to.face([f(w[0], w[1], A[t]) for w, _, t in P], [tuple(e[0]*(C(A[t])*side[j] + S(A[t])*up[j]) + e[1]*d[j] for j in range(3)) for _, e, t in P], region, [(turns*(i + t)/n, w[2]) for w, _, t in P])
    head(m, ([(3.4, -4.5, 0), (4.4, -1, .15), (8.2, 3, .55), (8.8, 7.2, .95)] if lod < 2 else [(3.4, -4.5, 0), (8.8, 7.2, .95)]), 'shade')
    if lod == 0: head(m, [(8.8, 7.2, .95), (6.2, 7.2, 1)], 'shade')
    head(glow, [(5.6, 6.8, .02), (6.0, 11, .4), (5.0, 17, .8), (2.2, 20.2, .97), (.1, 20.9, 1)][:: (1 if lod == 0 else 2)], 'lens')
    if lod == 2: return
    wires = 6 if lod == 0 else 4; f = lambda r, z, a: tuple(o[j] + d[j]*z + r*(C(a)*side[j] + S(a)*up[j]) for j in range(3)); curve = [(7.6, 7), (7.7, 12.5), (6.4, 19), (2.4, 23), (0, 23.4)] if lod == 0 else [(7.6, 7), (7.2, 17), (0, 23.4)]
    for i in range(wires):
        a = 2*math.pi*i/wires + .26; t = tuple(-S(a)*side[j] + C(a)*up[j] for j in range(3)); q = tuple(C(a)*side[j] + S(a)*up[j] for j in range(3)); w = .45
        for (r0, z0), (r1, z1) in zip(curve, curve[1:]):
            p0, p1 = f(r0, z0, a), f(r1, z1, a); mv = lambda p, s, h: tuple(p[j] + t[j]*s*w + q[j]*h*w for j in range(3))
            for s0, h0, s1, h1, nn in ((-1, -1, 0, 1, (-.8, .5)), (0, 1, 1, -1, (.8, .5)), (1, -1, -1, -1, (0, -1))): m.face([mv(p0, s0, h0), mv(p0, s1, h1), mv(p1, s1, h1), mv(p1, s0, h0)], tuple(t[j]*nn[0] + q[j]*nn[1] for j in range(3)), 'wire', [(.1, .2), (.1, .8), (.9, .8), (.9, .2)])
    if lod == 0:
        for z, r in ((12.5, 7.8),):
            for i in range(10):
                a, b = 2*math.pi*i/10, 2*math.pi*(i + 1)/10; ra = lambda a: tuple(C(a)*side[j] + S(a)*up[j] for j in range(3))
                m.face([f(r, z - .5, a), f(r, z - .5, b), f(r, z + .5, b), f(r, z + .5, a)], [ra(a), ra(b), ra(b), ra(a)], 'wire', [(.1, .2), (.9, .2), (.9, .8), (.1, .8)])
                m.face([f(r, z - .5, a), f(r, z - .5, b), f(r, z + .5, b), f(r, z + .5, a)], [tuple(-v for v in ra(q)) for q in (a, b, b, a)], 'wire', [(.1, .2), (.9, .2), (.9, .8), (.1, .8)])


TYRES = []
for half in (0, 1):
    for i in range(8):
        a = math.radians(WAY + 8.6 + (i + .5)*(180 - 2*WAY - 17.2)/8 + 180*half) if False else math.radians(half*180 + WAY + (i + .5)*(180 - 2*WAY)/8)
        TYRES.append(dict(half=half, a=a, r=RING + rng.uniform(-3, 3), yaw=rng.uniform(-.07, .07), lean=rng.uniform(-.05, .07), size=rng.uniform(.95, 1.07), sink=rng.uniform(-3.5, 1), off=rng.random()))


def place(m, t): return Local(m, (t['r']*C(t['a']), t['r']*S(t['a']), t['sink']), t['a'] + t['yaw'], t['lean'], t['size'])


def ground(r, a):
    """Height of the floor piece: flat inside, earth banked against the tyres, below the yard at its edge."""
    d = abs(((math.degrees(a) + 90) % 180) - 90); gap = max(0, min(1, (WAY + 1 - d)/5)); bank = math.exp(-((r - RING)/22)**2)*(8 + 1.6*S(a*31 + 1) + 9*max(math.exp(-(((math.degrees(a - t['a']) + 180) % 360 - 180)/3.6)**2) for t in TYRES))
    fall = max(0, (r - 412)/58); return .7 + bank*(1 - gap) - fall**1.4*3.4


def floor(lod):
    m = kit.mesh(); n = (96, 48, 24)[lod]; rows = [0, 110, 220, 320, 356, 372, 388, 404, 420, 440, 470] if lod == 0 else [0, 200, 350, 388, 420, 470] if lod == 1 else [0, 350, 388, 420, 470]; q4 = n//4
    kit.regions['floor'] = [0, 0, 2048, 2048]
    for i in range(n):
        A = [2*math.pi*(i + k)/n for k in (0, 1)]; quarter = i//q4*math.pi/2
        for r0, r1 in zip(rows, rows[1:]):
            P = [(r0, A[0]), (r1, A[0]), (r1, A[1]), (r0, A[1])] if r0 else [(0, A[0]), (r1, A[0]), (r1, A[1])]
            def no(r, a): h = 3; dr = (ground(r + h, a) - ground(max(r - h, 0), a))/(2*h); dt = (ground(r, a + h/max(r, 9)) - ground(r, a - h/max(r, 9)))/(2*h); v = (-dr*C(a) + dt*S(a), -dr*S(a) - dt*C(a), 1); s = math.sqrt(sum(w*w for w in v)); return tuple(w/s for w in v)
            pts, nn = [(r*C(a), r*S(a), ground(r, a)) for r, a in P], [no(r, a) for r, a in P]; uv = [(r*C(a - quarter)/SIDE*2045 + 1.5, 2046.5 - r*S(a - quarter)/SIDE*2045) for r, a in P]
            m.poly([kit.pt(p) for p in pts], [(-w[0], w[1], w[2]) for w in nn], uv)
    return m


def build(lod):
    ring, links, lamps, glow = (kit.mesh() for _ in range(4))
    for t in TYRES: L = place(ring, t); tyre(L, lod, t['off']); strap(L, lod)
    for i, (a, b) in enumerate(zip(TYRES, TYRES[1:])):
        if a['half'] == b['half']: chain(links, place(links, a).pt(EYE), place(links, b).pt(EYE), 17 + 6*((i*7 % 5)/5), lod, i)
    for i in range(4): a = math.radians(45 + 90*i + (3, -4, 2, -2)[i]); drum(Local(lamps, (585*C(a), 585*S(a), -.5), a + (.10, -.08, .05, .12)[i]), Local(glow, (585*C(a), 585*S(a), -.5), a + (.10, -.08, .05, .12)[i]), lod, (.04, .33, .58, .81)[i])
    z = (0, 0, 0); return {'Tyres': (ring, z), 'Chain': (links, z), 'Drums': (lamps, z), 'Lens': (glow, z), 'Floor': (floor(lod), z)}


main = kit.material; kit.spec['family'] = 'FightRingFloor'; sand = kit._material(); kit.spec['family'] = 'FightRing'; make = kit._object
def object_(mesh, name, pivot): kit.material = sand if 'Floor' in name else main; return make(mesh, name, pivot)
kit._object = object_; kit.finish(build)

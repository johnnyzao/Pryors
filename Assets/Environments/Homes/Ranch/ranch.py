"""Shape of the ranch, from ../plan.json. Used by build.py and check.py.
Axes of the plot in metres: X along the street front, +Y to the street, Z up, the gate at X 0. One mesh for each material:
Brick, Roof, Wall (rooms), Boards, Lino, Concrete and Ceiling (Town sheets of the game), Trim (sheet Parts), Glass.
The colour of the mesh is the paint of each room and the wear of the roof: linear values that multiply the texture."""
import json, math
from pathlib import Path
HERE = Path(__file__).resolve().parent; PLAN = json.loads((HERE.parent/'plan.json').read_text(encoding='utf-8')); REG = json.loads((HERE/'regions.json').read_text())
DY, H, HALF = PLAN['DY'], PLAN['H'], .1
sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2]); dot = lambda a, b: a[0]*b[0] + a[1]*b[1] + a[2]*b[2]
cross = lambda a, b: (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])
def unit(a): k = math.sqrt(dot(a, a)); return (a[0]/k, a[1]/k, a[2]/k)
def rand(*k): v = math.sin(sum(a*b for a, b in zip(k, (12.9898, 78.233, 37.719, 11.31))))*43758.5453; return v - math.floor(v)
def soft(x, y): return .5 + .25*math.sin(x*.83 + 1.3*math.sin(y*.61)) + .25*math.sin(y*1.07 + x*.37 + 2.)
lin = lambda h: tuple((int(h[i:i + 2], 16)/255)**2.2 for i in (1, 3, 5))
def paint(want, base): return tuple(min(1., a/b**2.2) for a, b in zip(lin(want), base))
WALLC = (.80, .795, .775); TOWN_C, TOWN_P = (.72,)*3, (.85,)*3
SMOOTH = 'smooth'


class Bag:
    """Faces of one mesh: points, uv (v up), normals, tones (r, g, b)."""
    def __init__(s): s.f = []
    def face(s, P, uv, n, tone=1., smooth=None):
        t = list(tone) if isinstance(tone, list) else [tone]*len(P); t = [q if isinstance(q, tuple) else (q,)*3 for q in t]; out = [i for i in range(len(P)) if max(abs(a - b) for a, b in zip(P[i], P[i - 1])) > 1e-5]
        if len(out) < 3: return
        P, uv, t = [P[i] for i in out], [uv[i] for i in out], [t[i] for i in out]; N = [unit(smooth[i]) for i in out] if smooth else [unit(n)]*len(P); g = [0, 0, 0]
        for i in range(1, len(P) - 1): g = [a + b for a, b in zip(g, cross(sub(P[i], P[0]), sub(P[i + 1], P[0])))]
        if dot(g, g) < 1e-14: return
        if dot(g, n) < 0: P, uv, t, N = P[::-1], uv[::-1], t[::-1], N[::-1]
        if len(P) > 4:
            for i in range(1, len(P) - 1): k = (0, i, i + 1); s.f.append(([P[j] for j in k], [uv[j] for j in k], [N[j] for j in k], [t[j] for j in k]))
        else: s.f.append((P, uv, N, t))
    def triangles(s): return sum(len(q[0]) - 2 for q in s.f)


class Sheet:
    """Places on a sheet of strips and pieces."""
    def __init__(s, name, h=2048): s.r, s.h = REG[name], h
    def strip(s, n, u, v): x, y, w, h, mw, mh = s.r[n]; return u/2.8, 1 - (y + min(max(v/mh, 0), 1)*h)/s.h
    def island(s, n, u, v): x, y, w, h = s.r[n][:4]; return (x + u*w)/1024, 1 - (y + v*h)/s.h
    def tall(s, n): return s.r[n][5]


PARTS, PROPS = Sheet('Parts'), Sheet('Props')
WORLD = ((lambda a, o, z: (a, o, z)), (1, 0, 0), (0, 1, 0))
def turned(x, y, deg, z0=0): c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return ((lambda a, o, z: (x + a*c - o*s, y + a*s + o*c, z0 + z)), (c, s, 0), (-s, c, 0))


def box(bag, sh, name, fr, a0, a1, o0, o1, z0, z1, skip='', up=None, shift=None, tone=1., isl=None):
    """Box in the axes of fr (along, out, up). The strip runs along its longest side. skip: faces nobody sees, f b l r d t. isl: {face: (piece, turned)}."""
    F, along, out = fr; k = shift if shift is not None else rand(a0, z0, o1)*2.8; mh = sh.tall(name); A_, O_, Z_ = a1 - a0, o1 - o0, z1 - z0; big = max(A_, O_, Z_); way = 'z' if (up if up is not None else Z_ == big) else 'a' if A_ >= O_ else 'o'
    neg = lambda v: tuple(-c for c in v); Z = (0, 0, 1)
    for tag, n, q in (('f', out, [(a0, o1, z0), (a1, o1, z0), (a1, o1, z1), (a0, o1, z1)]), ('b', neg(out), [(a0, o0, z0), (a1, o0, z0), (a1, o0, z1), (a0, o0, z1)]), ('l', neg(along), [(a0, o0, z0), (a0, o1, z0), (a0, o1, z1), (a0, o0, z1)]), ('r', along, [(a1, o0, z0), (a1, o1, z0), (a1, o1, z1), (a1, o0, z1)]), ('d', neg(Z), [(a0, o0, z0), (a1, o0, z0), (a1, o1, z0), (a0, o1, z0)]), ('t', Z, [(a0, o0, z1), (a1, o0, z1), (a1, o1, z1), (a0, o1, z1)])):
        if tag in skip: continue
        ax = {'f': 'az', 'b': 'az', 'l': 'oz', 'r': 'oz', 'd': 'ao', 't': 'ao'}[tag]; pos = dict(a=[p[0] for p in q], o=[p[1] for p in q], z=[p[2] for p in q])
        if isl and tag in isl:
            nm = isl[tag]; u, v = pos[ax[0]], pos[ax[1]]; r = lambda w: [(c - min(w))/(max(w) - min(w)) for c in w]; ru, rv = r(u), r(v); ru = [1 - c for c in ru] if tag in 'br' else ru; bag.face([F(*p) for p in q], [sh.island(nm, i, 1 - j) for i, j in zip(ru, rv)], n, tone); continue
        L = way if way in ax else ax[0] if pos[ax[0]][1] - pos[ax[0]][0] or 1 else ax[1]; S = ax.replace(L, ''); long, short = pos[L], pos[S]; lo, wide = min(short), max(short) - min(short); off = (mh - wide)/2 if wide < mh else 0; sc = 1 if wide <= mh else mh/wide
        bag.face([F(*p) for p in q], [sh.strip(name, l + k, mh - off - (s - lo)*sc) for l, s in zip(long, short)], n, tone)


def tube(bag, sh, name, P, r, n=8, tone=1., caps=False, r1=None, wide=.2):
    """Round bar through the points P. Smooth."""
    rings = []; run = 0.
    for i, p in enumerate(P):
        d = unit(sub(P[min(i + 1, len(P) - 1)], P[max(i - 1, 0)])); a = (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0); X = unit(cross(d, a)) if not i else unit(tuple(X[k] - d[k]*dot(X, d) for k in range(3))); Y = cross(d, X); rad = r if r1 is None else r + (r1 - r)*i/(len(P) - 1); run += math.dist(P[i - 1], p) if i else 0
        rings.append([(tuple(p[k] + (X[k]*math.cos(t) + Y[k]*math.sin(t))*rad for k in range(3)), tuple(X[k]*math.cos(t) + Y[k]*math.sin(t) for k in range(3)), run) for t in (2*math.pi*(j + .5)/n for j in range(n))])
    for A, B in zip(rings, rings[1:]):
        for j in range(n): q = [A[j], A[(j + 1) % n], B[(j + 1) % n], B[j]]; v = [j/n, (j + 1)/n, (j + 1)/n, j/n]; bag.face([c[0] for c in q], [sh.strip(name, c[2], sh.tall(name)*w) for c, w in zip(q, v)], tuple(sum(c[1][k] for c in q) for k in range(3)), tone, [c[1] for c in q])
    if caps:
        for R, s in ((rings[0], -1), (rings[-1], 1)): d = unit(sub(P[-1], P[0])); bag.face([c[0] for c in R], [sh.strip(name, math.cos(2*math.pi*(j + .5)/n)*r, sh.tall(name)*(.5 + .4*math.sin(2*math.pi*(j + .5)/n))) for j, c in enumerate(R)], tuple(c*s for c in d), tone)


# ---- the house
ROOMS = {r['name']: r['box'] for r in PLAN['rooms']}; BRICK, OUTC = 'brick', None
PAINT = {'Sala': '#b9af95', 'Cozinha': '#94a37c', 'Escritório': '#a08856', 'Quarto grande': '#b5ab93', 'Quarto pequeno': '#a9a693', 'Casa de banho': '#9caaa0', 'Sala dos guardas': '#96958d', 'Armazém': '#94928a', 'Garagem': '#96948b'}
PANELLED, BARE, WET = ('Sala', 'Escritório'), ('Garagem', 'Armazém'), ('Cozinha', 'Casa de banho')
OUTER = ('Quarto grande para o alpendre', 'Escritório para o alpendre', 'Porta da entrada', 'Sala dos guardas para o quintal', 'Cozinha para o quintal', 'Quarto pequeno para o quintal', 'Garagem para o telheiro'); BOARDED = -20.6
def room(x, y): return next((n for n, b in ROOMS.items() if b[0] - 1e-3 < x < b[2] + 1e-3 and b[1] - 1e-3 < y < b[3] + 1e-3), None)
along_x = lambda b: b[2] - b[0] > b[3] - b[1]


def house(lod):
    B = {k: Bag() for k in ('Brick', 'Roof', 'Wall', 'Boards', 'Lino', 'Concrete', 'Ceiling', 'Trim', 'Glass')}; T = B['Trim']; near = lod == 0; W = PLAN['walls']; TOPB = H + .1; doors = []
    bx = lambda name, *a, **k: box(T, PARTS, name, WORLD, *a, **k)
    def brick(P, U, n, tone=1.): B['Brick'].face(P, [(u/2.3, z/2.34) for u, z in U], n, tone)
    foot = lambda x, y, z: (lambda k: (k, k*(.985 if z < .7 else 1), k*(.96 if z < .7 else 1)))((.50 if z < .05 else .86 if z < .7 else 1.)*(1 - .16*soft(x*.9 + z, y*.9 + z*1.3)))
    # Walls: every edge is cut where another wall, a room or an opening begins; hidden pieces are left out.
    for wi, w in enumerate(W):
        x0, y0, x1, y1 = w['box']; X = along_x(w['box']); others = [q['box'] for q in W if q is not w]
        for tag, n in (('y1', (0, 1, 0)), ('y0', (0, -1, 0)), ('x1', (1, 0, 0)), ('x0', (-1, 0, 0))):
            ax = tag[0] == 'y'; face = dict(x0=x0, x1=x1, y0=y0, y1=y1)[tag]; a0, a1 = (x0, x1) if ax else (y0, y1); long = ax == X; i0, i1 = (0, 2) if ax else (1, 3); ops = w['op'] if long else []
            cuts = {a0, a1} | {b[i] for b in others + list(ROOMS.values()) for i in (i0, i1) if a0 < b[i] < a1} | {v for o in ops for v in (o['at'] - o['w']/2, o['at'] + o['w']/2)}; step_ = 4. if lod < 2 else 99; base = sorted(cuts)
            for a, b in zip(base, base[1:]): m = math.ceil((b - a)/step_ - 1e-6); cuts |= {a + (b - a)*i/m for i in range(1, m)}
            cuts = sorted(cuts); cuts = [c for i, c in enumerate(cuts) if not i or c - cuts[i - 1] > 1e-4]; s = n[1] if ax else n[0]; P = lambda a, z, o=0.: (a, face + s*o, z) if ax else (face + s*o, a, z); runs = []
            for a, b in zip(cuts, cuts[1:]):
                m = (a + b)/2; px, py = (m, face + s*.01) if ax else (face + s*.01, m)
                if any(q[0] - 1e-4 < px < q[2] + 1e-4 and q[1] - 1e-4 < py < q[3] + 1e-4 for q in others): continue
                r = room(px, py); o = next((o for o in ops if abs(o['at'] - m) < o['w']/2), None); top = H if r else TOPB; zs = {0, top} | ({o['z0'], o['z1']} if o else set()) | ({.7} if not r and near else set()) | ({1.} if r and near else set())
                zs = sorted(zs); zs = [z for i, z in enumerate(zs) if not i or z - zs[i - 1] > 1e-3]
                for z0, z1 in zip(zs, zs[1:]):
                    if o and o['z0'] - 1e-3 < (z0 + z1)/2 < o['z1'] + 1e-3: continue
                    q = [(a, z0), (b, z0), (b, z1), (a, z1)]; pts = [P(*v) for v in q]
                    if r:
                        if r in PANELLED and z1 <= 1.001 and lod < 2: continue
                        c = paint(PAINT[r], WALLC); k = rand(wi, face)*4; B['Wall'].face(pts, [((u + k)/4, z/3) for u, z in q], n, [tuple(v*(1 - .13*soft(p[0]*1.4 + p[2], p[1]*1.4)) for v in c) for p in pts])
                    else: brick(pts, [(u + (0 if ax else .115), z) for u, z in q], n, [foot(*p) for p in pts])
                if r and lod < 2:
                    if o and o['z0'] < .5: continue
                    if runs and runs[-1][2] == r and abs(runs[-1][1] - a) < 1e-3: runs[-1][1] = b
                    else: runs.append([a, b, r])
            # Panelling with its rail, or a skirting board. They stop at the frames of the doors.
            for a, b, r in runs:
                stop = [o['at'] + e*(o['w']/2 + .1) for o in ops if o['z0'] < .5 for e in (-1, 1)]; a = next((v for v in stop if abs(v - a - .1) < 1e-3), a); b = next((v for v in stop if abs(v - b + .1) < 1e-3), b)
                if b - a < .03 or r in BARE: continue
                up = .003 if ax else 0; fr = ((lambda a, o, z, P=P, up=up: P(a, z + up*(z > .05), o)), (1, 0, 0) if ax else (0, 1, 0), n)
                if r in PANELLED:
                    T.face([P(a, 0, .018), P(b, 0, .018), P(b, 1, .018), P(a, 1, .018)], [PARTS.strip('panel', u + face, v) for u, v in ((a, 1), (b, 1), (b, 0), (a, 0))], n, .86 + .14*rand(a, face)); box(T, PARTS, 'wood', fr, a, b, 0, .04, .985, 1.045, 'b' + ('' if near else 'd'), False)
                    if near: box(T, PARTS, 'wood', fr, a, b, 0, .032, 0, .11, 'bd', False)
                elif near: box(T, PARTS, 'wood', fr, a, b, 0, .018, 0, .10, 'bd', False)
        # Openings.
        c = (y0 + y1)/2 if X else (x0 + x1)/2; fr = ((lambda a, o, z, c=c: (a, c + o, z)), (1, 0, 0), (0, 1, 0)) if X else ((lambda a, o, z, c=c: (c + o, a, z)), (0, 1, 0), (1, 0, 0)); bw = lambda name, *a, **k: box(T, PARTS, name, fr, *a, **k)
        side = lambda s: room(*fr[0](o['at'], s*.3, 0)[:2])
        for o in w['op']:
            a, b, z0, z1, kind = o['at'] - o['w']/2, o['at'] + o['w']/2, o['z0'], o['z1'], o['kind']; out = 1 if side(1) is None else -1 if side(-1) is None else 0; t = .86 + .14*rand(o['at'], c)
            if kind == 'window':
                s = out or 1; lo, hi = (-.10, .13) if s > 0 else (-.13, .10)
                if lod == 2: bw('white', a, b, *sorted((s*.02, s*.05)), z0, z1, 'lrdt' + ('b' if s > 0 else 'f'), False, tone=.32)
                else:
                    for u0, u1, k in ((a, a + .07, 'l'), (b - .07, b, 'r')): bw('white', u0, u1, -.09, .09, z0, z1, k + 'dt', True, tone=t)
                    bw('white', a + .07, b - .07, -.09, .09, z0, z0 + .07, 'dlr', False, tone=t); bw('white', a + .07, b - .07, -.09, .09, z1 - .07, z1, 'tlr', False, tone=t); m = 4 if o['w'] > 1.5 else 2; zm = (z0 + z1)/2
                    bw('white', a + .07, b - .07, -.028, .028, zm - .028, zm + .028, 'lr' + ('' if near else 'dt'), False, tone=t)
                    for i in range(1, m): u = a + (b - a)*i/m; k = .034 if i*2 == m else .013; bw('white', u - k, u + k, -.022, .022, z0 + .07, z1 - .07, 'dt' + ('' if near else 'lr'), True, tone=t)
                    q = [(a + .05, 0, z0 + .05), (b - .05, 0, z0 + .05), (b - .05, 0, z1 - .05), (a + .05, 0, z1 - .05)]; g = rand(o['at'], c, 3); B['Glass'].face([fr[0](*v) for v in q], [(g + v[0]/2.4, v[2]/2.4) for v in q], fr[2])
                    # Casing outside and inside, and both sills.
                    for d in (1, -1):
                        f0, f1 = sorted((d*.10, d*.135)); hid = 'b' if d > 0 else 'f'; cas = 'white' if d == out else 'wood'
                        for u0, u1 in ((a - .11, a), (b, b + .11)): bw(cas, u0, u1, f0, f1, z0 - .06, z1, hid + 'dt' + ('' if near else 'lr'), True, tone=t)
                        bw(cas, a - .13, b + .13, f0, f1 + d*.012 if d > 0 else f1, z1, z1 + .13, hid + ('' if near else 'lrt'), False, tone=t); bw('white', a - .13, b + .13, *sorted((d*.09, d*.19)), z0 - .055, z0, hid + ('' if near else 'lrd'), False, tone=t)
                if abs(o['at'] - BOARDED) < .01 and lod < 2:
                    for dz, tilt in ((.10, .05), (.48, -.06), (.88, .035)):
                        F = lambda A, O, Z, dz=dz, tilt=tilt: fr[0](A, O, z0 + dz + Z + (A - o['at'])*tilt); box(T, PARTS, 'pale', (F, fr[1], fr[2]), a - .2, b + .2, .137, .162, 0, .19, 'b', False)
            elif kind == 'door':
                f = 'white' if out else 'wood'; d = .135; wide = o['w'] > 2
                if lod < 2:
                    for u0, u1, k in ((a - .1, a, 'l'), (b, b + .1, 'r')): bw(f, u0, u1, -d, d, 0, z1, 'dt' + ('' if near else k), True, tone=t)
                    bw(f, a - .12, b + .12, -d - .012, d + .012, z1, z1 + .12, '' if near else 'lrt', False, tone=t); bw('kerb' if out else 'wood', a, b, -.12, .12, -.005, .028 if out else .012, 'dlr', False)
                else:
                    for s in (1, -1) if not out else (out,): bw(f, a - .1, b + .1, *sorted((s*.1, s*.13)), z1, z1 + .12, 'lr' + ('b' if s > 0 else 'f'), False)
                if not wide: doors.append(dict(id=o['id'], at=list(fr[0](a, 0, 0)), along=list(fr[1]), out=list(fr[2]), wide=o['w'], street=bool(out), side=out))
            else:
                hid = {}
                for u0, u1 in ((a - .14, a), (b, b + .14)): bw('white', u0, u1, -.13, .14, 0, z1, 'dt', True, tone=t)
                bw('white', a - .14, b + .14, -.13, .145, z1, z1 + .14, '' if near else 'lr', False, tone=t); doors.append(dict(id=o['id'], gate=True, at=list(fr[0](o['at'], 0, 0)), along=list(fr[1]), out=list(fr[2]), wide=o['w']))
    # Floors and ceilings. Boards run along the house.
    def floor(b, bag, size, z, n, tone, cell):
        nx, ny = (max(1, math.ceil((b[2] - b[0])/cell)), max(1, math.ceil((b[3] - b[1])/cell))) if lod < 2 else (1, 1)
        for i in range(nx):
            for j in range(ny): q = [(b[0] + (b[2] - b[0])*u/nx, b[1] + (b[3] - b[1])*v/ny) for u, v in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]; bag.face([(*p, z) for p in q], [(p[0]/size, p[1]/size) for p in q], n, [tone(*p) for p in q])
    for n, b in ROOMS.items():
        e = (b[0] - .1, b[1] - .1, b[2] + .1, b[3] + .1); k = lambda x, y: 1 - .22*soft(x*1.9, y*1.9)
        if n in BARE: c = paint('#8f897d', TOWN_C); floor(e, B['Concrete'], 3, 0, (0, 0, 1), lambda x, y: tuple(v*(1 - .42*soft(x*1.6 + 1, y*1.3)) for v in c), 1.6 if near else 3.2)
        else: floor(e, B['Lino' if n in WET else 'Boards'], 2.4, 0, (0, 0, 1), k, 2.4)
        if lod < 2: c = paint('#a79d86', TOWN_P); floor(b, B['Ceiling'], 3, H, (0, 0, -1), lambda x, y: tuple(v*(1 - q*soft(x*1.5 + 4, y*1.7)) for v, q in zip(c, (.34, .40, .52))), 1.7 if near else 3.4)
    # Porch, forecourt and carport slabs, cast in pieces with open joints.
    g = paint('#9a958b', TOWN_C)
    for a, b, c, d in PLAN['slab']:
        nx, ny = (max(1, round((c - a)/2.6)), max(1, round((d - b)/2.6))) if lod < 2 else (1, 1)
        for i in range(nx):
            for j in range(ny):
                q = [a + (c - a)*i/nx + .008, b + (d - b)*j/ny + .008, a + (c - a)*(i + 1)/nx - .008, b + (d - b)*(j + 1)/ny - .008]; h = .012 + .014*rand(i, j, a) if near else .018; tn = .80 + .2*rand(i, b, j); P = [(q[0], q[1], h), (q[2], q[1], h), (q[2], q[3], h), (q[0], q[3], h)]; B['Concrete'].face(P, [(p[0]/3 + rand(i, j), p[1]/3) for p in P], (0, 0, 1), [tuple(v*tn*(1 - .22*soft(p[0]*1.3, p[1]*1.3)) for v in g) for p in P])
                for x, y, X_, Y_, n, on in ((q[0], q[1], q[2], q[1], (0, -1, 0), j == 0), (q[0], q[3], q[2], q[3], (0, 1, 0), j == ny - 1), (q[0], q[1], q[0], q[3], (-1, 0, 0), i == 0), (q[2], q[1], q[2], q[3], (1, 0, 0), i == nx - 1)):
                    if on and lod < 2: P = [(x, y, -.08), (X_, Y_, -.08), (X_, Y_, h), (x, y, h)]; B['Concrete'].face(P, [((p[0] + p[1])/3, p[2]/3) for p in P], n, tuple(v*.6 for v in g))
    # Pillars of the carport and posts of the porch.
    things = {t['id']: t['box'] for t in PLAN['things']}
    def column(b, z0, z1):
        for n, P in (((0, 1, 0), [(b[0], b[3]), (b[2], b[3])]), ((0, -1, 0), [(b[0], b[1]), (b[2], b[1])]), ((1, 0, 0), [(b[2], b[1]), (b[2], b[3])]), ((-1, 0, 0), [(b[0], b[1]), (b[0], b[3])])):
            zs = [z0, .7, z1] if near and z0 < .7 < z1 else [z0, z1]
            for lo, hi in zip(zs, zs[1:]): q = [(*P[0], lo), (*P[1], lo), (*P[1], hi), (*P[0], hi)]; brick(q, [((p[0] if n[1] else p[1] + .115) - b[0 if n[1] else 1], p[2]) for p in q], n, [foot(*p) for p in q])
    for i in range(4):
        b = things[f'pilar{i}']; column(b, 0, 2.76)
        if lod < 2: e = .05; box(T, PARTS, 'kerb', WORLD, b[0] - e, b[2] + e, b[1] - e, b[3] + e, 0, .12, 'd', False)
    for i in range(6):
        b = things[f'poste{i}']; cx, cy = (b[0] + b[2])/2, (b[1] + b[3])/2; q = (cx - .20, cy - .20, cx + .20, cy + .20); t = .85 + .15*rand(i)
        if lod < 2: column(q, 0, .55); bx('kerb', q[0] - .035, q[2] + .035, q[1] - .035, q[3] + .035, .55, .61, '', False)
        bx('white', cx - .075, cx + .075, cy - .075, cy + .075, .61 if lod < 2 else 0, 2.64, 'dt', True, tone=t)
        if near: bx('white', cx - .11, cx + .11, cy - .11, cy + .11, .61, .74, 'd', False, tone=t); bx('white', cx - .11, cx + .11, cy - .11, cy + .11, 2.5, 2.64, '', False, tone=t)
    # Roof.
    yb, yf = -16 + DY, -3.4 + DY; yc, hh = (yb + yf)/2, (yf - yb)/2; e = .45; za = H + .06; rise = 2.5; k = rise/hh; cos = 1/math.hypot(1, k); sin = k*cos; xl, xr = -31.5, 12.; th = .13; run = hh + e; zt = lambda u: za + rise + th - k*abs(u); full = run/cos
    def worn(x, u):                                                        # 0 dark old paint, 1 washed pale
        v = .5*math.sin(x*.71 + 1.9*math.sin(u*.9 + x*.13)) + .33*math.sin(u*1.7 + x*.45 + 2.1) + .30*math.sin(x*1.63 - u*1.1); return min(max((v - .20)/.26, 0), 1)
    dark = lambda x, u: (.36 + .10*soft(x*1.7, u*2), .175 + .05*soft(x*1.7, u*2), .185 + .05*soft(x*1.7, u*2)); nx, nu = ((30, 5), (15, 3), (15, 3))[lod]
    for s in (-1, 1):
        n = (0, s*sin, cos)
        for i in range(nx):
            for j in range(nu):
                q = [(xl + (xr - xl)*a/nx, run*b/nu) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]; tn = []
                for x, u in q: w_ = worn(x, u*s); tn.append(tuple(a + (b - a)*w_ for a, b in zip(dark(x, u*s), (.98, .93, .92))))
                B['Roof'].face([(x, yc + s*u, zt(u)) for x, u in q], [(x/3.2, -u/cos/3.2) for x, u in q], n, tn)
        # Under the eave, fascia board and gutter.
        y1, y0 = yc + s*run, yc + s*(hh - .5); lo = zt(run) - th; hi = lo + k*(run - hh + .5)
        for i in range(8 if lod < 2 else 1): m = 8 if lod < 2 else 1; a, b = xl + (xr - xl)*i/m, xl + (xr - xl)*(i + 1)/m; T.face([(a, y1, lo), (b, y1, lo), (b, y0, hi), (a, y0, hi)], [PARTS.strip('soffit', u, v) for u, v in ((a, 0), (b, 0), (b, .45), (a, .45))], (0, -s*sin, -cos), .8)
        f0, f1 = sorted((y1, y1 + s*.035)); hid = 'b' if s > 0 else 'f'; bx('white', xl, xr, f0, f1, lo - .10, zt(run) + .012, '' if near else hid + 'lr', False, shift=0)
        if lod < 2:
            m, r = (5, .07) if near else (3, .07); c, zc = y1 + s*.105, lo + .055; ring = [(c - s*r*math.cos(math.pi*i/m), zc - r*math.sin(math.pi*i/m)) for i in range(m + 1)]; a, b = xl + .06, xr - .06
            for i in range(m):
                (p0, q0), (p1, q1) = ring[i], ring[i + 1]; md = ((p0 + p1)/2 - c, (q0 + q1)/2 - zc)
                for sg in (1, -1): o_ = 0 if sg > 0 else .004; T.face([(a, p0, q0 + o_), (b, p0, q0 + o_), (b, p1, q1 + o_), (a, p1, q1 + o_)], [PARTS.strip('tin', u, .24*(i + j)/m) for u, j in ((a, 0), (b, 0), (b, 1), (a, 1))], (0, sg*md[0], sg*md[1]))
            for x, d in ((a, -1), (b, 1)): T.face([(x, *q) for q in ring], [PARTS.strip('tin', q[0], .12 + q[1] - zc) for q in ring], (d, 0, 0))
            wall = yf - .0 if s > 0 else yb
            for x in ((-31.1, -6.55, 11.72) if s > 0 else (-30.6, -10.2, 4.4)):
                w_ = (yf - .02 if x < 0 else yf - .15) if s > 0 else yb - .06; tube(T, PARTS, 'tin', [(x, c, zc - r + .01), (x, c, zc - .16), (x, w_, 2.45), (x, w_, .15), (x, w_ + s*.14, .06)], .04, 6 if near else 4)
        # Barge boards on both ends.
        for x, d in ((xl, -1), (xr, 1)):
            a, b = sorted((x, x + d*.035)); P = lambda u, up, x_: (x_, yc + s*u, zt(u) - th + up)
            q = [(0, -.10), (run, -.10), (run, th + .02), (0, th + .02)]; far = x + d*.035; T.face([P(u, v, far) for u, v in q], [PARTS.strip('white', u/cos + 1.1*d, .25 - (v + .10)) for u, v in q], (d, 0, 0))
            T.face([P(u, v, y) for u, v, y in ((0, th + .02, x), (run, th + .02, x), (run, th + .02, far), (0, th + .02, far))], [PARTS.strip('white', u, v) for u, v in ((0, 0), (full, 0), (full, .035), (0, .035))], (0, s*sin, cos)); T.face([P(u, v, y) for u, v, y in ((0, -.10, x), (run, -.10, x), (run, -.10, far), (0, -.10, far))], [PARTS.strip('white', u, v) for u, v in ((0, .2), (full, .2), (full, .235), (0, .235))], (0, -s*sin, -cos))
            inn = -31. if d < 0 else 11.5; low = hh - .5; q = [(0, 0, x), (low, 0, x), (low, 0, inn), (0, 0, inn)]; T.face([P(*v) for v in q], [PARTS.strip('soffit', u/cos, abs(y - x)*.9) for u, _, y in q], (0, -s*sin, -cos), .75)
            if near: T.face([P(u, v, x) for u, v in ((0, -.10), (run, -.10), (run, 0), (0, 0))], [PARTS.strip('white', u, v) for u, v in ((0, .2), (full, .2), (full, .1), (0, .1))], (-d, 0, 0))
    # Ridge caps: one folded strip.
    for s in (-1, 1): m = 14 if near else 5 if lod == 1 else 1; [B['Roof'].face([(a, yc, zt(0) + .035), (b, yc, zt(0) + .035), (b, yc + s*.16, zt(.16) + .022), (a, yc + s*.16, zt(.16) + .022)], [(u/3.2, v) for u, v in ((a, .0), (b, .0), (b, -.05), (a, -.05))], (0, s*sin, cos), tuple(v*(.75 + .25*rand(a)) for v in (.42, .25, .23))) for a, b in ((xl + (xr - xl)*i/m, xl + (xr - xl)*(i + 1)/m) for i in range(m))]
    # Gables.
    for x, d, z0, ya, yz in ((-31., -1, TOPB, yb, yf - 2.8), (11.5, 1, 2.76, yb, yf), (11.3, -1, 2.76, yb, yf)):
        mid = [y for y in (yb, yb + 3.15, yc, yf - 3.15, yf)]
        for a, b in zip(mid, mid[1:]):
            q = [(a, z0), (b, z0), (b, max(z0, zt(b - yc) - th + .01)), (a, max(z0, zt(a - yc) - th + .01))]; pts = [(x, *v) for v in q]
            if x == 11.3: T.face(pts, [PARTS.strip('soffit', y, .45 - (z - z0)) if 0 else PARTS.strip('soffit', y, .2) for y, z in q], (d, 0, 0), .4) if lod < 2 and 0 else None
            else: brick(pts, [(y + .115, z) for y, z in q], (d, 0, 0), [foot(*p) for p in pts])
        if x != 11.3 and lod < 2: p = [(x + d*.02, y, z) for y, z in ((yc - .5, 4.35), (yc + .5, 4.35), (yc + .5, 4.95), (yc - .5, 4.95))]; T.face(p, [PARTS.island('hatch', *v) for v in ((0, 1), (1, 1), (1, 0), (0, 0))], (d, 0, 0)); bx('white', *sorted((x, x + d*.045)), yc - .56, yc + .56, 4.95, 5.03, '', False)
    bx('white', 11.3, 11.515, yb + .01, yf - .01, 2.69, 2.77, 't', False)
    # Beams, porch ceiling and carport ceiling.
    bx('white', -31.1, -6.4, yf - .22, yf - .04, 2.62, 3.05, 't' if near else 'tlr', False); bx('white', 5., 11.49, yf - .41, yf - .215, 2.70, 3.05, 'tlr', False); bx('white', 5., 11.49, yb + .05, yb + .25, 2.70, 3.05, 'tlr', False)
    def deck(x0, x1, y0, y1, z, name):
        n = math.ceil((y1 - y0)/.45); m = max(1, round((x1 - x0)/2.8)) if near else 1
        for i in range(n): a, b = y0 + (y1 - y0)*i/n, y0 + (y1 - y0)*(i + 1)/n; o = rand(i, x0)*2.8; T.face([(x0, a, z), (x1, a, z), (x1, b, z), (x0, b, z)], [PARTS.strip(name, u + o, v) for u, v in ((x0, 0), (x1, 0), (x1, .45), (x0, .45))], (0, 0, -1), .62 + .2*rand(i, 3))
    if lod < 2:
        deck(-31, -6.4, -6.2 + DY, yf - .2, 2.94, 'soffit'); deck(5, 11.5, yb + .2, yf - .4, 3.0, 'soffit')
        for i in range(1, 5): y = yb + (yf - yb)*i/5; bx('wood', 5, 11.3, y - .06, y + .06, 2.84, 3.0, 'tlr', False)
    # Mends on the roof: blue sheet held by planks, rusty and new tin.
    def lay(x0, x1, u0, u1, up, name, sk=0., t=1.):
        s = 1; P = lambda x, u, h: (x, yc + u, zt(u) + h/cos); q = [(x0, u0), (x1, u0 + sk), (x1, u1 + sk), (x0, u1)]; T.face([P(x, u, up) for x, u in q], [PARTS.island(name, *v) for v in ((0, 0), (1, 0), (1, 1), (0, 1))], (0, sin, cos), t)
        if near:
            for i in range(4): a, b = q[i], q[(i + 1) % 4]; n = unit(((b[1] - a[1]), -(b[0] - a[0]), 0)); T.face([P(*a, 0), P(*b, 0), P(*b, up), P(*a, up)], [PARTS.island(name, *v) for v in ((.02, .98), (.9, .98), (.9, .95), (.02, .95))], n, t*.7)
    def plank(x0, x1, u, sk):
        P = lambda a, o, z: (a, yc + u + o + sk*(a - x0)/(x1 - x0), zt(u + o + sk*(a - x0)/(x1 - x0)) + .02 + z); box(T, PARTS, 'pale', (P, (1, 0, 0), (0, 1, 0)), x0, x1, 0, .13, 0, .035, 'd', False)
    lay(-21.5, -17.5, 1.6, 4.35, .018, 'tarp', .12); lay(-2.3, -.3, 3.9, 5.6, .02, 'patch'); lay(-.5, 1.3, 4.15, 5.8, .034, 'patch', .05, .75); lay(6.4, 7.6, 1.2, 2.9, .02, 'patch', .0, .9)
    if lod < 2: [plank(-21.75, -17.25, u, .12) for u in (1.68, 2.9, 4.2)]
    # Chimney, over the fireplace.
    b = (-15.2, -11.35 + DY, -14.0, -10.45 + DY)
    for n, P in (((0, 1, 0), [(b[0], b[3]), (b[2], b[3])]), ((0, -1, 0), [(b[0], b[1]), (b[2], b[1])]), ((1, 0, 0), [(b[2], b[1]), (b[2], b[3])]), ((-1, 0, 0), [(b[0], b[1]), (b[0], b[3])])): q = [(*P[0], 4.4), (*P[1], 4.4), (*P[1], 6.62), (*P[0], 6.62)]; brick(q, [((p[0] if n[1] else p[1]), p[2]) for p in q], n, [.62 if p[2] > 6 else .9 for p in q])
    bx('kerb', b[0] - .09, b[2] + .09, b[1] - .09, b[3] + .09, 6.62, 6.76, '', False)
    if lod < 2: tube(T, PARTS, 'tin', [(-14.6, (b[1] + b[3])/2, 6.74), (-14.6, (b[1] + b[3])/2, 7.12)], .15, 8 if near else 6, .5, True)
    return B, doors


def leaf(lod):
    """Door leaf 1.6 x 2.4, as the doors of the street: hinge at the origin, X along it, Y out, back face at Y 0."""
    B = Bag(); w, h, t, x0, z0 = 1.592, 2.385, .05, .006, .035
    for o, n in ((t, (0, 1, 0)), (0, (0, -1, 0))):
        for a, b, m in ((x0, .8, 0), (.8, w - .004, 1)): u = (0, 1) if not m else (1, 0); B.face([(a, o, z0), (b, o, z0), (b, o, h), (a, o, h)], [PARTS.island('leaf', *v) for v in ((u[0], 1), (u[1], 1), (u[1], 0), (u[0], 0))], n)
    for x, s in ((x0, -1), (w - .004, 1)): B.face([(x, 0, z0), (x, t, z0), (x, t, h), (x, 0, h)], [PARTS.island('leaf', *v) for v in ((.01, .98), (.06, .98), (.06, .02), (.01, .02))], (s, 0, 0), .8)
    B.face([(x0, 0, h), (w - .004, 0, h), (w - .004, t, h), (x0, t, h)], [PARTS.island('leaf', *v) for v in ((.01, .02), (.01, .5), (.06, .5), (.06, .02))], (0, 0, 1), .8)
    if lod == 2: return B
    for o, s in ((t, 1), (0, -1)):
        f = ((lambda a, d, z, o=o, s=s: (a, o + s*d, z)), (1, 0, 0), (0, s, 0)); box(B, PARTS, 'iron', f, 1.452, 1.500, 0, .008, .97, 1.19, 'b', True, .1)
        if lod == 0: box(B, PARTS, 'iron', f, 1.466, 1.486, .008, .055, 1.10, 1.12, 'b', False, .1); box(B, PARTS, 'iron', f, 1.352, 1.488, .042, .060, 1.098, 1.122, '', False, .1)
    if lod == 0:
        for z in (.30, 1.24, 2.08): box(B, PARTS, 'iron', WORLD, -.002, .02, -.014, .0, z, z + .1, 'f', True)
    return B


def gate(lod):
    """Garage door 4.4 x 2.6 in four sections, each with its pivot on the lower edge, in the middle. X along, Y out. Rails apart."""
    out = {}
    for i in range(4):
        B = Bag(); h = .65; z0, z1 = (.004 if i == 0 else 0.), (h - .004 if i == 3 else h); v = lambda z: 1 - (i*h + z)/2.6
        for y, s in ((.02, 1), (-.02, -1)): B.face([(-2.19, y, z0), (2.19, y, z0), (2.19, y, z1), (-2.19, y, z1)], [PROPS.island('gate', u if s > 0 else 1 - u, w) for u, w in ((1, v(z0)), (0, v(z0)), (0, v(z1)), (1, v(z1)))], (0, s, 0), 1. if s > 0 else .55)
        for z, s in ((z0, -1), (z1, 1)): B.face([(-2.19, -.02, z), (2.19, -.02, z), (2.19, .02, z), (-2.19, .02, z)], [PROPS.island('gate', u, .998 - (.003 if q else 0)) for u, q in ((0, 0), (1, 0), (1, 1), (0, 1))], (0, 0, s), .5)
        if lod == 0:
            for x in (-2.19, 2.19): s = 1 if x > 0 else -1; B.face([(x, -.02, z0), (x, .02, z0), (x, .02, z1), (x, -.02, z1)], [PROPS.strip('pipe', *q) for q in ((0, 0), (0, .04), (.65, .04), (.65, 0))], (s, 0, 0))
            for x in (-1.6, 0, 1.6): box(B, PROPS, 'pipe', ((lambda a, o, z: (a, -.02 - o, z)), (1, 0, 0), (0, -1, 0)), x - .03, x + .03, 0, .02, .02, h - .02, 'bdt', True)
            if i == 1: box(B, PROPS, 'pipe', WORLD, -.16, .16, .055, .075, .08, .11, '', False); [box(B, PROPS, 'pipe', WORLD, x - .012, x + .012, .02, .056, .083, .107, 'bf', False) for x in (-.14, .14)]
        out[f'Section{i + 1}'] = (B, (0, 0, i*h))
    R = Bag()
    for x in (-2.16, 2.16):
        s = 1 if x > 0 else -1; a, b = sorted((x + s*.035, x + s*.075)); box(R, PROPS, 'pipe', WORLD, a, b, -.17, -.13, 0, 2.62, 'd', True); box(R, PROPS, 'pipe', WORLD, a, b, -3.05, -.13, 2.74, 2.78, '' if lod == 0 else 't', False)
        if lod == 0: box(R, PROPS, 'pipe', WORLD, a, b, -3.02, -2.99, 2.78, 3.0, 't', True); box(R, PROPS, 'pipe', WORLD, a, b, -.17, -.13, 2.62, 2.74, 'dt', True)
    out['Rails'] = (R, (0, 0, 0)); return out

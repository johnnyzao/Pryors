"""Shape of the homes, from the plans of the game. Used by build.py.

Axes of the plot: metres, X along the front, +Y to the street, Z up, the gate at X 0. Every home is three meshes, one material each:
Walls (tile of 7.4 x 3.7 m), Roof (tile of 3.52 x 3.2 m) and Trim (sheet "Parts"). Doors are a piece of their own.
Vertex colour is only a tone, so a tile never repeats the same way along a front."""
import json, math
from pathlib import Path
HERE = Path(__file__).resolve().parent; R = json.loads((HERE/'regions.json').read_text()); PLANS = json.loads((HERE.parent/'propostas/homes.json').read_text())
TOP, EAVE, SIDE, THICK, TILE = 3.7, .45, .3, .06, 7.4
STYLE = dict(
    f1=dict(trim='wood', leaf='planks', eave='gutter', tone=.17),
    f2=dict(trim='cement', leaf='slats', eave='gutter', tone=.09, plinth=('cement', .55), mortar=1),
    f3=dict(trim='granite', leaf='slats', eave='double', tone=.09, plinth=('slab', .7), corner=1, mortar=1),
    dono=dict(trim='granite', leaf='slats', eave='double', tone=.06, plinth=('slab', .8), corner=1, mortar=1, band=1))
CHIMNEY = dict(dono=[(-18, -20, 6.4, 8.7), (-46, -20, 6.4, 8.7)]); CHIMNEY |= {k: [(-29, -17, 5.6, 7.8)] for k in ('f1', 'f2', 'f3')}
sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2]); dot = lambda a, b: a[0]*b[0] + a[1]*b[1] + a[2]*b[2]
cross = lambda a, b: (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])
def unit(a): k = math.sqrt(dot(a, a)); return (a[0]/k, a[1]/k, a[2]/k)


class Bag:
    """Faces of one mesh: points, uv (v up), normals, tones."""
    def __init__(s): s.f = []
    def face(s, P, uv, n, tone=1., smooth=None):
        out = [i for i in range(len(P)) if max(abs(a - b) for a, b in zip(P[i], P[i - 1])) > 1e-5]
        if len(out) < 3: return
        P, uv = [P[i] for i in out], [uv[i] for i in out]; t = [tone[i] for i in out] if isinstance(tone, (list, tuple)) else [tone]*len(P); N = [smooth[i] for i in out] if smooth else [unit(n)]*len(P)
        g = [0, 0, 0]
        for i in range(1, len(P) - 1): g = [a + b for a, b in zip(g, cross(sub(P[i], P[0]), sub(P[i + 1], P[0])))]
        if dot(g, g) < 1e-12: return
        if dot(g, n) < 0: P, uv, t, N = P[::-1], uv[::-1], t[::-1], N[::-1]
        if len(P) > 4:
            for i in range(1, len(P) - 1): k = (0, i, i + 1); s.f.append(([P[j] for j in k], [uv[j] for j in k], [N[j] for j in k], [t[j] for j in k]))
        else: s.f.append((P, uv, N, t))
    def triangles(s): return sum(len(q[0]) - 2 for q in s.f)


def strip(name, u, v):
    """Place on a strip: metres along it, metres down from its top edge."""
    x, y, w, h, mw, mh = R[name]; return u/2.8, 1 - (y + min(max(v/mh, 0), 1)*h)/2048
def island(name, u, v):
    """Place on a piece, 0 to 1 from its top left corner."""
    x, y, w, h = R[name][:4]; return (x + u*w)/1024, 1 - (y + v*h)/2048
def soft(x, y): return .5 + .25*math.sin(x*.83 + 1.3*math.sin(y*.61)) + .25*math.sin(y*1.07 + x*.37 + 2.)
def rand(*k): v = math.sin(sum(a*b for a, b in zip(k, (12.9898, 78.233, 37.719))))*43758.5453; return v - math.floor(v)


def box(bag, name, frame, a0, a1, o0, o1, z0, z1, skip='', turn=None, shift=None, tone=1.):
    """Box in the axes of a wall: along it, out of its face, up. The strip runs along its longest side."""
    F, along, out = frame; k = shift if shift is not None else rand(a0, z0, o1)*2.8; up = turn if turn is not None else (z1 - z0) > (a1 - a0); mh = R[name][5]
    def put(tag, P, n, long, short):
        if tag in skip: return
        lo, wide = min(short), max(short) - min(short); off = (mh - wide)/2 if wide < mh else 0; q = 1 if wide <= mh else mh/wide
        bag.face([F(*p) for p in P], [strip(name, l + k, mh - off - (s - lo)*q) for l, s in zip(long, short)], n, tone)
    neg = lambda v: tuple(-c for c in v); Z = (0, 0, 1); A, O, H = (lambda P: [p[0] for p in P]), (lambda P: [p[1] for p in P]), (lambda P: [p[2] for p in P])
    for tag, o, n in (('f', o1, out), ('b', o0, neg(out))): P = [(a0, o, z0), (a1, o, z0), (a1, o, z1), (a0, o, z1)]; put(tag, P, n, *((H(P), A(P)) if up else (A(P), H(P))))
    for tag, a, n in (('l', a0, neg(along)), ('r', a1, along)): P = [(a, o0, z0), (a, o1, z0), (a, o1, z1), (a, o0, z1)]; put(tag, P, n, *((H(P), O(P)) if up else (O(P), H(P))))
    for tag, z, n in (('d', z0, neg(Z)), ('t', z1, Z)): P = [(a0, o0, z), (a1, o0, z), (a1, o1, z), (a0, o1, z)]; put(tag, P, n, A(P), O(P))


def frame(w):
    x0, y0, x1, y1 = w['box']; ax = x1 - x0 > y1 - y0; out = w['out']; face = (y0 if out < 0 else y1) if ax else (x0 if out < 0 else x1)
    return ((lambda a, o, z: (a, face + out*o, z)) if ax else (lambda a, o, z: (face + out*o, a, z)), (1, 0, 0) if ax else (0, 1, 0), (0, out, 0) if ax else (out, 0, 0)), ax, (x0, x1) if ax else (y0, y1), face


def tube(bag, lod, P, axis, up, r0, r1, length, uv, tone):
    """Half round tile: P the middle of its lower end, axis along it."""
    Y = unit(axis); Z = unit(sub(up, tuple(dot(up, Y)*c for c in Y))); X = cross(Y, Z); n = (3 if r0 < .1 else 4) if lod == 0 else 2; rows = []
    for t, r in ((0, r0), (length, r1)):
        for i in range(n + 1): b = math.pi*i/n; c, s_ = math.cos(b), math.sin(b); rows.append((tuple(p + Y[k]*t + (X[k]*c + Z[k]*s_)*r for k, p in enumerate(P)), tuple(X[k]*c + Z[k]*s_ for k in range(3)), uv(i/n, t)))
    for i in range(n):
        q = [rows[i], rows[i + 1], rows[n + 2 + i], rows[n + 1 + i]]; m = tuple(sum(v[1][k] for v in q) for k in range(3)); bag.face([v[0] for v in q], [v[2] for v in q], m, tone, [v[1] for v in q])


def hole(t): return 1 + .13*math.sin(2*t + .6) + .10*math.sin(3*t + 2.1) + .07*math.sin(5*t + .3) + .05*math.sin(8*t + 1.7)


def home(key, lod):
    plan, s = PLANS[key], STYLE[key]; W, F, T = Bag(), Bag(), Bag(); outer = [w for w in plan['walls'] if w['out']]; trim = s['trim']; wood = trim == 'wood'; doors = []
    tone = lambda x, y, z=0: 1 - s['tone']*soft(x + z*.7, y + z*.9)
    ridged = [r for r in plan['roofs'] if r['ridge']]; flat = [r for r in plan['roofs'] if not r['ridge']]
    # Walls, cut round the openings.
    for wi, w in enumerate(outer):
        fr, ax, (a0, a1), face = frame(w); P, along, out = fr; shift = rand(wi, face)*TILE; U = lambda a: (lambda q: q if q < TILE else 2*TILE - q)((a + shift) % (2*TILE))/TILE
        def cell(a, b, z0, z1, off=0): q = [(a, off, z0), (b, off, z0), (b, off, z1), (a, off, z1)]; X = [P(*v) for v in q]; m = (a + b)/2; lo, hi = (U(a), U(b)); W.face(X, [(lo, z0/3.7), (hi, z0/3.7), (hi, z1/3.7), (lo, z1/3.7)], out, [tone(*v) for v in X])
        cuts = {a0, a1} | {k*TILE - shift for k in range(-12, 12) if a0 < k*TILE - shift < a1}; holes = w['holes'] if lod < 2 else [h for h in w['holes'] if not h[4]]
        for m, wide, *_ in holes: cuts |= {m - wide/2, m + wide/2}
        if lod < 2:
            for a, b in zip(sorted(cuts), sorted(cuts)[1:]): n = math.ceil((b - a)/(3.7 if lod == 0 else 7.4)); cuts |= {a + (b - a)*i/n for i in range(1, n)}
        cuts = sorted(cuts); cuts = [c for i, c in enumerate(cuts) if i == 0 or c - cuts[i - 1] > 1e-4]; rows = [0, 1, 2.2, 2.4, TOP] if lod < 2 else [0, 2.4, TOP]
        for a, b in zip(cuts, cuts[1:]):
            for z0, z1 in zip(rows, rows[1:]):
                if not any(abs((a + b)/2 - m) < wide/2 and low - 1e-3 <= z0 and z1 <= high + 1e-3 for m, wide, low, high, _ in holes): cell(a, b, z0, z1)
        # Openings.
        gaps = []; jw = .16 if wood else .17
        for m, wide, low, high, shut in w['holes']:
            a, b = m - wide/2, m + wide/2; back = -.12 if shut else -.2; over = .30 if wood else jw
            if not shut: gaps.append((a - .15, b + .15)); doors.append(dict(at=list(P(a, -.11, 0)), wide=wide, wall=wi, out=list(out), along=list(along), flip=bool(ax != (w['out'] > 0))))
            if lod < 2:
                for h in (-1, 1): c = m + h*(wide/2 + jw/2); box(T, trim, fr, c - jw/2, c + jw/2, back, .045, low, high, 'bdt', True, tone=.93 + .07*rand(c, h))
                box(T, trim, fr, a - over, b + over, back, .055, high, high + .21, 'b', False)
                if not shut: box(T, trim if not wood else 'cement', fr, a - (.0 if wood else jw + .012), b + (.0 if wood else jw + .012), -.2, .06, -.02, .03, 'bd', False)
            else:
                box(T, trim, fr, a - jw, b + jw, 0, .04, high, high + .21, 'bdlr', False)
                for h in (-1, 1): c = m + h*(wide/2 + jw/2); box(T, trim, fr, c - jw/2, c + jw/2, 0, .04, low, high, 'bdtlr', True)
            if not shut: continue
            box(T, trim, fr, a - .22, b + .22, -.12 if lod < 2 else 0, .13, low - .12, low + .012, 'b', False)
            d = -.05 if lod < 2 else .02
            for h in (0, 1):
                A, B = (a, m) if h == 0 else (m, b); q = [(A, d, low), (B, d, low), (B, d, high), (A, d, high)]; mir = (lambda u: u) if h == 0 else (lambda u: 1 - u)
                T.face([P(*v) for v in q], [island(s['leaf'], mir(u), v) for u, v in ((0, 1), (1, 1), (1, 0), (0, 0))], out, .9 + .1*rand(m, h))
                if lod == 0 and wood:
                    for z in (low + .2, high - .24): e = A + .02 if h == 0 else B - .02; f = e + (.62 if h == 0 else -.62); box(T, 'iron', fr, min(e, f), max(e, f), d, d + .012, z, z + .045, 'b' + ('l' if h == 0 else 'r'), False)
            if lod == 0:
                q = [(m - .028, d + .014), (m + .028, d + .014)]
                T.face([P(q[0][0], q[0][1], low), P(q[1][0], q[1][1], low), P(q[1][0], q[1][1], high), P(q[0][0], q[0][1], high)], [island(s['leaf'], u, v) for u, v in ((.01, .99), (.06, .99), (.06, .01), (.01, .01))], out, .95)
                for h in (-1, 1): e = m + h*.028; T.face([P(e, d, low), P(e, d + .014, low), P(e, d + .014, high), P(e, d, high)], [island(s['leaf'], u, v) for u, v in ((.01, .99), (.03, .99), (.03, .01), (.01, .01))], tuple(h*c for c in along), .8)
        # Foot, band, corners.
        if s.get('plinth'):
            name, hi = s['plinth']; p = a0
            corner = lambda e: any(frame(q)[1] != ax and abs((frame(q)[3]) - e) < .01 and q['box'][0 if not ax else 1] - .3 < face < q['box'][2 if not ax else 3] + .3 and (q['out'] > 0) == (e == a1) for q in outer)
            for a, b in gaps + [(a1, a1)]:
                x, y = p - (.05 if p == a0 and corner(a0) else 0), a + (.05 if a == a1 and corner(a1) else 0)
                if y - x > .05: box(T, name, fr, x, y, -.01, .05, 0, hi - (0 if ax else .003), 'bd' + ('l' if p == a0 else '') + ('r' if a == a1 else ''), False, shift=rand(wi)*2.8)
                p = b
        if s.get('band'):
            box(T, 'azul', fr, a0, a1, 0, .012, 2.90, 3.32, 'bdlrt', False, shift=0)
            for z in (2.848, 3.324): box(T, 'granite', fr, a0, a1, 0, .024, z + (0 if ax else .003), z + .055 - (0 if ax else .003), 'blr' if lod < 2 else 'bdtlr', False)
    if s.get('corner'):
        ends = {}
        for w in outer:
            fr, ax, (a0, a1), face = frame(w)
            for e in (a0, a1): ends.setdefault((e, face) if ax else (face, e), []).append((ax, w['out'], 1 if e == a1 else -1))
        for (x, y), v in ends.items():
            A, B = next((q for q in v if q[0]), None), next((q for q in v if not q[0]), None)
            if not A or not B or A[2] != B[1] or B[2] != A[1]: continue          # only corners that point outwards
            sx, sy = B[1], A[1]; z = s['plinth'][1]; i = 0
            fx = ((lambda a, o, z: (a, y + sy*o, z)), (1, 0, 0), (0, sy, 0)); fy = ((lambda a, o, z: (x + sx*o, a, z)), (0, 1, 0), (sx, 0, 0))
            while z < TOP - .1:
                la, lb = (.62, .36) if i % 2 else (.36, .62); hi = min(z + .352, TOP); t = .86 + .14*rand(i, x, y); lines = '' if lod == 0 else 'dt'; e1, e2 = sorted((x + sx*.03, x - sx*la)), sorted((y + sy*.03, y - sy*lb))
                box(T, 'granite', fx, *e1, 0, .03, z, hi, 'b' + lines + ('r' if sx > 0 else 'l'), False, tone=t); box(T, 'granite', fy, *e2, 0, .03, z + .003, hi - .003, 'b' + lines + ('r' if sy > 0 else 'l'), False, tone=t); z += .36; i += 1
    # Fallen render, in a few places only.
    if wood:
        spots = [(3, -17.5, 2.45, 1, 1), (0, -40.2, .72, .95, -1), (0, -39.0, 2.7, .55, 1), (1, 14.6, 1.9, 1.1, 1), (1, -6.6, .75, .8, -1), (4, 12.6, .7, .8, 1), (3, -36.6, .62, .75, -1), (2, -15.2, 2.7, .8, 1), (5, -39.9, 2.95, .7, -1)]
        for wi, a, z, k, mir in spots:
            fr, *_ = frame(outer[wi]); P, along, out = fr; assert not any(abs(a - h[0]) < h[1]/2 + .95*k and h[2] - .75*k < z < h[3] + .75*k for h in outer[wi]['holes']), (wi, a)
            n = (24, 14, 8)[lod]; ring = []
            for i in range(n): t = 2*math.pi*i/n; q = 1.03*hole(t); ring.append((max(min(q*.78*math.cos(t), 1.04), -1.04), max(min(q*.54*math.sin(t), .71), -.71)))
            pts = [(u, v) for u, v in ring if z - v*k > .03] ; o = (.006, .010, .02)[lod]
            uv = [island('brick', .5 + u/2.1, .5 + v/1.45) for u, v in pts]; X = [P(a + mir*u*k, o, z - v*k) for u, v in pts]
            c, cu = P(a, o, z), island('brick', .5, .5)
            for i in range(len(pts)): T.face([c, X[i - 1], X[i]], [cu, uv[i - 1], uv[i]], out)
    # Roofs.
    boxes = [(r['box'], EAVE - .02) for r in ridged]
    inside = lambda x, y, own: any(r is not own and b[0] - e < x < b[2] + e and b[1] - e < y < b[3] + e for r, (b, e) in zip(ridged, boxes)) or (own is not None and any(q['box'][0] - .01 < x < q['box'][2] + .01 and q['box'][1] - .01 < y < q['box'][3] + .01 for q in flat))
    def height(r, x, y): x0, y0, x1, y1 = r['box']; al = r['alongY']; m, h = ((x0 + x1)/2, (x1 - x0)/2) if al else ((y0 + y1)/2, (y1 - y0)/2); return TOP + r['ridge']*(1 - abs((x if al else y) - m)/h)
    clay = lambda k, b: (lambda f, t: ((k*.22 + (f - .5)*.08)/3.52, (b + t)/3.2)); shade = lambda *k: (.72 if wood else .85) + (.28 if wood else .15)*rand(*k)
    def spans(lo, hi, seen, dx=.11):
        n = max(1, round((hi - lo)/dx)); out, start = [], None
        for i in range(n):
            if seen(lo + (i + .5)*(hi - lo)/n):
                if start is None: start = lo + i*(hi - lo)/n
            elif start is not None: out.append((start, lo + i*(hi - lo)/n)); start = None
        return out + ([(start, hi)] if start is not None else [])
    def edge(pt, n, tan, wE, zE, lo, hi, dirw, wall, ends, own):
        """What hangs along an eave: end tiles, their mouths, boards below, and a gutter or a double row."""
        cos = 1/math.hypot(1, tan); sin = tan*cos; at = lambda u, w, z: pt(u, dirw*w, z); nn = tuple(n); dn = (0, 0, -1)
        for a, b in spans(lo, hi, lambda u: not inside(*at(u, wE, 0)[:2], own)):
            if lod < 2:
                for k in range(math.ceil((a + .03)/.22), math.floor((b - .03)/.22) + 1): p = at(k*.22, wE + .03*cos, zE + THICK/cos - .03*sin + .004); q = at(k*.22, wE - .4, zE + .4*tan); q0 = at(k*.22, wE, zE); tube(F, lod, p, sub(q, q0), (0, 0, 1), .082, .070, .42, clay(k % 16, -.03), shade(k, wE, lo))
            z1, z0 = zE + THICK/cos + (.05 if lod < 2 else .03), zE - .012; T.face([at(a, wE, z0), at(b, wE, z0), at(b, wE - .008, z1), at(a, wE - .008, z1)], [(u/2.86, strip('mouth', 0, v)[1]) for u, v in ((a + .11, .12), (b + .11, .12), (b + .11, 0), (a + .11, 0))], nn)
            wi = wall - .02; T.face([at(a, wE, zE), at(b, wE, zE), at(b, wi, zE + (wE - wi)*tan), at(a, wi, zE + (wE - wi)*tan)], [strip('soffit', a, 0), strip('soffit', b, 0), strip('soffit', b, .47), strip('soffit', a, .47)], tuple(c*sin*0 + d for c, d in zip(nn, dn)), .9)
            if s['eave'] == 'double' and lod < 2:
                w1 = wall + .15; zt = zE + (wE - w1)*tan; zb = zt - .27; a_, b_ = max(a, ends[0]), min(b, ends[1]); T.face([at(a_, wall + .07, zb), at(b_, wall + .07, zb), at(b_, w1, zt), at(a_, w1, zt)], [strip('cornice', a_, .27), strip('cornice', b_, .27), strip('cornice', b_, 0), strip('cornice', a_, 0)], nn)
                T.face([at(a_, wall, zb), at(b_, wall, zb), at(b_, wall + .07, zb), at(a_, wall + .07, zb)], [strip('cement', a_, .1), strip('cement', b_, .1), strip('cement', b_, .2), strip('cement', a_, .2)], dn)
                for e, sg in ((a_, -1), (b_, 1)): d = sub(at(1, 0, 0), at(0, 0, 0)); T.face([at(e, wall, zb), at(e, wall + .07, zb), at(e, w1, zt), at(e, wall, zt)], [strip('cement', x, y) for x, y in ((0, .4), (.08, .4), (.15, .1), (0, .1))], tuple(sg*c for c in d))
            if s['eave'] == 'gutter':
                shy = lambda e, sg: e + sg*(.012 if not inside(*at(e + sg*.4, wE, 0)[:2], own) else 0 if own is ridged[0] else -.145); a, b = shy(a, -1), shy(b, 1)
                m, r = 5 if lod == 0 else 3 if lod == 1 else 2, .078; c = wE + .062; zc = zE + .03; ring = [(c - r*math.cos(math.pi*i/m), zc - r*math.sin(math.pi*i/m)) for i in range(m + 1)]
                for i in range(m):
                    (w0, z0), (w1, z1) = ring[i], ring[i + 1]; mid = ((w0 + w1)/2 - c, (z0 + z1)/2 - zc)
                    for sg in (1, -1) if lod < 2 else (1,): o = 0 if sg > 0 else -.004; no = tuple(sg*(nn[k]*mid[0] + (mid[1] if k == 2 else 0)) for k in range(3)); T.face([at(a, w0, z0 - o), at(b, w0, z0 - o), at(b, w1, z1 - o), at(a, w1, z1 - o)], [strip('zinc', u, .24*(i + j)/m) for u, j in ((a, 0), (b, 0), (b, 1), (a, 1))], no)
                if lod < 2:
                    for e, sg in ((a, -1), (b, 1)):
                        d = tuple(sg*q for q in sub(at(1, 0, 0), at(0, 0, 0)))
                        T.face([at(e, *q) for q in ring], [strip('zinc', q[0], .12) for q in ring], d)
                        if b - a < 3 or (inside(*at(e + sg*.4, wE, 0)[:2], own) and own is not ridged[0]) or (own is None and abs(n[0]) > .5 and abs(e - (hi if sg > 0 else lo)) < .03 and abs((ends[1] if sg > 0 else ends[0]) - e) > .1): continue
                        u = e - sg*(.24 if not inside(*at(e + sg*.4, wE, 0)[:2], own) else .16); u = min(max(u, ends[0] + .14), ends[1] - .14); m = 6 if lod == 0 else 4; path = [(c, zc - r + .01), (c, zc - .17), (wall + .065, zc - .46), (wall + .065, .16), (wall + .20, .06)]
                        rr = [[at(u + .044*math.cos(2*math.pi*(i + .5)/m), w + .044*math.sin(2*math.pi*(i + .5)/m)*(1 if j < 4 else .5), z + (.044*math.sin(2*math.pi*(i + .5)/m)*.86 if j == 4 else 0)) for i in range(m)] for j, (w, z) in enumerate(path)]; cen = [at(u, w, z) for w, z in path]; run_ = 0
                        for j in range(4):
                            L = math.dist(cen[j], cen[j + 1])
                            for i in range(m): i2 = (i + 1) % m; N = [sub(rr[j][i], cen[j]), sub(rr[j][i2], cen[j]), sub(rr[j + 1][i2], cen[j + 1]), sub(rr[j + 1][i], cen[j + 1])]; T.face([rr[j][i], rr[j][i2], rr[j + 1][i2], rr[j + 1][i]], [strip('zinc', q, .24*(i + d_)/m) for q, d_ in ((run_, 0), (run_, 1), (run_ + L, 1), (run_ + L, 0))], tuple(sum(v[k] for v in N) for k in range(3)), 1., [unit(v) for v in N])
                            run_ += L
                        if lod == 0:
                            for z in (.9, 2.3): box(T, 'zinc', ((lambda a, o, z: at(a, wall + o, z)), sub(at(1, 0, 0), at(0, 0, 0)), nn), u - .062, u + .062, .0, .118, z, z + .035, 'b', False)
    for ri, r in enumerate(ridged):
        x0, y0, x1, y1 = r['box']; al = r['alongY']; mid, half, H = ((x0 + x1)/2, (x1 - x0)/2, r['ridge']) if al else ((y0 + y1)/2, (y1 - y0)/2, r['ridge']); tan = H/half; cos = 1/math.hypot(1, tan); sin = tan*cos; run = half + EAVE
        pt = (lambda u, w, z: (mid + w, u, z)) if al else (lambda u, w, z: (u, mid + w, z)); lo, hi = (y0, y1) if al else (x0, x1); ue, us = hi + SIDE, lo - SIDE; zt = lambda w: TOP + H - tan*abs(w); main = ridged[0]
        if al: mm, mH = (main['box'][1] + main['box'][3])/2, main['ridge']; valley = lambda w: mm + (mH - H)/tan + abs(w) - .12
        start = (lambda w: valley(w)) if al else (lambda w: us)
        for h in (-1, 1):
            n = (h*sin, 0, cos) if al else (0, h*sin, cos); bands = {0: 4, 1: 2, 2: 1}[lod]; ws = [run*i/bands for i in range(bands + 1)]; du = (3.52, 7.04, 1e9)[lod]
            us_ = [min(start(0), start(run))] + [k*du for k in range(-20, 12) if min(start(0), start(run)) < k*du < ue - .3 and lod < 2] + [ue]
            for wa, wb in zip(ws, ws[1:]):
                for ua, ub in zip(us_, us_[1:]):
                    q = [(max(ua, start(wa)), wa), (max(ub, start(wa)), wa), (max(ub, start(wb)), wb), (max(ua, start(wb)), wb)]; X = [pt(u, h*w, zt(w) + THICK/cos) for u, w in q]; F.face(X, [(u/3.52, (run - w)/cos/3.2) for u, w in q], n, [1 - s['tone']*.9*soft(v[0]*1.1 + 3, v[1]*1.1) for v in X])
            edge(pt, (h, 0, 0) if al else (0, h, 0), tan, run, zt(run), (valley(run) + .12) if al else us, ue, h, half, (lo, hi), r)
            # Ends over the gables: a row of tiles, a board and the wood below.
            for e, sg in ((ue, 1),) + (() if al else ((us, -1),)):
                d = (0, sg, 0) if al else (sg, 0, 0); m = (.02 if lod < 2 else 0)
                last = run if not inside(*pt(e - sg*SIDE, h*(run - .1), 0)[:2], r) else run
                T.face([pt(e, 0, zt(0) + THICK/cos + m), pt(e, h*last, zt(last) + THICK/cos + m), pt(e, h*last, zt(last) - (.05 if wood else .0)), pt(e, 0, zt(0) - (.05 if wood else .0))], [strip('wood' if wood else 'cement', a, b) for a, b in ((0, .05), (last/cos, .05), (last/cos, .2), (0, .2))], d)
                wl = half - .02; T.face([pt(e, 0, zt(0)), pt(e, h*wl, zt(wl)), pt(e - sg*(SIDE + .02), h*wl, zt(wl)), pt(e - sg*(SIDE + .02), 0, zt(0))], [strip('soffit', a, b) for a, b in ((.2, .0), (.2 + wl/cos, 0), (.2 + wl/cos, .32), (.2, .32))], tuple(-c for c in n), .9)
                if lod < 2:
                    k, L, j_ = 0, last/cos, 1 + lod
                    while k*.38 < L - .15: q = min(L + .03, .04 + (k + j_)*.38); w = q*cos; o_, l_ = (.07, .004) if wood else (.045, -.022); p = pt(e - sg*o_, h*w, zt(w) + THICK/cos + l_); p2 = pt(e - sg*o_, 0, zt(0) + THICK/cos + l_); tube(F, lod, p, sub(p2, p), (0, 0, 1), .118, .100, q - k*.38, clay(5 + k % 7, .4*(k % 8) - .02), shade(k, e, h)); k += j_
        # Ridge.
        a = lo - SIDE + .02 if not al else next(u/10 for u in range(int(lo*10) - 90, int(hi*10)) if height(main, mid, u/10) < TOP + H + .02); zr = TOP + H + THICK/cos
        if lod < 2:
            k = 0
            while a + k*.38 < ue - .1: p = pt(a + k*.38 - .0, 0, zr - .012); tube(F, lod, p, sub(pt(1, 0, 0), pt(0, 0, 0)), (0, 0, 1), .128, .112, min(.04 + .38*(1 + lod), ue - a - k*.38), clay(9 + k % 6, .4*(k % 8) - .02), shade(k, ri, 3)); k += 1 + lod
        for h in (-1, 1):
            if s.get('mortar') and lod < 2: q = [(a, .175, zr - .175*tan + .012), (ue - .02, .175, zr - .175*tan + .012), (ue - .02, .08, zr + .045), (a, .08, zr + .045)]; T.face([pt(u, h*w, z) for u, w, z in q], [strip('cement', u, v) for u, v in ((a, .2), (ue, .2), (ue, .1), (a, .1))], (h, 0, 1) if al else (0, h, 1), 1.)
            if lod == 2: q = [(a, .14, zr - .14*tan), (ue, .14, zr - .14*tan), (ue, 0, zr + .1), (a, 0, zr + .1)]; F.face([pt(u, h*w, z) for u, w, z in q], [(u/3.52, v) for u, v in ((a, 0), (ue, 0), (ue, .05), (a, .05))], (h, 0, 1) if al else (0, h, 1))
        # Gable walls. The tile is folded back above the top of the wall, so nothing jumps there.
        for e, sg in ((hi, 1),) + (() if al else ((lo, -1),)):
            w = next(i for i, q in enumerate(outer) if frame(q)[1] == al and abs(frame(q)[3] - e) < .01 and q['out'] == sg and (q['box'][0] if al else q['box'][1]) - .01 <= (x0 if al else y0) + .01 + .0*sg) if any(frame(q)[1] == al and abs(frame(q)[3] - e) < .01 and q['out'] == sg for q in outer) else 0
            sh = rand(w, e)*TILE; U = lambda v: (lambda q: q if q < TILE else 2*TILE - q)((v + sh) % (2*TILE))/TILE; c0, c1 = mid - half, mid + half
            cut = sorted({c0, mid, c1} | {k*TILE - sh for k in range(-12, 12) if c0 < k*TILE - sh < c1} | ({mid - half/2, mid + half/2} if lod == 0 else set())); z_ = lambda v: TOP + H*(1 - abs(v - mid)/half)
            for u, v in zip(cut, cut[1:]): X = [(u, e, TOP), (v, e, TOP), (v, e, z_(v)), (u, e, z_(u))] if al else [(e, u, TOP), (e, v, TOP), (e, v, z_(v)), (e, u, z_(u))]; W.face(X, [(U(u), 1), (U(v), 1), (U(v), 2 - z_(v)/3.7), (U(u), 2 - z_(u)/3.7)], (0, sg, 0) if al else (sg, 0, 0), [tone(*p) for p in X])
    # Flat roofs: a slab, and a short tiled eave on the sides that look at the yard.
    for r in flat:
        x0, y0, x1, y1 = r['box']; tan = .42; IN = .30; OUT = .36; cos = 1/math.hypot(1, tan); sides = {}
        for w in outer:
            fr, ax, (a0, a1), face = frame(w)
            for name, on in (('y0', ax and abs(face - y0) < .01 and w['out'] < 0), ('y1', ax and abs(face - y1) < .01 and w['out'] > 0), ('x0', not ax and abs(face - x0) < .01 and w['out'] < 0), ('x1', not ax and abs(face - x1) < .01 and w['out'] > 0)):
                if on and (a0 >= (x0 if ax else y0) - .3 and a1 <= (x1 if ax else y1) + .3): sides[name] = 1
        ins = lambda k: IN if k in sides else 0; Z = TOP + .16; X = [(x0 + ins('x0'), y0 + ins('y0'), Z), (x1 - ins('x1'), y0 + ins('y0'), Z), (x1 - ins('x1'), y1 - ins('y1'), Z), (x0 + ins('x0'), y1 - ins('y1'), Z)]; xa, xb, ya, yb = X[0][0], X[1][0], X[0][1], X[2][1]; fold = lambda v, k: (lambda q: q if q < k else 2*k - q)(v % (2*k))/k
        gx, gy = [sorted({p, q} | {k*c for k in range(-20, 20) if p < k*c < q}) for p, q, c in ((xa, xb, TILE), (ya, yb, 3.7))]
        for u0, u1 in zip(gx, gx[1:]):
            for v0, v1 in zip(gy, gy[1:]): W.face([(u0, v0, Z), (u1, v0, Z), (u1, v1, Z), (u0, v1, Z)], [(fold(u, TILE), fold(v, 3.7)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], (0, 0, 1), .8)
        for name in sides:
            al = name[0] == 'x'; h = 1 if name[1] == '1' else -1; f = dict(x0=x0, x1=x1, y0=y0, y1=y1)[name]; a0, a1 = (y0, y1) if al else (x0, x1); ends = ['y0', 'y1'] if al else ['x0', 'x1']; e0, e1 = (ends[0] in sides), (ends[1] in sides)
            pt = (lambda u, w, z: (f + w, u, z)) if al else (lambda u, w, z: (u, f + w, z)); zE = TOP - .02; zi = zE + (IN + OUT)*tan; n = (h*tan, 0, 1) if al else (0, h*tan, 1); lift = THICK/cos
            lo_o, hi_o, lo_i, hi_i = a0 - (OUT if e0 else 0), a1 + (OUT if e1 else 0), a0 + (IN if e0 else 0), a1 - (IN if e1 else 0)
            q = [(lo_o, OUT, zE), (hi_o, OUT, zE), (hi_i, -IN, zi), (lo_i, -IN, zi)]; F.face([pt(u, h*w, z + lift) for u, w, z in q], [(u/3.52, (OUT - w)/cos/3.2) for u, w, z in q], n, .95)
            q = [(lo_i, zi + lift), (hi_i, zi + lift), (hi_i, Z), (lo_i, Z)]; T.face([pt(u, -h*IN, z) for u, z in q], [strip('cement', u, .1 if i < 2 else .3) for i, (u, z) in enumerate(q)], (-h, 0, 0) if al else (0, -h, 0), .85)
            edge(pt, (h, 0, 0) if al else (0, h, 0), tan, OUT, zE, lo_o, hi_o, h, 0, (a0, a1), None)
            for has, u_o, u_i, sg in ((e0, lo_o, lo_i, -1), (e1, hi_o, hi_i, 1)):
                if has and lod < 2 and (not al): p = pt(u_o, h*OUT, zE + lift + .0); p2 = pt(u_i, -h*IN, zi + lift); L = math.dist(p, p2); tube(F, lod, p, sub(p2, p), (0, 0, 1), .115, .10, .42, clay(4, 0), .9); tube(F, lod, tuple(a + (b - a)*.38/L for a, b in zip(p, p2)), sub(p2, p), (0, 0, 1), .115, .10, L - .38, clay(7, .8), .85)
                if not has: q = [(OUT, zE - .04), (-IN, zi - .04), (-IN, zi + lift + .02), (OUT, zE + lift + .02)]; T.face([pt(u_o, h*w, z) for w, z in q], [strip('cement', w, v) for (w, z), v in zip(q, (.3, .3, .2, .2))], (0, sg, 0) if al else (sg, 0, 0), .9)
    for x, y, z0, z1 in CHIMNEY[key]:
        body, cap = ((lambda a, o, z: (x + a, y + o, z)), (1, 0, 0), (0, 1, 0)), 'cement' if wood else trim
        for nx, ny, wide in ((0, 1, .7), (0, -1, .7), (1, 0, .55), (-1, 0, .55)): t = lambda a, z: (x + (nx*.35 if nx else a), y + (ny*.275 if ny else a), z); q = [(-wide/2, z0), (wide/2, z0), (wide/2, z1), (-wide/2, z1)]; W.face([t(*v) for v in q], [((a + 2.2 + nx)/TILE, (z - z0 + 1)/3.7) for a, z in q], (nx, ny, 0), .85)
        box(T, cap, body, -.45, .45, -.375, .375, z1, z1 + .12, '' if lod < 2 else 'd', False)
        if lod < 2:
            for d in (-.25, .25): box(T, cap, body, d - .08, d + .08, -.2, .2, z1 + .12, z1 + .36, 'dt', False)
            box(T, cap, body, -.42, .42, -.34, .34, z1 + .36, z1 + .44, '', False)
    return dict(Walls=W, Roof=F, Trim=T), doors


def door(kind, lod):
    """Leaf of 1.6 x 2.4, hinge at the origin: X along it, Y out to the yard, back face at Y 0."""
    B = Bag(); w, h, t = 1.592, 2.385, .05; fr = ((lambda a, o, z: (a, o, z)), (1, 0, 0), (0, 1, 0)); x0, z0 = .006, .035
    for o, n in ((t, (0, 1, 0)), (0, (0, -1, 0))):
        for a, b, m in ((x0, .8, 0), (.8, w - .004, 1)): q = [(a, z0), (b, z0), (b, h), (a, h)]; u = (0, 1) if not m else (1, 0); B.face([(x, o, z) for x, z in q], [island(kind, u[0], 1), island(kind, u[1], 1), island(kind, u[1], 0), island(kind, u[0], 0)], n)
    e = lambda a: island(kind, a, .97), island(kind, a, .97), island(kind, a, .03)
    for x, sg in ((x0, -1), (w - .004, 1)): B.face([(x, 0, z0), (x, t, z0), (x, t, h), (x, 0, h)], [island(kind, *v) for v in ((.01, .98), (.05, .98), (.05, .02), (.01, .02))], (sg, 0, 0), .8)
    B.face([(x0, 0, h), (w - .004, 0, h), (w - .004, t, h), (x0, t, h)], [island(kind, *v) for v in ((.01, .02), (.01, .5), (.05, .5), (.05, .02))], (0, 0, 1), .8)
    if lod == 2: return B
    if kind == 'boards':
        for z in (.30, 1.24, 2.08): box(B, 'iron', fr, x0 + .01, 1.28, t, t + .012, z, z + .06, 'b' if lod == 0 else 'bdtlr', False)
    else: box(B, 'iron', fr, .03, w - .03, t, t + .006, .05, .22, 'b' if lod == 0 else 'bdtlr', False)
    for o, sg in ((t, 1), (0, -1)):
        f = ((lambda a, d, z: (a, o + sg*d, z)), (1, 0, 0), (0, sg, 0)); box(B, 'zinc', f, 1.452, 1.500, 0, .008, .97, 1.19, 'b', True, .1)
        if lod == 0: box(B, 'zinc', f, 1.466, 1.486, .008, .055, 1.10, 1.12, 'b', False, .1); box(B, 'zinc', f, 1.352, 1.488, .042, .060, 1.098, 1.122, '', False, .1)
    if lod == 0:
        for z in (.30, 1.24, 2.08): box(B, 'iron', fr, -.002, .02, -.014, .0, z, z + .1, 'f', True)
    return B

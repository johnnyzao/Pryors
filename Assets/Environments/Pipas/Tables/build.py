"""Betting tables of the drive-in. TABLE=Roulette (with the wheel, 300 cm) or TABLE=Paper (one sheet, 200 cm).
Unreal axes in cm: front +X, viewer's left +Y, floor at z 0. The top is at z 91. People stand on both long sides."""
import json, math, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'Assets/Environments/Shared/SteelProps'))
from steel import Steel  # noqa: E402
ID = os.environ.get('TABLE', 'Roulette'); LONG = ID == 'Roulette'
L, D, TOP, R = (150 if LONG else 100), 70, 91, 24                  # half length, half depth, deck height, corner
B = 132 if LONG else 84                                             # half length of the body
PANELS = [('louvre', 44), ('hatch', 52), ('cashback', 72), ('hatch', 52), ('louvre', 44)] if LONG else [('louvre', 48), ('cashback', 72), ('louvre', 48)]
WHEEL, SHEETS = 88, (-55 if LONG else 0)                            # centres along Y
moving = {'Rotor': {'yaw': 90, 'pivot_cm': [0, WHEEL, TOP], 'label': 'Wheel', 'through': ['Table']}} if LONG else {}
(HERE/ID/'prop.json').write_text(json.dumps(dict(id=ID + 'Table', title='Roulette table' if LONG else 'Paper table', family='BettingTable', sheet='..', atlas=[2048, 2048], tile='x', size_cm=[2*L, 140, 248], mount='floor', budget=6000,
    content='Lobby', bevel_m=1.4, moves=moving, meshes={'': {'collision': [{'centre_cm': [0, 0, 46], 'size_cm': [140, 2*L, 92]}]}}), indent=1))
kit = Steel(HERE/ID/'build.py'); kit.regions['b_w'] = kit.regions['bevel']
F = kit.face


def outline(l, d, r, n):
    """Rounded rectangle, from the front right corner on, with the outward direction and the length walked."""
    out = []
    for cx, cy, a0 in ((d - r, -(l - r), -90), (d - r, l - r, 0), (-(d - r), l - r, 90), (-(d - r), -(l - r), 180)):
        for i in range(n + 1): a = math.radians(a0 + 90*i/n); out.append((cx + r*math.cos(a), cy + r*math.sin(a), math.cos(a), math.sin(a)))
    out.append(out[0]); s = [0]
    for p, q in zip(out, out[1:]): s.append(s[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    return out, s


def top(m, lod):
    n = (7, 4, 2)[lod]; P, s = outline(L, D, R, n); turns = round(s[-1]/300); tile = [v/s[-1]*turns for v in s]
    c = .6 if lod == 0 else 0
    ins = lambda p, k: (p[0] - p[2]*k, p[1] - p[3]*k)
    for p, q, u, v in zip(P, P[1:], tile, tile[1:]):
        if (p[0], p[1]) == (q[0], q[1]): continue
        def strip(k0, z0, k1, z1, n0, n1, v0, v1):
            a, b, e, f = ins(p, k0), ins(q, k0), ins(q, k1), ins(p, k1); no = lambda w, n: (w[2]*n[0], w[3]*n[0], n[1])
            F(m, [(*a, z0), (*b, z0), (*e, z1), (*f, z1)], [no(p, n0), no(q, n0), no(q, n1), no(p, n1)], 'band', [(u, v0), (v, v0), (v, v1), (u, v1)])
        strip(0, 83, 0, TOP + 1.2 - c, (1, 0), (1, 0), .98, .04)
        if c: strip(0, TOP + 1.2 - c, c, TOP + 1.2, (1, 0), (0, 1), .05, .02)
        strip(c, TOP + 1.2, 3.4, TOP + 1.2, (0, 1), (0, 1), .02, .30)
        if lod < 2: strip(3.4, TOP + 1.2, 3.4, TOP, (-1, 0), (-1, 0), .30, .36)
        if lod < 2: strip(16, 79, 0, 83, (.3, -1), (.3, -1), .3, .7)
    deck = [ins(p, 3.4 if lod < 2 else 2) for p in P[:-1]]
    F(m, [(x, y, TOP) for x, y in deck], (0, 0, 1), 'deck', [((150 - y)/300, (x + 70)/140) for x, y in deck])


def body(m, lod):
    X, Z0, Z1 = 54, 17, 79; y = B; edges = [B]
    for r, w in PANELS:
        kit.bx(m, (-X, y - w, Z0), (X, y, Z1), {'fk': r}); y -= w; edges.append(y)
    for s, f in ((1, 'l'), (-1, 'r')): kit.bx(m, (-49, min(s*B, 0), Z0), (49, max(s*B, 0), Z1), {f: 'reel'})
    if lod < 2: F(m, [(X, B, Z0), (X, -B, Z0), (-X, -B, Z0), (-X, B, Z0)], (0, 0, -1), 'dark', [(.2, .2), (.8, .2), (.8, .8), (.2, .8)])
    e = 'w' if lod == 0 else None; c = .4 if lod == 0 else 0
    for sx in (-1, 1):
        for i, y in enumerate(edges):                               # columns, wrapped round the corners
            corner = i in (0, len(edges) - 1); s = 1 if y > 0 else -1; a, b = (y - 5.5, y + 1.6) if s > 0 else (y - 1.6, y + 5.5)
            if not corner: a, b = y - 3, y + 3
            if lod == 2 and not corner: continue
            x0, x1 = (48.6, 55.8) if corner else (53, 55.6)
            lo, hi = (x0, a, Z0 - 1), (x1, b, Z1)
            if sx < 0: lo, hi = (-x1, a, Z0 - 1), (-x0, b, Z1)
            side = ('l' if s > 0 else 'r') if corner else 'lr'
            kit.bx(m, lo, hi, {'f' if sx > 0 else 'k': ('post', (0, 0, 1, 1), True), side: ('post', (0, .2, 1, .8), True)}, c, e)
        # legs
        for y in ([B - 6, 0, -B + 6] if LONG else [B - 6, -B + 6]):
            x = sx*47; kit.bx(m, (x - 5, y - 5, 2), (x + 5, y + 5, Z0), {'fklr': ('post', (0, 0, .25, 1), True)}, c, e)
            kit.bx(m, (x - 9, y - 9, 0), (x + 9, y + 9, 2), {'t': 'foot', 'fklr': ('bar', (0, 0, .3, 1))}, c, e)
        # foot rail
        kit.tube(m, (sx*65, 25), 1, 2.4, -B - 4, B + 4, (12, 8, 5)[lod], 'bar', 'lockplate' if lod == 0 else None, 'lockplate' if lod == 0 else None)
        for y in ([edges[1], 0, edges[-2]] if LONG else [edges[1], edges[-2]]):
            x0, x1 = (54, 65) if sx > 0 else (-65, -54)
            if lod == 2: continue
            kit.bx(m, (x0, y - 2.6, 19), (x1, y + 2.6, 22.6), {'fk' + 'lr' + 'tb': ('plain', (.1, .1, .5, .4))}, c, e)
            kit.tube(m, (sx*65, 25), 1, 3.1, y - 3.1, y + 3.1, (12, 8, 5)[lod], 'bar', 'plain', 'plain')
            kit.bx(m, (min(sx*54, sx*55.4), y - 5, 17.5), (max(sx*54, sx*55.4), y + 5, 32), {'f' if sx > 0 else 'k': 'lockplate', 'lrt': ('bar', (0, 0, .3, 1))}, c, e)


def cash(m, lod):
    """Cash box under the front edge: sloped lid, slot, handle and padlock."""
    X, w, z0, z1 = 54, 28, 31, 73; f0, f1 = X + 13, X + 9
    s = math.hypot(f0 - f1, z1 - z0); no = ((z1 - z0)/s, 0, (f0 - f1)/s)
    F(m, [(f1, w, z1), (f1, -w, z1), (f0, -w, z0), (f0, w, z0)], no, 'cash', [(0, 0), (1, 0), (1, 1), (0, 1)])
    F(m, [(X, w, z1), (X, -w, z1), (f1, -w, z1), (f1, w, z1)], (0, 0, 1), 'side', [(0, 0), (1, 0), (1, .5), (0, .5)])
    if lod < 2: F(m, [(X, w, z0), (X, -w, z0), (f0, -w, z0), (f0, w, z0)], (0, 0, -1), 'side', [(0, 0), (1, 0), (1, .5), (0, .5)])
    for k in (1, -1): F(m, [(X, k*w, z1), (f1, k*w, z1), (f0, k*w, z0), (X, k*w, z0)], (0, k, 0), 'side', [(0, 0), (.3, 0), (.42, 1), (0, 1)])
    if lod == 2: return
    at = lambda z: f1 + (f0 - f1)*(z1 - z)/(z1 - z0); n = 8 if lod == 0 else 5
    kit.tube(m, (at(47) + 3, 47), 1, 1, -11, 11, n, 'bar')
    for y in (-11, 11): kit.tube(m, (y, 47), 0, 1, at(47) - .5, at(47) + 3.9, n, 'bar', 'bar')
    # padlock: body and round shackle
    x = at(53) + 1.2; kit.bx(m, (x, -4, 45.5), (x + 3, 4, 53.5), {'f': 'lockplate', 'lrtb': ('bar', (0, 0, .2, 1))}, .4 if lod == 0 else 0, 'w' if lod == 0 else None)
    k = 8 if lod == 0 else 4; g = [math.pi*i/k for i in range(k + 1)]
    for a, b in zip(g, g[1:]):
        P = [(-3*math.cos(q), 53.5 + 3.8*math.sin(q)) for q in (a, b)]; o = [(-math.cos(q), math.sin(q)) for q in (a, b)]
        for d0, d1 in ((0, 1), (1, 2), (2, 3), (3, 0)):
            h = [(.55, 0), (0, .55), (-.55, 0), (0, -.55)]; ring = lambda i, d: ((x + 1.5) + h[d][1], P[i][0] + o[i][0]*h[d][0], P[i][1] + o[i][1]*h[d][0]); nn = lambda i, d: (h[d][1], o[i][0]*h[d][0], o[i][1]*h[d][0])
            F(m, [ring(0, d0), ring(0, d1), ring(1, d1), ring(1, d0)], [nn(0, d0), nn(0, d1), nn(1, d1), nn(1, d0)], 'bar', [(0, 0), (.02, 0), (.02, .5), (0, .5)])


def trays(m, lod):
    for x in (54, -54):
        for y in ((SHEETS + 56, SHEETS, SHEETS - 56) if LONG else (56, 0, -56)):
            # steel tray with four hollows: the chips lie in them on their edge
            if lod == 2: kit.bx(m, (x - 6.5, y - 17, TOP), (x + 6.5, y + 17, TOP + .8), {'t': 'tray'}); continue
            F(m, [(x - 6, y + 16.5, TOP + .3), (x - 6, y - 16.5, TOP + .3), (x + 6, y - 16.5, TOP + .3), (x + 6, y + 16.5, TOP + .3)], (0, 0, 1), 'tray', [(0, 0), (1, 0), (1, 1), (0, 1)])
            for lo, hi in (((x - 7, y - 17.4), (x - 5.8, y + 17.4)), ((x + 5.8, y - 17.4), (x + 7, y + 17.4)), ((x - 5.8, y - 17.4), (x + 5.8, y - 16.2)), ((x - 5.8, y + 16.2), (x + 5.8, y + 17.4))):
                long = hi[0] - lo[0] < 2; kit.bx(m, (*lo, TOP), (*hi, TOP + 1.9), {'t': ('bar', (0, .1, .9, .4), not long), **({'fk': ('bar', (0, .4, .9, .9))} if long else {'lr': ('bar', (0, .4, .3, .9))}), **({'lr': ('bar', (.9, .4, 1, .9))} if long else {})}, .25 if lod == 0 else 0, 'w' if lod == 0 else None)


def lathe(m, cy, prof, n, region, turns=1, planar=None):
    """prof: (radius, height above the deck, v) with its normal worked out from the neighbours."""
    N = []
    for i in range(len(prof)):
        a, b = prof[max(i - 1, 0)], prof[min(i + 1, len(prof) - 1)]; dr, dz = b[0] - a[0], b[1] - a[1]; s = math.hypot(dr, dz) or 1; N.append((dz/s, -dr/s))
    for i in range(n):
        A = [2*math.pi*(i + k)/n for k in (0, 1)]
        for (p, q), (np_, nq) in zip(zip(prof, prof[1:]), zip(N, N[1:])):
            P = [(p, A[0], np_, 0), (p, A[1], np_, 1), (q, A[1], nq, 1), (q, A[0], nq, 0)]
            if q[0] < .02: P = P[:3]
            pts = [(w[0]*math.cos(a), cy + w[0]*math.sin(a), TOP + w[1]) for w, a, _, _ in P]; nn = [(v[0]*math.cos(a), v[0]*math.sin(a), v[1]) for _, a, v, _ in P]
            uv = [(.5 - w[0]/planar*math.sin(a)*.5, .5 + w[0]/planar*math.cos(a)*.5) for w, a, _, _ in P] if planar else [(((i % (n//turns)) + k)/(n//turns), w[2]) for w, a, _, k in P]
            if len(pts) == 3: kit.face(m, pts + [pts[2]], nn + [nn[2]], region, uv + [uv[2]]) if False else m.poly([kit.pt(v) for v in pts], [(-v[0], v[1], v[2]) for v in nn], [(kit.regions[region][0] + kit.regions[region][2]*t[0], kit.regions[region][1] + kit.regions[region][3]*t[1]) for t in uv])
            else: F(m, pts, nn, region, uv)


def wheel(m, lod):
    n = (48, 32, 16)[lod]
    # profiles run from the inside out so that the normals look at the viewer
    lathe(m, WHEEL, [(47.9, 0, .98), (47.9, 7.6, .55)], n, 'rim', 2)
    lathe(m, WHEEL, [(47.9, 7.6, .55), (46.6, 9.8, .42), (43.4, 9.8, .10), (42.4, 8.8, .02)], n, 'rim', 2)
    lathe(m, WHEEL, [(42.4, 8.8, .04), (41.6, 7.4, .12), (34, 4.4, .85), (33.2, 2.4, .98)], n, 'bowl', 2)
    if lod == 2: return
    for i in range(8):                                               # deflectors
        a = i*math.pi/4 + .2; r = 37.6; c, s = math.cos(a), math.sin(a); z = TOP + 5.8; P = lambda u, v, w: (c*(r + u) - s*v, WHEEL + s*(r + u) + c*v, z + w)
        tip, ends = P(0, 0, 1.3), [P(2.6, 0, 1), P(0, .9, 0), P(-2.6, 0, -1), P(0, -.9, 0)]
        for p, q in zip(ends, ends[1:] + ends[:1]): m.poly([kit.pt(v) for v in (p, q, tip)], [(0, 0, 1)]*3, [(kit.regions['bar'][0] + 20 + t, kit.regions['bar'][1] + 10 + u) for t, u in ((0, 0), (12, 0), (6, 9))])


def rotor(m, lod):
    n = (48, 32, 16)[lod]
    lathe(m, WHEEL, [(33.2, 3.3, 0), (26.6, 3.1, 0), (20.3, 3.2, 0), (19.6, 4.2, 0), (6, 8.4, 0), (4.4, 9.6, 0)], n, 'rotor', planar=33.2)
    k = (16, 10, 6)[lod]
    lathe(m, WHEEL, [(4.6, 9.2, 0), (4.6, 10, .2), (2.2, 11, .4), (1.7, 14.2, .6), (2.5, 15, .7), (1.5, 16.2, .8), (.01, 16.9, 1)], k, 'bar')
    if lod < 2:
        for i in range(4):
            a = i*math.pi/2 + .4; c, s = math.cos(a), math.sin(a)
            for r0, r1, w in ((1.5, 9, .55), (9, 10.6, 1.0)):
                for q in range(6):
                    e = [2*math.pi*(q + j)/6 for j in (0, 1)]; P = lambda r, t: (c*r - s*w*math.cos(t), WHEEL + s*r + c*w*math.cos(t), TOP + 13.2 + w*math.sin(t)); no = lambda t: (-s*math.cos(t), c*math.cos(t), math.sin(t))
                    F(m, [P(r0, e[0]), P(r0, e[1]), P(r1, e[1]), P(r1, e[0])], [no(e[0]), no(e[1]), no(e[1]), no(e[0])], 'bar', [(0, q/6), (0, (q + 1)/6), (.2, (q + 1)/6), (.2, q/6)])
                F(m, [P(r1, 2*math.pi*q/6) for q in range(6)], (c, s, 0), 'bar', [(.3 + .02*math.cos(q), .5 + .4*math.sin(q)) for q in range(6)])


def gantry(m, lod):
    """Posts at both ends, so that nobody on the long sides has steel before the face. Hood of 190, eight number plates each way."""
    e = 'w' if lod == 0 else None; c = .5 if lod == 0 else 0; Y = L - 9; H = 95 if LONG else 78; z0 = TOP + .1; T = 236
    for s in (1, -1):
        kit.bx(m, (-9, s*Y - 5.4, z0), (9, s*Y + 5.4, z0 + 1.6), {'t': 'foot', 'fklr': ('bar', (0, 0, .3, 1))}, c, e)
        for a, b in (((0), 62), ((62), T - z0 - 1.6)): kit.bx(m, (-6, s*Y - 4, z0 + 1.6 + a), (6, s*Y + 4, z0 + 1.6 + b), {'fklr': ('post', (0, 0, 1, 1), True)}, c, e)
        for x in (-1, 1):                                            # gussets at the foot and under the beam
            if lod == 2: break
            for za, zb, w in ((z0 + 1.6, z0 + 14, 9),):
                P = [(x*6, s*Y + d, za) for d in (-.6, .6)] + [(x*w, s*Y + d, za) for d in (-.6, .6)] + [(x*6, s*Y + d, zb) for d in (-.6, .6)]
                F(m, [P[2], P[3], P[5], P[4]], (x*.95, 0, .3), 'plain', [(0, 1), (.05, 1), (.05, 0), (0, 0)])
                for d, k in ((0, -1), (1, 1)): m.poly([kit.pt(P[0 + d]), kit.pt(P[2 + d]), kit.pt(P[4 + d])], [(0, k, 0)]*3, [(kit.regions['plain'][0] + u, kit.regions['plain'][1] + v) for u, v in ((4, 50), (20, 50), (4, 4))])
        y0, y1 = s*(Y - 4), s*(Y - 24)                               # slanted brace
        if lod < 2:
            for x in (-4, 4):
                k = 1 if x > 0 else -1; F(m, [(x, y0, T - 20), (x, y0, T - 26), (x, y1 - s*4, T), (x, y1 + s*2, T)], (k, 0, 0), 'bar', [(0, 0), (0, 1), (1, 1), (1, 0)])
            F(m, [(-4, y0, T - 26), (4, y0, T - 26), (4, y1 - s*4, T), (-4, y1 - s*4, T)], (0, -s*.7, -.7), 'bar', [(0, 0), (0, 1), (1, 1), (1, 0)])
            F(m, [(-4, y0, T - 20), (4, y0, T - 20), (4, y1 + s*2, T), (-4, y1 + s*2, T)], (0, s*.7, .7), 'bar', [(0, 0), (0, 1), (1, 1), (1, 0)])
        kit.bx(m, (-7.5, s*Y - 5.5, T - 3), (7.5, s*Y + 5.5, T + 12), {'fk': 'lockplate', 'lr': 'lockplate', 't': 'foot', 'b': 'plain'}, c, e)
    k = 5 if LONG else 3; w = 2*(Y - 5.5)/k
    for i in range(k): y = -(Y - 5.5) + i*w; kit.bx(m, (-5, y, T), (5, y + w, T + 9), {'fk': 'post', 'tb': 'post'}, c if lod == 0 else 0, e)
    # hood: folded steel, lens below
    a, b, h0, h1 = 7, 24, 205, 227
    for s in (1, -1):
        no = ((h1 - h0)*s/28, 0, (b - a)/28); F(m, [(s*a, s*H, h1), (s*a, -s*H, h1), (s*b, -s*H, h0 + 2), (s*b, s*H, h0 + 2)], no, 'hood', [(0, 0), (1, 0), (1, 1), (0, 1)])
        F(m, [(s*b, s*H, h0 + 2), (s*b, -s*H, h0 + 2), (s*b, -s*H, h0), (s*b, s*H, h0)], (s, 0, 0), 'bar', [(0, 0), (1, 0), (1, 1), (0, 1)])
        F(m, [(-a, s*H, h1), (a, s*H, h1), (b, s*H, h0), (-b, s*H, h0)], (0, s, 0), 'hoodend', [(.35, 0), (.65, 0), (1, 1), (0, 1)])
        if lod < 2: F(m, [(s*b, H, h0), (s*b, -H, h0), (s*(b - 3), -H, h0), (s*(b - 3), H, h0)], (0, 0, -1), 'bar', [(0, 0), (1, 0), (1, 1), (0, 1)])
    F(m, [(-a, H, h1), (a, H, h1), (a, -H, h1), (-a, -H, h1)], (0, 0, 1), 'bar', [(0, 0), (0, 1), (1, 1), (1, 0)])
    if lod < 2:
        for y in (-H*.6, 0, H*.6): kit.bx(m, (-3, y - 2.5, h1 - .2), (3, y + 2.5, T), {'fklr': ('plain', (.1, .1, .4, .8))}, c, e)
    if not LONG: return
    # bar with the last numbers
    kit.tube(m, (0, 202.6), 1, .9, -58, 58, (8, 6, 4)[lod], 'bar')
    if lod < 2:
        for y in (-57, 57): kit.bx(m, (-1.2, y - 1.2, 201.6), (1.2, y + 1.2, h0 + .5), {'fklr': ('bar', (0, 0, .1, 1))})
    for i in range(8):
        y = (3.5 - i)*14; kit.bx(m, (-.5, y - 5.5, 188), (.5, y + 5.5, 199.4), {'fk': 'number', **({'lrtb': ('bar', (0, 0, .1, 1))} if lod == 0 else {})})
        if lod == 0:
            for d in (-3, 3): kit.bx(m, (-1.3, y + d - .6, 198.6), (1.3, y + d + .6, 204), {'fklrt': ('bar', (0, 0, .1, 1))})


def glass(m, lod): H = 95 if LONG else 78; F(m, [(21, H - 1, 205.4), (21, 1 - H, 205.4), (-21, 1 - H, 205.4), (-21, H - 1, 205.4)], (0, 0, -1), 'lens', [(0, 0), (1, 0), (1, 1), (0, 1)])


def build(lod):
    t, g, l = kit.mesh(), kit.mesh(), kit.mesh(); top(t, lod); body(t, lod); cash(t, lod); trays(t, lod); gantry(g, lod); glass(l, lod); out = {'Table': (t, (0, 0, 0)), 'Gantry': (g, (0, 0, 0)), 'Lens': (l, (0, 0, 0))}
    if LONG: wheel(t, lod); r = kit.mesh(); rotor(r, lod); out['Rotor'] = (r, (0, WHEEL/100, TOP/100))
    return out


kit.finish(build)

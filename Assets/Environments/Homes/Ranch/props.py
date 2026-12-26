"""The ranch's own pieces. Local axes in metres: X along the piece, Y to its front, Z up, origin on the floor in the middle. Every piece has one material: sheet Parts or Props."""
import math
from ranch import Bag, PARTS, PROPS, WORLD, box, tube, turned, unit, rand
ALL = {}
def piece(sheet, name=None): return lambda f: ALL.setdefault(name or f.__name__, (sheet, f))


def stack(B, name, fr, a0, a1, o0, o1, z0, z1, skip='', tone=1.):
    """Stone in rows of the strip, so its courses stay level round the corners."""
    z = z0
    while z < z1 - 1e-3: hi = min(z + .76, z1); box(B, PARTS, name, fr, a0, a1, o0, o1, z, hi, skip + ('t' if hi < z1 else '') + ('d' if z > z0 else ''), False, tone=tone); z = hi


@piece('Parts')
def Fireplace(lod):
    B = Bag(); w, d = 1.5, .6; X0, X1, Y0, Y1 = -w/2, w/2, -d/2, d/2; W = WORLD
    if lod == 2: stack(B, 'stone', W, X0, X1, Y0, Y1, 0, 1.15, 'bd'); stack(B, 'stone', W, X0 + .12, X1 - .12, Y0, Y1 - .12, 1.15, 3, 'bdt'); B.face([(-.43, Y1 + .005, .05), (.43, Y1 + .005, .05), (.43, Y1 + .005, .8), (-.43, Y1 + .005, .8)], [PARTS.island('soot', *v) for v in ((0, 1), (1, 1), (1, 0), (0, 0))], (0, 1, 0)); return B
    stack(B, 'stone', W, X0, -.43, Y0, Y1, 0, 1.15, 'bdt'); stack(B, 'stone', W, .43, X1, Y0, Y1, 0, 1.15, 'bdt'); box(B, PARTS, 'stone', W, -.43, .43, Y0, Y1, .80, 1.15, 'btlr', False)
    I = lambda q, n, t=1.: B.face(q, [PARTS.island('soot', *v) for v in ((0, 1), (1, 1), (1, 0), (0, 0))], n, t)
    I([(-.43, Y0 + .06, .05), (.43, Y0 + .06, .05), (.43, Y0 + .06, .8), (-.43, Y0 + .06, .8)], (0, 1, 0)); box(B, PARTS, 'kerb', W, X0 + .06, X1 - .06, Y0, Y1 + .26, 0, .05, 'bd', False, tone=.6)
    box(B, PARTS, 'wood', W, X0 - .08, X1 + .08, Y0, Y1 + .12, 1.15, 1.24, 'b', False); stack(B, 'stone', W, X0 + .12, X1 - .12, Y0, Y1 - .12, 1.24, 3, 'bdt')
    for i, (y, z, t) in enumerate(((.02, .105, 8), (.17, .10, -12), (.10, .20, 25))):
        f = turned(0, y, t); tube(B, PARTS, 'pale', [f[0](-.28, 0, z), f[0](.28, 0, z)], .055, 7 if lod == 0 else 4, .28, True)
    if lod == 0: [box(B, PARTS, 'iron', W, x - .012, x + .012, -.12, .26, .05, .075, 'bd', False) for x in (-.2, 0, .2)]
    return B


@piece('Parts')
def LowWall(lod): B = Bag(); stack(B, 'stone', WORLD, -1.6, 1.6, -.22, .22, 0, 1.0, 'dt'); box(B, PARTS, 'kerb', WORLD, -1.64, 1.64, -.26, .26, 1.0, 1.1, 'd' if lod == 2 else '', False); return B


@piece('Parts')
def Planter(lod):
    B = Bag(); W = WORLD; stack(B, 'stone', W, -1.5, 1.5, -.6, .6, 0, .42, 'dt')
    if lod == 2: B.face([(-1.5, -.6, .42), (1.5, -.6, .42), (1.5, .6, .42), (-1.5, .6, .42)], [PARTS.strip('kerb', *v) for v in ((0, 0), (2.8, 0), (2.8, .3), (0, .3))], (0, 0, 1), .5); return B
    for a in ((-1.53, 1.53, .40, .63), (-1.53, 1.53, -.63, -.40), (-1.53, -1.30, -.40, .40), (1.30, 1.53, -.40, .40)): box(B, PARTS, 'kerb', W, *a, .42, .50, 'd', False, tone=.85 + .15*rand(*a))
    B.face([(-1.3, -.4, .44), (1.3, -.4, .44), (1.3, .4, .44), (-1.3, .4, .44)], [PARTS.island('soil', *v) for v in ((0, 1), (1, 1), (1, 0), (0, 0))], (0, 0, 1), 1.); return B


@piece('Parts')
def Trough(lod):
    B = Bag(); W = WORLD; X, Y, t = 1.5, .5, .025; box(B, PARTS, 'tin', W, -X, X, -Y, Y, .10, .70, 't', False)
    water = lambda z, k: B.face([(-X + t, -Y + t, z), (X - t, -Y + t, z), (X - t, Y - t, z), (-X + t, Y - t, z)], [PARTS.strip('iron', *v) for v in ((1., .02), (1.4, .02), (1.4, .04), (1., .04))], (0, 0, 1), k)
    if lod == 2: water(.701, (.5, .6, .55)); return B
    water(.56, (.55, .68, .60))
    for x0, y0, x1, y1, n in ((-X + t, Y - t, X - t, Y - t, (0, -1, 0)), (-X + t, -Y + t, X - t, -Y + t, (0, 1, 0)), (-X + t, -Y + t, -X + t, Y - t, (1, 0, 0)), (X - t, -Y + t, X - t, Y - t, (-1, 0, 0))): B.face([(x0, y0, .56), (x1, y1, .56), (x1, y1, .70), (x0, y0, .70)], [PARTS.strip('tin', *v) for v in ((x0 + y0, .2), (x1 + y1, .2), (x1 + y1, .06), (x0 + y0, .06))], n, .6)
    for a in ((-X - .02, X + .02, Y - .03, Y + .03), (-X - .02, X + .02, -Y - .03, -Y + .03), (-X - .02, -X + .04, -Y + .03, Y - .03), (X - .04, X + .02, -Y + .03, Y - .03)): box(B, PARTS, 'tin', W, *a, .69, .725, '' if lod == 0 else 'd', False)
    for x in (-1.2, 0, 1.2): box(B, PARTS, 'pale', W, x - .08, x + .08, -.46, .46, 0, .10, 't', False, tone=.6)
    if lod == 0: tube(B, PARTS, 'iron', [(1.38, -.62, 0), (1.38, -.62, .95), (1.30, -.50, 1.0), (1.20, -.34, .93)], .022, 6)
    return B


@piece('Parts')
def Bench(lod):
    B = Bag(); W = WORLD; box(B, PARTS, 'pale', W, -.85, .85, -.23, -.01, .42, .47, '', False); box(B, PARTS, 'pale', W, -.87, .83, .01, .22, .425, .47, '', False)
    if lod == 2: box(B, PARTS, 'pale', W, -.8, .8, -.15, .15, 0, .42, 'td', False, tone=.5); return B
    for x in (-.68, .68):
        for y in (-.17, .16): box(B, PARTS, 'pale', W, x - .035, x + .035, y - .035, y + .035, 0, .42, 'dt', True, tone=.8)
        box(B, PARTS, 'pale', W, x - .03, x + .03, -.13, .125, .16, .22, 'fb', False, tone=.75)
    return B


@piece('Parts')
def Pendant(lod):
    """Hanging bulb with a tin shade. Origin on the ceiling. The light itself belongs to the game."""
    B = Bag(); n = (12, 8, 5)[lod]; R = [(.045, -.60), (.19, -.74)]
    if lod < 2: tube(B, PARTS, 'iron', [(0, 0, 0), (0, 0, -.60)], .006, 4 if lod == 0 else 3)
    tube(B, PARTS, 'iron', [(0, 0, -.55), (0, 0, -.64)], .03, 6 if lod == 0 else 4, 1., lod == 0)
    for s in (1, -1):
        for j in range(n):
            a, b = 2*math.pi*j/n, 2*math.pi*(j + 1)/n; q = [(R[0][0], R[0][1], a), (R[0][0], R[0][1], b), (R[1][0], R[1][1], b), (R[1][0], R[1][1], a)]; N = [(s*math.cos(t)*.7, s*math.sin(t)*.7, s*.7) for *_, t in q]; m = (a + b)/2
            B.face([(r*math.cos(t), r*math.sin(t), z - (.002 if s < 0 else 0)) for r, z, t in q], [PARTS.strip('white', .1 + t*.08, v) for (_, _, t), v in zip(q, (.02, .02, .2, .2))], (s*math.cos(m), s*math.sin(m), s), 1.25 if s < 0 else (1., .98, .92), N)
    if lod < 2: tube(B, PARTS, 'white', [(0, 0, -.66), (0, 0, -.70), (0, 0, -.745)], .034, 8 if lod == 0 else 5, 1., True, .022)
    return B


@piece('Props')
def OfficeBoard(lod): B = Bag(); box(B, PROPS, 'old', WORLD, -1.5, 1.5, 0, .03, 0, 1.3, 'b', False, isl=dict(f='board')); return B


@piece('Props')
def OldTv(lod):
    B = Bag(); W = WORLD
    for i, x in enumerate((-.56, 0, .56)):
        isl = dict(f='block', b='block', l='block', r='block', t='block')
        if lod == 2 and i == 1: continue
        box(B, PROPS, 'old', W, x - .2, x + .2, -.20, .20, 0, .20, 'dt', False, isl=isl, tone=.8 + .2*rand(i))
    box(B, PROPS, 'old', W, -.80, .80, -.27, .27, .20, .245, '', False, tone=(1., .92, .82)); box(B, PROPS, 'old', W, -.375, .375, -.02, .22, .245, .835, 'd' + ('' if lod else 'b'), False, isl=dict(f='tv'), tone=(.85, .62, .48))
    if lod == 0:                                                         # the tube narrows to the back
        P = [(x, y, z) for x, y, z in ((-.375, -.02, .245), (.375, -.02, .245), (.375, -.02, .835), (-.375, -.02, .835), (-.22, -.25, .30), (.22, -.25, .30), (.22, -.25, .70), (-.22, -.25, .70))]
        for f, n in (((0, 1, 5, 4), (0, -.3, -1)), ((1, 2, 6, 5), (1, -.5, 0)), ((2, 3, 7, 6), (0, -.5, 1)), ((3, 0, 4, 7), (-1, -.5, 0)), ((4, 5, 6, 7), (0, -1, 0))): B.face([P[i] for i in f], [PROPS.strip('plastic', *v) for v in ((0, 0), (.7, 0), (.6, .2), (.1, .2))], n)
    if lod < 2:
        for s in (-1, 1): tube(B, PROPS, 'pipe', [(s*.03, .05, .835), (s*.26, .02, 1.36)], .005, 3)
        if lod == 0: box(B, PROPS, 'plastic', W, -.09, .09, .0, .10, .835, .865, 'd', False)
    return B


@piece('Props')
def BunkBed(lod):
    B = Bag(); W = WORLD; X, Y = .95, .5
    for x in (-X + .03, X - .03):
        for y in (-Y + .03, Y - .03): tube(B, PROPS, 'pipe', [(x, y, 0), (x, y, 1.8)], .025, (8, 5, 3)[lod], 1., lod == 0)
        if lod < 2:
            for z in (.62, 1.72): tube(B, PROPS, 'pipe', [(x, -Y + .03, z), (x, Y - .03, z)], .018, 6 if lod == 0 else 4)
    for i, z in enumerate((.33, 1.30)):
        box(B, PROPS, 'pipe', W, -X + .03, X - .03, -Y + .03, Y - .03, z, z + .05, 't', False); box(B, PROPS, 'cloth', W, -X + .05, X - .05, -Y + .045, Y - .045, z + .05, z + .19, 'd', False, isl=dict(t='mattress'))
        if lod == 2: continue
        s = 1 if i else -1; a0, a1 = (-.45, .905) if s > 0 else (-.88, .40); box(B, PROPS, 'cloth', W, a0, a1, -Y + .035, Y - .02, z + (.06 if i == 0 else .10), z + .215, 'd', False, isl=dict(t='blanket', f='blanket', b='blanket', l='blanket', r='blanket'))
        px = -.68 if s > 0 else .66; box(B, PROPS, 'cloth', W, px - .16, px + .16, -.27, .25, z + .19, z + .275, 'd', False, tone=(.9, .92, .95))
    if lod < 2:
        for x in (.45, .75): tube(B, PROPS, 'pipe', [(x, Y + .06, 0), (x, Y - .01, 1.40)], .014, 5 if lod == 0 else 3)
        for i in range(4 if lod == 0 else 0): z = .28 + i*.28; tube(B, PROPS, 'pipe', [(.45, Y + .06 - .07*z/1.4, z), (.75, Y + .06 - .07*z/1.4, z)], .011, 4)
    return B


@piece('Props')
def ScreensTable(lod):
    B = Bag(); W = WORLD; box(B, PROPS, 'old', W, -.95, .95, -.275, .275, .745, .78, '' if lod < 2 else 'd', False, tone=(1., .93, .84))
    for x in (-.89, .89):
        for y in (-.22, .22): box(B, PROPS, 'pipe', W, x - .018, x + .018, y - .018, y + .018, 0, .745, 'dt', True) if lod < 2 else None
    if lod == 2: [box(B, PROPS, 'pipe', W, x - .02, x + .02, -.24, .24, 0, .745, 'dt', True) for x in (-.89, .89)]
    for i, (x, t) in enumerate(((-.62, 9), (0, -2), (.60, -12))):
        f = turned(x, -.04, t, .78); on = .95 + .05*rand(i); box(B, PROPS, 'plastic', f, -.24, .24, -.01, .17, .02 if lod == 0 else 0, .44, 'd' + ('b' if lod == 0 else ''), False, tone=(3.2,)*3 if 0 else on, isl=dict(f='monitor'))
        if lod == 0:
            P = [f[0](*v) for v in ((-.24, -.01, .02), (.24, -.01, .02), (.24, -.01, .44), (-.24, -.01, .44), (-.14, -.19, .07), (.14, -.19, .07), (.14, -.19, .36), (-.14, -.19, .36))]; o = f[2]; a = f[1]
            for q, n in (((0, 1, 5, 4), (0, 0, -1)), ((1, 2, 6, 5), a), ((2, 3, 7, 6), (0, 0, 1)), ((3, 0, 4, 7), tuple(-c for c in a)), ((4, 5, 6, 7), tuple(-c for c in o))): B.face([P[i] for i in q], [PROPS.strip('plastic', *v) for v in ((0, 0), (.5, 0), (.4, .2), (.1, .2))], n)
            box(B, PROPS, 'plastic', f, -.10, .10, -.10, .12, 0, .02, 'dt', False)
    if lod < 2: f = turned(.03, .19, 4, .78); box(B, PROPS, 'cloth', f, -.225, .225, -.075, .075, 0, .026, 'd', False, tone=.6, isl=dict(t='keys'))
    if lod == 0:
        for x0, x1 in ((-.6, -.72), (0, .1), (.62, .7)): tube(B, PROPS, 'plastic', [(x0, -.22, .84), (x1, -.30, .70), (x1*.9, -.27, .30), (x1*.8, -.26, .01)], .006, 3)
    return B


@piece('Props')
def HayBale(lod):
    B = Bag(); X, Y, Z, c = .55, .30, .45, (.045, .045, 0)[lod]; ring = [(-Y + c, 0), (Y - c, 0), (Y, c), (Y, Z - c), (Y - c, Z), (-Y + c, Z), (-Y, Z - c), (-Y, c)] if c else [(-Y, 0), (Y, 0), (Y, Z), (-Y, Z)]; n = len(ring); cen = (0, Z/2)
    def loop(x0, x1, g, name, tone):
        v = 0
        for i in range(n):
            a, b = [(cen[0] + (p[0] - cen[0])*g, max(.0, cen[1] + (p[1] - cen[1])*g)) for p in (ring[i], ring[(i + 1) % n])]; L = math.dist(a, b); nn = (0, b[1] - a[1], -(b[0] - a[0]))
            if i == 0: v += L; continue
            B.face([(x0, *a), (x1, *a), (x1, *b), (x0, *b)], [PROPS.strip(name, u, w) for u, w in ((x0 + v*1.7, 0), (x1 + v*1.7, 0), (x1 + v*1.7, min(L, .45)), (x0 + v*1.7, min(L, .45)))], nn, tone); v += L
    loop(-X, X, 1, 'straw', 1.)
    for s in (-1, 1): B.face([(s*X, *p) for p in ring], [PROPS.strip('straw', p[0] + .9 + s*.4, .45 - p[1]) for p in ring], (s, 0, 0), .92)
    if lod == 0: [loop(x - .008, x + .008, 1.015, 'old', (.85, .62, .4)) for x in (-.27, .27)]
    return B


def fence(n):
    def f(lod):
        B = Bag(); L = 1.65*n; W = WORLD
        for i in range(n + 1): x = -L/2 + i*1.65; box(B, PROPS, 'old', turned(x, 0, 6*rand(i, n) - 3), -.065, .065, -.065, .065, 0, 1.25 + .06*rand(i), 'd', True, tone=.8 + .2*rand(i, 5))
        for z in (.42, .92):
            for i in range(n if lod < 2 else 1):
                a, b = (-L/2 + i*1.65, -L/2 + (i + 1)*1.65) if lod < 2 else (-L/2, L/2); s = .05*(rand(i, z, n) - .5) if lod < 2 else 0; F = lambda A, O, Z, a=a, s=s, q=.004*(i % 2): (A, O + q, Z + (A - a)*s); box(B, PROPS, 'old', (F, (1, 0, 0), (0, 1, 0)), a - .06, b + .06, .065, .10, z, z + .13, 'b' if lod else '', False, tone=.85 + .15*rand(i, z))
        return B
    return f


ALL['FenceShort'] = ('Props', fence(2)); ALL['FenceLong'] = ('Props', fence(3))


@piece('Props')
def Cart(lod):
    B = Bag(); W = WORLD; t = (1., .82, .66)
    box(B, PROPS, 'old', W, -1.2, 1.2, -.55, .55, .76, .82, '', False, tone=t)
    for y, k in ((-.55, 'b'), (.52, 'f')): [box(B, PROPS, 'old', W, -1.2, 1.2, y, y + .03, z, z + .19, '', False, tone=t) for z in ((.84, 1.05) if lod < 2 else (.95,))]
    box(B, PROPS, 'old', W, -1.2, -1.17, -.52, .52, .84, 1.22, '', False, tone=t)
    if lod < 2: [box(B, PROPS, 'old', W, x - .03, x + .03, y0, y0 + .035, .70, 1.27, 'dt' if lod else 'd', True, tone=.75) for x in (-1.0, 0, 1.0) for y0 in (-.586, .551)]; [box(B, PROPS, 'old', W, x - .05, x + .05, -.62, .62, .54, .62, '', False, tone=.6) for x in (-.8, .8)]; [box(B, PROPS, 'old', W, -1.1, 1.1, y - .04, y + .04, .62, .76, 'dt', False, tone=.6) for y in (-.35, .35)]
    n = (16, 9, 7)[lod]; R, r, h = .54, .47, .03
    for wx, wy, lean in ((-.8, -.69, 0), (.8, -.69, 0), (-.8, .69, 0), (.8, .69, 7)):
        L = math.radians(lean); P = lambda a, q, o: (wx + q*math.cos(a), wy + o + (.54 + q*math.sin(a))*math.sin(L)*(1 if wy > 0 else -1)*.6, .54 + q*math.sin(a))
        for i in range(n):
            a, b = 2*math.pi*i/n, 2*math.pi*(i + 1)/n; m = (a + b)/2; u = lambda k: [PROPS.strip(k, *v) for v in ((a*.5, .02), (b*.5, .02), (b*.5, .08), (a*.5, .08))]
            B.face([P(a, R, -h), P(b, R, -h), P(b, R, h), P(a, R, h)], u('rust'), (math.cos(m), 0, math.sin(m)))
            if lod < 2: B.face([P(a, r, -h), P(b, r, -h), P(b, r, h), P(a, r, h)], u('old'), (-math.cos(m), 0, -math.sin(m)), .6)
            for s in (-1, 1): B.face([P(a, r, s*h), P(b, r, s*h), P(b, R, s*h), P(a, R, s*h)], u('old'), (0, s, 0), t)
        for i in range(8 if lod == 0 else 6 if lod == 1 else 4):
            a = 2*math.pi*i/(8 if lod == 0 else 6 if lod == 1 else 4) + .2
            if wx > 0 and wy > 0 and i == 2: continue
            c, s = math.cos(a), math.sin(a); F = lambda A, O, Z, c=c, s=s: (wx + Z*c - A*s, wy + O + (.54 + Z*s + A*c)*math.sin(L)*.6, .54 + Z*s + A*c); box(B, PROPS, 'old', (F, (-s, 0, c), (0, 1, 0)), -.02, .02, -.016, .016, .05, r + .005, 'dt' if lod == 0 else 'dtlr', True, tone=t)
        if lod < 2: tube(B, PROPS, 'rust', [(wx, wy - .06, .54), (wx, wy + .06, .54)], .075, 8 if lod == 0 else 5, 1., True)
    if lod < 2:
        for y in (-.32, .32): box(B, PROPS, 'old', ((lambda a, o, z: (a, o, z - max(0, a - 1.2)*.30)), (1, 0, 0), (0, 1, 0)), 1.15, 1.64 - (.18 if y < 0 else 0), y - .03, y + .03, .64, .70, '', False, tone=.85)
    return B


@piece('Props')
def WaterTank(lod):
    B = Bag(); n = (28, 16, 9)[lod]; R = 1.15; C = lambda i: (math.cos(2*math.pi*i/n), math.sin(2*math.pi*i/n)); L = 2.8*round(2*math.pi*R/2.8)
    def ring(r0, r1, z0, z1, name, v0, v1, tone=1., k=0):
        for i in range(n): a, b = C(i), C(i + 1); q = [(a[0]*r0, a[1]*r0, z0), (b[0]*r0, b[1]*r0, z0), (b[0]*r1, b[1]*r1, z1), (a[0]*r1, a[1]*r1, z1)]; u0, u1 = L*i/n + k, L*(i + 1)/n + k; B.face(q, [PROPS.strip(name, u, v) for u, v in ((u0, v1), (u1, v1), (u1, v0), (u0, v0))], (a[0] + b[0], a[1] + b[1], 0), tone, [(*a, 0), (*b, 0), (*b, 0), (*a, 0)])
    ring(1.28, 1.28, 0, .30, 'cloth', 0, .2, (.55, .55, .56)); B.face([(C(i)[0]*1.28, C(i)[1]*1.28, .30) for i in range(n)], [PROPS.strip('cloth', C(i)[0], .1 + .09*C(i)[1]) for i in range(n)], (0, 0, 1), (.6, .6, .6))
    for j in range(3): ring(R - .006*j, R - .006*j, .30 + j*.70, 1.0 + j*.70, 'wall', 0, .70, (1., .97, .93, )[:3] if j else (.93, .88, .82), j*1.1)
    if lod < 2:
        for i in range(n): a, b = C(i), C(i + 1); I = lambda p, r: PROPS.island('lid', .5 + p[0]*r*.5, .5 + p[1]*r*.5); B.face([(a[0]*1.2, a[1]*1.2, 2.37), (b[0]*1.2, b[1]*1.2, 2.37), (0, 0, 2.70)], [I(a, 1), I(b, 1), (I(a, 0))], (a[0], a[1], 4), 1., [(a[0]*.3, a[1]*.3, 1), (b[0]*.3, b[1]*.3, 1), (0, 0, 1)])
        ring(1.2, 1.2, 2.33, 2.37, 'rust', 0, .1); B.face([(C(i)[0]*1.2, C(i)[1]*1.2, 2.33) for i in range(n)], [PROPS.strip('rust', C(i)[0], .15 + .1*C(i)[1]) for i in range(n)], (0, 0, -1), .3)
        tube(B, PROPS, 'rust', [(.2, 1.12, .42), (.2, 1.30, .42), (.2, 1.32, .34)], .03, 6 if lod == 0 else 4, 1., lod == 0)
    else: [B.face([(C(i)[0]*1.2, C(i)[1]*1.2, 2.37), (C(i + 1)[0]*1.2, C(i + 1)[1]*1.2, 2.37), (0, 0, 2.70)], [PROPS.island('lid', .5 + p[0]*.5, .5 + p[1]*.5) for p in (C(i), C(i + 1), (0, 0))], (C(i)[0], C(i)[1], 4)) for i in range(n)]
    if lod == 0:
        for x in (-.2, .2): tube(B, PROPS, 'pipe', [(1.27, x, .3), (1.27, x, 2.6)], .016, 5)
        for i in range(7): z = .55 + i*.3; tube(B, PROPS, 'pipe', [(1.27, -.2, z), (1.27, .2, z)], .012, 4)
    return B


@piece('Props')
def Firewood(lod):
    """Pile of 4 m by 0.8, 1.1 high. Logs lie along Y."""
    B = Bag(); g, L = .27, .40
    if lod == 2: box(B, PROPS, 'old', WORLD, -2, 2, -L, L, 0, 1.0, 'd', False, tone=.7); return B
    for j in range(4):
        m = 14 - (j % 2); y0 = 0
        for i in range(m):
            if j == 3 and i in (0, 1, 12): continue
            x, z, r = -2 + g*(i + .5 + (j % 2)*.5) + .1, .13 + j*.235, .125 + .015*rand(i, j); e = L + .05*(rand(i, j, 2) - .5); k = .78 + .22*rand(i, j, 7); a0 = 6.28*rand(i, j, 9); top = j == 3 or (j == 2 and i in (0, 1, 11, 12)); end = i in (0, m - 1); n = 7 if lod == 0 else 4
            for s in (-1, 1):
                q = [(math.cos(2*math.pi*c/n + .4), math.sin(2*math.pi*c/n + .4)) for c in range(n)]; f = 1 if lod == 0 else 1.05; B.face([(x + c*r*f, s*e, z + d*r*f) for c, d in q], [PROPS.island('log', .5 + .44*math.cos(math.atan2(d, c) + a0), .5 + .44*math.sin(math.atan2(d, c) + a0)) for c, d in q], (0, s, 0), k)
            if top or end or lod == 0: tube(B, PROPS, 'old', [(x, -e, z), (x, e, z)], r if lod == 0 else r*1.05, n if top or end else 4, (.62*k, .50*k, .42*k))
    return B

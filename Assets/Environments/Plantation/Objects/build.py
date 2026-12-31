"""Furniture of the plantation: blender -b --factory-startup --python-exit-code 1 -P build.py [-- Name ...]. Centimetres, same axes, sizes and pivots as
Assets/Environments/Farm/build.py: x along the piece, front -y, floor 0. Drop-in for SM_<Name>. Slot 0 opaque, slot 1 the parts that shine."""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Matrix, Vector
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists()); sys.path.append(str(ROOT/'.agents/skills/pryors-decor/scripts'))
from prop_kit import Kit, AX, normal  # noqa: E402
kit = Kit(str(HERE/'build.py')); R = kit.regions; pi = math.pi; ALL = ('-x', '+x', '-y', '+y', '-z', '+z'); LOD = 0
LONG = dict(zinc=(240, 90), wood=(200, 80), green=(300, 14.6), slot=(300, 5), sage=(300, 50), grey=(300, 12), ochre=(300, 8), blue=(300, 22), copper=(300, 12), brass=(300, 12), steel=(300, 6)); EDGE = dict(green='b_green', slot='b_green', sage='b_sage', ochre='b_ochre', grey='b_grey', blue='b_blue', zinc='b_zinc')
glow = bpy.data.materials.new('M_PlantationPropsLamp'); glow.use_nodes = True; _t = glow.node_tree; _i = _t.nodes.new('ShaderNodeTexImage'); _i.image = bpy.data.images['T_PlantationProps_BaseColor.png']; _b = _t.nodes['Principled BSDF']; _t.links.new(_i.outputs[0], _b.inputs['Base Color']); _t.links.new(_i.outputs[0], _b.inputs['Emission Color']); _b.inputs['Emission Strength'].default_value = 2.2; glow.use_backface_culling = True


class M:
    """A mesh of polygons in cm. seed moves each part to another place of its strip."""
    def __init__(s): s.f = []; s.k = 0
    def poly(s, p, n, t, lamp=False): n = n if isinstance(n, list) else [n]*len(p); s.f.append(([Vector(q)/100 for q in p], [Vector(q) for q in n], t, lamp))
    def turn(s, first, mat, at):
        """Turns the parts added since `first`, then moves them to `at` (cm)."""
        for i in range(first, len(s.f)): p, n, t, l = s.f[i]; s.f[i] = ([mat @ q + Vector(at)/100 for q in p], [mat @ q for q in n], t, l)


def fit(face, lo, hi, sub=(0, 0, 1, 1)):
    """Whole picture on a face, upright seen from outside."""
    u, a, b = {'-y': (0, lo[0], hi[0]), '+y': (0, hi[0], lo[0]), '-x': (1, hi[1], lo[1]), '+x': (1, lo[1], hi[1]), '+z': (0, lo[0], hi[0]), '-z': (0, lo[0], hi[0])}[face]; v, c, d = (2, hi[2], lo[2]) if face[1] != 'z' else (1, hi[1], lo[1])
    return lambda region: (lambda q: (R[region][0] + R[region][2]*(sub[0] + (sub[2] - sub[0])*min(max((q[u]*100 - a)/(b - a), 0), 1)), R[region][1] + R[region][3]*(sub[1] + (sub[3] - sub[1])*min(max((q[v]*100 - c)/(d - c), 0), 1))))


def strip(m, region, face, lo, hi):
    """Real scale along the strip; the longest side of the face runs with it."""
    x, y, w, h = R[region]; L, H = LONG[region]; a, b = [i for i in range(3) if i != AX[face][0]]
    if hi[b] - lo[b] > hi[a] - lo[a]: a, b = b, a
    m.k += 1; la, lb = hi[a] - lo[a], hi[b] - lo[b]; o = (m.k*.381966 % 1)*max(0, 1 - la/L); j = (m.k*.7548777 % 1)*max(0, 1 - lb/H); s = min(1, lb/H)
    if region == 'slot': j, s = 0, 1
    return lambda q: (x + w*(o + (q[a]*100 - lo[a])/max(L, la)), y + h*(j + s*min(max((q[b]*100 - lo[b])/lb, 0), 1)))


def box(m, c, size, region, faces=ALL, bev=0., pics=None, lamp=False):
    """c centre, size in cm. pics: {face: region or (region, sub)} fits a whole picture there."""
    lo = [c[i] - size[i]/2 for i in range(3)]; hi = [c[i] + size[i]/2 for i in range(3)]; uv = {}; pics = pics or {}
    for f in faces:
        if f in pics: p = pics[f]; p = p if isinstance(p, tuple) else (p,); uv[f] = fit(f, lo, hi, *p[1:])(p[0])
        elif region in LONG: uv[f] = strip(m, region, f, lo, hi)
        else: uv[f] = fit(f, lo, hi)(region)
    k = kit.mesh(); e = EDGE.get(region) if bev and LOD == 0 else None
    if e: R['bevel'] = [R[e][0] + (m.k*337) % 900, *R[e][1:]]; R['bevel'][2] = 1100
    kit.box(k, [v/100 for v in lo], [v/100 for v in hi], bev/100 if LOD == 0 else 0, uv, 'worn' if e else None); m.f += [(p, n, t, lamp) for p, n, t in k.faces]


def sides(n): return (n, max(5, round(n*.6)), max(3, round(n*.36)))[LOD]


def lathe(m, prof, n, region, axis=2, at=(0, 0, 0), caps=(), lamp=False):
    """prof: (radius, place along the axis), outside on the right hand going up. caps: (index, region) round pictures."""
    n = sides(n); x, y, w, h = R[region]; L, H = LONG.get(region, (None, None)); m.k += 1; o = (m.k*.381966 % 1)*.6; A = [2*pi*i/n for i in range(n + 1)]; u, v = [(1, 2), (2, 0), (0, 1)][axis]; rmax = max(p[0] for p in prof); tot = sum(math.dist(a, b) for a, b in zip(prof, prof[1:])); s = 0
    def P(a, r, z): q = list(at); q[axis] += z; q[u] += r*math.cos(a); q[v] += r*math.sin(a); return q
    def N(a, nr, nz): q = [0, 0, 0]; q[axis] = nz; q[u] = nr*math.cos(a); q[v] = nr*math.sin(a); return q
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        d = math.dist((r0, z0), (r1, z1)); nr, nz = (z1 - z0)/d, -(r1 - r0)/d; along = L and tot > 2*pi*rmax          # long parts run with the strip
        for a, b, i in zip(A, A[1:], range(n)):
            if L and along: T = [(x + w*(o*(1 - tot/L if tot < L else 0) + (s + e)/max(L, tot)), y + h*(k/n)) for e, k in ((0, i), (d, i), (d, i + 1), (0, i + 1))]
            elif L: g = min(1, 2*pi*rmax/L); T = [(x + w*(o*(1 - g) + g*k/n), y + h*min(1, (s + e)/max(tot, H))) for e, k in ((0, i), (d, i), (d, i + 1), (0, i + 1))]
            else: T = [(x + w*(.1 + .8*k/n), y + h*(.1 + .8*(s + e)/tot)) for e, k in ((0, i), (d, i), (d, i + 1), (0, i + 1))]
            q = [P(a, r0, z0), P(a, r1, z1), P(b, r1, z1), P(b, r0, z0)]; no = [N(a, nr, nz), N(a, nr, nz), N(b, nr, nz), N(b, nr, nz)]; keep = [j for j in range(4) if not (r1 < .01 and j == 2 or r0 < .01 and j == 3)]; m.poly([q[j] for j in keep], [no[j] for j in keep], [T[j] for j in keep], lamp)
        s += d
    for i, reg in caps: r, z = prof[i]; k = tuple(N(0, 0, 1 if i else -1)); X, Y, W_, H_ = R[reg]; m.poly([P(a, r, z) for a in A[:-1]], k, [(X + W_*(.5 + .48*math.cos(a)), Y + H_*(.5 - .48*math.sin(a))) for a in A[:-1]], lamp)


def rod(m, pts, r, region, n=6, r1=None):
    """Round bar through points, mitred."""
    n = sides(n); pts = [Vector(p) for p in pts]; x, y, w, h = R[region]; L = LONG.get(region, (60, 0))[0]; m.k += 1; o = (m.k*.381966 % 1)*.5; s = [0]; rings = []; up = None
    for a, b in zip(pts, pts[1:]): s.append(s[-1] + (b - a).length)
    for i, p in enumerate(pts):
        d = ((pts[i] - pts[i - 1]).normalized() if i else Vector()) + ((pts[i + 1] - pts[i]).normalized() if i < len(pts) - 1 else Vector()); d.normalize(); up = (up - d*up.dot(d)).normalized() if up else d.orthogonal().normalized(); t = d.cross(up); q = r if r1 is None else r + (r1 - r)*s[i]/s[-1]; rings.append([(p + (up*math.cos(k) + t*math.sin(k))*q, up*math.cos(k) + t*math.sin(k)) for k in (2*pi*j/n for j in range(n + 1))])
    for i in range(len(pts) - 1):
        for j in range(n): Q = [rings[i][j], rings[i + 1][j], rings[i + 1][j + 1], rings[i][j + 1]]; m.poly([q[0] for q in Q], [q[1] for q in Q], [(x + w*min(1, o*(1 - min(1, s[-1]/L)) + s[a]/max(L, s[-1])), y + h*(.06 + .88*b/n)) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
    for i, sg in ((0, -1), (-1, 1)): e = (pts[0] - pts[1]) if i == 0 else (pts[-1] - pts[-2]); m.poly([q[0] for q in rings[i][:-1]], e.normalized(), [(x + w*.5 + 3*math.cos(j), y + h*.5 + 3*math.sin(j)) for j in range(n)]) if LOD == 0 and n > 3 else None


def bend(pts, n=4):
    """Smooth run through the points, for cables and bent pipe."""
    if LOD: return pts
    P = [Vector(p) for p in pts]; P = [P[0]*2 - P[1]] + P + [P[-1]*2 - P[-2]]
    return [((b*2) + (c - a)*t + (a*2 - b*5 + c*4 - d)*t*t + (b*3 - a - c*3 + d)*t**3)/2 for a, b, c, d in zip(P, P[1:], P[2:], P[3:]) for t in (k/n for k in range(n))] + [P[-2]]


def sheet(m, outline, y, t, region, n_=-1):
    """Flat part cut from plate, outline in x, z seen from the front, front at y, t thick."""
    x, Y, w, h = R[region]; o = (m.k*.381966 % 1)*.35; m.k += 1; c = lambda p: (x + w*o + p[1]*w/300, Y + h*(.5 + max(-.45, min(.45, (p[0] - outline[0][0])/7)))); P = [(p[0], y, p[1]) for p in outline]; me = bpy.data.meshes.new('t'); me.from_pydata([Vector(p) for p in P], [], [list(range(len(P)))]); me.calc_loop_triangles()
    for k in me.loop_triangles: m.poly([P[i] for i in k.vertices], (0, -1, 0), [c(outline[i]) for i in k.vertices])
    if LOD == 0:
        area = sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(outline, outline[1:] + outline[:1])); g = 1 if area > 0 else -1
        for a, b in zip(outline, outline[1:] + outline[:1]): no = (g*(b[1] - a[1]), 0, -g*(b[0] - a[0])); m.poly([(a[0], y, a[1]), (b[0], y, b[1]), (b[0], y + t, b[1]), (a[0], y + t, a[1])], Vector(no).normalized(), [c(a), c(b), c(b), c(a)])


def frame(m, w, d, h, top):
    for x in (-w/2 + 5, w/2 - 5):
        for y in (-d/2 + 5, d/2 - 5):
            g = 0 if LOD == 2 else 3; box(m, (x, y, (h - 4 + g)/2), (5, 5, h - 4 - g), 'green', ('-x', '+x', '-y', '+y'), .5)
            if LOD == 0: box(m, (x, y, h - 9), (6.4, 6.4, 9), 'green', ('-x', '+x', '-y', '+y', '-z'), .4); lathe(m, [(1.4, 1), (1.4, 3.2)], 6, 'steel', at=(x, y, 0))
            if LOD < 2: lathe(m, [(4, 0), (3.6, 1.6), (1.4, 2)], 10, 'steel', at=(x, y, 0)); box(m, (x, y, 5), (6.4, 6.4, 4), 'green', ('-x', '+x', '-y', '+y', '+z', '-z') if LOD == 0 else ('-x', '+x', '-y', '+y'), .4)
        box(m, (x, 0, 18), (4, d - 14, 5), 'green', ('-x', '+x', '+z', '-z') if LOD < 2 else ('-x', '+x'), .4)
    for y in (-d/2 + 5, d/2 - 5): box(m, (0, y, h - 7.5), (w - 14, 4, 7), 'green', ('-y', '+y', '-z') if LOD < 2 else ('-y',) if y < 0 else ('+y',), .4)
    if top == 'zinc': g = (240 - w)/480; box(m, (0, 0, h - 1.7), (w, d, 3.4), 'zinc', ALL if LOD < 2 else ALL[:4] + ('+z',), .45, {'+z': ('zinc', (g, 0, 1 - g, 1))})
    else: box(m, (0, 0, h - 2.6), (w, d, 5.2), 'wood', ALL if LOD < 2 else ALL[:4] + ('+z',), .9, {'+z': ('wood', (0, 0, 1, 1))})


def table(m): frame(m, 240, 90, 80, 'zinc')


def light(m, plus):
    w, d = (218, 70) if plus else (170, 38); box(m, (0, 0, 6.2), (w - 8, d, 9.6), 'grey', ('-y', '+y', '+z', '-z'), .6)
    for x in (-w/2 + 4, w/2 - 4):
        box(m, (x, 0, 6), (8, d + 2, 12), 'grey', ALL, .7)
        for y in (-12, 12): rod(m, [(x, y, 11.5), (x, y, 106)], .4, 'steel', 4 if LOD == 0 else 3)
        if LOD == 0:
            for y in (-12, 12): lathe(m, [(1.5, 0), (1.1, 1.4), (.4, 1.6)], 6, 'steel', at=(x, y, 12))
            for y in (-d/2 + 3, d/2 - 3): lathe(m, [(.9, 0), (.8, .4), (0, .5)], 6, 'steel', 0, (x + 4 if x > 0 else x - 4, y, 6)) if x > 0 else None
    k = w - 18; e = d - 4; m.poly([(-k/2, -e/2, 1.2), (k/2, -e/2, 1.2), (k/2, e/2, 1.2), (-k/2, e/2, 1.2)], (0, 0, -1), [(R[q][0] + R[q][2]*a, R[q][1] + R[q][3]*b) for q in ('tubes5' if plus else 'tubes3',) for a, b in ((0, 1), (1, 1), (1, 0), (0, 0))], True)
    if LOD == 0:
        for i in range(-11, 12): box(m, (i*w/27, 0, 13.4), (1.2, d - 5, 4.8), 'grey', ('-x', '+x', '-y', '+y', '+z'))
        box(m, (w/2 - 34, -d/2 - .15, 6.6), (15, .5, 7), 'maker', ('-y', '-x', '+x', '+z', '-z'), 0); rod(m, bend([(w/2 - 24, 4, 11), (w/2 - 24, 4, 20), (w/2 - 29, 1, 44), (w/2 - 27, 3, 76), (w/2 - 30, 0, 106)], 3), .7, 'black', 5)
    elif LOD == 1: box(m, (0, 0, 13.4), (w*.83, d - 5, 4.8), 'grey', ('-x', '+x', '-y', '+y', '+z'))


def tripod(m):
    for i in range(3):
        t = i*2*pi/3; c, s = math.cos(t), math.sin(t); rod(m, [(2.5*c, 2.5*s, 52), (31*c, 31*s, 1.6)], 1.5, 'ochre', 7)
        if LOD < 2: rod(m, [(2*c, 2*s, 24), (17*c, 17*s, 27)], .7, 'steel', 5); rod(m, [(29.4*c, 29.4*s, 2.9), (30.8*c, 30.8*s, 1.9)], 1.9, 'black', 6)
    lathe(m, [(2.2, 22), (2.2, 135)], 10, 'ochre', caps=((0, 'black'),)); lathe(m, [(1.6, 135), (1.6, 201)], 10, 'ochre')
    for z, r in ((52, 4.2), (135, 3.4), (198, 3)): lathe(m, [(r - .6, z - 4.5), (r, z - 3.9), (r, z + 3.9), (r - .6, z + 4.5), (1, z + 4.5)], 10, 'black')
    if LOD == 0:
        for z in (52, 135): rod(m, [(0, -3, z), (0, -6.4, z)], .7, 'steel', 6); box(m, (0, -7, z), (5, 1.4, 1.6), 'black', ALL, .3)
    box(m, (0, 0, 202), (47, 5, 1.6), 'ochre', ALL, .3)
    for x in (-23, 23):
        box(m, (x, 0, 214), (1.6, 5, 25), 'ochre', ALL, .3)
        if LOD < 2: lathe(m, [(3.2, -2.2), (3.2, 2.2)], 8, 'black', 0, (x*1.04, 0, 225), ((0, 'black'), (1, 'black')))
    f = len(m.f); T = Matrix.Rotation(pi/4, 3, 'X'); box(m, (0, 0, 0), (41, 10, 29), 'grey', ('-x', '+x', '+y', '-z', '+z', '-y'), .8)
    box(m, (0, -5.6, 0), (39, 1.2, 27), 'black', ('-x', '+x', '-z', '+z')); m.poly([(-19.5, -6.2, -13.5), (19.5, -6.2, -13.5), (19.5, -6.2, 13.5), (-19.5, -6.2, 13.5)], (0, -1, 0), [(R['lens'][0] + R['lens'][2]*a, R['lens'][1] + R['lens'][3]*b) for a, b in ((0, 1), (1, 1), (1, 0), (0, 0))], True)
    if LOD == 0: [box(m, (x, 7, 0), (1.1, 5, 24), 'grey', ('-x', '+x', '+y', '+z', '-z')) for x in range(-16, 17, 4)]
    elif LOD == 1: box(m, (0, 7, 0), (33, 5, 24), 'grey', ('-x', '+x', '+y', '+z', '-z'))
    m.turn(f, T, (0, 0, 225))
    if LOD < 2: rod(m, bend([(4, 6, 224), (5, 7, 208), (3.4, 2.5, 190), (3.2, 2.2, 140), (3.6, 2.4, 60), (9, 6, 38), (24, 13, 9), (29, 9, 1.2)], 2), .7, 'black', 5)


def irrigation(m):
    lathe(m, [(1.7, -117), (1.7, 117)], 12, 'copper', 0, (0, 37, 85), ((0, 'brass'), (1, 'brass')))
    for x in (-90, -30, 30, 90):
        rod(m, [(x, 37, 85), (x, 36, 94.5), (x, 27, 105), (x, 17, 107.4), (x, 12.2, 103.6)] if LOD == 0 else [(x, 37, 85), (x, 25, 106), (x, 12, 106)], 1.05, 'copper', 7)
        lathe(m, [(1.8, -4), (2.9, -3.2), (2.9, 3.2), (1.8, 4)], 10, 'brass', 0, (x, 37, 85)); lathe(m, [(3, 80), (2.6, 80.8), (1.3, 81.2), (1.3, 84)], 8, 'brass', at=(x, 37, 0))
        if LOD == 0: lathe(m, [(1.6, 87.4), (1.6, 90)], 8, 'brass', at=(x, 36.9, 0)); lathe(m, [(1.5, 102.6), (1.5, 105)], 8, 'brass', at=(x, 12, 0), caps=((0, 'black'),))
    if LOD < 2: box(m, (62, 37, 85), (7, 5, 5), 'brass', ALL, .6); lathe(m, [(1, 87), (1, 91)], 6, 'brass', at=(62, 37, 0)); box(m, (65.5, 37, 91.4), (11, 1.8, 1), 'red', ALL, .2)
    if LOD == 0: [lathe(m, [(2.3, s*117 - 1.5), (2.3, s*117 + 1.5)], 8, 'brass', 0, (0, 37, 85), ((0, 'brass'), (1, 'brass'))) for s in (-.985, .985)]


def tray(m, x, y, full):
    w, d, z, h = 41, 34, 90, 6.2; box(m, (x, y, z + .5), (w - 3, d - 3, 1), 'zinc', ('+z',))
    for s in (-1, 1): box(m, (x + s*(w/2 - .5), y, z + h/2), (1, d, h), 'steel', ('-x', '+x', '+z'), .15); box(m, (x, y + s*(d/2 - .5), z + h/2), (w - 2, 1, h), 'steel', ('-y', '+y', '+z'), .15)
    if full:
        n = (6, 3, 1)[LOD]; X, Y, W, H = R['leaves']; z_ = lambda i, j: z + 1.4 + 3.4*math.sin(pi*i/n)*math.sin(pi*j/n)*(1 + .25*math.sin(i*2.1 + j*1.3)) if LOD < 2 else z + 3; P = lambda i, j: (x - w/2 + 1.2 + (w - 2.4)*i/n, y - d/2 + 1.2 + (d - 2.4)*j/n, z_(i, j))
        for i in range(n):
            for j in range(n): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; m.poly([P(*k) for k in q], [Vector(((z_(max(a - 1, 0), b) - z_(min(a + 1, n), b))*.18, (z_(a, max(b - 1, 0)) - z_(a, min(b + 1, n)))*.18, 1)).normalized() for a, b in q], [(X + W*a/n, Y + H*(1 - b/n)) for a, b in q])


def process(m):
    frame(m, 200, 80, 90, 'zinc'); box(m, (-56, 0, 96.2), (44, 36, 11), 'enamel', ALL[:4] + ('+z',), .9, {'-y': 'dial'}); lathe(m, [(6, 101), (6, 103)], 10, 'black', at=(-56, 0, 0)); lathe(m, [(16.2, 103), (17, 103.6), (17, 105.2), (16.4, 106)], 28, 'steel', at=(-56, 0, 0), caps=((3, 'disc'),))
    if LOD == 0: [lathe(m, [(1.6, 90), (1.6, 91)], 6, 'black', at=(-56 + a, b, 0)) for a in (-18, 18) for b in (-14, 14)]
    tray(m, -8, 0, False); tray(m, 37, 0, True); lathe(m, [(3.6, 94.6), (3.6, 90)], 16, 'kraft', at=(17, -28, 0)); lathe(m, [(6.2, 90), (6.2, 94.6)], 18, 'band', at=(17, -28, 0))
    n = sides(18); X, Y, W, H = R['tape']; A = [2*pi*i/n for i in range(n + 1)]
    for a, b in zip(A, A[1:]): q = [(3.6, a), (6.2, a), (6.2, b), (3.6, b)]; m.poly([(17 + r*math.cos(k), -28 + r*math.sin(k), 94.6) for r, k in q], (0, 0, 1), [(X + W*(.5 + .49*r/6.2*math.cos(k)), Y + H*(.5 - .49*r/6.2*math.sin(k))) for r, k in q])
    # box of paper bags
    c = (79, 15); w, d, h = 32, 26, 14
    for s in (-1, 1): box(m, (c[0] + s*(w/2 - .3), c[1], 90 + h/2), (.6, d, h), 'card', ('-x', '+x', '+z')); box(m, (c[0], c[1] + s*(d/2 - .3), 90 + h/2 - (1.5 if s < 0 else 0)), (w - 1.2, .6, h - (3 if s < 0 else 0)), 'card', ('-y', '+y', '+z'))
    for i in range((9, 3, 1)[LOD]):
        g = (9, 3, 1)[LOD]; f = len(m.f); k = (i*5 % 7)*.35; box(m, (0, 0, 9.5 - k), ((.9, 5, 24)[LOD], d - 5, 19), 'kraft', ('-x', '+x', '+z', '-y', '+y')); m.turn(f, Matrix.Rotation(.10 + .035*(i % 3), 3, 'Y'), (c[0] - 12.5 + 23*(i + .5)/g, c[1] + math.sin(i*2.4)*.8, 90.4))
    for i in range((6, 3, 1)[LOD]): k = (.8, 1.6, 4.8)[LOD]; f = len(m.f); box(m, (0, 0, 0), (22, 17, k*.92), 'kraft', ALL[:4] + ('+z',), .15); m.turn(f, Matrix.Rotation(.045*i - .1, 3, 'Z'), (75, -20, 90 + k*(i + .5)))
    # lamp with two arms
    lathe(m, [(8, 90), (8, 91.4), (6.8, 92.2), (1.4, 92.6), (1.4, 97)], 14, 'black', at=(-82, 26, 0)); up, elbow, head = (-82, 26, 96), (-88, 27.5, 124), (-50, 6, 147)
    for s in (-1, 1) if LOD == 0 else (0,): o = Vector((0, s*1.5, 0)); rod(m, [Vector(up) + o, Vector(elbow) + o], .7 if LOD == 0 else 1.4, 'ochre', 5); rod(m, [Vector(elbow) + o, Vector(head) + o], .7 if LOD == 0 else 1.4, 'ochre', 5)
    if LOD < 2: lathe(m, [(2.4, -2.6), (2.4, 2.6)], 8, 'black', 1, elbow, ((0, 'black'), (1, 'black'))); rod(m, [head, (-44, 2.4, 147)], 1, 'steel', 5); lathe(m, [(2, 146), (3.8, 141), (9.2, 131.4)], 14, 'warm', at=(-40, 0, 0), lamp=True)
    if LOD == 0: rod(m, [Vector(up) + Vector((0, 2.6, 0)), Vector(elbow) + Vector((-1.5, 2.8, 2)), Vector(head) + Vector((0, 1.5, 2.4)), (-41, 0, 149)], .4, 'black', 4)
    lathe(m, [(10.2, 131), (9.4, 135.6), (4.6, 141.4), (3.2, 143), (3.2, 147.4), (2.2, 148.6), (0, 148.8)], 18, 'ochre', at=(-40, 0, 0))


def spanner(m, x, L, s):
    """Open jaw below, ring above."""
    a = 1.75*s; ring = [(x + a*math.cos(t), 160 + a*math.sin(t)) for t in [pi*(-.30 + 1.6*i/7) for i in range(8)]]; z = 160 - L; j = 2.3*s
    sheet(m, ring + [(x - .75*s, z + 3.6*s), (x - j, z + 1.6*s), (x - j*.92, z - 1.6*s), (x - .85*s, z - 2.*s), (x - .85*s, z + .5*s), (x + .85*s, z + .9*s), (x + 1.3*s, z - 1.5*s), (x + j, z - .6*s), (x + j, z + 1.8*s), (x + .75*s, z + 3.6*s)], 31.6, .9, 'steel')
    if LOD == 0: lathe(m, [(.95*s, 0), (.95*s, .02)], 8, 'black', 1, (x, 31.5, 160), ((0, 'black'),))


def guns(m):
    frame(m, 200, 80, 90, 'wood'); box(m, (0, 36.2, 138), (196, 4.4, 96), 'green', ('-x', '+x', '-y', '+y', '+z') if LOD < 2 else ('-x', '+x', '-y', '+y'), .5, {'-y': 'peg'}); box(m, (0, 24.5, 186.6), (196, 28, 4), 'green', ALL, .5); box(m, (0, 11.4, 183.6), (196, 1.6, 5), 'green', ('-y', '+y', '-z', '-x', '+x') if LOD < 2 else ('-y',), .3)
    for x in (-96.6, 96.6): box(m, (x, 32.4, 137.5), (2.4, 6, 95), 'green', ('-x', '+x', '-y') if LOD < 2 else ('-y',), .3)
    box(m, (0, 18, 183.2), (176, 5, 2.4), 'cold', ('-y', '-z', '+y', '-x', '+x') if LOD < 2 else ('-z', '-y'), 0, None, True)
    if LOD < 2:
        for i in range(5): spanner(m, -85 + i*10, 34 - i*2.6, 1.3 - i*.07)
        for i, (reg, L) in enumerate((('oak', 24), ('oak', 27), ('steel', 29), ('navy', 23), ('ochre', 22))):
            x = -35 + i*9.6; z = 160; lathe(m, [(0, z + .4), (1.4, z), (1.75, z - 2), (1.35, z - 5), (1.7, z - 8), (1.2, z - 11), (.8, z - 11.6)][::-1], 8, reg, at=(x, 31.4, 0)); rod(m, [(x, 31.4, z - 11), (x, 31.4, z - L)], .42, 'steel', 5)
        x = 16; z = 160
        for s in (-1, 1): sheet(m, [(x + s*.1, z), (x + s*1.1, z - .6), (x + s*1.7, z - 6), (x + s*.9, z - 8.4), (x, z - 9), (x, z - 5)], 31.2, 1.2, 'steel'); rod(m, [(x - s*.4, 31.6, z - 7.6), (x + s*1.9, 31.6, z - 11), (x + s*3, 31.6, z - 16), (x + s*2.5, 31.6, z - 21)] if LOD == 0 else [(x, 31.6, z - 8), (x + s*2.8, 31.6, z - 21)], .75, 'red', 5)
        if LOD == 0: [box(m, (x, 32.4, 161.6), (.7, 3.4, .7), 'steel', ('-x', '+x', '-y', '+z', '-z')) for x in [-85 + i*10 for i in range(5)] + [-35 + i*9.6 for i in range(5)] + [16]]
    n = 4 if LOD == 0 else 1; X, Y, W, H = R['paper']; px = lambda i: 26 + 54*i/n; py = lambda i, j: 33.6 - (.9*math.sin(pi*i/n) if j == 0 else .1)
    for i in range(n): q = [(i, 0), (i + 1, 0), (i + 1, 1), (i, 1)]; m.poly([(px(a), py(a, b), 124 + 40*b) for a, b in q], (0, -1, 0), [(X + W*a/n, Y + H*(1 - b)) for a, b in q])
    n = (6, 3, 1)[LOD]; X, Y, W, H = R['cloth']; hz = lambda i, j: 90.35 + (.9*abs(math.sin(i*1.7 + j*.9)) + (.5 if j == n else 0) if LOD < 2 else .2)
    P = lambda i, j: Vector((-40 + (40*i/n - 20)*math.cos(.12) - (26*j/n - 13)*math.sin(.12), -10 + (40*i/n - 20)*math.sin(.12) + (26*j/n - 13)*math.cos(.12), hz(i, j)))
    for i in range(n):
        for j in range(n): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; m.poly([P(*k) for k in q], [Vector(((hz(max(a - 1, 0), b) - hz(min(a + 1, n), b))*.12, (hz(a, max(b - 1, 0)) - hz(a, min(b + 1, n)))*.12, 1)).normalized() for a, b in q], [(X + W*a/n, Y + H*(1 - b/n)) for a, b in q])
    if LOD == 0:
        for (a0, b0), (a1, b1), no in (((0, 0), (1, 0), (0, -1, 0)), ((1, 0), (1, 1), (1, 0, 0)), ((1, 1), (0, 1), (0, 1, 0)), ((0, 1), (0, 0), (-1, 0, 0))):
            for k in range(n): f = lambda t: (round((a0 + (a1 - a0)*t/n)*n), round((b0 + (b1 - b0)*t/n)*n)); p, q = P(*f(k)), P(*f(k + 1)); m.poly([(p.x, p.y, 90), (q.x, q.y, 90), q, p], no, [(X + 4, Y + 4), (X + 12, Y + 4), (X + 12, Y + 8), (X + 4, Y + 8)])
    # vice: the piece being made stands between the jaws, at (40, -12, 112)
    lathe(m, [(15, 90), (15, 92.4), (12, 94.4), (12, 98.4)], 18, 'blue', at=(40, -12, 0)); box(m, (40, -12, 101.6), (36, 19, 7.4), 'blue', ALL, 1.)
    if LOD == 0: [lathe(m, [(1.7, 92.4), (1.7, 94), (0, 94)], 6, 'steel', at=(40 + 13*math.cos(a), -12 + 13*math.sin(a), -.3)) for a in (.8, 2.4, 3.9, 5.5)]
    for x, s in ((27, -1), (53, 1)):
        box(m, (x, -12, 110.6), (9, 21, 12), 'blue', ALL[:4] + ('+z',), 1.); box(m, (x - s*.4, -12, 117.6), (9.4, 22, 3), 'steel', ALL, .4)
        if LOD < 2: box(m, (x - s*5, -12, 113.4), (1.2, 20, 7), 'steel', ALL, .2)
    if LOD < 2: rod(m, [(57, -12, 104), (69, -12, 104)], 1.8, 'steel', 8); rod(m, [(68, -12, 92.4), (68, -12, 115.6)], .8, 'steel', 6); [lathe(m, [(0, z - 1.4), (1.4, z - .8), (1.4, z + .8), (0, z + 1.4)], 6, 'steel', at=(68, -12, 0)) for z in (92.4, 115.6)]


def shelf(m, w):
    for x in (-w/2 + 2, w/2 - 2):
        for y in (-23, 23): box(m, (x, y, 90.4), (4, 4, 179.2), 'slot', ('-x', '+x', '-y', '+y', '+z') if LOD < 2 else ('-x', '+x', '-y', '+y'), .3); box(m, (x - math.copysign(.6, x), y, .5), (5.2, 5, 1), 'steel', ALL[:4] + ('+z',)) if LOD < 2 else None
    for z in (20, 60, 100, 140, 180):
        box(m, (0, 0, z - .6), (w - 8.2, 44, 1.2), 'zinc', ('+z', '-z'), 0, {'+z': ('zinc', (.03, .09, .03 + (w - 8)/240*.97, .58)), '-z': ('zinc', (.03, .42, .03 + (w - 8)/240*.97, .91))})
        for y in (-23.6, 23.6): box(m, (0, y, z - 2.6), (w - 8, 2.8, 5.2), 'ochre', ('-y', '+y', '+z', '-z') if LOD < 2 else ('-y',) if y < 0 else ('+y',), .35)
        if LOD == 0: [lathe(m, [(.9, -.5), (.9, 0)], 6, 'steel', 1, (x + dx, -25, z - 2.6), ((0, 'steel'),)) for x in (-w/2 + 2,) for dx in (0, w - 4)]
    if LOD < 2:
        for s in (-1, 1): rod(m, [(-w/2 + 3, 25 + s*.3 - .6, 90 - 80*s), (w/2 - 3, 25 + s*.3 - .6, 90 + 80*s)], .5, 'steel', 4)


def locker(m):
    for x in (-59, 59): box(m, (x, 0, 98), (2, 50, 164), 'sage', ('-x', '+x', '-y', '+y'), .5); [box(m, (x, y, 8.25), (2, 9, 16.5), 'sage', ('-x', '+x', '-y', '+y'), .3) for y in (-20.4, 20.4)]
    for s in (-1, 1): box(m, (s*53.5, -24.4, 8.25), (9, 1.2, 16.5), 'sage', ('-y', '+y', '-x', '+x'), .3) if LOD < 2 else None
    box(m, (0, 24.2, 98), (116, 1.6, 164), 'sage', ('+y',)); box(m, (0, 0, 179), (116, 50, 2), 'sage', ('+z', '-z', '-y'), .4)
    for z in (20, 60, 100, 140): box(m, (0, -.5, z - 2), (116, 49, 4), 'sage', ('+z', '-z', '-y') if LOD < 2 else ('+z', '-y'), .4)
    for x in (-20, 20): box(m, (x, .2, 98), (2, 47, 160), 'sage', ('-x', '+x', '-y'), .3)
    for z in (20, 60, 100, 140):
        for x in (-39.5, 0, 39.5):
            w = 37 if x else 38; a, b, c, d = x - w/2, x + w/2, z, 178 if z == 140 else z + 36; X, Y, W, H = R['bay']; m.poly([(a, 23.3, c), (b, 23.3, c), (b, 23.3, d), (a, 23.3, d)], (0, -1, 0), [(X, Y + H), (X + W, Y + H), (X + W, Y), (X, Y)])
            if LOD == 0: box(m, (x, -25.1, z - 2), (8, .5, 3), 'label', ('-y', '-x', '+x', '+z', '-z'))


PIECES = dict(Table=table, Light=lambda m: light(m, False), LightPlus=lambda m: light(m, True), Tripod=tripod, Irrigation=irrigation, Process=process, Guns=guns, Shelf=lambda m: shelf(m, 140), ShelfPlus=lambda m: shelf(m, 220), Locker=locker)
OLD = json.loads((ROOT/'Assets/Environments/Farm/catalog.json').read_text()); want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(PIECES)      # no names: report.json, the .blend and the file of the page, without the separate files
report = {}; (HERE/'parts').mkdir(exist_ok=True); (HERE/'fbx').mkdir(exist_ok=True); bpy.context.preferences.filepaths.save_version = 0
for i, name in enumerate(want):
    for LOD in range(3):
        m = M(); PIECES[name](m); pts, faces, no, uv, mat = [], [], [], [], []
        for p, n, t, lamp in m.f:
            if len(p) < 3: continue
            if sum((p[j] - p[0]).cross(p[(j + 1) % len(p)] - p[0]) .dot(sum(n, Vector())) for j in range(1, len(p) - 1)) < 0: p, n, t = p[::-1], n[::-1], t[::-1]
            faces.append(list(range(len(pts), len(pts) + len(p)))); pts += p; no += n; uv += t; mat.append(int(lamp))
        full = f'SM_Plantation{name}_LOD{LOD}'; me = bpy.data.meshes.new(full); me.from_pydata(pts, [], faces); me.materials.append(kit.material); 1 in mat and me.materials.append(glow); me.polygons.foreach_set('material_index', mat); me.polygons.foreach_set('use_smooth', [True]*len(faces)); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', [k for a, b in uv for k in (a/2048, 1 - b/2048)]); me.normals_split_custom_set([v.normalized() for v in no]); o = bpy.data.objects.new(full, me); bpy.context.scene.collection.objects.link(o)
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        if len(want) < len(PIECES): bpy.ops.export_scene.gltf(filepath=str(HERE/f'{full}.glb'), use_selection=True, export_image_format='WEBP'); bpy.ops.export_scene.fbx(filepath=str(HERE/f'fbx/{full}.fbx'), use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False, use_triangles=True, mesh_smooth_type='FACE')
        lo, hi = [min(p[k] for p in pts)*100 for k in range(3)], [max(p[k] for p in pts)*100 for k in range(3)]; bad = sum(f.area < 1e-9 for f in me.polygons); report[full] = dict(triangles=sum(len(f) - 2 for f in faces), cm=[round(b - a, 1) for a, b in zip(lo, hi)], low=[round(v, 1) for v in lo], old_cm=OLD[f'SM_{name}']['cm'], old_triangles=OLD[f'SM_{name}']['tris'], empty=bad, uv_out=sum(not (-1 <= a <= 2049 and -1 <= b <= 2049) for a, b in uv)); print('REPORT', full, report[full]); o.location = (i*3, LOD*3, 0)
(HERE/f'parts/{want[0]}.json').write_text(json.dumps(report))
if len(want) == len(PIECES): (HERE/'report.json').write_text(json.dumps(report, indent=1)); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'PlantationProps.blend'))

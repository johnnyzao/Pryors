"""Detail for the textures of the container. None of this goes to the game: height.py turns it into height maps.
One collection per panel, metres, facing +Z, centred. blender -b --factory-startup -P panels.py"""
import bpy, math, random
bpy.ops.wm.read_factory_settings(use_empty=True); random.seed(7); now = None


def panel(name, w, h, px):
    global now, HW, HH
    now = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(now); now['panel'] = [w, h, px]; HW, HH = w/2, h/2


def put(name, V, F, bevel=0, seg=3):
    m = bpy.data.meshes.new(name); m.from_pydata(V, [], F); o = bpy.data.objects.new(name, m); now.objects.link(o)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = .5
    return o


def box(x0, x1, y0, y1, z0, z1, b=.002):
    V = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return put('box', V, [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], b)


def base(z=0): box(-HW - .1, HW + .1, -HH - .1, HH + .1, z - .02, z, 0)


def sweep(prof, a, b, across='x', bevel=0):
    """prof: (position, z) from side to side, pulled along the other axis from a to b."""
    n = len(prof); V = [((p, t, z) if across == 'x' else (t, p, z)) for t in (a, b) for p, z in prof]
    F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]; put('sweep', V, F if across == 'x' else [f[::-1] for f in F], bevel, 4)


def disc(x, y, r, z0, z1, n=24, dome=0):
    V = [(x + r*k*math.cos(6.28319*i/n), y + r*k*math.sin(6.28319*i/n), z) for k, z in ((1, z0), (1, z1), (.55, z1 + dome)) for i in range(n)] + [(x, y, z1 + dome)]
    put('disc', V, [(j*n + i, j*n + (i + 1) % n, (j + 1)*n + (i + 1) % n, (j + 1)*n + i) for j in (0, 1) for i in range(n)] + [(2*n + i, 2*n + (i + 1) % n, 3*n) for i in range(n)])


def weld(x0, y0, x1, y1, z, r=.004):
    """Overlapping drops along a line."""
    g = math.hypot(x1 - x0, y1 - y0); k = int(g/(r*1.3)); V, F = [], []
    for i in range(k + 1):
        t = i/k; cx, cy, q = x0 + (x1 - x0)*t + random.uniform(-.0006, .0006), y0 + (y1 - y0)*t + random.uniform(-.0006, .0006), r*random.uniform(.85, 1.15); s = len(V)
        V += [(cx, cy, z + q*.6)] + [(cx + q*u*math.cos(.7854*j), cy + q*u*math.sin(.7854*j), z + q*.6*f) for u, f in ((.6, .75), (1, 0)) for j in range(8)]
        F += [(s, s + 1 + j, s + 1 + (j + 1) % 8) for j in range(8)] + [(s + 1 + j, s + 9 + j, s + 9 + (j + 1) % 8, s + 1 + (j + 1) % 8) for j in range(8)]
    put('weld', V, F)


W, D = .261, .036                                          # one wave of the approved container
def waves(k):
    p = []
    for i in range(-k//2 - 1, k//2 + 2): a = i*W; p += [(a, 0), (a + .072, 0), (a + .1305, -D), (a + .2025, -D)]
    return p


panel('wall', 2.61, 2.65, 2048); sweep(waves(10), -1.5, 1.5, 'x', .009)
for i in (-3, 2): weld(i*W + .166, -1.4, i*W + .166, 1.4, -D, .005)
panel('inner', 2.61, 2.65, 1024); sweep([(p, -z) for p, z in waves(10)], -1.5, 1.5, 'x', .009)

panel('rail', 2.61, .15, 2048); base(-.004); box(-2, 2, .058, .09, -.02, 0); box(-2, 2, -.09, -.060, -.02, 0)
weld(-1.4, .056, 1.4, .056, -.004, .0035); weld(-1.4, -.058, 1.4, -.058, -.004, .0035)
for x in (-.9, .05, .8): box(x, x + .06, -.035, .035, -.004, .002, .002); weld(x, -.037, x + .06, -.037, -.004, .003); weld(x, .037, x + .06, .037, -.004, .003)

panel('floor', 2.61, .60, 2048); base(-.008)
for i, cut in enumerate((-.35, .85, -.95, .30)):
    y = -.30 + i*.15
    for a, b in ((-1.7, cut), (cut, 1.7)): box(a + .0015, b - .0015, y + .002, y + .148, -.008, random.uniform(-.0012, 0), .0025)
    for x in (cut - .05, cut + .05):
        for q in (.04, .11): disc(x, y + q, .009, -.004, -.0025, 16)

panel('door', 2.29, 2.58, 1360); base(-.012)                # leaf: folded rim, sheet with five pressed ribs, rubber seal
box(-1.2, 1.2, 1.16, 1.35, -.02, 0, .004); box(-1.2, 1.2, -1.35, -1.16, -.02, 0, .004); box(-1.2, -1.015, -1.35, 1.35, -.02, 0, .004); box(1.015, 1.2, -1.35, 1.35, -.02, 0, .004)
now.objects[0].hide_render = True; bpy.data.objects.remove(now.objects[0]); p = [(-1.3, -.010)]
for y in (-.90, -.45, 0, .45, .90): p += [(y - .085, -.010), (y - .045, -.040), (y + .045, -.040), (y + .085, -.010)]
sweep(p + [(1.3, -.010)], -1.02, 1.02, 'y', .008)
for x in (-1.013, 1.013): weld(x, -1.15, x, 1.15, -.010, .0045)
for y in (-1.158, 1.158): weld(-1.0, y, 1.0, y, -.010, .0045)
for x0, x1, y0, y1 in ((-1.16, 1.16, 1.262, 1.31), (-1.16, 1.16, -1.31, -1.262), (-1.16, -1.117, -1.31, 1.31), (1.117, 1.16, -1.31, 1.31)): box(x0, x1, y0, y1, -.01, .007, .005)
for x in (-1.085, 1.085):
    for i in range(9): disc(x, -1.12 + i*.28, .008, 0, .002, 16, .002)
for i in range(8):
    for y in (-1.225, 1.225): disc(-.98 + i*.28, y, .008, 0, .002, 16, .002)

panel('cast', .18, .14, 256); box(-.082, .082, -.063, .063, -.03, 0, .007)   # corner casting: cast block with a deep oval hole
box(-.2, .2, -.2, .2, -.05, -.02, 0)
V = []; n = 40
for z, k in ((.004, 1.22), (.004, 1.04), (-.004, 1.0)): V += [((.016 if math.cos(a) > 0 else -.016) + .026*k*math.cos(a), .030*k*math.sin(a), z) for a in (6.28319*(i + .5)/n for i in range(n))]
put('lip', V, [(j*n + i, j*n + (i + 1) % n, (j + 1)*n + (i + 1) % n, (j + 1)*n + i) for j in (0, 1) for i in range(n)])
panel('pocket', .36, .12, 480); base(-.006); box(-.172, .172, -.052, .052, -.01, 0, .003); weld(-.17, .054, .17, .054, -.006, .003); weld(-.17, -.054, .17, -.054, -.006, .003)
panel('bracket', .12, .09, 288); base(-.004); box(-.052, .052, -.038, .038, -.01, 0, .003); [disc(x, y, .008, 0, .004, 6, .001) for x in (-.038, .038) for y in (-.024, .024)]
panel('lockbox', .14, .12, 288); base(-.006); box(-.062, .062, -.052, .052, -.01, 0, .004); box(-.034, .034, -.008, .040, 0, .006, .002); disc(0, -.028, .011, 0, .003); disc(0, -.028, .005, .002, .0045)
panel('hinge', .16, .10, 384); base(-.005); box(-.075, .055, -.040, .040, -.01, 0, .004); [disc(x, y, .009, 0, .005, 6, .001) for x in (-.055, -.01) for y in (-.022, .022)]; weld(.058, -.04, .058, .04, -.005, .004)
panel('steel', .25, .25, 400); base(); weld(-.125, .10, .125, .10, 0, .003); box(-.2, .2, -.13, -.10, -.01, .002)
panel('galv', .90, .107, 1008); base(); [box(x, x + .006, -.1, .1, -.01, .0006, .0004) for x in (-.31, .02, .27)]
for name, w, h, px in (('id', 1.13, .31, 1008), ('data', .80, .667, 720), ('sign', .30, .30, 264), ('name', 1.13, .336, 1008)):
    panel(name, w, h, px); base(-.0008); box(-w/2 + .006, w/2 - .006, -h/2 + .006, h/2 - .006, -.001, 0, .0004)
panel('hazard', .95, .08, 1008); base(-.0006); box(-.6, .6, -.036, .036, -.001, 0, .0003)
panel('seal', .30, .082, 264); base(-.004); [box(-.3, .3, y, y + .012, -.01, 0, .003) for y in (-.03, -.006, .018)]
bpy.ops.wm.save_as_mainfile(filepath='panels.blend')

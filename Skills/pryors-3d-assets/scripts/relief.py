"""Shapes for detail panels, in metres, facing +Z, centred: import in a script that draws them, then run height.py on the saved file.

    import sys; sys.path.append('<this folder>'); from relief import *
    start(); panel('door', 2.29, 2.58, 1360); base(-.012); box(...); weld(...); bpy.ops.wm.save_as_mainfile(filepath='panels.blend')
"""
import bpy, math, random
now, HW, HH = None, 0, 0


def start(seed=7): bpy.ops.wm.read_factory_settings(use_empty=True); random.seed(seed)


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

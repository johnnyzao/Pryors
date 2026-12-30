"""PX9-S levels for the game. The approved mesh and UV are read, never changed.
blender -b <Base/final.blend> --python-exit-code 1 -P build.py -- <Levels folder>
L0 Standard, L1 Enhanced, L2 Masterwork: whole gun, _Fixed without magazine and, for L2, its own _Piece.
Slot 0 keeps the approved sheet, so a finish still covers the gun. Slot 1 is the sheet of the new parts."""
import bpy, bmesh, math, os, sys, numpy as np
from mathutils import Vector
OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); sc = bpy.context.scene
sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../../../../.agents/skills/pryors-weapons/scripts')); import skin_uv
NEAR = [True, False, False, False]; ROUND = [28, 16, 10, 6]
# patch: x0, y0 (from the bottom), width, height in pixels of 1024
PATCH = dict(poly=(0, 0, 512, 1024), alu=(512, 0, 512, 512), steel=(512, 512, 256, 512), poly_e=(768, 512, 64, 512), alu_e=(832, 512, 64, 512), steel_e=(896, 512, 64, 512), hole=(960, 896, 64, 128), copper=(960, 768, 64, 128), dot=(960, 512, 64, 256))
NAMES = list(PATCH); DENS = 34.
def sheet(name, folder, tag):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']
    def tex(k, cs):
        t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{folder}/T_{tag}_{k}.png'); t.image.colorspace_settings.name = cs; return t
    n.links.new(tex('BaseColor', 'sRGB').outputs[0], b.inputs['Base Color']); r = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(tex('ORM', 'Non-Color').outputs[0], r.inputs[0])
    n.links.new(r.outputs[1], b.inputs['Roughness']); n.links.new(r.outputs[2], b.inputs['Metallic'])
    k = n.nodes.new('ShaderNodeNormalMap'); n.links.new(tex('Normal', 'Non-Color').outputs[0], k.inputs[1]); n.links.new(k.outputs[0], b.inputs['Normal']); return m
for m in bpy.data.materials: m.name = 'base_' + m.name
GUN = sheet('M_PX9S', OUT + '/../Base/textures', 'PX9S'); NEW = sheet('M_PX9S_Parts', OUT + '/textures', 'PX9S_Parts')
TMP = [bpy.data.materials.new('tmp_' + k) for k in NAMES]

def make(verts, faces, kind, bevel, L, tool=None):
    me = bpy.data.meshes.new('part'); me.from_pydata([tuple(v) for v in verts], [], faces)
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    o = bpy.data.objects.new('part', me); sc.collection.objects.link(o)
    for t in TMP: me.materials.append(t)
    me.polygons.foreach_set('material_index', [NAMES.index(kind)] * len(me.polygons))
    if bevel and NEAR[L]:
        q = o.modifiers.new('b', 'BEVEL'); q.width = bevel; q.segments = 1; q.limit_method = 'ANGLE'; q.angle_limit = math.radians(32); q.material = NAMES.index(kind + '_e'); q.harden_normals = False
    tool = tool if isinstance(tool, list) else [tool] if tool else []
    for t in tool: q = o.modifiers.new('c', 'BOOLEAN'); q.object = t; q.operation = 'DIFFERENCE'; q.solver = 'EXACT'
    bpy.context.view_layer.update(); d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = d
    b = bmesh.new(); b.from_mesh(d); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=.004); bmesh.ops.triangulate(b, faces=b.faces); b.to_mesh(d); b.free()
    for t in tool: bpy.data.objects.remove(t)
    while d.uv_layers: d.uv_layers.remove(d.uv_layers[0])   # the cutter brings its own
    uv = d.uv_layers.new(name='UVMap'); V = np.array([v.co[:] for v in d.vertices]); lo, hi = V.min(0), V.max(0); mid = (lo + hi) / 2; long = int(np.argmax(hi - lo))
    for p in d.polygons:
        k = NAMES[p.material_index]; x, y, w, h = PATCH[k]; ax = int(np.argmax(np.abs(p.normal[:])))
        for li in p.loop_indices:
            c = V[d.loops[li].vertex_index] - mid
            if k in ('hole', 'dot'): a = (0, 0)
            elif k.endswith('_e'): a = (sum(c[i] for i in range(3) if i != long) * 2 % 24 - 12, c[long] * DENS)
            else:
                i, j = [i for i in range(3) if i != ax]
                a = (c[i] * DENS, c[j] * DENS)
                if h > w and long == i: a = (a[1], a[0])
            uv.data[li].uv = ((x + w / 2 + max(-w / 2 + 3, min(w / 2 - 3, a[0]))) / 1024, (y + h / 2 + max(-h / 2 + 3, min(h / 2 - 3, a[1]))) / 1024)
    d.materials.clear(); d.materials.append(GUN); d.materials.append(NEW); d.polygons.foreach_set('material_index', [1] * len(d.polygons))
    if len(tool) > 1: d.shade_flat(); return o   # many pockets: smooth corners would bleed between them
    d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(50 if bevel and NEAR[L] else 34))
    q = o.modifiers.new('n', 'WEIGHTED_NORMAL'); q.keep_sharp = True; d2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = d2
    return o
def loft(rings, kind, L, bevel=0, caps=True, ring=False, tool=None):
    n = len(rings[0]); R = len(rings); v = [p for r in rings for p in r]
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) % R * n + (j + 1) % n, (i + 1) % R * n + j) for i in range(R if ring else R - 1) for j in range(n)]
    if caps and not ring: f += [tuple(range(n)), tuple(range((R - 1) * n, R * n))]
    return make(v, f, kind, bevel, L, tool)
def plate(prof, y0, y1, kind, L, bevel=0, tool=None): return loft([[(x, y0, z) for x, z in prof], [(x, y1, z) for x, z in prof]], kind, L, bevel, tool=tool)
def turn(prof, kind, L, axis='x', at=(0, 6.37), n=None, caps=True):   # at: the other two axes, in order
    n = n or ROUND[L]; T = [2 * math.pi * i / n for i in range(n)]; C = [(math.cos(t), math.sin(t)) for t in T]
    put = dict(x=lambda a, u, w: (a, at[0] + u, at[1] + w), y=lambda a, u, w: (at[0] + u, a, at[1] + w), z=lambda a, u, w: (at[0] + u, at[1] + w, a))[axis]
    return loft([[put(a, r * c, r * s) for c, s in C] for a, r in prof], kind, L, caps=caps)
def sect(prof, x0, x1, kind, L, bevel=0, tool=None): return loft([[(x, y, z) for y, z in prof] for x in (x0, x1)], kind, L, bevel, tool=tool)

def muzzle(L): # the bare crown, where the suppressor comes off
    p = [(19.30, 1.), (19.32, 1.17), (19.92, 1.17), (20.05, 1.04), (20.05, .74), (19.93, .58), (19.2, .56)] if L < 2 else [(19.30, 1.17), (20.05, 1.1), (20.05, .54)]
    return [turn(p, 'steel', L, caps=L > 1), turn([(19.3, .57), (19.31, .01)] if L < 2 else [(20.05, .53), (20.06, .01)], 'hole', L)]
def optic(L): # small open sight on the slide, behind the port
    B = .05 if L == 0 else 0
    q = [sect([(-1.47, 7.66), (-1.47, 8.06), (-1.24, 8.30), (1.24, 8.30), (1.47, 8.06), (1.47, 7.66), (1., 7.5), (-1., 7.5)] if L < 3 else [(-1.47, 7.66), (-1.47, 8.3), (1.47, 8.3), (1.47, 7.66)], 2.30, 6.95, 'alu', L, B)]
    w = [(-1.06, 9.02), (-.94, 8.84), (.94, 8.84), (1.06, 9.02), (1.06, 10.2), (.80, 10.54), (-.80, 10.54), (-1.06, 10.2)]
    tool = sect(w, 3, 9, 'hole', 3) if L < 3 else None
    q.append(plate([(2.50, 8.24), (6.75, 8.24), (6.75, 9.75), (6.62, 10.55), (6.36, 10.90), (5.72, 10.90), (5.46, 10.62), (5.12, 9.55), (4.72, 8.92), (4.35, 8.74), (2.62, 8.70), (2.50, 8.58)] if L < 2 else [(2.5, 8.24), (6.75, 8.24), (6.75, 9.75), (6.4, 10.9), (5.6, 10.9), (5.12, 9.55), (4.5, 8.74), (2.5, 8.66)], -1.36, 1.36, 'alu', L, .09 if L == 0 else 0, tool))
    if L < 2:
        q.append(turn([(8.6, .30), (8.80, .30), (8.84, .24), (8.84, .01)], 'steel', L, 'z', (4.15, 0), 16 - 6 * L))
        for y in (-.88, .88): q.append(turn([(8.6, .25), (8.76, .25), (8.78, .21), (8.78, .01)], 'steel', L, 'z', (3.15, y), 14 - 6 * L))
        for s in (-1, 1):
            q += [turn([(s * 1.30, .23), (s * 1.43, .23), (s * 1.46, .18), (s * 1.46, .01)], 'steel', L, 'y', (x, 8.72), 14 - 6 * L) for x in (5.55, 6.2)]
            if L == 0: q += [plate([(x, 8.34), (x + .13, 8.34), (x + .13, 8.60), (x, 8.60)], s * 1.33, s * 1.40, 'steel', L) for x in (2.75, 3.05, 3.35, 3.65, 3.95)] + [turn([(8.7, .12), (8.785, .12), (8.785, .01)], 'hole', L, 'z', (3.15, s * .88), 6)]
        n = 10; o = make([(6.05, .055 * math.cos(2 * math.pi * i / n), 9.68 + .055 * math.sin(2 * math.pi * i / n)) for i in range(n)], [tuple(range(n))], 'dot', 0, L)
        if o.data.polygons[0].normal.x > 0: o.data.flip_normals()
        q.append(o)
    return q
def weight(L): # on the rail under the barrel, clear of the slide
    cut = [plate([(x, 1.72), (x + .55, 1.72), (x + .80, 2.72), (x + .25, 2.72)], s * 1.28, s * 2, 'steel', 3) for s in (-1, 1) for x in (14., 15.02, 16.04, 17.06)] if L < 2 else None
    q = [plate([(13.45, 3.16), (13.30, 2.72), (13.12, 2.05), (13.22, 1.62), (13.55, 1.42), (17.55, 1.42), (18.10, 1.62), (18.62, 2.35), (18.62, 3.16)] if L < 3 else [(13.4, 3.16), (13.15, 1.42), (17.9, 1.42), (18.62, 2.35), (18.62, 3.16)], -1.5, 1.5, 'steel', L, .13 if L < 2 else 0, cut)]
    for s in (-1, 1):
        q.append(plate([(13.62, 2.95), (18.1, 2.95), (18.1, 3.72), (17.8, 4.02), (13.92, 4.02), (13.62, 3.72)] if L < 2 else [(13.62, 2.95), (18.1, 2.95), (18.1, 4.02), (13.62, 4.02)], s * 1.36, s * 1.72, 'alu', L, .07 if L == 0 else 0))
        if L < 2:
            for x in (14.55, 17.15): q += [turn([(s * 1.6, .27), (s * 1.80, .27), (s * 1.83, .22), (s * 1.83, .01)], 'steel', L, 'y', (x, 3.44), 14 - 6 * L)] + ([turn([(s * 1.75, .14), (s * 1.835, .14), (s * 1.835, .01)], 'hole', L, 'y', (x, 3.44), 6)] if L == 0 else [])
    return q
def rr(zc, x0, x1, w, a, b, L): # rounded section of the grip at height zc, lower in front as its floor
    n = [6, 4, 3, 2][L]; q = []
    for cx, cy, r, t0 in ((x1 - b, w - b, b, 0), (x0 + a, w - a, a, 90), (x0 + a, -w + a, a, 180), (x1 - b, -w + b, b, 270)):
        q += [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in (math.radians(t0 + 90 * i / (n - 1)) for i in range(n))]
    return [(x, y, zc - .178 * (x - .5)) for x, y in q]
def well(L): # wide mouth round the grip; the inside is clean and ends in the dark under the floor
    o = [rr(-5.62, -2.50, 3.72, 1.90, 1.2, .9, L), rr(-6.10, -2.78, 3.92, 2.06, 1.25, .9, L), rr(-6.95, -3.05, 4.22, 2.34, 1.3, .95, L), rr(-7.42, -3.12, 4.30, 2.42, 1.3, .95, L)]
    i = [rr(-7.42, -2.77, 3.88, 2.06, 1.17, .75, L), rr(-6.95, -2.3, 3.3, 1.56, 1.1, .6, L)]
    q = [loft((o if L < 2 else [o[0], o[2], o[3]]) + i, 'alu', L, .07 if L < 2 else 0, caps=False), make(rr(-6.97, -2.35, 3.35, 1.6, 1.1, .6, L), [tuple(range(len(i[0])))], 'hole', 0, L)]
    if q[1].data.polygons[0].normal.z > 0: q[1].data.flip_normals()
    if L < 2:
        for s in (-1, 1): q += [turn([(s * 1.9, .30), (s * 2.24, .30), (s * 2.27, .25), (s * 2.27, .01)], 'steel', L, 'y', (.55, -6.55), 16 - 6 * L)] + ([turn([(s * 2.1, .16), (s * 2.275, .16), (s * 2.275, .01)], 'hole', L, 'y', (.55, -6.55), 6)] if L == 0 else [])
    return q
# The drum of the game: the VX-9 model (section, disc, wrap, magazine in VX9/Levels/build.py) at the size of this grip.
# K = radius and KA = length against the VX-9. Own details: the lean of the grip, a short neck and six rounds in the cover.
K, KA = .84, .93; AXIS = (.5 + .21 * (-7.15 - 4.75 * K + 6.8), -7.15 - 4.75 * K, math.radians(-10))
def section(r, f, w, L):
    r, f = Vector(r), Vector(f); l = (f - r).length; e = (f - r) / l
    h = [(0, w - .4), (.4, w), (l * .62 - .1, w), (l * .62, w - .1), (l * .8, w - .1), (l * .8 + .1, w), (l - .75, w), (l, w - .71)] if L < 2 else [(0, w - .4), (.4, w), (l - .75, w), (l, w - .71)]
    return [tuple(r + e * a + Vector((0, y, 0))) for a, y in h] + [tuple(r + e * a + Vector((0, -y, 0))) for a, y in h[::-1]]
def on(a, y, u): x, z, g = AXIS; return (x + a * math.cos(g) - u * math.sin(g), y, z + a * math.sin(g) + u * math.cos(g))
def disc(prof, kind, L, n, bevel=0, at=(0, 0), caps=True): return loft([[on(a, at[0] + r * math.cos(2 * math.pi * i / n), at[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)] for a, r in prof], kind, L, bevel, caps)
def wrap(o): # the round side is unrolled in one strip: no seam between flat projections, so the edge stays clean
    d = o.data; x, z, g = AXIS; uv = d.uv_layers[0].data; X, Y, W, H = PATCH['poly']
    for p in d.polygons:
        c = [((v.co.x - x) * math.cos(g) + (v.co.z - z) * math.sin(g), v.co.y, -(v.co.x - x) * math.sin(g) + (v.co.z - z) * math.cos(g)) for v in (d.vertices[i] for i in p.vertices)]
        if abs(p.normal.x * math.cos(g) + p.normal.z * math.sin(g)) > .95: continue
        t = [math.atan2(q[2], q[1]) for q in c]; t = [q + 2 * math.pi if max(t) - min(t) > math.pi and q < 0 else q for q in t]
        for l, q, a in zip(p.loop_indices, c, t):
            v = q[0] + math.copysign(4.66 * K - math.hypot(q[1], q[2]), q[0]); uv[l].uv = ((X + W / 2 + v * DENS) / 1024, (Y + 24 + (a + math.pi) / (3 * math.pi) * (H - 48)) / 1024)
    return o
def magazine(L):
    n = [44, 26, 16, 10][L]; band = lambda a: [(a - .2, 4.5), (a - .16, 4.66), (a + .16, 4.66), (a + .2, 4.5)]; size = lambda p: [(a * KA, r * K) for a, r in p]
    S = [(5.45, 2.74, 1.46), (5., 2.74, 1.52), (4.5, 2.72, 1.76), (3.8, 2.68, 2.8 * K), (3.2, 2.64, 3.28 * K), (2.6, 2.6, 3.62 * K)]
    q = [loft([section(on(-h * KA, 0, u * K), on(h * KA, 0, u * K), w, L) for u, h, w in (S if L < 3 else S[::2] + S[-1:])], 'poly', L, .06)]
    shell = [(-2.85, 3.2), (-3.05, 3.3), (-3.05, 4.), (-2.75, 4.45), (-2.5, 4.5)] + band(-2.2) + band(2.2) + [(2.5, 4.5), (2.75, 4.45), (3.05, 4.), (3.05, 3.3), (3., 3.2)] if L < 2 else [(-3.05, 4.1), (-2.6, 4.6), (2.6, 4.6), (3.05, 4.1)]
    q.append(wrap(disc(size(shell), 'poly', L, n)))
    if L < 3:
        q.append(disc(size([(-.18, 4.4), (-.18, 4.66), (.18, 4.66), (.18, 4.4)] if L < 2 else [(-.18, 4.4), (-.18, 4.7), (.18, 4.7), (.18, 4.4)]), 'alu', L, n, .04))
        q.append(disc(size([(3., 3.75), (3.22, 3.7), (3.22, 3.2), (3., 3.15)]), 'alu', L, n if L < 2 else 12, .04, caps=False))
        q.append(disc(size([(3., 1.25), (3.35, 1.15), (3.35, .65), (3.15, .6)]), 'steel', L, [28, 18, 10][L], .04))
        for i in range(6): # the six rounds more, in sight
            t = 2 * math.pi * i / 6 + math.pi / 2; c = (2.28 * K * math.cos(t), 2.28 * K * math.sin(t)); r = .587
            if L < 2: q += [disc([(2.75, r), (2.94, r), (2.98, r - .05), (2.98, r - .1)], 'steel', L, 14 - 5 * L, 0, c), disc([(2.9, r - .1), (2.985, r - .1), (2.985, .01)], 'hole', L, 14 - 5 * L, 0, c)]
            q.append(disc([(2.9, r - .15), (2.99, r - .17), (3.06, r - .26), (3.09, .01)] if L < 2 else [(2.8, r - .15), (3.05, r - .2)], 'copper', L, [12, 8, 6][L], 0, c))
    return q

def keep(src, faces):
    o = src.copy(); o.data = src.data.copy(); sc.collection.objects.link(o); b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table()
    # the approved corner normals are kept through the cut
    o.data.materials.clear(); o.data.materials.append(GUN); o.data.materials.append(NEW)
    N = np.zeros(len(src.data.loops) * 3, 'f4'); src.data.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3); layer = b.loops.layers.float_vector.new('n')
    for f in b.faces:
        for l in f.loops: l[layer] = N[l.index]
        f.material_index = 0
    bmesh.ops.delete(b, geom=[f for f, k in zip(list(b.faces), faces) if not k], context='FACES'); return o, b
def finish(o, b):
    layer = b.loops.layers.float_vector['n']; b.faces.ensure_lookup_table(); b.faces.index_update(); n = [tuple(l[layer]) for f in b.faces for l in f.loops]
    b.loops.layers.float_vector.remove(layer); b.to_mesh(o.data); b.free(); o.data.normals_split_custom_set(n); return o
def split(src):
    me = src.data; v = np.array([x.co[:] for x in me.vertices]) * 100; _, inv = np.unique(np.round(v * 500).astype(int), axis=0, return_inverse=True); inv = inv.ravel(); p = list(range(inv.max() + 1))
    def find(a):
        while p[a] != a: p[a] = p[p[a]]; a = p[a]
        return a
    for q in me.polygons:
        i = [find(inv[k]) for k in q.vertices]
        for k in i[1:]: p[find(k)] = find(i[0])
    root = np.array([find(a) for a in inv]); kind = {}
    for c in np.unique(root):
        w = v[root == c]; lo, hi = w.min(0), w.max(0); kind[c] = 'can' if lo[0] > 19.7 else 'gun'
    return [kind[root[q.vertices[0]]] for q in me.polygons]
def seed(): # one small face of the gun's own slot, closed inside the drum: without it the import drops slot 0 and a skin would land on the wrong part
    x, z, _ = AXIS; me = bpy.data.meshes.new('seed'); me.from_pydata([(x / 100, 0, z / 100), (x / 100 + .001, 0, z / 100), (x / 100, .001, z / 100)], [], [(0, 1, 2)]); me.uv_layers.new(name='UVMap')
    me.materials.append(GUN); me.materials.append(NEW); o = bpy.data.objects.new('seed', me); sc.collection.objects.link(o); return o
def join(objs, name):
    c = []
    for o in objs:
        q = o.copy(); q.data = o.data.copy(); sc.collection.objects.link(q); c.append(q)
    bpy.ops.object.select_all(action='DESELECT')
    for o in c: o.hide_viewport = o.hide_render = False; o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = c[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name
    assert [m.name for m in o.data.materials] == ['M_PX9S', 'M_PX9S_Parts'], (name, [m.name for m in o.data.materials]); assert [u.name for u in o.data.uv_layers] == ['UVMap', 'Skin'], (name, [u.name for u in o.data.uv_layers]); return o
report, made, skin = {}, [], None
for L in range(4):
    body, mag = bpy.data.objects[f'PX9S_body_L{L}'], bpy.data.objects[f'PX9S_mag_L{L}']; k = split(body); print('SPLIT', L, {x: k.count(x) for x in ('gun', 'can')})
    own = {x: finish(*keep(body, [y == x for y in k])) for x in ('gun', 'can')}; straight = finish(*keep(mag, [True] * len(mag.data.polygons)))
    small = {n: fn(L) for n, fn in (('muzzle', muzzle), ('optic', optic), ('weight', weight), ('well', well), ('drum', magazine))}
    for q in small.values():
        for o in q: o.data.transform(__import__('mathutils').Matrix.Scale(.01, 4))
    skin = skin or skin_uv.plan(small)   # the second UV, for skins: LOD0 decides, the others follow
    for n, q in small.items():
        for o in q: skin_uv.apply(o, skin, n)
    drum = [seed()] + small['drum']
    fixed = [[own['gun']] + small['muzzle'], [own['gun']] + small['muzzle'] + small['optic'] + small['weight'], [own['gun'], own['can']] + small['optic'] + small['weight'] + small['well']]
    for o in {id(o): o for q in fixed + [drum, [straight]] for o in q}.values():
        o.data.uv_layers[0].name = 'UVMap'
        if 'Skin' not in o.data.uv_layers: skin_uv.empty(o)
    want = {}
    for i in range(3): want[f'_L{i}'] = fixed[i] + ([straight] if i < 2 else drum); want[f'_L{i}_Fixed'] = fixed[i]
    want['_L2_Piece'] = drum
    for s, q in want.items():
        o = join(q, f'SM_PX9S{s}_LOD{L}'); made.append(o); b = [v.co for v in o.data.vertices]
        report[o.name] = len(o.data.polygons); print('MADE', o.name, len(o.data.polygons), 'box', [round(min(c[i] for c in b) * 100, 2) for i in range(3)], [round(max(c[i] for c in b) * 100, 2) for i in range(3)])
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/export/{o.name}.fbx', use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, path_mode='STRIP')
for o in list(bpy.data.objects):
    if o not in made: bpy.data.objects.remove(o)
for o in made: o.hide_viewport = o.hide_render = not o.name.endswith('LOD0')
skin_uv.save(skin, OUT + '/skin.json'); bpy.ops.wm.save_as_mainfile(filepath=OUT + '/levels.blend'); print('BUILT', len(made))

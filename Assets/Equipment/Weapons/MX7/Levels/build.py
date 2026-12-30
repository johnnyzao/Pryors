"""MX7 levels for the game. The approved mesh and UV are read, never changed.
blender -b <Base/final.blend> --python-exit-code 1 -P build.py -- <Levels folder>
L0 Standard, L1 Enhanced, L2 Masterwork: whole gun, _Fixed without magazine and, for L2, its own _Piece.
Slot 0 keeps the approved sheet, so a finish still covers the gun. Slot 1 is the sheet of the new parts."""
import bpy, bmesh, math, os, sys, numpy as np
from mathutils import Vector
OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); sc = bpy.context.scene
sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../../../../.agents/skills/pryors-weapons/scripts')); import skin_uv
NEAR = [True, False, False, False]; ROUND = [28, 16, 10, 6]
# patch: x0, y0 (from the bottom), width, height in pixels of 1024
PATCH = dict(poly=(0, 0, 512, 1024), alu=(512, 0, 512, 512), steel=(512, 512, 256, 256), alloy=(512, 768, 256, 256), poly_e=(768, 512, 64, 512), alu_e=(832, 512, 64, 512), steel_e=(896, 512, 64, 512), hole=(960, 768, 64, 256), alloy_e=(960, 512, 64, 256))
NAMES = list(PATCH); DENS = 34.
def sheet(name, folder, tag):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']
    def tex(k, cs):
        t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{folder}/T_{tag}_{k}.png'); t.image.colorspace_settings.name = cs; return t
    n.links.new(tex('BaseColor', 'sRGB').outputs[0], b.inputs['Base Color']); r = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(tex('ORM', 'Non-Color').outputs[0], r.inputs[0])
    n.links.new(r.outputs[1], b.inputs['Roughness']); n.links.new(r.outputs[2], b.inputs['Metallic'])
    k = n.nodes.new('ShaderNodeNormalMap'); n.links.new(tex('Normal', 'Non-Color').outputs[0], k.inputs[1]); n.links.new(k.outputs[0], b.inputs['Normal']); return m
for m in bpy.data.materials: m.name = 'base_' + m.name
GUN = sheet('M_MX7', OUT + '/../Base/textures', 'MX7'); NEW = sheet('M_MX7_Parts', OUT + '/textures', 'MX7_Parts')
TMP = [bpy.data.materials.new('tmp_' + k) for k in NAMES]

def make(verts, faces, kind, bevel, L, tool=None):
    me = bpy.data.meshes.new('part'); me.from_pydata([tuple(v) for v in verts], [], faces)
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    o = bpy.data.objects.new('part', me); sc.collection.objects.link(o)
    for t in TMP: me.materials.append(t)
    me.polygons.foreach_set('material_index', [NAMES.index(kind)] * len(me.polygons))
    for t in tool or []:   # cut first, so the edges of the openings are turned too
        q = o.modifiers.new('c', 'BOOLEAN'); q.object = t; q.operation = 'DIFFERENCE'; q.solver = 'EXACT'
    if bevel and NEAR[L]:
        q = o.modifiers.new('b', 'BEVEL'); q.width = bevel; q.segments = 1; q.limit_method = 'ANGLE'; q.angle_limit = math.radians(32); q.material = NAMES.index(kind + '_e'); q.harden_normals = False
    bpy.context.view_layer.update(); d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = d
    b = bmesh.new(); b.from_mesh(d); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=.004); bmesh.ops.triangulate(b, faces=b.faces); b.to_mesh(d); b.free()
    for t in tool or []: bpy.data.objects.remove(t)
    while d.uv_layers: d.uv_layers.remove(d.uv_layers[0])   # the cutter brings its own
    uv = d.uv_layers.new(name='UVMap'); V = np.array([v.co[:] for v in d.vertices]); lo, hi = V.min(0), V.max(0); mid = (lo + hi) / 2; long = int(np.argmax(hi - lo))
    for p in d.polygons:
        k = NAMES[p.material_index]; x, y, w, h = PATCH[k]; ax = int(np.argmax(np.abs(p.normal[:])))
        for li in p.loop_indices:
            c = V[d.loops[li].vertex_index] - mid
            if k == 'hole': a = (0, 0)
            elif k.endswith('_e'): a = (sum(c[i] for i in range(3) if i != long) * 2 % 24 - 12, c[long] * DENS)
            else:
                i, j = [i for i in range(3) if i != ax]
                a = (c[i] * DENS, c[j] * DENS)
                if h > w and long == i: a = (a[1], a[0])
            uv.data[li].uv = ((x + w / 2 + max(-w / 2 + 3, min(w / 2 - 3, a[0]))) / 1024, (y + h / 2 + max(-h / 2 + 3, min(h / 2 - 3, a[1]))) / 1024)
    d.materials.clear(); d.materials.append(GUN); d.materials.append(NEW); d.polygons.foreach_set('material_index', [1] * len(d.polygons))
    d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(15 if tool and kind == 'alu' else 50 if bevel and NEAR[L] else 34))
    q = o.modifiers.new('n', 'WEIGHTED_NORMAL'); q.keep_sharp = True; d2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = d2
    return o
def loft(rings, kind, L, bevel=0, caps=True, ring=False, tool=None):
    n = len(rings[0]); R = len(rings); v = [p for r in rings for p in r]
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) % R * n + (j + 1) % n, (i + 1) % R * n + j) for i in range(R if ring else R - 1) for j in range(n)]
    if caps and not ring: f += [tuple(range(n)), tuple(range((R - 1) * n, R * n))]
    return make(v, f, kind, bevel, L, tool)
def turn(prof, z, kind, L, axis='x', at=(0, 0), n=None):
    n = n or ROUND[L]; T = [2 * math.pi * i / n for i in range(n)]
    return loft([[(a, r * math.cos(t), z + r * math.sin(t)) if axis == 'x' else (at[0] + r * math.cos(t), a, at[1] + r * math.sin(t)) for t in T] for a, r in prof], kind, L)
A = 6.5   # line of the barrel
def box(x0, x1, y0, y1, z0, z1, kind, roll=0, lean=0):
    c, s = math.cos(roll), math.sin(roll); P = lambda x, y, z: (x + lean * (z - z0), y * c - (z - A) * s, A + y * s + (z - A) * c)
    return loft([[P(x0, y0, z), P(x1, y0, z), P(x1, y1, z), P(x0, y1, z)] for z in (z0, z1)], kind, 3)
def muzzle(L): # Standard: short flash hider with four open slots
    if L > 1: return [turn([(22.9, 1.05), (23.8, 1.08), (26.75, 1.12), (26.9, .98)], A, 'steel', L), turn([(26.905, .6), (26.92, .01)], A, 'hole', L)]
    n = ROUND[L]; T = [2 * math.pi * i / n for i in range(n)]; p = [(22.9, .62), (22.9, 1.02), (23., 1.1), (23.75, 1.1), (23.85, 1.), (24.05, 1.), (24.15, 1.12), (26.75, 1.12), (26.9, .98), (26.9, .6), (23.6, .6)]
    slots = [box(24.75, 27.4, -.2, .2, A + .45, A + 2, 'steel', math.pi * i / 2 + math.pi / 4) for i in range(4)]
    return [loft([[(x, r * math.cos(t), A + r * math.sin(t)) for t in T] for x, r in p], 'steel', L, ring=True, tool=slots), turn([(23.7, .61), (23.72, .01)], A, 'hole', L)]
def comp(L): # Enhanced: compensator, square to the gun
    def octo(x, w, h0, h1, c): return [(x, -w + c, A - h0), (x, w - c, A - h0), (x, w, A - h0 + c), (x, w, A + h1 - c), (x, w - c, A + h1), (x, -w + c, A + h1), (x, -w, A + h1 - c), (x, -w, A - h0 + c)]
    tool = [turn([(24.9, .56), (30, .56)], A, 'hole', L)] + [box(x, x + .52, -1, 1, A + .62, A + 2.4, 'alu', 0, .28) for x in (25., 26.1, 27.2)] + [box(x, x + .52, -2.2, 2.2, A - .38, A + .62, 'alu', 0, .28) for x in (25., 26.1, 27.2)] if L < 2 else None
    q = [loft([octo(24.3, 1.62, 1.62, 1.62, .5), octo(28.6, 1.62, 1.62, 1.62, .5), octo(29.35, 1.3, 1.45, 1., .42)], 'alu', L, .07, tool=tool)]
    if L > 1: q.append(turn([(29.36, .56), (29.37, .01)], A, 'hole', L))
    if L == 2: # the ports stay as dark faces
        for x in (25., 26.1, 27.2):
            q.append(loft([[(x, -1, z), (x + .52, -1, z), (x + .52, 1, z), (x, 1, z)] for z in (A + 1.5, A + 1.64)], 'hole', L)); q.append(loft([[(x, y, A - .38), (x + .52, y, A - .38), (x + .8, y, A + .62), (x + .28, y, A + .62)] for y in (-1.64, 1.64)], 'hole', L))
    return q
GL = [(-3.42, 0.), (-3.4, .75), (-3.2, 1.3), (-2.8, 1.7), (-2.35, 1.93), (-1.95, 1.98), (1.9, 1.98), (2.5, 1.8), (3.05, 1.42), (3.42, .88), (3.6, .35)]
def lip(z, d, L):
    h = [(x + (.3 if x > 3 and d > 0 else .16 if x > 2 and d > 0 else 0) + math.copysign(min(d, d * abs(x - .1) / 2.4), x - .1) + (-6 - z) * .15, y + (d + (.1 if x > 2 and d > 0 else 0) if y > .7 else d * y / .7)) for x, y in GL]
    if L > 1: h = [h[i] for i in ((0, 2, 4, 6, 8, 10) if L == 2 else (0, 3, 6, 9))]
    return [(x, y, z + (.06 * (x - .1) if z < -6.2 else 0)) for x, y in [(x, -y) for x, y in h] + [(x, y) for x, y in h[:0:-1]]]
def well(L): # Masterwork: wide mouth under the grip
    R = [(-5.86, .03), (-5.86, .15), (-6.3, .16), (-6.42, .24), (-7.25, .5), (-7.55, .5), (-7.55, .3), (-6.6, -.02), (-6.3, -.28), (-5.95, -.28)]
    return [loft([lip(z, d, L) for z, d in (R if L < 2 else [R[i] for i in (1, 3, 5, 6, 8)])], 'alu', L, .06, ring=True)]
# The drum is the one of the VX-9 (VX9/Levels/build.py), K times its size. Neck, colours and wear are of the MX7.
K, AXIS = .92, (1.42, -13.45, math.radians(8))
def on(a, y, u): x, z, g = AXIS; return (x + K * (a * math.cos(g) - u * math.sin(g)), K * y, z + K * (a * math.sin(g) + u * math.cos(g)))
def disc(prof, kind, L, n, bevel=0): return loft([[on(a, r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)] for a, r in prof], kind, L, bevel)
def wrap(o): # the round side is unrolled in one strip: no seam between flat projections, so the edge stays clean
    d = o.data; x, z, g = AXIS; uv = d.uv_layers[0].data; X, Y, W, H = PATCH['poly']
    for p in d.polygons:
        c = [(( v.co.x - x) * math.cos(g) + (v.co.z - z) * math.sin(g), v.co.y, -(v.co.x - x) * math.sin(g) + (v.co.z - z) * math.cos(g)) for v in (d.vertices[i] for i in p.vertices)]
        if abs(p.normal.x * math.cos(g) + p.normal.z * math.sin(g)) > .95: continue
        t = [math.atan2(q[2], q[1]) for q in c]; t = [q + 2 * math.pi if max(t) - min(t) > math.pi and q < 0 else q for q in t]
        for l, q, a in zip(p.loop_indices, c, t):
            v = q[0] + math.copysign(4.66 * K - math.hypot(q[1], q[2]), q[0]); uv[l].uv = ((X + W / 2 + v * DENS) / 1024, (Y + 24 + (a + math.pi) / (3 * math.pi) * (H - 48)) / 1024)
    return o
def magazine(L):
    n = [44, 26, 16, 10][L]; band = lambda a: [(a - .2, 4.5), (a - .16, 4.66), (a + .16, 4.66), (a + .2, 4.5)]
    def neck(P, h, w):   # chamfered outline of the neck, with the shallow channel
        l = 2 * h; H = [(0, w - .4), (.4, w), (l * .62 - .1, w), (l * .62, w - .13), (l * .8, w - .13), (l * .8 + .1, w), (l - .75, w), (l, w - .71)] if L < 2 else [(0, w - .4), (.4, w), (l - .75, w), (l, w - .71)]
        return [P(a - h, -y) for a, y in H] + [P(a - h, y) for a, y in H[::-1]]
    z = -8.05; r, f = -.6 + (z + 16.2) * -.1615, 2.93 + (z + 8) * -.1625   # rear and front lines of the approved magazine
    S = [(4.35, 2.72, 2.42), (3.8, 2.68, 2.8), (3.2, 2.64, 3.28), (2.6, 2.6, 3.62)]
    q = [loft([neck(lambda a, y: ((r + f) / 2 + a, y, z), (f - r) / 2 + .04, 2.06)] + [neck(lambda a, y, u=u: on(a, y, u), h, w) for u, h, w in (S if L < 3 else S[::3])], 'poly', L, .06)]
    shell = [(-2.85, 3.2), (-3.05, 3.3), (-3.05, 4.), (-2.75, 4.45), (-2.5, 4.5)] + band(-2.2) + band(2.2) + [(2.5, 4.5), (2.75, 4.45), (3.05, 4.), (3.05, 3.3), (3., 3.2)] if L < 2 else [(-3.05, 4.1), (-2.6, 4.6), (2.6, 4.6), (3.05, 4.1)]
    q.append(disc([x for i, x in enumerate(shell) if i == 0 or x != shell[i - 1]], 'poly', L, n)); wrap(q[-1])
    if L < 3:
        q.append(disc([(-.18, 4.4), (-.18, 4.66), (.18, 4.66), (.18, 4.4)] if L < 2 else [(-.18, 4.4), (-.18, 4.7), (.18, 4.7), (.18, 4.4)], 'alloy', L, n, .05))
        m = n if L < 2 else 12; R = [(3., 3.75), (3.22, 3.7), (3.22, 3.2), (3., 3.15)]
        q.append(loft([[on(a, r * math.cos(2 * math.pi * i / m), r * math.sin(2 * math.pi * i / m)) for i in range(m)] for a, r in R], 'alloy', L, .05, caps=False))
        q.append(disc([(3., 1.5), (3.35, 1.4), (3.35, .75), (3.15, .7)], 'steel', L, [28, 18, 10][L], .05))
    if L < 2:
        for i in range(8):
            t = 2 * math.pi * i / 8 + .39; c, d = math.cos(t), math.sin(t)
            q.append(loft([[on(a, r * c - k * d, r * d + k * c) for r, k in ((1.75, -.16), (3.05, -.26), (3.05, .26), (1.75, .16))] for a in (3., 3.16)], 'poly', L, .04))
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
        w = v[root == c]; lo, hi = w.min(0), w.max(0)
        kind[c] = 'crown' if lo[0] > 23.35 and hi[0] < 24.45 else 'can' if lo[0] > 24.3 else 'holo' if lo[0] > -6.25 and hi[0] < 2.6 and lo[2] > 10.75 and hi[2] > 12 else \
            'peep' if lo[0] > -9.2 and hi[0] < -8.3 and lo[2] > 12.3 and hi[2] > 13 else 'blade' if lo[0] > 16.45 and hi[0] < 16.85 and lo[2] > 11.8 and hi[2] > 12.38 and hi[1] < .15 else 'guard' if lo[0] > 15.35 and hi[0] < 17.45 and lo[2] > 10.95 and hi[2] > 12.6 else 'gun'
    return [kind[root[q.vertices[0]]] for q in me.polygons]
def cut(src): # the approved top of the magazine
    o, b = keep(src, [True] * len(src.data.polygons)); bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, -.082), plane_no=(0, 0, 1), clear_inner=True); bmesh.ops.triangulate(b, faces=b.faces); return finish(o, b)
def raise_sight(o, n): # folded irons up, with the factors of MakeMX7Iron in PryorsIronView.cpp
    for q in o.data.vertices:
        c = q.co * 100
        if n == 'peep': c.z = 12.4 + (c.z - 12.4) * 1.6; c.y *= 1.6
        if n == 'blade': c.z = 11.85 + (c.z - 11.85) * 2.12
        if n == 'guard': c.z = 11 + (c.z - 11) * 1.54; c.y = math.copysign(.48 + .72 * (abs(c.y) - .2), c.y)
        q.co = c / 100
    return o

def join(objs, name):
    c = []
    for o in objs:
        q = o.copy(); q.data = o.data.copy(); sc.collection.objects.link(q); c.append(q)
    bpy.ops.object.select_all(action='DESELECT')
    for o in c: o.hide_viewport = o.hide_render = False; o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = c[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name
    assert [m.name for m in o.data.materials] == ['M_MX7', 'M_MX7_Parts'], (name, [m.name for m in o.data.materials]); assert [u.name for u in o.data.uv_layers] == ['UVMap', 'Skin'], (name, [u.name for u in o.data.uv_layers]); return o
report, made, skin = {}, [], None
for L in range(4):
    body, mag = bpy.data.objects[f'MX7_body_L{L}'], bpy.data.objects[f'MX7_mag_L{L}']; k = split(body); names = ('gun', 'crown', 'can', 'holo', 'peep', 'blade', 'guard'); print('SPLIT', L, {x: k.count(x) for x in names})
    irons = [x for x in names[4:] if x in k]; own = {x: finish(*keep(body, [y == x for y in k])) for x in names if x in k}; up = [raise_sight(finish(*keep(body, [y == x for y in k])), x) for x in irons]
    straight = finish(*keep(mag, [True] * len(mag.data.polygons))); flat = [own[x] for x in irons]
    small = {n: fn(L) for n, fn in (('muzzle', muzzle), ('comp', comp), ('well', well), ('drum', magazine))}
    for q in small.values():
        for o in q: o.data.transform(__import__('mathutils').Matrix.Scale(.01, 4))
    skin = skin or skin_uv.plan(small)   # the second UV, for skins: LOD0 decides, the others follow
    for n, q in small.items():
        for o in q: skin_uv.apply(o, skin, n)
    drum = [cut(mag)] + small['drum']; full = [own['gun'], own['crown'], own['holo']] + flat
    fixed = [[own['gun']] + up + small['muzzle'], full + small['comp'], full + [own['can']] + small['well']]
    for o in {id(o): o for q in fixed + [drum, [straight]] for o in q}.values():
        o.data.uv_layers[0].name = 'UVMap'
        if 'Skin' not in o.data.uv_layers: skin_uv.empty(o)
    want = {}
    for i in range(3): want[f'_L{i}'] = fixed[i] + ([straight] if i < 2 else drum); want[f'_L{i}_Fixed'] = fixed[i]
    want['_L2_Piece'] = drum
    for s, q in want.items():
        o = join(q, f'SM_MX7{s}_LOD{L}'); made.append(o); b = [v.co for v in o.data.vertices]
        report[o.name] = len(o.data.polygons); print('MADE', o.name, len(o.data.polygons), 'box', [round(min(c[i] for c in b) * 100, 2) for i in range(3)], [round(max(c[i] for c in b) * 100, 2) for i in range(3)])
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/export/{o.name}.fbx', use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, path_mode='STRIP')
for o in list(bpy.data.objects):
    if o not in made: bpy.data.objects.remove(o)
for o in made: o.hide_viewport = o.hide_render = not o.name.endswith('LOD0')
skin_uv.save(skin, OUT + '/skin.json'); bpy.ops.wm.save_as_mainfile(filepath=OUT + '/levels.blend'); print('BUILT', len(made))

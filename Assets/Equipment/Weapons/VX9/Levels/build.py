"""VX-9 levels for the game. The approved mesh and UV are read, never changed.
blender -b <Base/final.blend> --python-exit-code 1 -P build.py -- <Levels folder>
L0 Standard, L1 Enhanced, L2 Masterwork: whole gun, _Fixed without magazine and, for L2, its own _Piece.
Slot 0 keeps the approved sheet, so a finish still covers the gun. Slot 1 is the sheet of the new parts."""
import bpy, bmesh, math, os, sys, numpy as np
from mathutils import Vector
OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); sc = bpy.context.scene
sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../../../../.agents/skills/pryors-weapons/scripts')); import skin_uv
NEAR = [True, False, False, False]; ROUND = [28, 16, 10, 6]
# patch: x0, y0 (from the bottom), width, height in pixels of 1024
PATCH = dict(poly=(0, 0, 512, 1024), alu=(512, 0, 512, 512), steel=(512, 512, 256, 512), poly_e=(768, 512, 64, 512), alu_e=(832, 512, 64, 512), steel_e=(896, 512, 64, 512), hole=(960, 768, 64, 256), dot=(960, 512, 64, 256))
NAMES = list(PATCH); DENS = 34.
def sheet(name, folder, tag):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']
    def tex(k, cs):
        t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{folder}/T_{tag}_{k}.png'); t.image.colorspace_settings.name = cs; return t
    n.links.new(tex('BaseColor', 'sRGB').outputs[0], b.inputs['Base Color']); r = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(tex('ORM', 'Non-Color').outputs[0], r.inputs[0])
    n.links.new(r.outputs[1], b.inputs['Roughness']); n.links.new(r.outputs[2], b.inputs['Metallic'])
    k = n.nodes.new('ShaderNodeNormalMap'); n.links.new(tex('Normal', 'Non-Color').outputs[0], k.inputs[1]); n.links.new(k.outputs[0], b.inputs['Normal']); return m
for m in bpy.data.materials: m.name = 'base_' + m.name
GUN = sheet('M_VX9', OUT + '/../Base/textures', 'VX9'); NEW = sheet('M_VX9_Parts', OUT + '/textures', 'VX9_Parts')
TMP = [bpy.data.materials.new('tmp_' + k) for k in NAMES]

def make(verts, faces, kind, bevel, L, tool=None):
    me = bpy.data.meshes.new('part'); me.from_pydata([tuple(v) for v in verts], [], faces)
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    o = bpy.data.objects.new('part', me); sc.collection.objects.link(o)
    for t in TMP: me.materials.append(t)
    me.polygons.foreach_set('material_index', [NAMES.index(kind)] * len(me.polygons))
    if bevel and NEAR[L]:
        q = o.modifiers.new('b', 'BEVEL'); q.width = bevel; q.segments = 1; q.limit_method = 'ANGLE'; q.angle_limit = math.radians(32); q.material = NAMES.index(kind + '_e'); q.harden_normals = False
    if tool:
        q = o.modifiers.new('c', 'BOOLEAN'); q.object = tool; q.operation = 'DIFFERENCE'; q.solver = 'EXACT'
    bpy.context.view_layer.update(); d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = d
    b = bmesh.new(); b.from_mesh(d); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=.004); bmesh.ops.triangulate(b, faces=b.faces); b.to_mesh(d); b.free()
    if tool: bpy.data.objects.remove(tool)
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
    d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(50 if bevel and NEAR[L] else 34))
    q = o.modifiers.new('n', 'WEIGHTED_NORMAL'); q.keep_sharp = True; d2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = d2
    return o
def loft(rings, kind, L, bevel=0, caps=True, ring=False, tool=None):
    n = len(rings[0]); R = len(rings); v = [p for r in rings for p in r]
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) % R * n + (j + 1) % n, (i + 1) % R * n + j) for i in range(R if ring else R - 1) for j in range(n)]
    if caps and not ring: f += [tuple(range(n)), tuple(range((R - 1) * n, R * n))]
    return make(v, f, kind, bevel, L, tool)
def plate(prof, y0, y1, kind, L, bevel=0, tool=None): return loft([[(x, y0, z) for x, z in prof], [(x, y1, z) for x, z in prof]], kind, L, bevel, tool=tool)
def turn(prof, z, kind, L, axis='x', at=(0, 0), n=None):
    n = n or ROUND[L]; T = [2 * math.pi * i / n for i in range(n)]
    return loft([[(a, r * math.cos(t), z + r * math.sin(t)) if axis == 'x' else (at[0] + r * math.cos(t), a, at[1] + r * math.sin(t)) for t in T] for a, r in prof], kind, L)
def sec(r, f, w, c=.5):
    r, f = Vector((r[0], 0, r[1])), Vector((f[0], 0, f[1])); l = (f - r).length; e = (f - r) / l
    return [tuple(r + e * a + Vector((0, y, 0))) for a, y in ((0, -w + c), (0, w - c), (c, w), (l - c, w), (l, w - c), (l, -w + c), (l - c, -w), (c, -w))]

def muzzle(L):
    p = [(44.55, .95), (44.6, 1.2), (45., 1.28), (45.15, 1.16), (45.3, 1.28), (48.1, 1.28), (48.3, 1.12), (48.3, .6), (46.5, .6)] if L < 2 else [(44.55, 1.2), (48.1, 1.28), (48.3, 1.12), (48.3, .5)]
    q = [turn(p, 10.88, 'steel', L), turn([(48.0, .62), (48.02, .01)], 10.88, 'hole', L)]
    if L < 2:
        for i in range(6): # ports, a dark face just over the round body
            t = 2 * math.pi * i / 6; c, s = math.cos(t), math.sin(t); r = 1.292
            q.append(loft([[(x, r * c - y * s, 10.88 + r * s + y * c) for x, y in ((45.95, -.19), (47.65, -.19), (47.65, .19), (45.95, .19))], [(x, 1.2 * c - y * s, 10.88 + 1.2 * s + y * c) for x, y in ((45.95, -.19), (47.65, -.19), (47.65, .19), (45.95, .19))]], 'hole', L))
    return q
def optic(L):
    B = .14 if L == 0 else 0
    q = [plate([(8.6, 13.55), (14.2, 13.55), (14.2, 14.75), (13.6, 15.35), (9.2, 15.35), (8.6, 14.75)], -1.45, 1.45, 'alu', L, B)]
    w = [(-1.28, 16.35), (1.28, 16.35), (1.3, 18.25), (.95, 18.75), (-.95, 18.75), (-1.3, 18.25)]
    tool = loft([[(x, y, z) for y, z in w] for x in (5, 18)], 'hole', 3) if L < 3 else None
    q.append(plate([(9., 15.25), (13.9, 15.25), (13.9, 16.1), (13.45, 18.85), (12.95, 19.25), (11.3, 19.25), (10.75, 18.9), (10.1, 16.7), (9., 16.2)] if L < 3 else [(9., 15.25), (13.9, 15.25), (13.45, 19.1), (11., 19.1), (9., 16.2)], -1.72, 1.72, 'alu', L, .2 if L == 0 else 0, tool))
    if L < 3: q.append(plate([(9.7, 13.35), (13.1, 13.35), (13.1, 14.3), (9.7, 14.3)], -1.95, -1.4, 'steel', L, .1))
    if L < 2:
        q += [turn([(-1.9, .36), (-2.2, .36), (-2.2, .01)], 0, 'steel', L, 'y', (x, 13.85), 14 - 6 * L) for x in (10.5, 12.3)]
        q.append(turn([(-1.6, .62), (-2.12, .62), (-2.2, .54), (-2.2, .01)], 0, 'steel', L, 'y', (12.6, 16.6), 20 - 8 * L))
        q.append(plate([(9.5, 15.65), (11.4, 15.65), (11.4, 16.15), (9.5, 16.15)], -1.82, -1.6, 'steel', L, .05))
        n = 10; o = make([(12.45, .075 * math.cos(2 * math.pi * i / n), 17.7 + .075 * math.sin(2 * math.pi * i / n)) for i in range(n)], [tuple(range(n))], 'dot', 0, L)
        if o.data.polygons[0].normal.x > 0: o.data.flip_normals()
        q.append(o)
    return q
def well(L): # a closed collar, so the inside is clean
    o = [sec((9.72, 4.6), (16.8, 5.5), 2.62), sec((9.5, 3.9), (16.95, 4.85), 2.99), sec((8.95, 1.95), (17.25, 3.4), 3.1), sec((8.9, 1.45), (17.27, 2.9), 3.1)]   # clears the lip of the receiver, 2.93 wide
    i = [sec((9.5, 1.5), (16.65, 2.9), 2.5, .4), sec((10.1, 3.2), (16.3, 4.2), 1.86, .3), sec((10.1, 4.6), (16.5, 5.3), 1.86, .3)]
    return [loft(o + i, 'alu', L, .1, ring=True)] if L < 2 else [loft([o[0], o[1], o[3], i[0], i[2]], 'alu', L, ring=True)]
def section(r, f, w, L): # chamfered outline of the neck between its rear and front points, with the shallow channel
    r, f = Vector(r), Vector(f); l = (f - r).length; e = (f - r) / l
    h = [(0, w - .4), (.4, w), (l * .62 - .1, w), (l * .62, w - .13), (l * .8, w - .13), (l * .8 + .1, w), (l - .75, w), (l, w - .71)] if L < 2 else [(0, w - .4), (.4, w), (l - .75, w), (l, w - .71)]
    return [tuple(r + e * a + Vector((0, y, 0))) for a, y in h] + [tuple(r + e * a + Vector((0, -y, 0))) for a, y in h[::-1]]
def tower(z, L): # at rear height z, on the lines of the approved magazine
    f = z + .47 + (-1.62 - z) * .033; return section((9.79 + (z + 1.62) * .16, 0, z), (15.27 + (f + 1.15) * .18, 0, f), 1.78, L)
AXIS = (12.5, -7.7, math.radians(3))   # drum: centre x, z and lean; it turns round the line of the barrel
def on(a, y, u): x, z, g = AXIS; return (x + a * math.cos(g) - u * math.sin(g), y, z + a * math.sin(g) + u * math.cos(g))
def disc(prof, kind, L, n, bevel=0): return loft([[on(a, r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)] for a, r in prof], kind, L, bevel)
def wrap(o): # the round side is unrolled in one strip: no seam between flat projections, so the edge stays clean
    d = o.data; x, z, g = AXIS; uv = d.uv_layers[0].data; X, Y, W, H = PATCH['poly']
    for p in d.polygons:
        c = [(( v.co.x - x) * math.cos(g) + (v.co.z - z) * math.sin(g), v.co.y, -(v.co.x - x) * math.sin(g) + (v.co.z - z) * math.cos(g)) for v in (d.vertices[i] for i in p.vertices)]
        if abs(p.normal.x * math.cos(g) + p.normal.z * math.sin(g)) > .95: continue
        t = [math.atan2(q[2], q[1]) for q in c]; t = [q + 2 * math.pi if max(t) - min(t) > math.pi and q < 0 else q for q in t]
        for l, q, a in zip(p.loop_indices, c, t):
            v = q[0] + math.copysign(4.66 - math.hypot(q[1], q[2]), q[0]); uv[l].uv = ((X + W / 2 + v * DENS) / 1024, (Y + 24 + (a + math.pi) / (3 * math.pi) * (H - 48)) / 1024)
    return o
def magazine(L):
    n = [44, 26, 16, 10][L]; band = lambda a: [(a - .2, 4.5), (a - .16, 4.66), (a + .16, 4.66), (a + .2, 4.5)]
    # the neck opens over the drum and dies inside its round side, so both read as one piece
    S = [(5.0, 2.74, 1.84), (4.5, 2.72, 2.15), (3.8, 2.68, 2.8), (3.2, 2.64, 3.28), (2.6, 2.6, 3.62)]
    q = [loft([tower(-1.05, L), tower(-2.1, L)] + [section(on(-h, 0, u), on(h, 0, u), w, L) for u, h, w in (S if L < 2 else S[1::3] if L == 3 else S[1::1])], 'poly', L, .07)]
    shell = [(-2.85, 3.2), (-3.05, 3.3), (-3.05, 4.), (-2.75, 4.45), (-2.5, 4.5)] + band(-2.2) + band(2.2) + [(2.5, 4.5), (2.75, 4.45), (3.05, 4.), (3.05, 3.3), (3., 3.2)] if L < 2 else [(-3.05, 4.1), (-2.6, 4.6), (2.6, 4.6), (3.05, 4.1)]
    q.append(disc([x for i, x in enumerate(shell) if i == 0 or x != shell[i - 1]], 'poly', L, n)); wrap(q[-1])
    if L < 3:
        q.append(disc([(-.18, 4.4), (-.18, 4.66), (.18, 4.66), (.18, 4.4)] if L < 2 else [(-.18, 4.4), (-.18, 4.7), (.18, 4.7), (.18, 4.4)], 'alu', L, n, .05))
        m = n if L < 2 else 12; R = [(3., 3.75), (3.22, 3.7), (3.22, 3.2), (3., 3.15)]
        q.append(loft([[on(a, r * math.cos(2 * math.pi * i / m), r * math.sin(2 * math.pi * i / m)) for i in range(m)] for a, r in R], 'alu', L, .05, caps=False))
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
        w = v[root == c]; lo, hi = w.min(0), w.max(0); kind[c] = 'can' if lo[0] > 44.9 else 'stop' if abs(lo[0] - 21.4) < .02 and abs(hi[0] - 31.85) < .02 else 'gun'
    return [kind[root[q.vertices[0]]] for q in me.polygons]
def neck(src): # the approved top of the magazine, cut above its sleeve
    o, b = keep(src, [True] * len(src.data.polygons)); co = Vector((.12, 0, -.0095)); no = Vector((-.0835, 0, 1)).normalized()
    bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=co, plane_no=no, clear_inner=True); bmesh.ops.triangulate(b, faces=b.faces); return finish(o, b)

def join(objs, name):
    c = []
    for o in objs:
        q = o.copy(); q.data = o.data.copy(); sc.collection.objects.link(q); c.append(q)
    bpy.ops.object.select_all(action='DESELECT')
    for o in c: o.hide_viewport = o.hide_render = False; o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = c[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name
    assert [m.name for m in o.data.materials] == ['M_VX9', 'M_VX9_Parts'], (name, [m.name for m in o.data.materials]); assert [u.name for u in o.data.uv_layers] == ['UVMap', 'Skin'], (name, [u.name for u in o.data.uv_layers]); return o
report, made, skin = {}, [], None
for L in range(4):
    body, mag = bpy.data.objects[f'VX9_body_L{L}'], bpy.data.objects[f'VX9_mag_L{L}']; k = split(body); print('SPLIT', L, {x: k.count(x) for x in ('gun', 'stop', 'can')})
    own = {x: finish(*keep(body, [y == x for y in k])) for x in ('gun', 'stop', 'can')}; straight = finish(*keep(mag, [True] * len(mag.data.polygons)))
    small = {n: fn(L) for n, fn in (('muzzle', muzzle), ('optic', optic), ('well', well), ('drum', magazine))}
    for q in small.values():
        for o in q: o.data.transform(__import__('mathutils').Matrix.Scale(.01, 4))
    skin = skin or skin_uv.plan(small)   # the second UV, for skins: LOD0 decides, the others follow
    for n, q in small.items():
        for o in q: skin_uv.apply(o, skin, n)
    drum = [neck(mag)] + small['drum']
    fixed = [[own['gun']] + small['muzzle'], [own['gun'], own['stop']] + small['muzzle'] + small['optic'], [own['gun'], own['stop'], own['can']] + small['optic'] + small['well']]
    for o in {id(o): o for q in fixed + [drum, [straight]] for o in q}.values():
        o.data.uv_layers[0].name = 'UVMap'
        if 'Skin' not in o.data.uv_layers: skin_uv.empty(o)
    want = {}
    for i in range(3): want[f'_L{i}'] = fixed[i] + ([straight] if i < 2 else drum); want[f'_L{i}_Fixed'] = fixed[i]
    want['_L2_Piece'] = drum
    for s, q in want.items():
        o = join(q, f'SM_VX9{s}_LOD{L}'); made.append(o); b = [v.co for v in o.data.vertices]
        report[o.name] = len(o.data.polygons); print('MADE', o.name, len(o.data.polygons), 'box', [round(min(c[i] for c in b) * 100, 2) for i in range(3)], [round(max(c[i] for c in b) * 100, 2) for i in range(3)])
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/export/{o.name}.fbx', use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, path_mode='STRIP')
for o in list(bpy.data.objects):
    if o not in made: bpy.data.objects.remove(o)
for o in made: o.hide_viewport = o.hide_render = not o.name.endswith('LOD0')
skin_uv.save(skin, OUT + '/skin.json'); bpy.ops.wm.save_as_mainfile(filepath=OUT + '/levels.blend'); print('BUILT', len(made))

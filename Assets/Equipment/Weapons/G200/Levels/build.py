"""G-200 levels for the game. The frozen arrays and sheets of Base are read, never changed.
blender -b --factory-startup --python-exit-code 1 -P build.py -- <this folder> <Base folder>
L0 Standard, L1 Enhanced, L2 Masterwork: whole gun, _Fixed without the box and, for L2, its own _Piece.
Slot 0 keeps the approved sheet, so a finish still covers the gun. Slot 1 is the sheet of the new parts."""
import bpy, bmesh, math, os, sys, numpy as np
from mathutils import Matrix
H = os.path.dirname(os.path.abspath(__file__))
while not os.path.isdir(H + '/.agents'): H = os.path.dirname(H)
sys.path.insert(0, H + '/.agents/skills/pryors-weapons/scripts'); import skin_uv
OUT, BASE = map(os.path.abspath, sys.argv[sys.argv.index('--') + 1:][:2]); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
NEAR = [True, False, False, False]; ROUND = [32, 20, 12, 8]; AX, SHORT = 11.136, 6.6   # axis of the barrel, and how much shorter Standard and Enhanced are
# patch: x0, y0 (from the bottom), width, height in pixels of 1024
PATCH = dict(olive=(0, 0, 704, 640), park=(0, 640, 704, 384), steel=(704, 0, 128, 1024), olive_e=(832, 0, 64, 1024), park_e=(896, 0, 64, 512), steel_e=(896, 512, 64, 512), hole=(960, 0, 64, 1024))
NAMES = list(PATCH); DENS = 34.
def sheet(name, folder, tag):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']
    def tex(k, cs):
        t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{folder}/T_{tag}_{k}.png'); t.image.colorspace_settings.name = cs; return t
    n.links.new(tex('BaseColor', 'sRGB').outputs[0], b.inputs['Base Color']); r = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(tex('ORM', 'Non-Color').outputs[0], r.inputs[0])
    n.links.new(r.outputs[1], b.inputs['Roughness']); n.links.new(r.outputs[2], b.inputs['Metallic'])
    k = n.nodes.new('ShaderNodeNormalMap'); n.links.new(tex('Normal', 'Non-Color').outputs[0], k.inputs[1]); n.links.new(k.outputs[0], b.inputs['Normal']); return m
GUN = sheet('M_G200', BASE + '/textures', 'G200'); NEW = sheet('M_G200_Parts', OUT + '/textures', 'G200_Parts')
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
            if k == 'hole': a = (0, 0)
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
def turn(prof, z, kind, L, axis='x', at=(0, 0), n=None, ring=False, tool=None):
    n = n or ROUND[L]; T = [2 * math.pi * i / n for i in range(n)]
    return loft([[(a, r * math.cos(t), z + r * math.sin(t)) if axis == 'x' else (at[0] + r * math.cos(t), a, at[1] + r * math.sin(t)) for t in T] for a, r in prof], kind, L, ring=ring, tool=tool)
def rr(x0, x1, z0, z1, r, k):  # rounded outline, k steps in each corner
    q = []
    for cx, cz, a in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)): q += [(cx + r * math.cos(math.radians(a + 90 * i / k)), cz + r * math.sin(math.radians(a + 90 * i / k))) for i in range(k + 1)]
    return q
def sides(prof, y0, y1, kind, L, bevel=0): return [plate(prof, s * y0, s * y1, kind, L, bevel) for s in (-1, 1)]
def pins(x, z, y, r, h, kind, L): return [turn([(s * (y - .2), r), (s * (y + h * .7), r), (s * (y + h), r * .8)], 0, kind, L, 'y', (x, z), [16, 8][L]) for s in (-1, 1)]
def muzzle(L):  # Standard: a plain crowned end
    E = 70 - SHORT; p = [(E - 1.7, 1.36), (E - 1.65, 1.56), (E - .1, 1.56), (E + .12, 1.42), (E + .12, .72), (E - .3, .66)] if L < 2 else [(E - 1.7, 1.56), (E + .12, 1.5)]
    return [turn(p, AX, 'steel', L)] + ([turn([(E - .28, .7), (E - .26, .01)], AX, 'hole', L)] if L < 2 else [turn([(E + .13, .7), (E + .14, .01)], AX, 'hole', L)] if L == 2 else [])
def shield(L):  # Masterwork, range: the whole barrel under a vented jacket
    H = [(math.pi / 6 + a * math.pi / 3, 60.9 + i * 1.85) for a in range(6) for i in range(4)]
    def patch(t, x, r0, r1, k, f=1.): return [[(a, AX and h * math.cos(t) - c * math.sin(t), AX + h * math.sin(t) + c * math.cos(t)) for a, c in rr(x - .62 * f, x + .62 * f, -.42 * f, .42 * f, .41 * f, k)] for h in (r0, r1)]
    if L == 0:
        cut = [loft(patch(t, x, 1.6, 3., 2), 'hole', 1) for t, x in H]; bpy.ops.object.select_all(action='DESELECT')
        for o in cut: o.select_set(True)
        bpy.context.view_layer.objects.active = cut[0]; bpy.ops.object.join(); tool = bpy.context.object
        q = [turn([(59.6, 2.22), (67.9, 2.22), (67.9, 1.98), (59.6, 1.98)], AX, 'park', L, n=30, ring=True, tool=tool)]
    else:
        q = [turn([(59.6, 2.22), (67.9, 2.22)], AX, 'park', L)]
        if L == 1: q += [loft(patch(t, x, 2.0, 2.23, 2), 'hole', L) for t, x in H]
        if L == 2: q += [loft([[(x, h * math.cos(t) - c * math.sin(t), AX + h * math.sin(t) + c * math.cos(t)) for x, c in ((60.3, -.3), (67.1, -.3), (67.1, .3), (60.3, .3))] for h in (2., 2.16)], 'hole', L) for t in (math.pi / 6 + a * math.pi / 3 for a in range(6))]
    for a, b in ((59., 60.), (67.45, 68.5)): q.append(turn([(a, 1.3), (a, 2.12), (a + .12, 2.36), (b - .12, 2.36), (b, 2.12), (b, 1.3)] if L < 2 else [(a, 2.36), (b, 2.36)], AX, 'steel', L, n=30 if L == 0 else None)) if L < 3 else None
    if L < 2: q += sides(rr(59.1, 59.9, AX - .45, AX + .45, .3, [3, 1][L]), 2.2, 2.62, 'steel', L)
    return q
def box(L):  # Masterwork, reload: a pressed steel box of the same size, with one lever on the approved rail
    k = [3, 2, 1, 1][L]; B = .1 if L == 0 else 0
    R = [(-9.9, 15.1, 32.7, 4.6, 1.), (-9.55, 14.35, 33.45, 5.3, 1.2), (-9.2, 14.2, 33.6, 5.45, 1.25), (4.4, 14.2, 33.6, 5.45, 1.25), (4.42, 13.9, 33.85, 5.75, 1.35), (6.7, 13.9, 33.85, 5.75, 1.35)]
    R = R if L < 2 else [R[0], R[2]] + R[3:] if L == 2 else [R[1], R[5]]
    q = [loft([[(x, y, z) for x, y in rr(x0, x1, -w, w, r, k)] for z, x0, x1, w, r in R], 'olive', L)]
    if L == 3: return q
    for z in (-7.4, -4.7, -2., .7): q += sides(rr(15.9, 31.9, z - .55, z + .55, .54, [3, 2, 1][L]), 5.3, 5.68, 'olive', L, B)
    q += sides(rr(21.9, 25.9, -1.3, 5.6, .5, [3, 1, 1][L]), 5.6, 5.92, 'steel', L, B)
    lever = [(17.3, 7.), (17.6, 7.65), (18.3, 7.95), (19.1, 7.85), (19.8, 7.6), (27.4, 7.6), (28.3, 7.35), (29.3, 6.55), (29.1, 6.15), (28.4, 6.1), (27.2, 6.75), (19.6, 6.75), (18.5, 6.3), (17.7, 6.45)]
    q += sides(lever if L < 2 else [(17.3, 7.), (18.3, 7.95), (19.8, 7.6), (27.4, 7.6), (29.3, 6.55), (28.4, 6.1), (27.2, 6.75), (18.5, 6.3)], 6., 6.42, 'steel', L, B)
    if L < 2:
        q += sides(rr(22.5, 25.3, -.7, 1.1, .35, [3, 1][L]), 5.85, 6.15, 'park', L, B) + pins(18.45, 7.12, 6.4, .4, .22, 'park', L)
        for x in (22.6, 25.2): q += pins(x, 4.7, 5.9, .3, .16, 'steel', L)
    return q
D = np.load(BASE + '/levels.npz', allow_pickle=True)
def own(L, pick, back=False):  # approved faces, whole parts, same UV and corner normals
    P, U, N = D[f'p{L}'], D[f'uv{L}'], D[f'n{L}']; m = np.array([pick(str(c).split('/')[0]) for c in D[f'chart{L}']]); v = P[m].reshape(-1, 3).copy()
    if back: v[v[:, 0] > 61.5, 0] -= SHORT
    d = bpy.data.meshes.new('own'); d.from_pydata((v * .01).tolist(), [], np.arange(len(v)).reshape(-1, 3).tolist()); d.uv_layers.new(name='UVMap').data.foreach_set('uv', U[m].reshape(-1))
    d.materials.append(GUN); d.materials.append(NEW); d.polygons.foreach_set('use_smooth', [True] * len(d.polygons)); d.normals_split_custom_set(N[m].reshape(-1, 3).tolist())
    o = bpy.data.objects.new('own', d); sc.collection.objects.link(o); return o
BRAKE = ('tip', 'endcap', 'crown2', 'crown3'); JOIN = ('binding', 'bagRear', 'bagFront'); BAG = ('case', 'flap', 'belt', 'fastening', 'clasp')
base = lambda n: n.rstrip('1').rstrip('-'); bipod = lambda n: base(n) in ('fold', 'shoe', 'hinge'); brake = lambda n: n in BRAKE; join_ = lambda n: base(n) in JOIN; bag = lambda n: base(n) in BAG
core = lambda n: not (bipod(n) or brake(n) or join_(n) or bag(n) or n == 'pipe')
def join(objs, name):
    c = []
    for o in objs: q = o.copy(); q.data = o.data.copy(); sc.collection.objects.link(q); c.append(q)
    bpy.ops.object.select_all(action='DESELECT')
    for o in c: o.select_set(True)
    bpy.context.view_layer.objects.active = c[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name
    assert [m.name for m in o.data.materials] == ['M_G200', 'M_G200_Parts'], name; assert [u.name for u in o.data.uv_layers] == ['UVMap', 'Skin'], name; return o
made, skin = [], None
for L in range(4):
    a = dict(core=own(L, core), short=own(L, lambda n: n == 'pipe', True), long=own(L, lambda n: n == 'pipe'), brake=own(L, brake, True), tip=own(L, brake), bipod=own(L, bipod), mag=own(L, lambda n: bag(n) or join_(n)))
    rail = [own(L, join_)] if L < 3 else []; new = dict(muzzle=muzzle(L), shield=shield(L), box=box(L))
    for q in new.values():
        for o in q: o.data.transform(Matrix.Scale(.01, 4))
    bpy.context.view_layer.update(); skin = skin or skin_uv.plan(new)   # the second UV, for skins: LOD0 decides, the others follow
    for k, q in new.items():
        for o in q: skin_uv.apply(o, skin, k)
    for o in list(a.values()) + rail: skin_uv.empty(o)
    fixed = [[a['core'], a['short']] + new['muzzle'], [a['core'], a['short'], a['brake'], a['bipod']], [a['core'], a['long'], a['tip'], a['bipod']] + new['shield']]
    piece = rail + new['box']; want = {}
    for i in range(3): want[f'_L{i}'] = fixed[i] + (piece if i == 2 else [a['mag']]); want[f'_L{i}_Fixed'] = fixed[i]
    want['_L2_Piece'] = piece
    for s, q in want.items():
        o = join(q, f'SM_G200{s}_LOD{L}'); made.append(o); v = np.array([x.co[:] for x in o.data.vertices]) * 100; print('MADE', o.name, len(o.data.polygons), 'box', v.min(0).round(2), v.max(0).round(2))
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/export/{o.name}.fbx', use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, path_mode='STRIP')
for o in list(bpy.data.objects):
    if o not in made: bpy.data.objects.remove(o)
for o in made: o.hide_viewport = o.hide_render = not o.name.endswith('LOD0')
bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=OUT + '/levels.blend'); skin_uv.save(skin, OUT + '/skin.json'); print('BUILT', len(made))

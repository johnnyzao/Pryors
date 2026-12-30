"""AWX levels for the game. The approved mesh and UV are read, never changed.
blender -b <Base/final.blend> --python-exit-code 1 -P build.py -- <Levels folder>
L0 Standard, L1 Enhanced, L2 Masterwork: whole gun, _Fixed without magazine and bolt and, for L2, its own _Piece.
The side lever stays the approved _Bolt at every level and nothing new stands in its path.
Slot 0 keeps the approved sheet, so a finish still covers the gun. Slot 1 is the sheet of the new parts."""
import bpy, bmesh, math, os, sys, numpy as np
from mathutils import Vector, Matrix
OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); sc = bpy.context.scene
sys.path.insert(0, os.path.abspath(OUT + '/../../../../../.agents/skills/pryors-weapons/scripts')); import skin_uv
NEAR = [True, False, False, False]; ROUND = [32, 20, 12, 7]; CY = .02   # the gun stands 0.2 mm off centre
# patch: x0, y0 (from the bottom), width, height in pixels of 1024
PATCH = dict(alu=(0, 0, 512, 1024), mag=(512, 0, 512, 512), steel=(512, 512, 256, 512), alu_e=(768, 512, 64, 512), mag_e=(832, 512, 64, 512), steel_e=(896, 512, 64, 512), hole=(960, 512, 64, 512))
NAMES = list(PATCH); DENS = 34.
def sheet(name, folder, tag):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']
    def tex(k, cs):
        t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{folder}/T_{tag}_{k}.png'); t.image.colorspace_settings.name = cs; return t
    n.links.new(tex('BaseColor', 'sRGB').outputs[0], b.inputs['Base Color']); r = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(tex('ORM', 'Non-Color').outputs[0], r.inputs[0])
    n.links.new(r.outputs[1], b.inputs['Roughness']); n.links.new(r.outputs[2], b.inputs['Metallic'])
    k = n.nodes.new('ShaderNodeNormalMap'); n.links.new(tex('Normal', 'Non-Color').outputs[0], k.inputs[1]); n.links.new(k.outputs[0], b.inputs['Normal']); return m
for m in bpy.data.materials: m.name = 'base_' + m.name
GUN = sheet('M_AWX', OUT + '/../Base/textures', 'AWX'); NEW = sheet('M_AWX_Parts', OUT + '/textures', 'AWX_Parts')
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

BORE = 9.25
def tube(prof, kind, L, n=None): # round part on the line of the barrel, its side unrolled so the grain has no seam
    n = n or ROUND[L]; o = turn(prof, BORE, kind, L, n=n); d = o.data; uv = d.uv_layers[0].data; X, Y, W, H = PATCH[kind]
    if kind == 'hole': return o
    x0 = (prof[0][0] + prof[-1][0]) / 2
    for p in d.polygons:
        if abs(p.normal.x) > .95: continue
        c = [d.vertices[i].co for i in p.vertices]; t = [math.atan2(q.z - BORE, q.y) for q in c]
        t = [q + 2 * math.pi if max(t) - min(t) > math.pi and q < 0 else q for q in t]
        for l, q, a in zip(p.loop_indices, c, t):
            uv[l].uv = ((X + 6 + (a + math.pi) / (3 * math.pi) * (W - 12)) / 1024, (Y + H / 2 + max(-H / 2 + 6, min(H / 2 - 6, (q.x - x0) * DENS))) / 1024)
    return o
def teeth(x0, x1, r, h, n, L): # knurl, only on the near level
    q = []
    for i in range(n):
        t = 2 * math.pi * i / n; c, s = math.cos(t), math.sin(t)
        q.append(loft([[(x, a * c - k * s, BORE + a * s + k * c) for a, k in ((r - .06, -h), (r + .12, -h * .55), (r + .12, h * .55), (r - .06, h))] for x in (x0, x1)], 'steel', L))
    return q
def muzzle(L): # Standard: plain barrel, a ring over the thread
    p = [(76.6, 1.2), (76.7, 1.62), (76.85, 1.7), (79.3, 1.7), (79.5, 1.58), (79.55, 1.2), (79.95, 1.1), (79.95, .62), (78.5, .6)] if L < 2 else [(76.6, 1.4), (76.85, 1.7), (79.4, 1.7), (79.95, 1.1), (79.95, .5)]
    return [tube(p, 'steel', L)] + ([tube([(79.55, .61), (79.57, .01)], 'hole', L, 14)] if L < 3 else []) + (teeth(77.1, 79.05, 1.66, .12, 20, L) if L == 0 else [])
def can(L): # slides back over the barrel, so the gun grows only 3 cm
    R = 2.5; g = lambda x: [(x - .02, R), (x + .03, R - .1), (x + .27, R - .1), (x + .32, R)]
    if L == 0: p = [(62.2, 1.5), (62.2, 1.95), (62.5, 2.1), (64.9, 2.1), (65.1, 2.), (65.5, 2.), (65.9, R - .08), (66.05, R)] + g(68.65) + g(82.65) + [(87.55, R), (87.9, R - .18), (88., R - .4), (88., 1.55), (87.6, 1.4), (87.6, .75), (86., .7)]
    elif L == 1: p = [(62.2, 1.5), (62.2, 1.95), (62.5, 2.1), (65.1, 2.1), (65.5, 2.), (66., R), (87.6, R), (88., R - .35), (88., 1.55), (87.6, 1.4), (87.6, .75), (86., .7)]
    elif L == 2: p = [(62.2, 1.5), (62.2, 2.1), (65.4, 2.05), (66., R), (87.6, R), (88., R - .35), (88., .7)]
    else: p = [(62.2, 2.1), (65.4, 2.05), (66., R), (88., R)]
    q = [tube(p, 'alu', L)] + ([tube([(87.1, .75), (87.12, .01)] if L < 2 else [(87.99, .8), (88.01, .75)], 'hole', L, 14 if L < 2 else 8)] if L < 3 else [])
    if L < 2:
        for i in range(6): # the flats where the tool holds it, a shallow steel key instead of a cut
            t = 2 * math.pi * i / 6 + math.pi / 2; c, s = math.cos(t), math.sin(t)
            q.append(loft([[(x, a * c - k * s, BORE + a * s + k * c) for a, k in ((R - .12, -.56), (R + .025, -.5), (R + .025, .5), (R - .12, .56))] for x in (83.9, 86.7)], 'steel', L, .03))
    return q + (teeth(62.75, 64.7, 2.06, .15, 24, L) if L == 0 else [])
def rr(x0, x1, w, z, c, sl=.0): return [(x, y, z + sl * (x - 16)) for x, y in ((x0, -w + c), (x0, w - c), (x0 + c, w), (x1 - c, w), (x1, w - c), (x1, -w + c), (x1 - c, -w), (x0 + c, -w))]
def well(L): # a closed flared collar keyed into the arch of the stock
    o = [rr(10.1, 22., 2.75, 1.1, .6), rr(10., 22.1, 2.8, -.1, .6, .03), rr(9.85, 22.35, 3., -.62, .7, .05), rr(9.85, 22.35, 3., -1., .7, .05), rr(10.05, 22.15, 2.8, -1.1, .6, .05)]
    i = [rr(10.6, 21.55, 2.2, -.3, .4, .05), rr(10.6, 21.55, 2.2, 1.1, .4)]
    q = [loft((o if L < 2 else [o[0], o[1], o[3]]) + i, 'alu', L, .07, ring=True)]; n = (15, 9, 5, 0)[L]
    if n:
        a = [(13.2, .1)] + [(15.35 + 1.62 * math.cos(t), .32 + 1.5 * math.sin(t)) for t in np.linspace(math.pi, 0, n)] + [(17.5, .1)]; q.append(plate(a, -2.72, 2.72, 'alu', L, .07))
    if L < 2:
        for y, d in ((-2.6, -.26), (2.6, .26)):
            q.append(turn([(y, .42), (y + d * .8, .42), (y + d, .36), (y + d, .01)], 0, 'steel', L, 'y', (15.35, .75), 18 - 6 * L))
            q.append(plate([(15.1, .69), (15.6, .69), (15.6, .81), (15.1, .81)], y + d - .02, y + d + .012 * math.copysign(1, d), 'hole', L))
    return q
CUT = lambda x: -.32 + .095 * (x - 10.8); DEEP = 5.   # the player chose the magazine 5 cm deeper
def ring(zf, L, hw=1.72, x0=10.9, x1=21.2, g1=.28, g2=.26, r=.22, n2=0): # the section of the approved magazine, from Base/awx.py
    h = [(x0, hw - r - .1), (x0 + .06, hw - r), (x0 + r + .04, hw), (12.62, hw), (12.85, hw - g1), (13.25, hw - g1), (13.5, hw), (17.7 + n2, hw), (17.95 + n2 * .6, hw - g2), (18.45 - n2 * .6, hw - g2), (18.72 - n2, hw), (x1 - r - .04, hw), (x1 - .06, hw - r), (x1, hw - r - .1)]
    k = [range(14), (0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13), (0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13), (0, 2, 11, 13)][L]; h = [h[i] for i in k]
    return [(x, -y, zf(x)) for x, y in h] + [(x, y, zf(x)) for x, y in h[::-1]]
def magazine(L):
    zb = lambda x: -3.95 + .13 * (x - 11) - DEEP; zl = lambda x: zb(x) + .85; cut = lambda d: (lambda x: CUT(x) + d)
    # the front groove closes in a round end: its corners rise in three steps near, one step far
    s = [(cut(-.5), {}, 3), (cut(-1.3 - DEEP), {}, 2), (cut(-1.5 - DEEP), dict(n2=.12), 0), (cut(-1.64 - DEEP), dict(n2=.26, g2=.22), 1), (cut(-1.74 - DEEP), dict(n2=.36, g2=0), 2), (lambda x: zl(x) + .25, dict(g2=0), 3), (zl, dict(hw=1.9, x0=10.86, x1=21.32, g1=.06, g2=0), 2), (lambda x: zb(x) + .12, dict(hw=1.9, x0=10.86, x1=21.32, g1=0, g2=0), 3), (zb, dict(hw=1.78, x0=10.98, g1=0, g2=0), 1)]
    return [loft([ring(z, L, **k) for z, k, far in s if L <= far], 'mag', L, .05)]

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
def neck(src): # the approved top of the magazine; the cut hides inside the collar
    o, b = keep(src, [True] * len(src.data.polygons)); x = .16; co = Vector((x, 0, (CUT(16) - .4) / 100)); no = Vector((-.095, 0, 1)).normalized()
    bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=co, plane_no=no, clear_inner=True); bmesh.ops.triangulate(b, faces=b.faces); return finish(o, b)

def join(objs, name):
    c = []
    for o in objs:
        q = o.copy(); q.data = o.data.copy(); sc.collection.objects.link(q); c.append(q)
    bpy.ops.object.select_all(action='DESELECT')
    for o in c: o.hide_viewport = o.hide_render = False; o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = c[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name
    assert [m.name for m in o.data.materials] == ['M_AWX', 'M_AWX_Parts'], (name, [m.name for m in o.data.materials]); assert [u.name for u in o.data.uv_layers] == ['UVMap', 'Skin'], (name, [u.name for u in o.data.uv_layers]); return o
SETS = dict(cheek=['cheek', 'moon'], brake=['muzzleclamp', 'brake', 'brakeC', 'brk', 'brakebore'], bipod=['bitop', 'sleeveL', 'sleeveR', 'bsideL', 'bsideR', 'bclampL', 'bclampR', 'bpin', 'strapL', 'strapR', 'roller', 'centre', 'fin', 'foot'])
D = np.load(OUT + '/../Base/levels.npz'); made, skin = [], None
for L in range(4):
    body, mag, bolt = (bpy.data.objects[f'AWX_{k}_L{L}'] for k in ('body', 'mag', 'bolt'))
    own = D[f'obj{L}'] == 'body'; name = np.array([s.split('/')[0] for s in D[f'chart{L}'][own]]); cen = np.array([p.center[:] for p in body.data.polygons]) * 100
    assert len(name) == len(cen) and np.abs(cen - D[f'p{L}'][own].mean(1)).max() < .02, 'order of the faces changed'
    k = np.full(len(name), 'gun', dtype=object)
    for g, v in SETS.items(): k[np.isin(name, v)] = g
    print('SPLIT', L, {x: int((k == x).sum()) for x in ('gun', *SETS)})
    own = {x: finish(*keep(body, list(k == x))) for x in ('gun', *SETS)}; whole = lambda o: finish(*keep(o, [True] * len(o.data.polygons))); straight, lever = whole(mag), whole(bolt)
    small = {n: fn(L) for n, fn in (('muzzle', muzzle), ('can', can), ('well', well), ('mag', magazine))}
    for n, q in small.items():
        for o in q: o.data.transform(Matrix.Translation((0, CY / 100, 0)) @ Matrix.Scale(.01, 4))
    skin = skin or skin_uv.plan(small)   # the second UV, for skins: LOD0 decides, the others follow
    for n, q in small.items():
        for o in q: skin_uv.apply(o, skin, n)
    deep = [neck(mag)] + small['mag']
    fixed = [[own['gun']] + small['muzzle'], [own[x] for x in ('gun', 'cheek', 'brake', 'bipod')], [own[x] for x in ('gun', 'cheek', 'bipod')] + small['can'] + small['well']]
    for o in {id(o): o for q in fixed + [deep, [straight, lever]] for o in q}.values():
        o.data.uv_layers[0].name = 'UVMap'
        if 'Skin' not in o.data.uv_layers: skin_uv.empty(o)
    want = {}
    for i in range(3): want[f'_L{i}'] = fixed[i] + (deep if i == 2 else [straight]) + [lever]; want[f'_L{i}_Fixed'] = fixed[i]
    want['_L2_Piece'] = deep
    for s, q in want.items():
        o = join(q, f'SM_AWX{s}_LOD{L}'); made.append(o); b = np.array([v.co[:] for v in o.data.vertices]) * 100
        print('MADE', o.name, len(o.data.polygons), 'new', sum(p.material_index for p in o.data.polygons), 'box', b.min(0).round(2), b.max(0).round(2))
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/export/{o.name}.fbx', use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, path_mode='STRIP')
for o in list(bpy.data.objects):
    if o not in made: bpy.data.objects.remove(o)
for o in made: o.hide_viewport = o.hide_render = not o.name.endswith('LOD0')
skin_uv.save(skin, OUT + '/skin.json'); bpy.ops.wm.save_as_mainfile(filepath=OUT + '/levels.blend'); print('BUILT', len(made))

"""R-880 levels for the game. The approved mesh and UV are read, never changed.
blender -b <Base/final.blend> --python-exit-code 1 -P build.py -- <Levels folder>
L0 Standard, L1 Enhanced, L2 Masterwork: whole gun and _Fixed without the fore-end. The approved SM_R880_Piece serves the three.
Slot 0 keeps the approved sheet, so a finish still covers the gun. Slot 1 is the sheet of the new parts."""
import bpy, bmesh, math, os, sys, numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../../../../.agents/skills/pryors-weapons/scripts')); import skin_uv
OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); sc = bpy.context.scene
NEAR = [True, False, False, False]; ROUND = [28, 16, 10, 6]
# patch: x0, y0 (from the bottom), width, height in pixels of 1024
PATCH = dict(steel=(512, 512, 256, 512), gun=(0, 0, 512, 768), bright=(0, 768, 512, 256), alu=(512, 0, 512, 512), gun_e=(768, 512, 64, 512), alu_e=(832, 512, 64, 512), steel_e=(896, 512, 64, 512), hole=(960, 768, 64, 256), dot=(960, 512, 64, 128), red=(960, 640, 64, 64), brass=(960, 704, 64, 64))
FLAT = ('hole', 'dot', 'red', 'brass'); EDGE = dict(steel='steel_e', gun='gun_e', bright='gun_e', alu='alu_e')
NAMES = list(PATCH); DENS = 34.
def sheet(name, folder, tag):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']
    def tex(k, cs):
        t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{folder}/T_{tag}_{k}.png'); t.image.colorspace_settings.name = cs; return t
    n.links.new(tex('BaseColor', 'sRGB').outputs[0], b.inputs['Base Color']); r = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(tex('ORM', 'Non-Color').outputs[0], r.inputs[0])
    n.links.new(r.outputs[1], b.inputs['Roughness']); n.links.new(r.outputs[2], b.inputs['Metallic'])
    k = n.nodes.new('ShaderNodeNormalMap'); n.links.new(tex('Normal', 'Non-Color').outputs[0], k.inputs[1]); n.links.new(k.outputs[0], b.inputs['Normal']); return m
for m in bpy.data.materials: m.name = 'base_' + m.name
GUN = sheet('M_R880', OUT + '/../Base/textures', 'R880'); NEW = sheet('M_R880_Parts', OUT + '/textures', 'R880_Parts')
TMP = [bpy.data.materials.new('tmp_' + k) for k in NAMES]

def make(verts, faces, kind, bevel, L, tool=None):
    me = bpy.data.meshes.new('part'); me.from_pydata([tuple(v) for v in verts], [], faces)
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    o = bpy.data.objects.new('part', me); sc.collection.objects.link(o)
    for t in TMP: me.materials.append(t)
    me.polygons.foreach_set('material_index', [NAMES.index(kind)] * len(me.polygons))
    if bevel and NEAR[L]:
        q = o.modifiers.new('b', 'BEVEL'); q.width = bevel; q.segments = 1; q.limit_method = 'ANGLE'; q.angle_limit = math.radians(32); q.material = NAMES.index(EDGE.get(kind, kind)); q.harden_normals = False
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
            if k in FLAT: a = (0, 0)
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
BA, TA = 3.43, -.37                       # height of the barrel axis and of the tube axis
def tx(prof, z, kind, L, y=0, n=None, bevel=0, tool=None):   # turned along the barrel, at any side offset
    n = n or ROUND[L]; return loft([[(a, y + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)] for a, r in prof], kind, L, bevel, tool=tool)
def xplate(yz, x0, x1, kind, L, bevel=0): return loft([[(x, y, z) for y, z in yz] for x in (x0, x1)], kind, L, bevel)
def arc(cz, r, a0, a1, n): return [(r * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]
FACE = lambda z: -24.55 + .6 * (.66 - z) / 14.   # where the wood of the stock ends
def butt(L): # Standard: a thin steel plate on the outline of the approved pad
    v = np.array([x.co[:] for x in bpy.data.objects['R880_body_L0'].data.vertices]) * 100; e = v[(v[:, 0] < -23.8) & (abs(v[:, 0] - FACE(v[:, 2])) < .12)]
    h = np.array([e[i][1:] for i in __import__('mathutils').geometry.convex_hull_2d([Vector(p[1:]) for p in e])]); c = (h.max(0) + h.min(0)) / 2; n = [40, 24, 14, 8][L]; o = []
    for t in np.linspace(0, 2 * math.pi, n, endpoint=False): # where the ray from the centre leaves the hull
        d = np.array((math.cos(t) * 2.95, math.sin(t) * 6.9)); best = 9.
        for a, b in zip(h, np.roll(h, -1, 0)):
            k = b - a; q = d[0] * k[1] - d[1] * k[0]
            if abs(q) > 1e-9:
                g = a - c; s, u = (g[0] * k[1] - g[1] * k[0]) / q, (g[0] * d[1] - g[1] * d[0]) / q
                if s > 0 and -1e-6 <= u <= 1 + 1e-6: best = min(best, s)
        o.append(tuple(c + d * best))
    ring = lambda x, k: [(FACE(z) + x, y * k, c[1] + (z - c[1]) * (1 - (1 - k) * .4)) for y, z in o]
    q = [loft([ring(-.75, .95), ring(-.6, 1), ring(.06, 1)], 'gun', L)]
    if L < 2: q += [tx([(FACE(z) - .86, .3), (FACE(z) - .82, .42), (FACE(z) - .7, .46)], z, 'steel', L, n=16 - 6 * L) for z in (-2.2, -10.6)]
    return q
def optic(L): # Enhanced: a low open sight on the approved rail
    B = .12 if L == 0 else 0
    q = [plate([(10.2, 6.5), (15.9, 6.5), (15.9, 7.35), (15.3, 7.75), (11., 7.75), (10.2, 7.3)], -1.42, 1.42, 'alu', L, B)]
    fr = [(-1.62, 7.3), (-1.62, 9.6), (-1.2, 10.35), (-.6, 10.6), (.6, 10.6), (1.2, 10.35), (1.62, 9.6), (1.62, 7.3)]; w = [(-1.22, 7.95), (-1.22, 9.45), (-.92, 9.98), (-.45, 10.15), (.45, 10.15), (.92, 9.98), (1.22, 9.45), (1.22, 7.95)]
    lean = lambda x, z: x + (z - 7.3) * .10
    tool = loft([[(x, y, z) for y, z in w] for x in (12, 17)], 'hole', 3) if L < 3 else None
    q.append(loft([[(lean(x, z), y, z) for y, z in fr] for x in (13.7, 15.3)], 'alu', L, B, tool=tool))
    if L < 3: q += [plate([(10.9, 5.75), (15.2, 5.75), (15.2, 6.95), (10.9, 6.95)], *y, 'steel', L, .1) for y in ((-2.02, -1.4), (1.4, 2.02))]
    if L < 2:
        q += [turn([(-1.95, .42), (-2.3, .42), (-2.3, .01)], 0, 'steel', L, 'y', (x, 6.35), 14 - 6 * L) for x in (12., 14.1)]
        q.append(turn([(-1.4, .42), (-1.72, .42), (-1.78, .36), (-1.78, .01)], 0, 'steel', L, 'y', (11.9, 7.15), 16 - 6 * L))
        n = 10; o = make([(14.5, .08 * math.cos(2 * math.pi * i / n), 9. + .08 * math.sin(2 * math.pi * i / n)) for i in range(n)], [tuple(range(n))], 'dot', 0, L)
        if o.data.polygons[0].normal.x > 0: o.data.flip_normals()
        q.append(o)
    return q
def rod(x0, x1, r0, r1, t, hw, z, kind, L): # a bar along the barrel, at angle t round height z
    c, s = math.cos(t), math.sin(t); return loft([[(x, a * c - b * s, z + a * s + b * c) for a, b in ((r0, -hw[0]), (r1, -hw[1]), (r1, hw[1]), (r0, hw[0]))] for x in (x0, x1)], kind, L)
def choke(L): # Masterwork: the tight end of the barrel
    P = [(69.2, 1.5), (69.2, 1.78), (69.45, 1.9), (71., 1.9), (71.2, 1.76), (74.2, 1.76), (74.45, 1.62), (74.45, 1.), (73.2, 1.)] if L < 2 else [(69.2, 1.5), (69.3, 1.9), (71.1, 1.9), (74.3, 1.74), (74.45, 1.)]
    q = [tx(P, BA, 'steel', L), tx([(73.3 if L < 2 else 74.46, 1.0), (73.32 if L < 2 else 74.47, .01)], BA, 'hole', L)]
    if L == 0: q += [rod(69.55, 70.9, 1.83, 1.97, 2 * math.pi * i / 20, (.16, .09), BA, 'steel', L) for i in range(20)]
    if L < 2: q += [rod(71.8, 73.7, 1.55, 1.775, 2 * math.pi * (i + .5) / 6, (.16, .16), BA, 'hole', L) for i in range(6)]
    return q
def mouth(L): # Masterwork: two flared lips beside the loading port, the way of the shell stays free
    if L > 2: return []
    S = [(14., [(1.62, -1.5), (2.52, -1.5), (2.72, -2.55), (2.3, -2.7), (1.62, -2.)]), (16., [(1.62, -1.5), (2.52, -1.5), (2.95, -3.), (2.5, -3.2), (1.62, -2.2)]), (20.4, [(1.62, -1.5), (2.52, -1.5), (2.9, -2.95), (2.5, -3.12), (1.62, -2.2)]), (21.6, [(1.62, -1.5), (2.52, -1.5), (2.6, -2.75), (2.3, -2.86), (1.62, -2.)])]
    return [loft([[(x, sd * y, z) for y, z in r] for x, r in S], 'bright', L, .07) for sd in (-1, 1)]
CR, X0, X1 = 1.80, 53., 66.4; CZ = TA - CR   # the cluster: radius of the ring, ends and height of its axle
def clover(r, n, k=.17): return [(r * (1 - k * .5 * (1 - math.cos(4 * t))) * math.cos(t), CZ + r * (1 - k * .5 * (1 - math.cos(4 * t))) * math.sin(t)) for t in [2 * math.pi * i / n for i in range(n)]]
def cluster(L): # Masterwork: four short tubes round one axle, ahead of the fore-end; a shell shows on each side
    if L == 3: return [xplate(clover(3.2, 8), X0, X1 - .2, 'gun', L), xplate([(-.6, .3), (.6, .3), (.6, 2.4), (-.6, 2.4)], X1 - 1.6, X1 - .3, 'gun', L)]
    n = [48, 24, 16][L]; q = [xplate(clover(3.28, n), a, b, 'gun', L, .12) for a, b in ((X0, X0 + 1.5), (X1 - 1.7, X1 - .2))]
    if L < 2: q.append(tx([(X1 - .25, .95), (X1 + .2, .95), (X1 + .3, .8), (X1 + .3, .01)], CZ, 'steel', L, n=6))
    for i in range(4):
        t = math.pi / 2 * i; y, z = CR * math.cos(t), CZ + CR * math.sin(t); tool = None; k = [22, 14, 8][L]
        if i in (0, 2) and L < 2:
            sd = round(math.cos(t)); W = [(X0 + 3., z - .2), (X0 + 3.3, z - .5), (X1 - 3.5, z - .5), (X1 - 3.2, z - .2), (X1 - 3.2, z + .2), (X1 - 3.5, z + .5), (X0 + 3.3, z + .5), (X0 + 3., z + .2)]
            tool = loft([[(x, y + sd * d, h) for x, h in W] for d in (.05, 2)], 'hole', 3)
            q += [tx([(X0 + 3.7, .01), (X0 + 3.7, .9), (X0 + 4.95, .9), (X0 + 4.95, .8)], z, 'brass', L, y, k), tx([(X0 + 4.9, .87), (X0 + 9.6, .87), (X0 + 9.9, .7), (X0 + 9.9, .01)], z, 'red', L, y, k)]
        elif i in (0, 2):
            sd = round(math.cos(t)); q.append(plate([(X0 + 3.7, z - .45), (X0 + 9.9, z - .45), (X0 + 9.9, z + .45), (X0 + 3.7, z + .45)], y + sd * .9, y + sd * 1.2, 'red', L))
        q.append(tx([(X0 + .8, 1.22), (X1 - .9, 1.22)], z, 'gun', L, y, k, tool=tool))
        if L < 2: q.append(tx([(X1 - .3, 1.), (X1 + .05, 1.), (X1 + .15, .88), (X1 + .15, .01)], z, 'steel', L, y, k))
    # the band that hangs it from the barrel: a closed collar, whole round the back
    m = [21, 13, 9][L]; q.append(xplate(arc(BA, 1.93, -20, 200, m) + [(-1.25, 1.6), (-1., .4), (1., .4), (1.25, 1.6)], X1 - 1.6, X1 - .3, 'gun', L, .08)); return q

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
def pick(lo, hi): # the loose parts of the approved gun that come and go with the level
    if lo[2] > 5.3 and hi[0] < 23.4: return 'rail'
    if hi[0] < -23.8 and lo[0] < -26: return 'pad'
    if abs(lo[0] - 23.7) < .05 and abs(hi[0] - 62) < .05: return 'tube'
    if lo[0] > 61.8 and hi[0] < 64.8 and hi[2] < 1.4: return 'cap'
    if lo[0] > 59.5 and hi[0] < 62.1: return 'clamp'
    return 'gun'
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
        w = v[root == c]; lo, hi = w.min(0), w.max(0); kind[c] = pick(lo, hi)
    return [kind[root[q.vertices[0]]] for q in me.polygons]
def ended(src, faces, x): # the approved tube, ended inside the back plate of the cluster
    o, b = keep(src, faces); bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(x / 100, 0, 0), plane_no=(1, 0, 0), clear_outer=True); bmesh.ops.triangulate(b, faces=b.faces); return finish(o, b)

def join(objs, name):
    c = []
    for o in objs:
        q = o.copy(); q.data = o.data.copy(); sc.collection.objects.link(q); c.append(q)
    bpy.ops.object.select_all(action='DESELECT')
    for o in c: o.hide_viewport = o.hide_render = False; o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = c[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name
    assert [m.name for m in o.data.materials] == ['M_R880', 'M_R880_Parts'], (name, [m.name for m in o.data.materials]); assert [u.name for u in o.data.uv_layers] == ['UVMap', 'Skin'], (name, [u.name for u in o.data.uv_layers]); return o
report, made, skin = {}, [], None; OWN = ('gun', 'rail', 'pad', 'tube', 'cap', 'clamp')
for L in range(4):
    body, fore = bpy.data.objects[f'R880_body_L{L}'], bpy.data.objects[f'R880_fore_L{L}']; k = split(body); print('SPLIT', L, {x: k.count(x) for x in OWN}); assert all(x in k for x in OWN)
    own = {x: finish(*keep(body, [y == x for y in k])) for x in OWN}; own['short'] = ended(body, [y == 'tube' for y in k], 53.6); wood = finish(*keep(fore, [True] * len(fore.data.polygons)))
    new = {n: fn(L) for n, fn in (('butt', butt), ('optic', optic), ('choke', choke), ('mouth', mouth), ('cluster', cluster))}
    for q in new.values():
        for o in q: o.data.transform(__import__('mathutils').Matrix.Scale(.01, 4))
    skin = skin or skin_uv.plan(new)   # the second UV, for skins: LOD0 decides, the others follow
    for n, q in new.items():
        for o in q: skin_uv.apply(o, skin, n)
    g = lambda *n: [own[x] for x in n]
    fixed = [g('gun', 'tube', 'cap', 'clamp') + new['butt'], g('gun', 'tube', 'cap', 'clamp', 'rail', 'pad') + new['optic'], g('gun', 'short', 'rail', 'pad') + new['optic'] + new['choke'] + new['mouth'] + new['cluster']]
    for o in {id(o): o for q in fixed + [[wood]] for o in q}.values():
        o.data.uv_layers[0].name = 'UVMap'
        if 'Skin' not in o.data.uv_layers: skin_uv.empty(o)
    want = {}
    for i in range(3): want[f'_L{i}'] = fixed[i] + [wood]; want[f'_L{i}_Fixed'] = fixed[i]
    for s, q in want.items():
        o = join(q, f'SM_R880{s}_LOD{L}'); made.append(o); b = [v.co for v in o.data.vertices]
        report[o.name] = len(o.data.polygons); print('MADE', o.name, len(o.data.polygons), 'box', [round(min(c[i] for c in b) * 100, 2) for i in range(3)], [round(max(c[i] for c in b) * 100, 2) for i in range(3)])
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/export/{o.name}.fbx', use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, path_mode='STRIP')
for o in list(bpy.data.objects):
    if o not in made: bpy.data.objects.remove(o)
for o in made: o.hide_viewport = o.hide_render = not o.name.endswith('LOD0')
skin_uv.save(skin, OUT + '/skin.json'); bpy.ops.wm.save_as_mainfile(filepath=OUT + '/levels.blend'); print('BUILT', len(made))

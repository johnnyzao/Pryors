"""GR-12 levels for the game. The approved mesh and UV are read, never changed.
blender -b <Base/final.blend> --python-exit-code 1 -P build.py -- <Levels folder>
L0 Standard, L1 Enhanced, L2 Masterwork: whole gun and _Fixed without magazine or handle. L0 and L1 bring the box of twelve as their _Piece;
L2 keeps the approved drum. The charging handle stays the approved _Handle.
Slot 0 keeps the approved sheet, so a finish still covers the gun. Slot 1 is the sheet of the new parts."""
import bpy, bmesh, math, os, sys, numpy as np
from mathutils import Vector
OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); sc = bpy.context.scene
sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../../../../.agents/skills/pryors-weapons/scripts')); import skin_uv
NEAR = [True, False, False, False]; ROUND = [28, 16, 10, 6]
# patch: x0, y0 (from the bottom), width, height in pixels of 1024
PATCH = dict(poly=(0, 0, 512, 1024), alu=(512, 0, 512, 512), steel=(512, 512, 256, 512), poly_e=(768, 512, 64, 512), alu_e=(832, 512, 64, 512), steel_e=(896, 512, 64, 512), hole=(960, 768, 64, 256), glass=(960, 512, 64, 256))
NAMES = list(PATCH); DENS = 34.
def sheet(name, folder, tag):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']
    def tex(k, cs):
        t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{folder}/T_{tag}_{k}.png'); t.image.colorspace_settings.name = cs; return t
    n.links.new(tex('BaseColor', 'sRGB').outputs[0], b.inputs['Base Color']); r = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(tex('ORM', 'Non-Color').outputs[0], r.inputs[0])
    n.links.new(r.outputs[1], b.inputs['Roughness']); n.links.new(r.outputs[2], b.inputs['Metallic'])
    k = n.nodes.new('ShaderNodeNormalMap'); n.links.new(tex('Normal', 'Non-Color').outputs[0], k.inputs[1]); n.links.new(k.outputs[0], b.inputs['Normal']); return m
for m in bpy.data.materials: m.name = 'base_' + m.name
GUN = sheet('M_GR12', OUT + '/../Base/textures', 'GR12'); NEW = sheet('M_GR12_Parts', OUT + '/textures', 'GR12_Parts')
TMP = [bpy.data.materials.new('tmp_' + k) for k in NAMES]

def make(verts, faces, kind, bevel, L, tool=None):
    me = bpy.data.meshes.new('part'); me.from_pydata([tuple(v) for v in verts], [], faces)
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    o = bpy.data.objects.new('part', me); sc.collection.objects.link(o)
    for t in TMP: me.materials.append(t)
    me.polygons.foreach_set('material_index', [NAMES.index(kind)] * len(me.polygons))
    if bevel and NEAR[L]:
        q = o.modifiers.new('b', 'BEVEL'); q.width = bevel; q.segments = 1; q.limit_method = 'ANGLE'; q.angle_limit = math.radians(32); q.material = NAMES.index(kind + '_e'); q.harden_normals = False
    for t in tool or []:
        q = o.modifiers.new('c', 'BOOLEAN'); q.object = t; q.operation = 'DIFFERENCE'; q.solver = 'EXACT'
    bpy.context.view_layer.update(); d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = d
    b = bmesh.new(); b.from_mesh(d); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=.004); bmesh.ops.triangulate(b, faces=b.faces); b.to_mesh(d); b.free()
    for t in tool or []: bpy.data.objects.remove(t)
    while d.uv_layers: d.uv_layers.remove(d.uv_layers[0])   # the cutter brings its own
    uv = d.uv_layers.new(name='UVMap'); V = np.array([v.co[:] for v in d.vertices]); lo, hi = V.min(0), V.max(0); mid = (lo + hi) / 2; long = int(np.argmax(hi - lo))
    for p in d.polygons:
        k = NAMES[p.material_index]; x, y, w, h = PATCH[k]; ax = int(np.argmax(np.abs(p.normal[:])))
        for li in p.loop_indices:
            c = V[d.loops[li].vertex_index] - mid
            if k in ('hole', 'glass'): a = (0, 0)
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
def turn(prof, kind, L, at=(0, 10.8), axis='x', n=None, ring=False, bevel=0, tool=None, caps=True):
    n = n or ROUND[L]; T = [2 * math.pi * i / n for i in range(n)]
    f = dict(x=lambda a, c, s: (a, at[0] + c, at[1] + s), y=lambda a, c, s: (at[0] + c, a, at[1] + s), z=lambda a, c, s: (at[0] + c, at[1] + s, a))[axis]
    return loft([[f(a, r * math.cos(t), r * math.sin(t)) for t in T] for a, r in prof], kind, L, bevel, caps, ring, tool)
def rr(x0, z0, x1, z1, r, n): return [(cx + r * math.cos(t), cz + r * math.sin(t)) for cx, cz, a in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)) for t in [math.radians(a + 90 * i / n) for i in range(n + 1)]]
def sides(prof, a, b, kind, L, bevel=0): return [plate(prof, *sorted((q * a, q * b)), kind, L, bevel) for q in (-1, 1)]
def radial(prof, t, r0, r1, kind, L, bevel=0): # an outline x, y laid on the barrel at the angle t
    c, s = math.cos(t), math.sin(t); return loft([[(x, r * c - y * s, 10.8 + r * s + y * c) for x, y in prof] for r in (r0, r1)], kind, L, bevel)

def sight(L): # short tube, its axis on the line of the iron sights
    Z = 19.45; X0, X1 = 8.2, 14.9; B = .14 if L == 0 else 0
    q = [plate([(9.3, 15.75), (13.9, 15.75), (13.9, 17.2), (13.3, 17.75), (9.9, 17.75), (9.3, 17.2)], -1.72, 1.72, 'alu', L, B)]
    if L < 3: q.append(plate([(10., 17.4), (13.35, 17.4), (13.35, 18.1), (10., 18.1)], -1.35, 1.35, 'alu', L))
    p = [(X0, 1.62), (X0, 1.98), (X0 + .25, 2.08), (X0 + 1., 2.08), (X0 + 1.15, 1.95), (X1 - 1.7, 1.95), (X1 - 1.5, 2.12), (X1 - .2, 2.12), (X1, 2.), (X1, 1.7), (X0 + .8, 1.6)]
    q.append(turn(p if L < 2 else [p[0], p[2], p[7], p[9], p[10]] if L == 2 else [p[2], p[7]], 'alu', L, (0, Z), n=[28, 18, 12, 8][L], ring=L < 3))
    if L < 3: q += [turn([(x, 1.68), (x + .03, 1.68)], 'glass', L, (0, Z), n=[28, 18, 12][L]) for x in (X0 + .7, X1 - .9)]
    if L < 3: q += sides([(9.6, 15.55), (13.6, 15.55), (13.6, 16.75), (9.6, 16.75)], 1.55, 2.15, 'steel', L, .12)
    if L < 3:
        q.append(turn([(-1.8, .82), (-2.75, .82), (-2.85, .72)], 'steel', L, (11.72, Z), 'y', [22, 12, 8][L])); q.append(turn([(20.9, .72), (21.95, .72), (22.05, .62)], 'steel', L, (11.72, 0), 'z', [20, 12, 8][L]))
    if L < 2:
        q += [turn([(a - .02, 1.9), (a - .02, 2.2), (a + .75, 2.2), (a + .75, 1.9)], 'steel', L, (0, Z), n=[28, 18][L], ring=True) for a in (10.05, 12.55)]
        q.append(plate([(10.85, 20.9), (12.6, 20.9), (12.6, 21.42), (10.85, 21.42)], -.85, .85, 'alu', L, .1))
    if L == 0:
        q += [turn([(-2.1, .42), (-2.5, .42), (-2.56, .36)], 'steel', L, (x, 16.15), 'y', 14) for x in (10.6, 12.6)]
    return q
SH = 1.2    # the drawing, a little further ahead: room for the support hand
def stop(L):
    p = [(38.6, 6.95), (47.6, 6.95), (47.6, 5.55), (47.2, 5.2), (46.6, 5.05), (46., 3.2), (45.5, 2.55), (44.7, 2.4), (43.9, 2.75), (42.9, 4.1), (41.6, 4.95), (39.6, 5.3), (38.6, 5.7)]
    if L > 1: p = [p[i] for i in ((0, 1, 2, 4, 5, 7, 8, 9, 10, 12) if L == 2 else (0, 1, 4, 7, 9, 12))]
    q = [plate([(x + SH, z) for x, z in p], -1.35, 1.35, 'poly', L, .24 if L == 0 else 0)]
    if L < 2: q += sides([(39.2 + SH, 5.75), (47.1 + SH, 5.75), (47.1 + SH, 7.), (39.2 + SH, 7.)], 1.3, 1.72, 'poly', L, .12)
    if L == 0:
        for i in range(4):
            x, z = 43. + SH + i * .27, 3.96 - i * .365; q.append(plate([(x + .15 * a + .8 * b, z - .2 * a + .6 * b) for a, b in ((-.6, -.12), (.6, -.12), (.6, .3), (-.6, .3))], -1.12, 1.12, 'poly', L))
        q += [turn([(s * 1.65, .42), (s * 1.86, .42), (s * 1.9, .36)], 'steel', L, (x + SH, 6.35), 'y', 14) for x in (40.4, 45.9) for s in (-1, 1)]
    return q
def choke(L):
    p = [(51.05, 1.2), (51.05, 2.), (51.25, 2.12), (52.9, 2.12), (53.1, 1.98), (53.35, 1.82), (61.6, 1.82), (61.8, 1.98), (62., 2.06), (64., 2.06), (64.15, 1.96), (64.15, 1.12), (63.8, .98), (52., .98)]
    if L > 1: p = [(51.05, 1.2), (51.05, 2.1), (52.9, 2.1), (53.35, 1.82), (61.6, 1.82), (62., 2.06), (64.15, 2.), (64.15, 1.1), (63., .98)] if L == 2 else [(49.4, 1.95), (53., 2.), (53.3, 1.82), (61.6, 1.82), (62., 2.06), (64.15, 2.)]
    S = [(54.3, 57.1), (57.9, 60.7)]; A = [2 * math.pi * i / 6 for i in range(6)]; tools = []
    if L == 0: tools += [radial(rr(a, -.36, b, .36, .34, 1), t, .6, 2.6, 'hole', 3) for t in A for a, b in S]
    if L < 2: tools += [radial([(63.25, -.12), (63.25, .12), (64.5, .42), (64.5, -.42)], 2 * math.pi * (i + .5) / 8, .6, 2.6, 'hole', 3) for i in range(8)]
    q = [turn(p, 'steel', L, n=[30, 18, 12, 8][L], ring=L < 3, tool=tools)]
    q.append(turn([(52.5, .97), (63., .97)], 'hole', L, n=[16, 12, 10, 8][L]) if L < 3 else turn([(64.1, 1.1), (64.17, 1.1)], 'hole', L, n=8))
    if 0 < L < 3: q += [radial(rr(a, -.34, b, .34, .3, 1), t, 1.6, 1.835, 'hole', L) for t in A for a, b in S]
    if L == 0: q += [radial(rr(51.55, -.42, 52.6, .42, .2, 2), 2 * math.pi * (i + .5) / 6, 1.9, 2.2, 'steel', L, .05) for i in range(6)]
    return q
def paddle(L):
    p = [(9.9, 7.25), (12.55, 7.25), (12.75, 6.9), (12.6, 5.2), (13.05, 3.1), (13., .5), (12.6, .05), (11.3, .05), (10.85, .5), (10.7, 2.9), (9.7, 5.2), (9.6, 6.9)]
    if L > 1: p = [(9.6, 7.25), (12.75, 7.25), (12.6, 5.2), (13.05, 3.1), (13., .05), (10.85, .05), (10.7, 2.9), (9.65, 5.2)]
    q = sides(p, 3.32, 3.86, 'steel', L, .12)
    if L < 2: q += [turn([(s * 3., .62), (s * 4.05, .62), (s * 4.15, .5)], 'steel', L, (11.15, 6.1), 'y', [20, 12][L]) for s in (-1, 1)]
    if L == 0:
        for i in range(5): q += sides([(11.1, .55 + i * .5), (12.75, .55 + i * .5), (12.75, .8 + i * .5), (11.1, .8 + i * .5)], 3.8, 4.02, 'steel', L)
    return q
LEAN = math.radians(8.6)   # the frame of the approved drum: d along the barrel, u up
def on(d, y, u): return (d * math.cos(LEAN) - u * math.sin(LEAN), y, d * math.sin(LEAN) + u * math.cos(LEAN))
bend = lambda u: .0052 * max(0, 2.2 - u) ** 2     # the rims make the stack lean forward
def section(u, w, e, L):
    a, b = 13.95 + bend(u) - e, 21.75 + bend(u) + e
    p = [(a, w - .55), (a + .55, w), (b - 1., w), (b, w - .9)] if L < 3 else [(a, w - .3), (b - .8, w), (b, w - .8)]
    return [on(d, y, u) for d, y in p] + [on(d, -y, u) for d, y in p[::-1]]
def seed(): # a hidden speck in slot 0: without it the importer drops the slot of the gun and a finish would paint the box
    o = make([on(17., 0, -5.), on(17.02, 0, -5.), on(17., .02, -5.)], [(0, 1, 2)], 'poly', 0, 3); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons)); o.data.transform(__import__('mathutils').Matrix.Scale(.01, 4)); return o
def box(L): # twelve shells in two rows
    U = [[1.95, -.6, -3.1, -5.6, -8.1, -10.6, -12.75], [1.95, -2.3, -6., -9.6, -12.75], [1.95, -5., -12.75], [1.95, -12.75]][L]
    q = [loft([section(u, 2.45, 0, L) for u in (4., 1.9)], 'poly', L, .1), loft([section(u, 2.72, .18, L) for u in U], 'poly', L, .1)]
    q.append(loft([section(-12.75, 2.98, .42, L), section(-14., 2.98, .46, L)], 'alu', L, .16))
    if L < 3: q.append(loft([section(-13.95, 2.6, .1, L), section(-14.5, 2.45, -.1, L)], 'poly', L, .14))
    if L < 3: q += [loft([section(u, 2.86, .32, L), section(u - .55, 2.86, .32, L)], 'poly', L, .09) for u in (-4.6, -6., -7.4, -8.8, -10.2, -11.6)]
    if L < 2: q += [loft([[on(d + bend(u), y, u) for d, u in ((14.95, -3.2), (20.4, -3.2), (20.4, .75), (14.95, .75))] for y in (s * 2.6, s * 2.83)], 'poly', L, .09) for s in (-1, 1)]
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
def split(src): # the plain muzzle of the approved gun, which the choke replaces
    v = np.array([x.co[:] for x in src.data.vertices]) * 100
    return ['muzzle' if max(v[i][0] for i in q.vertices) > 51.3 and all(abs(v[i][2] - 10.8) < 2 for i in q.vertices) else 'gun' for q in src.data.polygons]

def join(objs, name):
    c = []
    for o in objs:
        q = o.copy(); q.data = o.data.copy(); sc.collection.objects.link(q); c.append(q)
    bpy.ops.object.select_all(action='DESELECT')
    for o in c: o.hide_viewport = o.hide_render = False; o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = c[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name
    assert [m.name for m in o.data.materials] == ['M_GR12', 'M_GR12_Parts'], (name, [m.name for m in o.data.materials]); assert [u.name for u in o.data.uv_layers] == ['UVMap', 'Skin'], (name, [u.name for u in o.data.uv_layers]); return o
report, made, skin = {}, [], None
for L in range(4):
    body, mag, handle = (bpy.data.objects[f'GR12_{n}_L{L}'] for n in ('body', 'mag', 'handle')); k = split(body); print('SPLIT', L, {x: k.count(x) for x in ('gun', 'muzzle')})
    whole = lambda o: finish(*keep(o, [True] * len(o.data.polygons))); own = {x: finish(*keep(body, [y == x for y in k])) for x in ('gun', 'muzzle')}; drum, lever = whole(mag), whole(handle)
    small = {f.__name__: f(L) for f in (sight, stop, choke, paddle, box)}
    for n, q in small.items():
        print('PART', L, n, sum(len(o.data.polygons) for o in q))
        for o in q: o.data.transform(__import__('mathutils').Matrix.Scale(.01, 4))
    skin = skin or skin_uv.plan(small)   # the second UV, for skins: LOD0 decides, the others follow
    speck = seed()
    for n, q in small.items():
        for o in q: o.data.uv_layers[0].name = 'UVMap'; skin_uv.apply(o, skin, n)
    for o in (*own.values(), drum, lever, speck): o.data.uv_layers[0].name = 'UVMap'; skin_uv.empty(o)
    aim = small['sight'] + small['stop']
    fixed = [[own['gun'], own['muzzle']], [own['gun'], own['muzzle']] + aim, [own['gun']] + aim + small['choke'] + small['paddle']]
    want = {}
    for i in range(3): want[f'_L{i}'] = fixed[i] + [lever] + (small['box'] if i < 2 else [drum]); want[f'_L{i}_Fixed'] = fixed[i]
    for i in range(2): want[f'_L{i}_Piece'] = [speck] + small['box']
    for s, q in want.items():
        o = join(q, f'SM_GR12{s}_LOD{L}'); made.append(o); b = [v.co for v in o.data.vertices]
        report[o.name] = len(o.data.polygons); print('MADE', o.name, len(o.data.polygons), 'box', [round(min(c[i] for c in b) * 100, 2) for i in range(3)], [round(max(c[i] for c in b) * 100, 2) for i in range(3)])
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/export/{o.name}.fbx', use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, path_mode='STRIP')
for o in list(bpy.data.objects):
    if o not in made: bpy.data.objects.remove(o)
for o in made: o.hide_viewport = o.hide_render = not o.name.endswith('LOD0')
skin_uv.save(skin, OUT + '/skin.json'); bpy.ops.wm.save_as_mainfile(filepath=OUT + '/levels.blend'); print('BUILT', len(made))

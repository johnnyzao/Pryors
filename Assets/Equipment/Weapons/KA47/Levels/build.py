"""KA-47 levels for the game. The approved mesh and UV are read, never changed.
blender -b <Base/final.blend> --python-exit-code 1 -P build.py -- <Levels folder>
L0 Standard, L1 Enhanced, L2 Masterwork: whole gun, _Fixed without magazine and, for L2, its own _Piece.
Slot 0 keeps the approved sheet, so a finish still covers the gun. Slot 1 is the sheet of the new parts."""
import bpy, bmesh, math, os, sys, numpy as np
ROOT = os.path.abspath(__file__).replace('\\', '/').split('/Assets/')[0]; sys.path.insert(0, ROOT + '/.agents/skills/pryors-weapons/scripts'); import skin_uv
sys.path.insert(0, ROOT + '/Assets/Equipment/Weapons/KA47/Slim'); import slim   # the thin shape, last of all
from mathutils import Vector
OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); sc = bpy.context.scene
NEAR = [True, False, False, False]; ROUND = [24, 14, 10, 6]
# patch: x0, y0 (from the bottom), width, height in pixels of 1024
PATCH = dict(enamel=(0, 0, 512, 1024), wood=(512, 0, 256, 512), steel=(512, 512, 256, 512), enamel_e=(768, 512, 64, 512), steel_e=(832, 512, 64, 512), wood_e=(896, 512, 64, 512), glass=(960, 768, 64, 256), dot=(960, 640, 64, 128), hole=(960, 512, 64, 128))
NAMES = list(PATCH); DENS = 34.
def sheet(name, folder, tag):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']
    def tex(k, cs):
        t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{folder}/T_{tag}_{k}.png'); t.image.colorspace_settings.name = cs; return t
    n.links.new(tex('BaseColor', 'sRGB').outputs[0], b.inputs['Base Color']); r = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(tex('ORM', 'Non-Color').outputs[0], r.inputs[0])
    n.links.new(r.outputs[1], b.inputs['Roughness']); n.links.new(r.outputs[2], b.inputs['Metallic'])
    k = n.nodes.new('ShaderNodeNormalMap'); n.links.new(tex('Normal', 'Non-Color').outputs[0], k.inputs[1]); n.links.new(k.outputs[0], b.inputs['Normal']); return m
for m in bpy.data.materials: m.name = 'base_' + m.name
GUN = sheet('M_KA47', ROOT + '/Assets/Equipment/Weapons/KA47/Base/textures', 'KA47'); NEW = sheet('M_KA47_Parts', ROOT + '/Assets/Equipment/Weapons/KA47/Levels/textures', 'KA47_Parts')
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
            if k in ('hole', 'dot', 'glass'): a = (0, 0)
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
BORE = 6.1   # height of the barrel
def screw(L, x, z, s, y0, r=.4): return turn([(s * y0, r), (s * (y0 + .24), r), (s * (y0 + .31), r * .78), (s * (y0 + .31), .01)], 0, 'steel', L, 'y', (x, z), [14, 8][L])
def sight(L):
    B = .08 if L == 0 else 0; C = 14.95; q = []; n = [24, 16, 12, 8][L]
    for s in (-1, 1): # bridge over the iron sights, screwed to their block
        p = [(22.3, 8.75), (24.9, 8.75), (25.3, 9.15), (25.3, 10.4), (24.9, 11.6), (25.6, 13.1), (21.3, 13.1), (22.2, 11.6), (21.9, 10.4), (21.9, 9.15)] if L < 2 else [(22., 8.75), (25.2, 8.75), (24.9, 11.6), (25.6, 13.1), (21.3, 13.1), (22.2, 11.6)]
        y = sorted((s * 2.02, s * 2.36)); tool = plate([(22.9, 10.35), (24.3, 10.35), (24.3, 11.7), (23.9, 12.1), (23.3, 12.1), (22.9, 11.7)], *sorted((s * 1.5, s * 3)), 'enamel', 3) if L < 2 else None
        q.append(plate(p, *y, 'enamel', L, B, tool))
        if L < 2: q += [screw(L, x, 9.45, s, 2.3) for x in (22.75, 24.45)]
    q.append(plate([(20.4, 12.86), (26.6, 12.86), (26.6, 13.2), (26.2, 13.5), (20.8, 13.5), (20.4, 13.2)] if L < 2 else [(20.4, 12.86), (26.6, 12.86), (26.2, 13.5), (20.8, 13.5)], -2.36, 2.36, 'enamel', L, B))
    out = [(19.3, 1.72), (19.5, 1.8), (20.6, 1.8), (20.75, 1.56), (21.5, 1.56), (21.6, 1.72), (22.5, 1.72), (22.6, 1.56), (24.4, 1.56), (24.5, 1.72), (25.4, 1.72), (25.5, 1.56), (25.8, 1.56), (25.95, 1.82), (26.9, 1.82), (27.05, 1.72)] if L < 2 else [(19.3, 1.8), (20.7, 1.7), (25.7, 1.65), (27.05, 1.8)]
    T = [2 * math.pi * i / n for i in range(n)]; R = lambda pr: [[(a, r * math.cos(t), C + r * math.sin(t)) for t in T] for a, r in pr]
    if L < 3: # an open tube with a coated lens near each end
        q.append(loft(R(out + [(27.05, 1.42), (19.3, 1.42)]), 'enamel', L, ring=True)); q += [turn([(26.5, 1.45), (26.54, 1.45)], C, 'glass', L, n=n), turn([(19.9, 1.45), (19.94, 1.45)], C, 'glass', L, n=n)]
    else: q.append(loft(R(out), 'enamel', L))
    if L < 2:
        q.append(plate([(21.2, 13.4), (25.8, 13.4), (25.2, 13.9), (21.8, 13.9)], -.95, .95, 'enamel', L)); m = [20, 12][L]; q.append(turn([(-1.4, .72), (-2.35, .72), (-2.45, .62)], 0, 'steel', L, 'y', (23.5, C), m))
        q.append(turn([(19.87, .09), (19.90, .09)], C, 'dot', L, n=8))
    if L < 3:
        m = [20, 12, 8][L]; q.append(loft([[(23.5 + r * math.cos(2 * math.pi * i / m), r * math.sin(2 * math.pi * i / m), z) for i in range(m)] for z, r in ((C + 1.4, .72), (C + 2.2, .72), (C + 2.3, .62))], 'steel', L))
    return q
def brake(L):
    p = [(57.95, 1.5), (58.05, 1.66), (59.2, 1.66), (59.3, 1.56), (59.5, 1.56), (59.6, 1.82), (64.6, 1.82), (64.85, 1.64), (64.9, .55)] if L < 2 else [(57.95, 1.66), (59.5, 1.66), (59.6, 1.82), (64.9, 1.75)]
    o = turn(p, BORE, 'steel', L)
    if L < 2:
        for i in range(3): # slanted cuts through both sides
            x = 60.35 + i * 1.42; tool = loft([[(x + a + .29 * (z - BORE), y, z) for a, z in ((0, 5.55), (.68, 5.55), (.68, 8.6), (0, 8.6))] for y in (-3, 3)], 'hole', 3); m = o.modifiers.new('c', 'BOOLEAN'); m.object = tool; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'
            bpy.context.view_layer.update(); d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = d; bpy.data.objects.remove(tool)
        b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=.004); bmesh.ops.triangulate(b, faces=b.faces); b.to_mesh(o.data); b.free(); o.data.set_sharp_from_angle(angle=math.radians(34))
        q = o.modifiers.new('n', 'WEIGHTED_NORMAL'); q.keep_sharp = True; bpy.context.view_layer.update(); d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = d
        return [o, turn([(59.7, 1.12), (64.5, 1.12)], BORE, 'hole', L, n=12), turn([(64.89, .56), (64.91, .56), (64.91, .01)], BORE, 'hole', L, n=12)]
    return [o]
def silencer(L):
    ring = lambda a: [(a, 2.21), (a + .04, 2.3), (a + .34, 2.3), (a + .38, 2.21)]
    p = [(60.4, 1.95), (60.6, 2.21), (63., 2.21), (63.06, 2.15), (63.2, 2.15), (63.26, 2.21)] + ring(65.2) + ring(66.) + ring(66.8) + [(73.4, 2.21), (73.46, 2.15), (73.6, 2.15), (73.66, 2.21), (75.2, 2.21), (75.5, 2.), (75.55, .62)] if L < 2 else [(60.4, 2.1), (60.6, 2.22), (75.3, 2.22), (75.55, 1.95)]
    q = [turn(p, BORE, 'enamel', L), turn([(58., 1.75), (58.1, 1.92), (60.1, 1.92), (60.45, 1.82)], BORE, 'steel', L)]
    if L < 3: q.append(turn([(75.54, .6), (75.57, .6), (75.57, .01)], BORE, 'hole', L, n=[16, 10, 8][L]))
    if L == 0:
        for i in range(18): # knurled collar
            t = 2 * math.pi * i / 18; c, s = math.cos(t), math.sin(t); q.append(loft([[(x, r * c - w * s, BORE + r * s + w * c) for r, w in ((1.88, .24), (2.03, .16), (2.03, -.16), (1.88, -.24))] for x in (58.35, 59.85)], 'steel', L))
    return q
def stop(L): # walnut, ahead of the hand
    p = [(34.9, 3.9), (38.15, 3.9), (38.1, 2.7), (37.75, 1.2), (37.1, .35), (36.45, .45), (36.15, 1.4), (35.75, 2.5), (34.9, 3.05)] if L < 3 else [(34.9, 3.9), (38.15, 3.9), (37.1, .35), (36.45, .45)]
    r = [(-1, .92), (-.72, 1.35), (.72, 1.35), (1, .92)] if L < 2 else [(-1, 1.25), (1, 1.25)]
    q = [loft([[(36.7 + (x - 36.7) * (.86 if abs(y) == 1 and L < 2 else 1), (1.35 if abs(y) == 1 else .98) * (1 if y > 0 else -1) if L < 2 else y * w, 2.2 + (z - 2.2) * (.9 if abs(y) == 1 and L < 2 and z < 3.5 else 1)) for x, z in p] for y, w in r], 'wood', L, .1 if L == 0 else 0)]
    if L < 3: q.append(plate([(34.5, 3.55), (38.5, 3.55), (38.5, 4.), (34.5, 4.)], -1.75, 1.75, 'enamel', L, .08))
    return q
def guides(L): # cheeks beside the opening and a long release lever
    q = []; S = [(3.55, 0, 12.3, 18.3), (3.2, 0, 11.95, 18.65), (1.5, 0, 11.95, 18.65), (1.15, .05, 12.1, 18.5), (.75, .32, 12.5, 18.1)]; S = S if L < 2 else [S[1], S[2], S[4]]
    for s in (-1, 1):
        q.append(loft([[(x0, s * (2.36 + f), z), (x1, s * (2.36 + f), z + .02 * (x1 - x0)), (x1, s * (2.62 + f), z + .02 * (x1 - x0)), (x0, s * (2.62 + f), z)] for z, f, x0, x1 in S], 'enamel', L, .06))
        if L < 2: q += [screw(L, x, 2.45, s, 2.5, .34) for x in (12.9, 17.7)]
    if L < 3: q.append(plate([(9.75, -.5), (10.75, -.5), (10.9, -1.8), (10.55, -3.2), (9.9, -3.95), (9.35, -3.85), (9.7, -3.), (9.95, -1.8)] if L < 2 else [(9.75, -.5), (10.75, -.5), (10.7, -3.), (9.5, -3.9)], -1.35, 1.35, 'steel', L, .12))
    return q
ARC, LEAN, HALF = 25., math.radians(60), 3.36
def at(s, u, y): # s down the magazine, u to the muzzle: it starts at the approved cut and leans forward along one circle
    a = LEAN * s / ARC; R = ARC / LEAN; return (14.83 + R * (1 - math.cos(a)) + math.cos(a) * u, y, 2.33 - R * math.sin(a) + math.sin(a) * u)
def sweep(half, s0, s1, kind, L, n, bevel=0): return loft([[at(s0 + (s1 - s0) * i / n, u, y) for u, y in half + [(u, -y) for u, y in half[::-1]]] for i in range(n + 1)], kind, L, bevel)
def boxy(w, c=.3, h=HALF): return [(-h, w - c * 1.6), (-h + c * 1.5, w), (h - c * 1.5, w), (h, w - c * 1.6)]
def magazine(L): # forty five in pressed steel: long ribs, cross ribs near the floor, straps on both edges
    n = [14, 9, 6, 3][L]; q = [sweep(boxy(1.84), 0, 24.4, 'enamel', L, n, .05)]
    q.append(sweep(boxy(2.12, .3, HALF + .26), 24.2, 25.2, 'steel', L, 1, .1))
    if L < 2:
        m = [10, 7][L]; P = [(-1, 1.8), (-.72, 2.03), (-.3, 2.12), (.3, 2.12), (.72, 2.03), (1, 1.8)] if L == 0 else [(-1, 1.8), (-.4, 2.12), (.4, 2.12), (1, 1.8)]
        for d in (-1, 1):
            for u in (-1.75, 0, 1.75): q.append(loft([[at(3.6 + 15 * i / m, u + .42 * a, d * (1.8 + (y - 1.8) * (.05 if i in (0, m) else 1))) for a, y in P] for i in range(m + 1)], 'enamel', L))
            for s in (20., 21.3, 22.6): q.append(loft([[at(s + .38 * a, u, d * (1.8 + (y - 1.8) * k)) for a, y in P] for u, k in ((-2.7, .05), (-2.4, 1), (2.4, 1), (2.7, .05))], 'enamel', L))
        q += [sweep([(-HALF - .16, 1.), (-HALF + .5, 1.)], .6, 24.3, 'steel', L, m), sweep([(HALF - .5, 1.), (HALF + .16, 1.)], 2.4, 24.3, 'steel', L, m)]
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
def join(objs, name):
    c = []
    for o in objs:
        q = o.copy(); q.data = o.data.copy(); sc.collection.objects.link(q); c.append(q)
    bpy.ops.object.select_all(action='DESELECT')
    for o in c: o.hide_viewport = o.hide_render = False; o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = c[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name
    assert [m.name for m in o.data.materials] == ['M_KA47', 'M_KA47_Parts'], (name, [m.name for m in o.data.materials]); assert [u.name for u in o.data.uv_layers] == ['UVMap', 'Skin'], (name, [u.name for u in o.data.uv_layers]); return o
report, made, skin = {}, [], None
for L in range(4):
    body, mag = bpy.data.objects[f'KA47_body_L{L}'], bpy.data.objects[f'KA47_mag_L{L}']; gun, straight = (finish(*keep(o, [True] * len(o.data.polygons))) for o in (body, mag))
    new = {n: fn(L) for n, fn in dict(sight=sight, brake=brake, silencer=silencer, stop=stop, guides=guides, magazine=magazine).items()}
    for k, q in new.items():
        print('PART', L, k, sum(len(o.data.polygons) for o in q))
        for o in q: o.data.transform(__import__('mathutils').Matrix.Scale(.01, 4))
    bpy.context.view_layer.update(); skin = skin or skin_uv.plan(new)   # the second UV, for skins: LOD0 decides, the others follow
    for k, q in new.items():
        for o in q: skin_uv.apply(o, skin, k)
    for o in [gun, straight] + sum(new.values(), []): o.data.uv_layers[0].name = 'UVMap'
    for o in (gun, straight): skin_uv.empty(o)
    slim.gun(gun, L); slim.gun(straight, L)
    for k, q in new.items():
        for o in q: slim.part(o, k)
    base = [join([gun, straight], f'SM_KA47_LOD{L}'), join([gun], f'SM_KA47_Fixed_LOD{L}'), join([straight], f'SM_KA47_Piece_LOD{L}')]; made += base
    for o in base:
        report[o.name] = len(o.data.polygons)
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/../Base/export/{o.name}.fbx', use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, path_mode='STRIP')
    fixed = [[gun], [gun] + new['sight'] + new['stop'] + new['brake'], [gun] + new['sight'] + new['stop'] + new['silencer'] + new['guides']]
    want = {}
    for i in range(3): want[f'_L{i}'] = fixed[i] + ([straight] if i < 2 else new['magazine']); want[f'_L{i}_Fixed'] = fixed[i]
    want['_L2_Piece'] = new['magazine']
    for s, q in want.items():
        o = join(q, f'SM_KA47{s}_LOD{L}'); made.append(o); b = [v.co for v in o.data.vertices]
        report[o.name] = len(o.data.polygons); print('MADE', o.name, len(o.data.polygons), 'box', [round(min(c[i] for c in b) * 100, 2) for i in range(3)], [round(max(c[i] for c in b) * 100, 2) for i in range(3)])
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/export/{o.name}.fbx', use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, path_mode='STRIP')
for o in list(bpy.data.objects):
    if o not in made: bpy.data.objects.remove(o)
for o in made: o.hide_viewport = o.hide_render = not o.name.endswith('LOD0')
skin_uv.save(skin, OUT + '/skin.json'); bpy.ops.wm.save_as_mainfile(filepath=OUT + '/levels.blend'); print('BUILT', len(made))

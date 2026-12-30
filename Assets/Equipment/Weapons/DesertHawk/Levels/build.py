"""Desert Hawk levels for the game. The approved mesh and UV are read, never changed.
blender -b <Base/final.blend> --python-exit-code 1 -P build.py -- <Levels folder>
L0 Standard, L1 Enhanced, L2 Masterwork: whole gun and _Fixed without magazine. Every level reloads with the approved _Piece.
Slot 0 keeps the approved sheet, so a finish still covers the gun. Slot 1 is the sheet of the new parts."""
import bpy, bmesh, math, os, sys, numpy as np
from mathutils import Vector
OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); sc = bpy.context.scene
sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../../../../.agents/skills/pryors-weapons/scripts')); import skin_uv
NEAR = [True, False, False, False]; ROUND = [28, 16, 10, 6]
# patch: x0, y0 (from the bottom), width, height in pixels of 1024
PATCH = dict(dark=(0, 0, 1024, 512), alu=(0, 512, 640, 512), dark_e=(640, 512, 64, 512), alu_e=(704, 512, 64, 512), hole=(768, 512, 64, 256), lens=(832, 512, 64, 256), dot=(896, 512, 64, 256))
NAMES = list(PATCH); DENS = 40.
def sheet(name, folder, tag):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']
    def tex(k, cs):
        t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{folder}/T_{tag}_{k}.png'); t.image.colorspace_settings.name = cs; return t
    n.links.new(tex('BaseColor', 'sRGB').outputs[0], b.inputs['Base Color']); r = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(tex('ORM', 'Non-Color').outputs[0], r.inputs[0])
    n.links.new(r.outputs[1], b.inputs['Roughness']); n.links.new(r.outputs[2], b.inputs['Metallic'])
    k = n.nodes.new('ShaderNodeNormalMap'); n.links.new(tex('Normal', 'Non-Color').outputs[0], k.inputs[1]); n.links.new(k.outputs[0], b.inputs['Normal']); return m
for m in bpy.data.materials: m.name = 'base_' + m.name
GUN = sheet('M_DesertHawk', OUT + '/../Base/textures', 'DesertHawk'); NEW = sheet('M_DesertHawk_Parts', OUT + '/textures', 'DesertHawk_Parts')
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
    for t in tool:   # the walls of a cut take the material of the cutter
        t.data.materials.clear(); [t.data.materials.append(m) for m in TMP]; t.data.polygons.foreach_set('material_index', [NAMES.index(t['kind'])] * len(t.data.polygons)); q = o.modifiers.new('c', 'BOOLEAN'); q.object = t; q.operation = 'DIFFERENCE'; q.solver = 'EXACT'
    bpy.context.view_layer.update(); d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = d
    b = bmesh.new(); b.from_mesh(d); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=.004); bmesh.ops.triangulate(b, faces=b.faces); b.to_mesh(d); b.free()
    for t in tool: bpy.data.objects.remove(t)
    while d.uv_layers: d.uv_layers.remove(d.uv_layers[0])   # the cutter brings its own, and its corner normals
    for k in ('custom_normal', 'sharp_edge', 'sharp_face'):
        if k in d.attributes: d.attributes.remove(d.attributes[k])
    uv = d.uv_layers.new(name='UVMap'); V = np.array([v.co[:] for v in d.vertices]); lo, hi = V.min(0), V.max(0); mid = (lo + hi) / 2; long = int(np.argmax(hi - lo))
    for p in d.polygons:
        k = NAMES[p.material_index]; x, y, w, h = PATCH[k]; ax = int(np.argmax(np.abs(p.normal[:])))
        for li in p.loop_indices:
            c = V[d.loops[li].vertex_index] - mid
            if k in ('hole', 'dot', 'lens'): a = (0, 0)
            elif k.endswith('_e'): a = (sum(c[i] for i in range(3) if i != long) * 2 % 24 - 12, c[long] * DENS)
            else:
                i, j = [i for i in range(3) if i != ax]
                a = (c[i] * DENS, c[j] * DENS)   # the brushing runs along the barrel
            uv.data[li].uv = ((x + w / 2 + max(-w / 2 + 3, min(w / 2 - 3, a[0]))) / 1024, (y + h / 2 + max(-h / 2 + 3, min(h / 2 - 3, a[1]))) / 1024)
    d.materials.clear(); d.materials.append(GUN); d.materials.append(NEW); d.polygons.foreach_set('material_index', [1] * len(d.polygons))
    d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(50 if bevel and NEAR[L] else 34))
    q = o.modifiers.new('n', 'WEIGHTED_NORMAL'); q.keep_sharp = True; d2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = d2; o['kind'] = kind
    return o
def loft(rings, kind, L, bevel=0, caps=True, ring=False, tool=None):
    n = len(rings[0]); R = len(rings); v = [p for r in rings for p in r]
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) % R * n + (j + 1) % n, (i + 1) % R * n + j) for i in range(R if ring else R - 1) for j in range(n)]
    if caps and not ring: f += [tuple(range(n)), tuple(range((R - 1) * n, R * n))]
    return make(v, f, kind, bevel, L, tool)
def plate(prof, y0, y1, kind, L, bevel=0, tool=None): return loft([[(x, y0, z) for x, z in prof], [(x, y1, z) for x, z in prof]], kind, L, bevel, tool=tool)
def turn(prof, kind, L, axis='x', at=(0, 7.25), n=None, caps=True):   # at: the other two axes, in order
    n = n or ROUND[L]; T = [2 * math.pi * i / n for i in range(n)]; C = [(math.cos(t), math.sin(t)) for t in T]
    put = dict(x=lambda a, u, w: (a, at[0] + u, at[1] + w), y=lambda a, u, w: (at[0] + u, a, at[1] + w), z=lambda a, u, w: (at[0] + u, at[1] + w, a))[axis]
    return loft([[put(a, r * c, r * s) for c, s in C] for a, r in prof], kind, L, caps=caps)
def sect(prof, x0, x1, kind, L, bevel=0, tool=None): return loft([[(x, y, z) for y, z in prof] for x in (x0, x1)], kind, L, bevel, tool=tool)

BZ = 7.25   # the line of the barrel
def sight(L): # low open sight on the ribs of the barrel, which never move
    x = 12.; P = lambda q, a, b, k, bv, tool=None: plate([(x + u, z) for u, z in q], a, b, k, L, bv, tool)
    q = [P([(-.15, 7.98), (3.35, 7.98), (3.35, 8.45), (3.15, 8.62), (.05, 8.62), (-.15, 8.45)] if L < 2 else [(-.15, 7.98), (3.35, 7.98), (3.35, 8.6), (-.15, 8.6)], -1.33, 1.33, 'dark', .05)]
    w = [(-1.02, 8.86), (1.02, 8.86), (1.03, 9.5), (.78, 9.79), (-.78, 9.79), (-1.03, 9.5)]; tool = loft([[(x + a, y, z) for y, z in w] for a in (1.2, 4)], 'dark', 3) if L < 3 else None
    q.append(P([(0, 8.5), (3.2, 8.5), (3.2, 9.75), (2.98, 10.02), (2.45, 10.02), (2.15, 9.75), (1.75, 8.98), (1.45, 8.82), (.12, 8.78), (0, 8.68)] if L < 2 else [(0, 8.5), (3.2, 8.5), (3.2, 9.75), (2.98, 10.02), (2.45, 10.02), (1.6, 8.85), (0, 8.75)], -1.3, 1.3, 'dark', .09, tool))
    if L < 2:
        for s in (-1, 1): q += [turn([(s * 1.28, .2), (s * 1.40, .2), (s * 1.42, .17), (s * 1.42, .01)], 'alu', L, 'y', (x + u, 8.27), 14 - 6 * L) for u in (.6, 2.6)]
        n = 10; o = make([(x + 2.68, .05 * math.cos(2 * math.pi * i / n), 9.28 + .05 * math.sin(2 * math.pi * i / n)) for i in range(n)], [tuple(range(n))], 'dot', 0, L)
        if o.data.polygons[0].normal.x > 0: o.data.flip_normals()
        q.append(o)
    return q
def slab(x, yt, zb, r=.42, zt=4.25, L=0):
    h = [(yt, zt), (yt, zb + r), (yt - r * .3, zb + r * .3), (yt - r, zb)] if L < 2 else [(yt, zt), (yt, zb + r), (yt - r, zb)]
    return [(x, -y, z) for y, z in h] + [(x, y, z) for y, z in h[::-1]]
def weight(L): # steel ahead of the guard, clear of the finger
    S = [(10.35, 1.30, 3.45, .3), (10.75, 1.36, 2.75), (11.3, 1.36, 2.32), (17.6, 1.36, 2.32), (18.15, 1.36, 2.72), (18.4, 1.28, 3.25, .3)]
    tool = [plate([(11.6, 3.02), (17.3, 3.02), (17.3, 3.20), (11.6, 3.20)], *sorted((s * 1.27, s * 2)), 'hole', 3) for s in (-1, 1)] if L < 2 else None
    q = [loft([slab(*a, L=L) for a in (S if L < 3 else S[::2] + S[-1:])], 'dark', L, .05, tool=tool)]
    if L < 2: q += [turn([(s * 1.33, .24), (s * 1.43, .24), (s * 1.45, .21), (s * 1.45, .01)], 'alu', L, 'y', (x, 3.72), 14 - 6 * L) for s in (-1, 1) for x in (11.9, 17.)]
    return q
def laser(L): # the nose of the weight
    S = [(17.9, 1.40, 2.24, .36, 3.9), (18., 1.46, 2.18, .4, 3.92), (19.35, 1.46, 2.18, .4, 3.92), (19.6, 1.32, 2.32, .36, 3.8)]; at = (0, 3.05)
    q = [loft([slab(*a, L=L) for a in (S if L < 2 else [S[1], S[3]])], 'dark', L, .045, tool=turn([(19.2, .52), (21, .52)], 'hole', 3, at=at, n=[24, 14][L]) if L < 2 else None)]
    if L < 2:
        q.append(turn([(19.45, .50), (19.72, .50), (19.72, .66), (19.45, .66)], 'alu', L, at=at, n=[24, 14][L], caps=False))
        q += [turn([(s * 1.44, .36), (s * 1.66, .36), (s * 1.70, .30), (s * 1.70, .01)], 'alu', L, 'y', (18.7, 3.1), 20 - 8 * L) for s in (-1, 1)]
    if L < 3: q.append(turn([(19.21, .5), (19.42, .5), (19.5, .3), (19.52, .01)] if L < 2 else [(19.55, .5), (19.63, .5)], 'lens', L, at=at, n=[24, 14, 8][L]))
    return q
half = [(.55, 4.2), (1., 4.32), (1.42, 4.55), (1.7, 4.95), (1.765, 5.3), (1.765, 5.75), (1.36, 6.62), (1.24, 7.), (1.24, 7.97), (1., 8.25), (.6, 8.45)]
def outline(x, k, L): h = half if L < 2 else half[::3] + half[-1:]; return [(x, y * k, BZ + (z - BZ) * k) for y, z in h] + [(x, -y * k, BZ + (z - BZ) * k) for y, z in h[::-1]]
def back(r): return [(a - max(0, 5.75 - z) * .42, y, z) for a, y, z in r]     # the approved crown leans back below
def octo(x, k, r=2.02): return [(x, r * k * math.cos(math.pi * (i + .5) / 4), BZ + r * k * math.sin(math.pi * (i + .5) / 4)) for i in range(8)]
def silencer(L): # a sleeve with the outline of the muzzle, eight flat sides and two steel bands
    q = [loft([back(outline(20.20, .99, L)), back(outline(20.28, 1.035, L)), outline(21.05, 1.035, L), outline(21.2, .95, L)] if L < 2 else [back(outline(20.2, 1.035, L)), outline(21.2, 1., L)], 'alu', L)]
    if L < 2: q.append(turn([(21.1, 1.5), (21.12, 1.62), (21.55, 1.62), (21.57, 1.5)], 'dark', L, n=[36, 20][L]))
    q.append(loft([octo(21.45 if L < 2 else 21.15, .86), octo(21.65, 1), octo(32.85, 1), octo(33.2, .86)], 'dark', L, .06, tool=turn([(31, .66), (35, .66)], 'hole', 3, n=[24, 14][L]) if L < 2 else None))
    q.append(turn([(31.02, .655), (31.04, .01)] if L < 2 else [(33.19, .62), (33.21, .62)], 'hole', L, n=[24, 14, 8, 6][L]))
    if L < 3: q += [loft([octo(x, 1.03), octo(x + .42, 1.03)], 'alu', L, .03) for x in (22.5, 31.5)]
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
def seed(): # one small face of the slot of the parts, closed inside the grip of the Standard: without it the import drops the slot
    me = bpy.data.meshes.new('seed'); me.from_pydata([(0, 0, 0), (.001, 0, 0), (0, .001, 0)], [], [(0, 1, 2)]); me.uv_layers.new(name='UVMap')
    me.materials.append(GUN); me.materials.append(NEW); me.polygons[0].material_index = 1; o = bpy.data.objects.new('seed', me); sc.collection.objects.link(o); return o
def join(objs, name):
    c = []
    for o in objs:
        q = o.copy(); q.data = o.data.copy(); sc.collection.objects.link(q); c.append(q)
    bpy.ops.object.select_all(action='DESELECT')
    for o in c: o.hide_viewport = o.hide_render = False; o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = c[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name
    assert [m.name for m in o.data.materials] == ['M_DesertHawk', 'M_DesertHawk_Parts'], (name, [m.name for m in o.data.materials]); assert [u.name for u in o.data.uv_layers] == ['UVMap', 'Skin'], (name, [u.name for u in o.data.uv_layers]); return o
report, made, skin = {}, [], None
for L in range(4):
    body, mag = bpy.data.objects[f'DESERTHAWK_body_L{L}'], bpy.data.objects[f'DESERTHAWK_mag_L{L}']
    gun, straight = (finish(*keep(o, [True] * len(o.data.polygons))) for o in (body, mag))
    small = {n: fn(L) for n, fn in (('sight', sight), ('weight', weight), ('laser', laser), ('silencer', silencer))}
    for q in small.values():
        for o in q: o.data.transform(__import__('mathutils').Matrix.Scale(.01, 4))
    skin = skin or skin_uv.plan(small)   # the second UV, for skins: LOD0 decides, the others follow
    for n, q in small.items():
        for o in q: skin_uv.apply(o, skin, n)
    fixed = [[gun, seed()], [gun] + small['sight'] + small['weight'], [gun] + small['sight'] + small['weight'] + small['laser'] + small['silencer']]
    for o in {id(o): o for q in fixed + [[straight]] for o in q}.values():
        o.data.uv_layers[0].name = 'UVMap'
        if 'Skin' not in o.data.uv_layers: skin_uv.empty(o)
    want = {}
    for i in range(3): want[f'_L{i}'] = fixed[i] + [straight]; want[f'_L{i}_Fixed'] = fixed[i]
    for s, q in want.items():
        o = join(q, f'SM_DesertHawk{s}_LOD{L}'); made.append(o); b = [v.co for v in o.data.vertices]
        report[o.name] = len(o.data.polygons); print('MADE', o.name, len(o.data.polygons), 'box', [round(min(c[i] for c in b) * 100, 2) for i in range(3)], [round(max(c[i] for c in b) * 100, 2) for i in range(3)])
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/export/{o.name}.fbx', use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, path_mode='STRIP')
for o in list(bpy.data.objects):
    if o not in made: bpy.data.objects.remove(o)
for o in made: o.hide_viewport = o.hide_render = not o.name.endswith('LOD0')
skin_uv.save(skin, OUT + '/skin.json'); bpy.ops.wm.save_as_mainfile(filepath=OUT + '/levels.blend'); print('BUILT', len(made))

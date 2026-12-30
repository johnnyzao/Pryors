"""R-38 levels for the game. The approved mesh, cylinder and UV are read, never changed.
blender -b --factory-startup --python-exit-code 1 -P build.py
L1 Enhanced: red dot and weight. L2 Masterwork: long barrel sleeve, red dot and wide cylinder catch.
Each is the whole gun and its _Fixed, without the cylinder, which stays the approved SM_R38_Piece. L0 Standard is the
approved gun, copied by import.py. Slot 0 keeps the approved sheet, so a finish still covers the gun. Slot 1 is the new parts."""
import bpy, bmesh, math, sys, numpy as np
from pathlib import Path
OUT = Path(__file__).resolve().parent; W = OUT.parent
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sys.path.insert(0, str(Path(__file__).resolve().parents[5] / '.agents/skills/pryors-weapons/scripts')); import skin_uv
Z = np.load(W / 'Base/levels.npz', allow_pickle=False); D = np.load(W / 'Opening/parts.npz', allow_pickle=False); FLIP = np.array([1, -1, 1.])
PATCH = dict(blue=(0, 512, 1024, 512), black=(0, 128, 512, 384), steel=(512, 128, 384, 384), blue_e=(896, 128, 64, 384), black_e=(960, 128, 64, 384), steel_e=(896, 0, 64, 128), hole=(0, 0, 128, 128), dot=(128, 0, 64, 128), plain=(192, 0, 704, 128))
NAMES = list(PATCH); DENS = 58.
def sheet(name, folder, tag):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']
    def tex(k, cs):
        t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(folder / f'T_{tag}_{k}.png')); t.image.colorspace_settings.name = cs; return t
    n.links.new(tex('BaseColor', 'sRGB').outputs[0], b.inputs['Base Color']); r = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(tex('ORM', 'Non-Color').outputs[0], r.inputs[0])
    n.links.new(r.outputs[1], b.inputs['Roughness']); n.links.new(r.outputs[2], b.inputs['Metallic'])
    k = n.nodes.new('ShaderNodeNormalMap'); n.links.new(tex('Normal', 'Non-Color').outputs[0], k.inputs[1]); n.links.new(k.outputs[0], b.inputs['Normal']); return m
GUN = sheet('M_R38', W / 'Opening/textures', 'R38'); NEW = sheet('M_R38_Parts', OUT / 'textures', 'R38_Parts')
TMP = [bpy.data.materials.new('tmp_' + k) for k in NAMES]
def approved(name, p, n, uv):
    v = p.reshape(-1, 3) * .01; u, k = np.unique(v.round(7), axis=0, return_inverse=True); f = k.reshape(-1, 3)
    m = bpy.data.meshes.new(name); m.from_pydata(u.tolist(), [], f.tolist()); assert len(m.polygons) == len(f)
    m.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.reshape(-1).astype('f4')); m.polygons.foreach_set('use_smooth', [True] * len(f)); m.normals_split_custom_set(n.reshape(-1, 3).tolist())
    m.materials.append(GUN); m.materials.append(NEW); o = bpy.data.objects.new(name, m); sc.collection.objects.link(o); return o
def body(L, sight): k = (Z[f'obj{L}'] == 'body') & (sight | (Z[f'part{L}'] != 7)); return approved('body', Z[f'p{L}'][k], Z[f'n{L}'][k], Z[f'uv{L}'][k])
def cylinder(L):
    if L < 2: return approved('cylinder', (D[f'Piece{L}_p'] * FLIP)[:, ::-1], (D[f'Piece{L}_n'] * FLIP)[:, ::-1], D[f'Piece{L}_uv'][:, ::-1])
    k = Z[f'obj{L}'] == 'cylinder'; return approved('cylinder', Z[f'p{L}'][k], Z[f'n{L}'][k], Z[f'uv{L}'][k])

def raw(verts, faces, kind):
    """Game centimetres in, Blender centimetres out."""
    me = bpy.data.meshes.new('part'); me.from_pydata([(x, -y, z) for x, y, z in verts], [], faces)
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    o = bpy.data.objects.new('part', me); sc.collection.objects.link(o)
    for t in TMP: me.materials.append(t)
    me.polygons.foreach_set('material_index', [NAMES.index(kind)] * len(me.polygons)); return o
def baked(o):
    bpy.context.view_layer.update(); d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = d; return d
def done(o, L, bevel=0, tools=()):
    for t in tools:
        q = o.modifiers.new('c', 'BOOLEAN'); q.object = t; q.operation = 'DIFFERENCE'; q.solver = 'EXACT'
    if tools:
        d = baked(o); [bpy.data.objects.remove(t) for t in tools]
        b = bmesh.new(); b.from_mesh(d); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.002); bmesh.ops.dissolve_limit(b, angle_limit=math.radians(.5), verts=b.verts, edges=b.edges, delimit={'MATERIAL'}); b.to_mesh(d); b.free()
    if bevel and L == 0:
        kind = NAMES[o.data.polygons[0].material_index]
        # only the edges seen from outside: the short ones around an inner hole would shrink every other bevel to nothing
        d = o.data; b = bmesh.new(); b.from_mesh(d); w = b.edges.layers.float.new('bevel_weight_edge'); dark = NAMES.index('hole')
        for e in b.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(30) and all(f.material_index != dark for f in e.link_faces): e[w] = 1
        b.to_mesh(d); b.free()
        q = o.modifiers.new('b', 'BEVEL'); q.width = bevel; q.segments = 1; q.limit_method = 'WEIGHT'; q.material = NAMES.index(kind + '_e'); q.use_clamp_overlap = True
    d = baked(o); b = bmesh.new(); b.from_mesh(d); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=.003); bmesh.ops.triangulate(b, faces=b.faces); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=.002); bmesh.ops.triangulate(b, faces=b.faces); b.to_mesh(d); b.free()
    while d.uv_layers: d.uv_layers.remove(d.uv_layers[0])
    uv = d.uv_layers.new(name='UVMap'); V = np.array([v.co[:] for v in d.vertices]); lo, hi = V.min(0), V.max(0); mid = (lo + hi) / 2; long = int(np.argmax(hi - lo))
    for p in d.polygons:
        k = NAMES[p.material_index]; x, y, w, h = PATCH[k]; ax = int(np.argmax(np.abs(p.normal[:])))
        for li in p.loop_indices:
            c = V[d.loops[li].vertex_index] - mid
            if k in ('hole', 'dot'): a = (0, 0)
            elif k.endswith('_e'): a = (sum(c[i] for i in range(3) if i != long) * 6 % 30 - 15, c[long] * 22)
            else: i, j = [i for i in range(3) if i != ax]; a = (c[i] * DENS, c[j] * DENS)
            uv.data[li].uv = ((x + w / 2 + max(3 - w / 2, min(w / 2 - 3, a[0]))) / 1024, (y + h / 2 + max(3 - h / 2, min(h / 2 - 3, a[1]))) / 1024)
    d.materials.clear(); d.materials.append(GUN); d.materials.append(NEW); d.polygons.foreach_set('material_index', [1] * len(d.polygons))
    d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(29))
    q = o.modifiers.new('n', 'WEIGHTED_NORMAL'); q.keep_sharp = True; baked(o); return o
def solid(rings, kind):
    n = len(rings[0]); R = len(rings); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(R - 1) for j in range(n)]
    return raw([p for r in rings for p in r], f + [tuple(range(n)), tuple(range((R - 1) * n, R * n))], kind)
plate = lambda prof, y0, y1, kind: solid([[(x, y, z) for x, z in prof] for y in (y0, y1)], kind)
run = lambda sec, x0, x1, kind: solid([[(x, y, z) for y, z in sec] for x in (x0, x1)], kind)
def turn(prof, kind, n, at=(0, 7.), axis='x'):
    T = [2 * math.pi * (i + .5) / n for i in range(n)]
    return solid([[(a, at[0] + r * math.cos(t), at[1] + r * math.sin(t)) if axis == 'x' else (at[0] + r * math.cos(t), a, at[1] + r * math.sin(t)) for t in T] for a, r in prof], kind)
mir = lambda h: h + [(-y, z) for y, z in reversed(h)]
def slot(x0, x1, z0, z1, L, lean=0):
    n = (6, 3, 2, 1)[L]; r = min(z1 - z0, x1 - x0) / 2; up = (z1 - z0) >= (x1 - x0); c, e = (x0 + x1) / 2, (z0 + z1) / 2; out = []
    for (a, b), st in ([((c, z1 - r), 0), ((c, z0 + r), math.pi)] if up else [((x1 - r, e), -math.pi / 2), ((x0 + r, e), math.pi / 2)]):
        out += [(a + r * math.cos(st + math.pi * i / n), b + r * math.sin(st + math.pi * i / n)) for i in range(n + 1)]
    return [(x + lean * (z - e), z) for x, z in out]
SIDES = (1, -1)
def screw(x, z, y, r, L, sides=SIDES):
    if L > 1: return []
    q = []
    for k in sides:
        q.append(done(turn([(k * (y - .1), r), (k * (y + .08), r), (k * (y + .12), r - .05)], 'steel', (16, 8)[L], (x, z), 'y'), L))
        if L == 0: q.append(done(plate([(x - r * .72, z - .045), (x + r * .72, z - .045), (x + r * .72, z + .045), (x - r * .72, z + .045)], k * (y + .06), k * (y + .126), 'hole'), L))
    return q
def optic(L):
    q = [done(plate([(4.85, 8.45), (10.15, 8.45), (10.35, 8.62), (10.1, 9.02), (5., 9.02), (4.7, 8.62)], -.98, .98, 'blue'), L, .07)]
    if L == 3: return q + [done(plate([(5., 8.95), (9.75, 8.95), (9.75, 11.5), (8.9, 11.5), (7.6, 9.8), (5., 9.6)], -1.22, 1.22, 'black'), L)]
    win = mir([(.92, 10.), (.98, 10.12), (.98, 11.), (.72, 11.34)]) if L < 2 else mir([(.96, 10.), (.96, 11.25)])
    tools = [run(win, 7., 11., 'black')] + ([plate([(5.5, 9.42), (7.35, 9.42), (7.35, 11), (5.5, 11)], -.82, .82, 'hole')] if L < 2 else [])
    q.append(done(plate([(5., 8.95), (9.75, 8.95), (9.75, 11.25), (9.5, 11.62), (8.95, 11.62), (8.55, 11.3), (7.75, 9.95), (7.3, 9.72), (5., 9.62)], -1.22, 1.22, 'black'), L, .1, tools))
    if L < 2:
        q += [done(turn([(k * 1.1, .36), (k * 1.42, .36), (k * 1.48, .3)], 'steel', (20, 10)[L], (6.3, 9.32), 'y'), L) for k in SIDES] + screw(5.6, 8.74, .98, .17, L) + screw(9.4, 8.74, .98, .17, L)
        # both sides of the dot are drawn, as nothing else is behind it
        q.append(done(solid([[(x, .06 * math.cos(2 * math.pi * i / 8), 10.68 + .06 * math.sin(2 * math.pi * i / 8)) for i in range(8)] for x in (9.18, 9.2)], 'dot'), L))
    return q
def weight(L):
    x = 21.35; prof = [(13., 4.45), (13.35, 4.), (x - 1.5, 4.), (x, 5.1), (x, 6.), (13., 6.)]
    q = [done(plate(prof, -.98, .98, 'blue'), L, .09, [plate(slot(15., x - 3., 4.62, 5.12, L), k * .8, k * 1.4, 'blue') for k in SIDES] if L < 2 else ())]
    return q + screw(14.15, 5.15, .98, .29, L) + screw(x - 1.9, 5.35, .98, .29, L)
def catch(L):
    p = [(1.62, 4.62), (1.85, 4.38), (4.1, 4.38), (4.28, 4.56), (4.28, 5.78), (4.1, 5.98), (2.6, 5.98), (1.62, 5.3)]; q = []
    for k in SIDES:
        t = [plate([(2.55 + i * .33, 4.62), (2.69 + i * .33, 4.62), (2.69 + i * .33, 5.72), (2.55 + i * .33, 5.72)], k * 1.36, k * 1.7, 'hole') for i in range(5)] if L == 0 else []
        q.append(done(plate(p, k * .98, k * 1.46, 'steel'), L, .08, t))
    return q
def barrel(L):
    n = (32, 20, 12, 8)[L]; h = [(.80, 4.), (.98, 4.2), (.98, 5.75), (1.32, 6.15), (1.32, 7.75), (.92, 8.2), (.55, 8.25)] if L < 2 else [(.98, 4.), (.98, 5.75), (1.32, 6.15), (1.32, 7.75), (.7, 8.25)]
    wins = [(13.1, 17.7, 6.55, 7.55, 0)] + [(18.45 + i * 1.75, 19.2 + i * 1.75, 6.35, 7.7, .35) for i in range(5)]; q = []
    # room for the rod of the cylinder, which ends at 12.4 and swings out to the left
    rod = plate([(11, 3), (13., 3), (13., 4.45), (12.62, 4.9), (12.62, 6.12), (11, 6.12)], -3, 3, 'blue'); nose = plate([(25.4, 3.4), (29, 3.4), (29, 6.), (27., 6.)], -3, 3, 'blue'); t = [rod, nose]
    if L < 2:
        t += [turn([(11, 1.14), (27., 1.14)], 'hole', n)] + [plate(slot(*w[:4], L, w[4]), -3, 3, 'blue') for w in wins] + [plate(slot(15., 24.3, 4.62, 5.12, L), k * .8, k * 1.4, 'blue') for k in SIDES]
    q.append(done(run(mir(h), 11.95, 27.4, 'blue'), L, .055, t))
    if L < 2: # plain tube behind the windows: covers the name a finish prints on the gun's own barrel, R-38 stays in sight
        q.append(done(turn([(15.62, 1.), (15.66, 1.125), (26.8, 1.125)], 'plain', n), L))
    if L == 2: # windows read as dark shapes, no hole
        q += [done(plate(slot(*w[:4], 2, w[4]), k * 1.25, k * 1.335, 'hole'), L) for w in wins for k in SIDES]
    if L < 3:
        q.append(done(turn([(21.6, 1.08), (27.55, 1.08), (27.75, .98)] if L < 2 else [(27., 1.08), (27.55, 1.08), (27.75, .98)], 'blue', n), L, 0, [turn([(26.9, .62), (29, .62)], 'hole', n)]))
    # .15 of the gun's own front end stays inside: nothing of the sleeve is seen through
    rib = run(mir([(.5, 8.15), (.5, 8.98), (.44, 9.04)] if L < 2 else [(.5, 8.15), (.5, 9.04)]), 11.75, 27.3, 'blue'); gaps = [(12.6 + i * 1.72, 13.85 + i * 1.72, 8.47, 8.8) for i in range(8)]
    q.append(done(rib, L, .035, [plate(slot(*g, L), -2, 2, 'blue') for g in gaps] if L < 2 else ()))
    q.append(done(plate([(24.4, 8.98), (26.9, 8.98), (26.75, 9.95), (26.35, 9.95)], -.2, .2, 'black'), L, .035))
    return q + screw(14., 5.15, .98, .29, L) + screw(24.95, 5., .98, .24, L)

def join(objs, name):
    c = []
    for o in objs: q = o.copy(); q.data = o.data.copy(); sc.collection.objects.link(q); c.append(q)
    bpy.ops.object.select_all(action='DESELECT')
    for o in c: o.select_set(True)
    bpy.context.view_layer.objects.active = c[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name
    assert [m.name for m in o.data.materials] == ['M_R38', 'M_R38_Parts'], name; assert [u.name for u in o.data.uv_layers] == ['UVMap', 'Skin'], name; return o
from mathutils import Matrix
made, skin = [], None
for L in range(4):
    parts = {n: f(L) for n, f in (('optic', optic), ('weight', weight), ('catch', catch), ('barrel', barrel))}
    for n, q in parts.items():
        print('PART', L, n, sum(len(o.data.polygons) for o in q))
        for o in q: o.data.transform(Matrix.Scale(.01, 4))
    skin = skin or skin_uv.plan(parts)   # the second UV, for skins: LOD0 decides, the others follow
    for n, q in parts.items():
        for o in q: skin_uv.apply(o, skin, n)
    cyl = cylinder(L); fixed = {1: [body(L, True)] + parts['optic'] + parts['weight'], 2: [body(L, False)] + parts['optic'] + parts['catch'] + parts['barrel']}
    for o in {o for q in fixed.values() for o in q + [cyl]}:
        if 'Skin' not in o.data.uv_layers: skin_uv.empty(o)
    for i, q in fixed.items():
        for s, w in (('', q + [cyl]), ('_Fixed', q)):
            o = join(w, f'SM_R38_L{i}{s}_LOD{L}'); made.append(o); v = np.array([x.co[:] for x in o.data.vertices]) * 100
            area = [p.area for p in o.data.polygons]; loose = sum(1 for a in area if a < 1e-12)
            print('MADE', o.name, len(area), 'flat', loose, 'box', v.min(0).round(2), v.max(0).round(2))
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
            bpy.ops.export_scene.fbx(filepath=str(OUT / f'export/{o.name}.fbx'), use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, path_mode='STRIP')
for o in list(bpy.data.objects):
    if o not in made: bpy.data.objects.remove(o)
for o in made: o.hide_viewport = o.hide_render = not o.name.endswith('LOD0')
skin_uv.save(skin, OUT / 'skin.json')
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'levels.blend')); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(); print('BUILT', len(made))

"""T-45 levels for the game. The approved triangles, UV and normals are read from Base and never changed.
blender -b --factory-startup --python-exit-code 1 -P build.py
L0 Standard, L1 Enhanced, L2 Masterwork: whole gun, _Fixed without drum and, for L2, its own _Piece.
Slot 0 keeps the approved sheet, so a finish still covers the gun. Slot 1 is the sheet of the new parts."""
import bpy, bmesh, math, os, sys, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
sys.dont_write_bytecode = True; HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.join(HERE, '..', 'Base'); sys.path[:0] = [HERE, BASE]
sys.path.insert(0, os.path.abspath(HERE + '/../../../../../.agents/skills/pryors-weapons/scripts')); import t45, skin_uv; from shape import *
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; TAU = 2 * math.pi; Z = 7.70
def sheet(name, folder, tag):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']
    def tex(k, cs): t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.abspath(f'{folder}/T_{tag}_{k}.png')); t.image.colorspace_settings.name = cs; return t
    n.links.new(tex('BaseColor', 'sRGB').outputs[0], b.inputs['Base Color']); r = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(tex('ORM', 'Non-Color').outputs[0], r.inputs[0])
    n.links.new(r.outputs[1], b.inputs['Roughness']); n.links.new(r.outputs[2], b.inputs['Metallic']); k = n.nodes.new('ShaderNodeNormalMap'); n.links.new(tex('Normal', 'Non-Color').outputs[0], k.inputs[1]); n.links.new(k.outputs[0], b.inputs['Normal']); return m
GUN, NEW = sheet('M_T45', BASE + '/textures', 'T45'), sheet('M_T45_Parts', HERE + '/textures', 'T45_Parts')
# ---- a part is a list of (corner positions, corner normals, corner uv, slot)
def soup(p, n, uv, slot): return dict(p=np.asarray(p, float), n=np.asarray(n, float), uv=np.asarray(uv, float), s=np.full(len(p), slot))
def own(L, want):
    q = [m for m in t45.model(L).values()]; o = []
    for m in q:
        k = np.isin(m['name'], want); o.append(soup(m['p'][k], m['n'][k], m['uv'][k], 0))
    return join(o)
def join(q): return {k: np.concatenate([x.get(k, np.zeros((len(x['p']), 3, 2))) for x in q]) for k in ('p', 'n', 'uv', 's', 'skin')}
NAMES = list(dict.fromkeys(n for m in t45.model(0).values() for n in m['name'])); GUNS = [n for n in NAMES if n not in ('bell', 'drum')]
def put(k, u, v):
    x, y, w, h = PATCH[k]; f = lambda a, w: max(-w / 2 + 3, min(w / 2 - 3, a)); return (x + w / 2 + f(u, w)) / 1024, (y + h / 2 + f(v, h)) / 1024
def bake(verts, faces, kinds, uvmode, sharp=34, bevel=0, edge=None):
    """faces with one kind each -> triangles with smooth normals split at sharp edges and a UV by the mode"""
    me = bpy.data.meshes.new('p'); me.from_pydata([tuple(v) for v in verts], [], faces); KN = list(PATCH)
    for k in KN: me.materials.append(bpy.data.materials.get('t_' + k) or bpy.data.materials.new('t_' + k))
    me.polygons.foreach_set('material_index', [KN.index(k) for k in (kinds if isinstance(kinds, list) else [kinds] * len(faces))])
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.002); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=.002); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    o = bpy.data.objects.new('p', me); sc.collection.objects.link(o)
    if bevel: q = o.modifiers.new('b', 'BEVEL'); q.width = bevel; q.segments = 1; q.limit_method = 'ANGLE'; q.angle_limit = math.radians(32); q.material = KN.index(edge)
    q = o.modifiers.new('t', 'TRIANGULATE'); bpy.context.view_layer.update(); d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(50 if bevel else sharp)); o.modifiers.clear(); o.data = d
    q = o.modifiers.new('n', 'WEIGHTED_NORMAL'); q.keep_sharp = True; bpy.context.view_layer.update(); d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    P, NN, U = [], [], []
    for f in d.polygons:
        c = [d.vertices[i].co.copy() for i in f.vertices]
        if (c[1] - c[0]).cross(c[2] - c[0]).length < 1e-6: continue
        P.append([tuple(v) for v in c]); NN.append([tuple(d.corner_normals[l].vector) for l in f.loop_indices]); U.append(uvmode(KN[f.material_index], c, f.normal))
    bpy.data.objects.remove(o); return soup(P, NN, U, 1)
def box(at, dens=34.):
    def f(k, c, n):
        if k == 'hole': return [put(k, 0, 0)] * 3
        a = [abs(x) for x in n]; i, j = ((1, 2), (0, 2), (0, 1))[a.index(max(a))]
        if k.endswith('_e') or k == 'cord': s = [sum(v - at) for v in c]; return [put(k, (q * 6) % 40 - 20 if False else (v[1] * 9) % 40 - 20, ((v[0] - at[0]) * .8 + (v[2] - at[2]) * .6) * dens) for q, v in zip(s, c)]
        return [put(k, (v[i] - at[i]) * dens, (v[j] - at[j]) * dens) for v in c]
    return f
def loft(rings, kind, at, bevel=0, edge=None, caps=True, loop=False, dens=34., uv=None, sharp=34):
    n, R_ = len(rings[0]), len(rings); v = [p for r in rings for p in r]; f, k = [], []
    for i in range(R_ if loop else R_ - 1):
        for j in range(n): f.append((i * n + j, i * n + (j + 1) % n, ((i + 1) % R_) * n + (j + 1) % n, ((i + 1) % R_) * n + j)); k.append(kind[i] if isinstance(kind, list) else kind)
    if caps and not loop: f += [tuple(range(n)), tuple(range((R_ - 1) * n, R_ * n))]; k += [kind[0], kind[-1]] if isinstance(kind, list) else [kind] * 2
    return bake(v, f, k, uv or box(Vector(at), dens), sharp, bevel, edge)
def cyl(x0, span):
    """x along the patch, angle across it"""
    def f(k, c, n):
        if k == 'hole': return [put(k, 0, 0)] * 3
        t = [math.atan2(v[2] - Z, v[1]) for v in c]; t = [q + TAU if max(t) - min(t) > math.pi and q < 0 else q for q in t]
        w, h = PATCH[k][2:]; r = [math.hypot(v[1], v[2] - Z) for v in c]
        if k.endswith('_e'): return [put(k, ((v[0] - x0) * 14) % 30 - 15, (a / (1.5 * math.pi) - .333) * h * .95) for v, a in zip(c, t)]
        return [put(k, (v[0] - x0 + (1.9 - q) * (abs(n[0]) > .8)) * min(34, w / span), (a / (1.5 * math.pi) - .333) * h * .95) for v, a, q in zip(c, t, r)]
    return f
def turnx(prof, kinds, n, x0, span, sharp=34): return loft([[(x, r * math.cos(TAU * i / n), Z + r * math.sin(TAU * i / n)) for i in range(n)] for x, r in prof], kinds, (0, 0, 0), uv=cyl(x0, span), sharp=sharp, caps=False)
def turny(prof, at, kinds, n, caps=False, uv=None): return loft([[(at[0] + r * math.cos(TAU * i / n), y, at[1] + r * math.sin(TAU * i / n)) for i in range(n)] for r, y in prof], kinds, (at[0], 0, at[1]), caps=caps, uv=uv)
def block(M, size, kind, bevel=0, edge=None, bottom=True):
    c = [M @ Vector((x * size[0] / 2, y * size[1] / 2, z * size[2] / 2)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    return bake(c, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3)] + ([(0, 2, 6, 4)] if bottom else []), kind, box(M.translation), 34, bevel, edge)
AROUND = [40, 26, 16, 9]; SMALL = [18, 12, 8, 0]
# ---- muzzles
def standard(L):
    n = AROUND[L]; full = [(44.6, .99, 0), (45.24, .99, 0), (45.3, 1.02, 0), (45.3, 1.28, 1), (45.38, 1.36, 0), (49.2, 1.36, 1), (49.28, 1.28, 0), (49.28, .99, 0), (50.66, .99, 0), (50.72, 1.12, 0), (51.22, 1.12, 1), (51.36, .98, 1), (51.36, .60, 0), (51.28, .56, 2), (49.8, .56, 2), (49.8, .01, 2)]
    if L == 2: full = [(44.6, .99, 0), (45.3, .99, 0), (45.3, 1.36, 0), (49.28, 1.36, 0), (49.28, .99, 0), (51.3, 1.1, 0), (51.36, .98, 0), (51.36, .56, 2), (50.4, .01, 2)]
    if L == 3: full = [(44.6, .99, 0), (45.3, 1.36, 0), (49.28, 1.36, 0), (49.4, 1.02, 0), (51.36, 1.02, 0), (51.36, .01, 0)]
    q = [turnx([p[:2] for p in full], [('blued', 'blued_e', 'hole')[p[2]] for p in full], n, 48, 9)]
    if L < 2: q += [turny([(.27, s * 1.0), (.27, s * 1.45), (.20, s * 1.5), (.01, s * 1.5)], (x, Z - .25), 'dark', SMALL[L] - 4) for x in (46.2, 48.4) for s in (-1, 1)]
    return join(q)
def enhanced(L):
    o = own(L, ['bell'])
    if L == 3: return o
    slots = [(s, 46.25 + 1.18 * i) for s in (-1, 1) for i in range(4)]
    M = lambda s, x: Matrix.Translation((x, 0, Z)) @ Matrix.Rotation(-s * math.radians(48), 4, 'X') @ Matrix.Translation((0, 0, 1.75)) @ Matrix.Rotation(s * math.radians(14), 4, 'Z')
    if L == 2: # a dark face just over the round body
        q = [o]
        for s, x in slots:
            m = Matrix.Translation((x, 0, Z)); g = lambda X, t: m @ Vector((X + s * .25 * t, 1.825 * math.sin(s * (.838 + .45 * t)), 1.825 * math.cos(s * (.838 + .45 * t)))); v = [g(X, t) for t in (-1, 0, 1) for X in (-.27, .27)]
            q.append(bake(v, [(0, 1, 3, 2), (2, 3, 5, 4)], 'hole', box(Vector((x, 0, Z)))))
            k = q[-1]; c = k['p'].mean(1) - np.array([x, 0, Z]); nn = np.cross(k['p'][:, 1] - k['p'][:, 0], k['p'][:, 2] - k['p'][:, 0]); w = (nn[:, 1:] * c[:, 1:]).sum(1) < 0
            for a in ('p', 'n', 'uv'): k[a][w] = k[a][w][:, ::-1]
            k['n'] = np.concatenate([np.zeros_like(k['p'][..., :1]), k['p'][..., 1:] - [0, Z]], -1); k['n'] /= np.linalg.norm(k['n'], axis=-1, keepdims=True)
        return join(q)
    me = bpy.data.meshes.new('b'); me.from_pydata(o['p'].reshape(-1, 3).tolist(), [], np.arange(len(o['p']) * 3).reshape(-1, 3).tolist()); me.uv_layers.new(name='UV').data.foreach_set('uv', o['uv'].ravel())
    me.materials.append(GUN); me.materials.append(NEW); b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.002); print('BELL open edges', sum(not e.is_manifold for e in b.edges)); bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0); b.to_mesh(me); b.free()
    a = bpy.data.objects.new('b', me); sc.collection.objects.link(a); V, F = [], []
    for s, x in slots:
        k = len(V); V += [tuple(M(s, x) @ Vector((X * .29, Y * .95, W * .62))) for X in (-1, 1) for Y in (-1, 1) for W in (-1, 1)]; F += [tuple(k + j for j in f) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    t = bpy.data.meshes.new('t'); t.from_pydata(V, [], F); t.materials.append(GUN); t.materials.append(NEW); t.polygons.foreach_set('material_index', [1] * len(F)); c = bmesh.new(); c.from_mesh(t); bmesh.ops.recalc_face_normals(c, faces=c.faces); c.to_mesh(t); c.free()
    t = bpy.data.objects.new('t', t); sc.collection.objects.link(t); q = a.modifiers.new('c', 'BOOLEAN'); q.object = t; q.solver = 'EXACT'; q.operation = 'DIFFERENCE'; a.modifiers.new('q', 'TRIANGULATE'); bpy.context.view_layer.update()
    d = bpy.data.meshes.new_from_object(a.evaluated_get(bpy.context.evaluated_depsgraph_get())); src = BVHTree.FromPolygons([tuple(v) for v in o['p'].reshape(-1, 3)], np.arange(len(o['p']) * 3).reshape(-1, 3).tolist()); P, NN, U, S = [], [], [], []
    fn = np.cross(o['p'][:, 1] - o['p'][:, 0], o['p'][:, 2] - o['p'][:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-9)
    for f in d.polygons:
        c = [d.vertices[i].co.copy() for i in f.vertices]
        if (c[1] - c[0]).cross(c[2] - c[0]).length < 1e-5: continue
        P.append([tuple(v) for v in c]); S.append(f.material_index)
        if f.material_index: NN.append([tuple(f.normal)] * 3); U.append([put('dark', (v[0] - 48) * 20, (v[2] - Z) * 20) if abs(f.normal.x) > .5 or True else 0 for v in c]); continue
        U.append([tuple(d.uv_layers[0].data[l].uv) for l in f.loop_indices]); mid = f.center   # the approved triangle this one was cut from
        near = [i for _, _, i, _ in src.find_nearest_range(mid, .02)] or [src.find_nearest(mid)[2]]; i = max(near, key=lambda i: fn[i] @ np.array(f.normal)); T = [Vector(v) for v in o['p'][i]]
        w = [np.clip(poly_3d_calc(T, v), 0, 1) for v in c]; r = [np.array(x) @ o['n'][i] for x in w]; NN.append([tuple(x / max(np.linalg.norm(x), 1e-6)) for x in r])
    bpy.data.objects.remove(a); bpy.data.objects.remove(t); g = soup(P, NN, U, 0); g['s'] = np.array(S); return g
def silencer(L):
    # x, radius, kind of the band that starts here: 0 steel, 1 worn edge, 2 dark, 3 bore
    p = [(38.35, 1.2, 2), (38.35, 1.55, 1), (38.42, 1.62, 2), (39.5, 1.62, 0), (39.78, 1.95, 0), (39.98, 2.12, 1), (40.06, 2.14, 0), (41.58, 2.14, 1), (41.68, 2.05, 0), (41.92, 2.05, 1), (42.02, 2.14, 0), (44.33, 2.14, 1), (44.43, 2.05, 0), (44.67, 2.05, 1), (44.77, 2.14, 0), (49.73, 2.14, 1), (49.83, 2.03, 0), (50.07, 2.03, 1), (50.17, 2.14, 0), (51.12, 2.14, 1), (51.36, 1.92, 0), (51.36, 1.15, 1), (51.28, 1.06, 0), (51.02, .92, 3), (51.02, .6, 3), (49.8, .6, 3), (49.8, .01, 3)]
    if L == 2: p = [(38.35, 1.2, 2), (38.35, 1.62, 2), (39.55, 1.62, 0), (40., 2.14, 0), (49.75, 2.14, 0), (49.95, 2.04, 0), (50.15, 2.14, 0), (51.12, 2.14, 1), (51.36, 1.92, 0), (51.36, 1.05, 3), (50.9, .01, 3)]
    if L == 3: p = [(38.35, 1.6, 0), (39.5, 1.62, 0), (40., 2.14, 0), (51.2, 2.14, 0), (51.36, 1.9, 0), (51.36, .01, 0)]
    q = [turnx([x[:2] for x in p], [('blued', 'blued_e', 'dark', 'hole')[x[2]] for x in p], AROUND[L], 44.9, 14)]; turn = lambda x, t, r: Matrix.Translation((x, 0, Z)) @ Matrix.Rotation(t, 4, 'X') @ Matrix.Translation((0, 0, r))
    if L < 2:
        q += [block(turn(50.63, TAU * i / 14, 2.13), (.62, .42, .13), 'dark', bottom=False) for i in range(14)]
        q += [block(turn(38.95, TAU * (i + .5) / 8, 1.6), (.8, .5, .16), 'dark', bottom=False) for i in range(8)]
    return join(q)
# ---- leather on the stock, laid on the approved wood
def boot(L):
    o = own(L, ['stock']); me = bpy.data.meshes.new('k'); me.from_pydata(o['p'].reshape(-1, 3).tolist(), [], np.arange(len(o['p']) * 3).reshape(-1, 3).tolist()); b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.004); bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for co, no in (BOOT_REAR, BOOT_FRONT): bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=co, plane_no=Vector(no).normalized(), clear_outer=True)
    bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.x < -.9 and f.calc_center_median().x < -32], context='FACES'); bmesh.ops.triangulate(b, faces=b.faces); b.normal_update()
    off = {v: v.co + v.normal * .30 for v in b.verts}; rim = [e for e in b.edges if e.is_boundary]; V, F, K, ix = [], [], [], {}
    def add(p): V.append(tuple(p)); return len(V) - 1
    for v in b.verts: ix[v] = add(off[v])
    for f in b.faces: F.append(tuple(ix[v] for v in f.verts)); K.append('leather')
    low = {}
    for e in rim:
        for v in e.verts:
            if v not in low: low[v] = add(v.co - v.normal * .02)
        F.append((ix[e.verts[0]], ix[e.verts[1]], low[e.verts[1]], low[e.verts[0]])); K.append('leather_e')
    b.free()
    def uv(k, c, n):
        if k == 'leather_e': return [put(k, v[1] * 8, (v[2] - v[0]) * 9) for v in c]
        return [put(k, (v[0] - BOOT_AT[0]) * LEATHER, (v[2] - BOOT_AT[1]) * LEATHER) for v in c] if abs(n[1]) > .35 else [put(k, (v[0] - BOOT_AT[0]) * LEATHER, v[1] * LEATHER - 60) for v in c]
    q = [bake(V, F, K, uv, 40)]; tree = BVHTree.FromPolygons(V, F); on = lambda s, x, z, lift: Vector((x, tree.ray_cast(Vector((x, s * 9, z)), Vector((0, -s, 0)))[0].y + s * lift, z))
    if L < 2:
        for s in (-1, 1):
            for i in range(len(HOLES) - 1):
                for g in (-1, 1):
                    a, c = (HOLES[i], seam(HOLES[i]) + g * .95), (HOLES[i + 1], seam(HOLES[i + 1]) - g * .95); T = (0, .5, 1) if L == 0 else (0, 1); up = lambda t: -.02 if t in (0, 1) else .11 + .10 * (g > 0)
                    pts = [on(s, a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t, up(t) if L == 0 else .06) for t in T]; w = Vector((-(c[1] - a[1]), 0, c[0] - a[0])).normalized() * .125; y = Vector((0, s * .115, 0))
                    q.append(loft([[p - w - y * .4, p - w * .55 + y, p + w * .55 + y, p + w - y * .4] for p in pts], 'cord', pts[0], caps=False, sharp=80, uv=lambda k, c_, n, p0=pts[0], w=w: [put(k, (v - p0).dot(w.normalized()) * 110, (v - p0).length * 150 - 170) for v in c_]))
    return join(q)
# ---- steel cheeks beside the drum: a funnel, measured against the path of the drum in the reload
def guides(L):
    N_ = [20, 10, 6, 3][L]; xs = [14.9 + i * 8.8 / N_ for i in range(N_ + 1)]
    if L == 1: xs = [19.3 + 4.4 * q for q in (-1, -.89, -.64, -.59, -.45, -.2, .2, .45, .59, .64, .89, 1)]
    inner = lambda z: NECK + .10 + max(0, 5.75 - z) * .42; q = []
    def low(x): u = abs(x - 19.3) / 4.4; return (1.75 * max(0, 1 - (u / .62) ** 4) ** .5 if L < 3 else 1.0 * (u < .5)) + (1.0 * max(0, (u - .86) / .14) ** 2 if L < 2 else 0)
    for s in (-1, 1):
        rings = []
        for x in xs:
            b = 2.62 + low(x); outer = [(1.95, 6.72), (inner(6) + .06, 6.46), (inner(5.8) + .28, 6.12), (inner(b) + .26, b + .10)]; ins = [(inner(b) + .04, b), (inner(5.8), 5.9), (1.95, 6.34)]; rings.append([(x, s * y, z) for y, z in outer + ins])
        q.append(loft(rings, 'dark', (19.3, s * 4, 4.6), .07 if L == 0 else 0, 'dark_e', sharp=30))
        if L < 2:
            for x in (15.85, 22.75):
                y = inner(4.9) + .27; m = Matrix.Translation((x, s * y, 4.9)) @ Matrix.Rotation(s * math.atan(.42), 4, 'X')
                c = [[m @ Vector((r * math.cos(TAU * i / (SMALL[L] - 4)), s * h, r * math.sin(TAU * i / (SMALL[L] - 4)))) for i in range(SMALL[L] - 4)] for r, h in ((.42, -.12), (.42, .16), (.32, .24), (.01, .24))]
                q.append(loft(c, ['dark', 'dark_e', 'dark', 'dark'], (x, s * y, 4.9), caps=False))
                if L == 0: q.append(block(m @ Matrix.Translation((0, s * .235, 0)) @ Matrix.Rotation(.6, 4, 'Y'), (.62, .03, .10), 'hole'))
    return join(q)
# ---- the drum of sixty-five: the model of the VX-9 (magazine, disc and wrap of VX9/Levels/build.py), K times larger, in blued steel
on = lambda a, y, u: (CENTRE[0] + a * K, y * K, CENTRE[1] + u * K)
def drum_uv(k, c, n):
    if k == 'hole': return [put(k, 0, 0)] * 3
    if n[0] > .6: return [put('face' if k != 'dark' else k, v[1] * FACE, (v[2] - CENTRE[1]) * FACE) for v in c]
    if n[0] < -.6: return [put('blued', v[1] * 30, (v[2] - CENTRE[1]) * 30) for v in c]
    t = [math.atan2(v[1], CENTRE[1] - v[2]) for v in c]; t = [q + TAU if max(t) - min(t) > math.pi and q < 0 else q for q in t]   # unrolled in one strip, the seam under the neck
    if k.endswith('_e'): return [put(k, (v[0] - CENTRE[0]) * 7, a / 4.8 * 480) for v, a in zip(c, t)]
    return [put(k, a / 4.8 * PATCH[k][2], (v[0] - CENTRE[0]) * 34) for v, a in zip(c, t)]
def disc(prof, kinds, n, bevel=0, edge=None, caps=True): return loft([[on(a, r * math.cos(TAU * i / n), r * math.sin(TAU * i / n)) for i in range(n)] for a, r in prof], kinds, (0, 0, 0), bevel, edge, caps, uv=drum_uv)
def outline(h, w, z, L):   # chamfered neck with the shallow channel, as on the VX-9
    l = 2 * h; q = [(0, w - .5), (.5, w), (l * .62 - .12, w), (l * .62, w - .16), (l * .8, w - .16), (l * .8 + .12, w), (l - .9, w), (l, w - .85)] if L < 2 else [(0, w - .5), (.5, w), (l - .9, w), (l, w - .85)]
    return [(CENTRE[0] - h + a, y, z) for a, y in q] + [(CENTRE[0] - h + a, -y, z) for a, y in q[::-1]]
def drum(L):
    n = [44, 26, 16, 10][L]; S = [(5.0, 2.74, 1.84), (4.5, 2.72, 2.15), (3.8, 2.68, 2.8), (3.2, 2.64, 3.28), (2.6, 2.6, 3.62)]; S = S[1::3] if L == 3 else S
    q = [loft([outline(2.74 * K, NECK, 5.3, L), outline(2.74 * K, NECK, CENTRE[1] + 5.35 * K, L)] + [outline(h * K, w * K, CENTRE[1] + u * K, L) for u, h, w in S], 'blued', (CENTRE[0], 0, 0), .08 if L == 0 else 0, 'blued_e', uv=box(Vector((CENTRE[0], 0, 0))))]
    band = lambda a: [(a - .2, 4.5, 0), (a - .16, 4.66, 1), (a - .11, 4.68, 0), (a + .11, 4.68, 1), (a + .16, 4.66, 0), (a + .2, 4.5, 0)]
    shell = [(-2.85, 3.2, 0), (-3.05, 3.3, 1), (-3.07, 3.38, 0), (-3.05, 4., 0), (-2.75, 4.45, 0), (-2.5, 4.5, 0)] + band(-2.2) + band(2.2) + [(2.5, 4.5, 0), (2.75, 4.45, 0), (3.05, 4., 0), (3.05, 3.3, 0), (3., 3.2, 0)] if L < 2 else [(-3.05, 4.1, 0), (-2.6, 4.6, 0), (2.6, 4.6, 0), (3.05, 4.1, 0)]
    q.append(disc([x[:2] for x in shell], [('blued', 'blued_e')[x[2]] for x in shell], n))
    if L < 3:
        q.append(disc([(-.18, 4.4), (-.18, 4.72), (.18, 4.72), (.18, 4.4)], 'dark', n, .05 if L == 0 else 0, 'dark_e'))
        q.append(disc([(3., 3.75), (3.22, 3.7), (3.22, 3.2), (3., 3.15)], 'blued', n if L < 2 else 12, .05 if L == 0 else 0, 'blued_e', caps=False))
        q.append(disc([(3., 1.5), (3.35, 1.4), (3.35, .85), (3.22, .8)], 'dark', [28, 18, 10][L], .05 if L == 0 else 0, 'dark_e'))
    if L < 2:
        for i in range(8):
            t = TAU * i / 8 + .39; c, d = math.cos(t), math.sin(t)
            q.append(loft([[on(a, r * c - k * d, r * d + k * c) for r, k in ((1.75, -.16), (3.05, -.26), (3.05, .26), (1.75, .16))] for a in (3., 3.16)], 'blued', (0, 0, 0), .05 if L == 0 else 0, 'blued_e', uv=drum_uv))
        m = Matrix.Translation(on(3.36, 0, 0)) @ Matrix.Rotation(.5, 4, 'X'); q.append(block(m, (.62, .30, 1.75), 'dark', .06 if L == 0 else 0, 'dark_e'))   # the winding key
    return join(q)
def bare(q):   # a plain object in metres, only to place the second UV
    k = q['s'] == 1; me = bpy.data.meshes.new('skin'); me.from_pydata((q['p'][k] * .01).reshape(-1, 3).tolist(), [], np.arange(k.sum() * 3).reshape(-1, 3).tolist()); o = bpy.data.objects.new('skin', me); sc.collection.objects.link(o); return o, k
def skinned(parts, plan):   # the second UV, for skins: LOD0 decides, the others follow
    made = {n: bare(q) for n, q in parts.items()}; bpy.context.view_layer.update(); plan = plan or skin_uv.plan({n: [o] for n, (o, _) in made.items()})
    for n, (o, k) in made.items():
        skin_uv.apply(o, plan, n); uv = np.zeros(len(o.data.loops) * 2, 'f4'); o.data.uv_layers['Skin'].data.foreach_get('uv', uv); a = np.zeros((len(k), 3, 2)); a[k] = uv.reshape(-1, 3, 2); parts[n]['skin'] = a; bpy.data.objects.remove(o)
    return plan
def mesh(q, name):
    P = q['p'] * .01; key = np.round(P.reshape(-1, 3) * 1e6).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel().reshape(-1, 3); good = (inv[:, 0] != inv[:, 1]) & (inv[:, 1] != inv[:, 2]) & (inv[:, 0] != inv[:, 2])
    # the same triangle twice would be dropped by Blender: keep corners apart instead
    me = bpy.data.meshes.new(name); idx = np.arange(good.sum() * 3).reshape(-1, 3); me.from_pydata(P[good].reshape(-1, 3).tolist(), [], idx.tolist()); me.uv_layers.new(name='UVMap').data.foreach_set('uv', q['uv'][good].ravel()); me.uv_layers.new(name='Skin', do_init=False).data.foreach_set('uv', q['skin'][good].ravel()); me.uv_layers.active_index = 0
    me.materials.append(GUN); me.materials.append(NEW); me.polygons.foreach_set('material_index', q['s'][good]); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); n = q['n'][good].reshape(-1, 3)
    b = bmesh.new(); b.from_mesh(me); lay = b.loops.layers.float_vector.new('n'); b.faces.ensure_lookup_table()
    for f in b.faces:
        for j, l in enumerate(f.loops): l[lay] = n[f.index * 3 + j]
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); b.faces.index_update(); n = [tuple(l[lay]) for f in b.faces for l in f.loops]; b.loops.layers.float_vector.remove(lay); b.to_mesh(me); b.free(); me.normals_split_custom_set(n)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
os.makedirs(HERE + '/export', exist_ok=True); made, skin = [], None
for L in range(4):
    gun, bag = own(L, GUNS), boot(L); parts = dict(standard=standard(L), enhanced=enhanced(L), silencer=silencer(L), guides=guides(L), boot=bag, drum=drum(L)); skin = skinned(parts, skin); old, new = own(L, ['drum']), parts['drum']
    body = [[gun, parts['standard']], [gun, parts['enhanced'], bag], [gun, parts['silencer'], parts['guides'], bag]]; want = {}
    print('PART', L, dict(standard=len(body[0][1]['p']), enhanced=len(body[1][1]['p']), silencer=len(body[2][1]['p']), guides=len(body[2][2]['p']), boot=len(bag['p']), drum=len(new['p'])))
    for i in range(3): want[f'_L{i}'] = body[i] + [old if i < 2 else new]; want[f'_L{i}_Fixed'] = body[i]
    want['_L2_Piece'] = [new]
    for s, q in want.items():
        o = mesh(join(q), f'SM_T45{s}_LOD{L}'); made.append(o); v = np.array([x.co[:] for x in o.data.vertices]) * 100; print('MADE', o.name, len(o.data.polygons), v.min(0).round(2), v.max(0).round(2)); assert np.isfinite(v).all()
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=f'{HERE}/export/{o.name}.fbx', use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, path_mode='STRIP')
for o in made: o.hide_viewport = o.hide_render = not o.name.endswith('LOD0')
skin_uv.save(skin, HERE + '/skin.json'); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=HERE + '/levels.blend'); print('BUILT', len(made))

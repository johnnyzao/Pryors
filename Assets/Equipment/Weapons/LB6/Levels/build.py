"""LB-6 levels for the game. The frozen arrays and sheets of Base are read, never changed.
blender -b --factory-startup --python-exit-code 1 -P build.py -- <this folder> <Base folder>
L0 Standard, L1 Enhanced, L2 Masterwork: whole gun, _Fixed without magazine and, for L2, its own _Piece.
Slot 0 keeps the approved sheet, so a finish still covers the gun and both magazines. Slot 1 is the sheet of the new parts."""
import bpy, bmesh, math, os, sys, numpy as np
from mathutils import Matrix, Vector
H = os.path.dirname(os.path.abspath(__file__))
while not os.path.isdir(H + '/.agents'): H = os.path.dirname(H)
sys.path.insert(0, H + '/.agents/skills/pryors-weapons/scripts'); import skin_uv
OUT, BASE = map(os.path.abspath, sys.argv[sys.argv.index('--') + 1:][:2]); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
NEAR = [True, False, False, False]; ROUND = [32, 20, 12, 8]; AX, SHIFT = 254 / 23.5, 7.   # axis of the barrel, and how much further out the brake of the Masterwork sits
# patch: x0, y0 (from the bottom), width, height in pixels of 1024
PATCH = dict(steel=(0, 0, 384, 512), clamp=(0, 512, 384, 512), enamel=(384, 0, 384, 512), olive=(768, 0, 128, 1024), enamel_e=(384, 512, 48, 512), steel_e=(432, 512, 48, 512), clamp_e=(480, 512, 48, 512), olive_e=(528, 512, 48, 512), raw=(576, 512, 96, 512), brass=(672, 512, 48, 512), copper=(720, 512, 48, 512), hole=(896, 0, 128, 1024))
NAMES = list(PATCH); DENS = 28.
def sheet(name, folder, tag):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']
    def tex(k, cs):
        t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{folder}/T_{tag}_{k}.png'); t.image.colorspace_settings.name = cs; return t
    n.links.new(tex('BaseColor', 'sRGB').outputs[0], b.inputs['Base Color']); r = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(tex('ORM', 'Non-Color').outputs[0], r.inputs[0])
    n.links.new(r.outputs[1], b.inputs['Roughness']); n.links.new(r.outputs[2], b.inputs['Metallic'])
    k = n.nodes.new('ShaderNodeNormalMap'); n.links.new(tex('Normal', 'Non-Color').outputs[0], k.inputs[1]); n.links.new(k.outputs[0], b.inputs['Normal']); return m
GUN = sheet('M_LB6', BASE + '/textures', 'LB6'); NEW = sheet('M_LB6_Parts', OUT + '/textures', 'LB6_Parts')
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
def discs(prof, c, kind, L, put=lambda p: p, n=None):  # turned round a line along Y
    n = n or ROUND[L]; return loft([[put((c[0] + r * math.cos(2 * math.pi * i / n), y, c[1] + r * math.sin(2 * math.pi * i / n))) for i in range(n)] for y, r in prof], kind, L)
def bare(L):  # Standard: a plain crowned end over the approved barrel
    p = [(48.6, 1.1), (48.65, 1.24), (52.2, 1.24), (52.2, 1.42), (52.45, 1.5), (53.7, 1.5), (53.95, 1.36), (53.95, .62), (53.2, .6)] if L < 2 else [(48.6, 1.24), (52.2, 1.24), (52.25, 1.5), (53.95, 1.45)] if L == 2 else [(48.6, 1.3), (53.95, 1.45)]
    return [turn(p, AX, 'steel', L)] + ([turn([(53.22, .62), (53.24, .01)], AX, 'hole', L)] if L < 2 else [turn([(53.96, .62), (53.97, .01)], AX, 'hole', L)] if L == 2 else [])
def cover(L):  # Standard: closes the place of the folded support, where the approved hand holds
    q = [loft([[(x, y, z) for x, z in ((14.6, 6.6), (14.9, 5.5), (16.8, 4.05), (32.6, 4.05), (35., 5.5), (35.5, 6.6))] for y in (-2., 2.)], 'olive', L, .4)]
    if L < 2: q += [plate([(a, 3.88), (a + .9, 3.88), (a + .9, 4.3), (a, 4.3)], -1.5, 1.5, 'olive', L, .08) for a in (17.9 + i * 1.9 for i in range(8))]
    if L < 2: q += [discs([(1.9 * s, .34), (2.13 * s, .34), (2.17 * s, .26)], (x, 5.35), 'enamel', L, n=[14, 8][L]) for s in (-1, 1) for x in (16.9, 33.9)]
    return q
def sights(L):  # Standard: iron sights on the approved rails
    q = []
    for x, z in ((-8.6, 16.9), (23.6, 15.55)):
        q.append(plate([(x - 1.3, z - .15), (x + 1.3, z - .15), (x + 1.3, z + .5), (x + .95, z + .8), (x - .95, z + .8), (x - 1.3, z + .5)] if L < 2 else [(x - 1.3, z - .15), (x + 1.3, z - .15), (x + .95, z + .8), (x - .95, z + .8)], -1.5, 1.5, 'enamel', L, .1))
        if L < 2: q.append(discs([(-1.72, .27), (1.72, .27)], (x, z + .35), 'raw', L, n=[12, 8][L]))
    leaf = [(-9.35, 17.5), (-7.75, 17.5), (-8.1, 18.7), (-8.25, 19.35), (-8.95, 19.35), (-9.1, 18.7)]
    q.append(plate(leaf if L < 2 else [leaf[0], leaf[1], leaf[3], leaf[4]], -1., 1., 'enamel', L, .14, tool=turn([(-12, .3), (-6, .3)], 18.65, 'hole', 3, n=14) if L == 0 else None))
    ear = [(22.7, 16.2), (24.5, 16.2), (24.15, 18.1), (23.95, 19.1), (23.3, 19.1), (23.1, 18.1)]
    if L < 3: q += [plate(ear if L < 2 else [ear[0], ear[1], ear[3], ear[4]], *sorted((s * .72, s * 1.12)), 'enamel', L, .08) for s in (-1, 1)]
    q.append(plate([(23.45, 16.2), (23.8, 16.2), (23.75, 18.6), (23.5, 18.6)], -.12, .12, 'raw', L) if L < 3 else plate([ear[0], ear[1], ear[3], ear[4]], -1.1, 1.1, 'enamel', L)); return q
smooth = lambda t: max(0, min(1, t)) ** 2 * (3 - 2 * max(0, min(1, t)))
def barrel(L):  # Masterwork, range: a long heavy barrel with six channels between two collars
    n = [48, 24, 12, 8][L]
    def ring(x, k):
        q = []
        for i in range(n):
            t = 2 * math.pi * i / n; r = 1.68 - .34 * k * smooth(1.5 * max(0, math.cos(6 * t + math.pi))) if L < 2 else 1.64
            q.append((x, r * math.cos(t), AX + r * math.sin(t)))
        return q
    X = [(42., 0), (43.05, 0), (43.35, .4), (43.65, .8), (44., 1), (51.2, 1), (51.55, .8), (51.85, .4), (52.15, 0), (53., 0)] if L == 0 else [(42., 0), (43.05, 0), (43.9, 1), (51.3, 1), (52.15, 0), (53., 0)] if L == 1 else [(41., 0), (54.6 if L == 2 else 56.6, 0)]
    q = [loft([ring(x, k) for x, k in X], 'steel', L)]
    if L < 3:
        q.append(turn([(40.35, 1.25), (40.35, 1.78), (40.55, 1.95), (42., 1.95), (42.2, 1.78), (42.2, 1.4)] if L < 2 else [(40.35, 1.95), (42.2, 1.95)], AX, 'clamp', L))
        q.append(turn([(52.9, 1.2), (52.9, 1.68), (53.12, 1.78), (54.1, 1.78), (54.3, 1.62), (54.3, 1.2)] if L < 2 else [(52.9, 1.78), (54.3, 1.78)], AX, 'clamp', L))
    return q
def sec(r, f, w, c=.5):
    r, f = Vector((r[0], 0, r[1])), Vector((f[0], 0, f[1])); l = (f - r).length; e = (f - r) / l
    return [tuple(r + e * a + Vector((0, y, 0))) for a, y in ((0, -w + c), (0, w - c), (c, w), (l - c, w), (l, w - c), (l, -w + c), (l - c, -w), (c, -w))]
def mouth(L):  # Masterwork, reload: a wide mouth under the well, a closed collar
    o = [sec((-21.4, 5.6), (-9.7, 5.6), 2.6), sec((-21.7, 4.1), (-9.8, 4.1), 2.82), sec((-22.5, 2.7), (-9.95, 2.4), 3.), sec((-22.55, 2.15), (-9.9, 1.85), 3.)]
    i = [sec((-21.9, 2.15), (-10.35, 1.85), 2.45), sec((-20.9, 4.2), (-10.7, 4.2), 1.8), sec((-20.9, 5.6), (-11., 5.6), 1.75)]
    return [loft(o + i, 'enamel', L, .1, ring=True)] if L < 2 else [loft([o[0], o[1], o[3], i[0], i[2]] if L == 2 else [o[0], o[3], i[0], i[2]], 'enamel', L, ring=True)]
# ---- Masterwork, 75 rounds: the pair approved on the MK4-A, two approved LB-6 magazines in a V with one bolted steel block
X_ = lambda x: (x - 985) / 23.5
def bow(t): return X_(511 + 13 * t + 84 * t * t), X_(710 + 19 * t + 50 * t * t), (139 - 322 * t + 5 * t * t) / 23.5, (139 - 261 * t + 3 * t * t) / 23.5   # line of the approved magazine
def pt(z, u):  # z of the rear edge, u from rear 0 to front 1
    lo, hi = -1.5, 2.
    for _ in range(40):
        m = (lo + hi) / 2; lo, hi = (m, hi) if bow(m)[2] > z else (lo, m)
    a, b, v, w = bow(m); return np.array((a + (b - a) * u, v + (w - v) * u))
def near(x, z):
    lo, hi = -13., 8.5
    for _ in range(34):
        m = (lo + hi) / 2; p, q = pt(m, 0), pt(m, 1)
        if p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0]) > z: hi = m
        else: lo = m
    return m, (x - p[0]) / (q[0] - p[0])
DY, DZ, TILT, ZC, TOP, FOOT, KEEP, W = 4.1, -2.6, math.radians(6.5), -2.55, 3.45, -7.57, 3., 1.42   # the spare one is on the body side: on the other it sits inside the firing forearm
OFF = pt(ZC, .5)[0] - pt(ZC - DZ, .5)[0]
TURN = Matrix.Translation((0, DY / 2, ZC)) @ Matrix.Rotation(TILT, 4, 'X') @ Matrix.Translation((0, -DY / 2, -ZC))
spin = lambda p: tuple(TURN @ Vector(p))
def spare(L):  # same faces and sheet as the approved magazine, a little shorter at the top, where the other is hidden in the gun
    P, U = D[f'p{L}'], D[f'uv{L}']; m = np.array([name(c) in MAG for c in D[f'chart{L}']]); P, U = P[m], U[m]
    k = np.round(P.reshape(-1, 3) * 500).astype(int); _, ix, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1, 3); v = []
    ok = (inv[:, 0] != inv[:, 1]) & (inv[:, 1] != inv[:, 2]) & (inv[:, 0] != inv[:, 2])
    for x, y, z in P.reshape(-1, 3)[ix]:
        h, u = near(x, z); h = h if h < FOOT + KEEP else TOP + (h - 5.91) * (TOP - FOOT - KEEP) / (5.91 - FOOT - KEEP); q = pt(h, u); v.append(spin((q[0] + OFF, y + DY, q[1] + DZ)))
    d = bpy.data.meshes.new('spare'); d.from_pydata(v, [], inv[ok].tolist()); d.uv_layers.new(name='UVMap').data.foreach_set('uv', U[ok].reshape(-1).astype('f4')); d.materials.append(GUN); d.materials.append(NEW)
    d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(28)); o = bpy.data.objects.new('spare', d); sc.collection.objects.link(o)
    q = o.modifiers.new('n', 'WEIGHTED_NORMAL'); q.keep_sharp = True; d2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = d2; o.data.transform(Matrix.Scale(.01, 4)); return o
def rounds(L):
    if L > 1: return []
    a, b = [np.array((p[0] + OFF, p[1] + DZ)) for p in (pt(TOP, 0), pt(TOP, 1))]; l = np.linalg.norm(b - a); e = (b - a) / l; up = np.array((-e[1], e[0])); lid = lambda s, h: a + e * s + up * h
    lip = [(-.1, 1.38), (.4, 1.38), (.66, 1.05), (.66, .72), (.56, .72), (.32, 1.24), (-.1, 1.24)] if L == 0 else [(-.1, 1.38), (.4, 1.38), (.66, .9), (-.1, 1.1)]
    q = [loft([[spin((lid(s, h)[0], DY + g * y, lid(s, h)[1])) for h, y in lip] for s in (.4, l - 3.9)], 'clamp', L) for g in (-1, 1)]; n = [14, 8][L]
    for y, h in ((-.4, .40), (.5, .04)):
        for prof, k in (([(0, .3), (0, .46), (.17, .4), (.3, .4), (.36, .475), (3.8, .455), (4.2, .33), (4.8, .32)], 'brass'), ([(4.78, .285), (5.2, .27), (5.7, .18), (6.14, .02)], 'copper')):
            prof = prof if L == 0 else [prof[0], prof[-1]] if k == 'copper' else [prof[0], prof[1], prof[-3], prof[-1]]; c = lid(.7, h)
            q.append(loft([[spin((*(lambda w: (w[0], DY + y + r * math.cos(t), w[1]))(c + e * s + up * (r * math.sin(t))),)) for t in (2 * math.pi * i / n for i in range(n))] for s, r in prof], k, L))
    return q
def octa(y, h, k, t=0, cz=ZC, cu=.17, ch=.42):
    v = []
    for u, z in ((-k, -h * (1 - ch)), (-k, h * (1 - ch)), (cu - k, h), (1 - cu + k, h), (1 + k, h * (1 - ch)), (1 + k, -h * (1 - ch)), (1 - cu + k, -h), (cu - k, -h)):
        q = pt(cz + z, u); q = (q[0], y, q[1]); v.append(spin(q) if t else q)
    return v
def clamp(L):
    H = 1.85; E = DY + W   # flat on the arm side, tall plate and bolts on the other
    R = [(-W - .2, H - .4, .03, 0), (-W - .14, H - .1, .075, 0), (-W, H, .085, 0), (W * .55, H, .085, 0), (W * .95, H * .62, .05, 0), (DY - W * .95, H * .62, .05, 1), (DY - W * .55, H, .085, 1), (E + .1, H, .085, 1), (E + .35, H - .1, .075, 1), (E + .42, H - .45, .03, 1)]
    q = [loft([octa(*r) for r in (R if L == 0 else R[:1] + R[2:8] + R[9:] if L == 1 else [R[0], R[2], R[7], R[9]])], 'clamp', L, .08)]
    if L > 1: return q
    a, b = E + .36, [18, 10][L]
    q.append(loft([octa(a, .78, -.10, 1), octa(a + .26, .78, -.10, 1), octa(a + .36, .66, -.125, 1)] if L == 0 else [octa(a, .78, -.10, 1), octa(a + .36, .7, -.12, 1)], 'clamp', L, .04))
    for u in (.25, .75):
        c = pt(ZC, u)
        q.append(discs([(-W - .1, .6), (-W - .27, .6), (-W - .31, .54), (-W - .31, .36), (-W - .22, .34), (-W - .22, .01)] if L == 0 else [(-W - .1, .6), (-W - .31, .56)], c, 'raw', L, n=b))
        q.append(discs([(a + .3, .66), (a + .46, .66), (a + .5, .6)], c, 'clamp', L, spin, b)); q.append(discs([(a + .45, .47), (a + .86, .47), (a + .93, .38), (a + .93, .22), (a + .74, .2)] if L == 0 else [(a + .45, .47), (a + .93, .4)], c, 'raw', L, spin, 6))
    if L == 0: q += [loft([octa(a - .05, .12, -.2, 1, ZC + z, cu=.02), octa(a + .2, .10, -.21, 1, ZC + z, cu=.02)], 'clamp', L) for z in (-1.2, 1.2)]
    return q
D = np.load(BASE + '/levels.npz', allow_pickle=True)
name = lambda c: str(c).split('/')[0]
MAG = ('mag', 'magHeel'); BRAKE = ('frontRing', 'frontBand', 'tip', 'endDisc', 'trim'); BIPOD = ('farArm', 'nearArm', 'toeFar', 'toeNear', 'yoke', 'hingeL', 'hingeR', 'hingeHubL', 'hingeHubR')
sight = lambda n: n.startswith(('optic', 'bridge', 'glass', 'lip', 'dial', 'turret')); gun = lambda n: not (n in MAG + BRAKE + BIPOD or sight(n))
def own(L, pick, out=0):  # approved faces, whole parts, same UV and corner normals
    P, U, N = D[f'p{L}'], D[f'uv{L}'], D[f'n{L}']; m = np.array([pick(name(c)) for c in D[f'chart{L}']]); v = P[m].reshape(-1, 3) + (out, 0, 0)
    d = bpy.data.meshes.new('own'); d.from_pydata((v * .01).tolist(), [], np.arange(len(v)).reshape(-1, 3).tolist()); d.uv_layers.new(name='UVMap').data.foreach_set('uv', U[m].reshape(-1))
    d.materials.append(GUN); d.materials.append(NEW); d.polygons.foreach_set('use_smooth', [True] * len(d.polygons)); d.normals_split_custom_set(N[m].reshape(-1, 3).tolist())
    o = bpy.data.objects.new('own', d); sc.collection.objects.link(o); return o
def join(objs, name):
    c = []
    for o in objs: q = o.copy(); q.data = o.data.copy(); sc.collection.objects.link(q); c.append(q)
    bpy.ops.object.select_all(action='DESELECT')
    for o in c: o.select_set(True)
    bpy.context.view_layer.objects.active = c[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name
    assert [m.name for m in o.data.materials] == ['M_LB6', 'M_LB6_Parts'], name; assert [u.name for u in o.data.uv_layers] == ['UVMap', 'Skin'], name; return o
made, skin = [], None
for L in range(4):
    a = dict(gun=own(L, gun), optic=own(L, sight), bipod=own(L, lambda n: n in BIPOD), brake=own(L, lambda n: n in BRAKE), tip=own(L, lambda n: n in BRAKE, SHIFT), mag=own(L, lambda n: n in MAG), spare=spare(L))
    assert sum(len(a[k].data.polygons) for k in ('gun', 'optic', 'bipod', 'brake', 'mag')) == len(D[f'p{L}'])
    new = dict(bare=bare(L), cover=cover(L), sights=sights(L), barrel=barrel(L), mouth=mouth(L), pair=clamp(L) + rounds(L))
    for q in new.values():
        for o in q: o.data.transform(Matrix.Scale(.01, 4))
    bpy.context.view_layer.update(); skin = skin or skin_uv.plan(new)   # the second UV, for skins: LOD0 decides, the others follow
    for k, q in new.items():
        for o in q: skin_uv.apply(o, skin, k)
    for o in a.values(): skin_uv.empty(o)
    fixed = [[a['gun']] + new['bare'] + new['cover'] + new['sights'], [a['gun'], a['optic'], a['bipod'], a['brake']], [a['gun'], a['optic'], a['bipod'], a['tip']] + new['barrel'] + new['mouth']]
    piece = [a['mag'], a['spare']] + new['pair']; want = {}
    for i in range(3): want[f'_L{i}'] = fixed[i] + (piece if i == 2 else [a['mag']]); want[f'_L{i}_Fixed'] = fixed[i]
    want['_L2_Piece'] = piece
    for s, q in want.items():
        o = join(q, f'SM_LB6{s}_LOD{L}'); made.append(o); v = np.array([x.co[:] for x in o.data.vertices]) * 100; print('MADE', o.name, len(o.data.polygons), 'box', v.min(0).round(2), v.max(0).round(2))
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/export/{o.name}.fbx', use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, path_mode='STRIP')
for o in list(bpy.data.objects):
    if o not in made: bpy.data.objects.remove(o)
for o in made: o.hide_viewport = o.hide_render = not o.name.endswith('LOD0')
bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=OUT + '/levels.blend'); skin_uv.save(skin, OUT + '/skin.json'); print('BUILT', len(made))

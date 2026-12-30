"""MK4-A levels for the game. The approved mesh and UV are read, never changed.
blender -b <Base/MK4A/final.blend> --python-exit-code 1 -P build.py -- <Levels folder>
L0 Standard, L1 Enhanced, L2 Masterwork: whole gun, _Fixed without magazine, _Open also without the charging handle that the
reload pulls (SM_MK4A_Handle, cut by Pull/split.py) and, for L2, its own _Piece.
Slot 0 keeps the approved sheet, so a finish still covers the gun and both magazines. Slot 1 is the sheet of the new parts."""
import bpy, bmesh, math, os, sys, numpy as np
sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../../../../.agents/skills/pryors-weapons/scripts')); import skin_uv
from mathutils import Matrix, Vector
OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); sc = bpy.context.scene
NEAR = [True, False, False, False]; ROUND = [32, 16, 10, 6]
# patch: x0, y0 (from the bottom), width, height in pixels of 1024. hole stays second: a cutter gives that index to the faces it opens
PATCH = dict(steel=(0, 0, 512, 1024), hole=(960, 832, 64, 64), alu=(512, 0, 512, 512), poly=(512, 512, 256, 512), steel_e=(768, 512, 64, 512), alu_e=(832, 512, 64, 512), poly_e=(896, 512, 64, 512), glass=(960, 896, 64, 128), dot=(960, 768, 64, 64), copper=(960, 640, 64, 128), brass=(960, 512, 64, 128))
FLAT = ('hole', 'dot', 'glass')
NAMES = list(PATCH); DENS = 34.
def sheet(name, folder, tag):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']
    def tex(k, cs):
        t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{folder}/T_{tag}_{k}.png'); t.image.colorspace_settings.name = cs; return t
    n.links.new(tex('BaseColor', 'sRGB').outputs[0], b.inputs['Base Color']); r = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(tex('ORM', 'Non-Color').outputs[0], r.inputs[0])
    n.links.new(r.outputs[1], b.inputs['Roughness']); n.links.new(r.outputs[2], b.inputs['Metallic'])
    k = n.nodes.new('ShaderNodeNormalMap'); n.links.new(tex('Normal', 'Non-Color').outputs[0], k.inputs[1]); n.links.new(k.outputs[0], b.inputs['Normal']); return m
for m in bpy.data.materials: m.name = 'base_' + m.name
GUN = sheet('M_MK4A', OUT + '/../Base/MK4A/textures', 'MK4A'); NEW = sheet('M_MK4A_Parts', OUT + '/textures', 'MK4A_Parts')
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
            if k in FLAT: a = (0, 0)
            elif k.endswith('_e'): a = (sum(c[i] for i in range(3) if i != long) * 2 % 24 - 12, c[long] * DENS)
            else:
                i, j = [i for i in range(3) if i != ax]
                a = (c[i] * DENS, c[j] * DENS)
                if h > w and long == i: a = (a[1], a[0])
            uv.data[li].uv = ((x + w / 2 + max(-w / 2 + 3, min(w / 2 - 3, a[0]))) / 1024, (y + h / 2 + max(-h / 2 + 3, min(h / 2 - 3, a[1]))) / 1024)
    d.materials.clear(); d.materials.append(GUN); d.materials.append(NEW); d.polygons.foreach_set('material_index', [1] * len(d.polygons))
    d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(50 if bevel and NEAR[L] else 34 if L < 3 else 62))
    q = o.modifiers.new('n', 'WEIGHTED_NORMAL'); q.keep_sharp = True; d2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = d2; o['kind'] = kind
    return o
def loft(rings, kind, L, bevel=0, caps=True, ring=False, tool=None):
    n = len(rings[0]); R = len(rings); v = [p for r in rings for p in r]
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) % R * n + (j + 1) % n, (i + 1) % R * n + j) for i in range(R if ring else R - 1) for j in range(n)]
    if caps and not ring: f += [tuple(range(n)), tuple(range((R - 1) * n, R * n))]
    return make(v, f, kind, bevel, L, tool)
def plate(prof, y0, y1, kind, L, bevel=0, tool=None): return loft([[(x, y0, z) for x, z in prof], [(x, y1, z) for x, z in prof]], kind, L, bevel, tool=tool)
def turn(prof, z, kind, L, axis='x', at=(0, 0), n=None, tool=None):
    n = n or ROUND[L]; T = [2 * math.pi * i / n for i in range(n)]
    return loft([[(a, r * math.cos(t), z + r * math.sin(t)) if axis == 'x' else (at[0] + r * math.cos(t), a, at[1] + r * math.sin(t)) for t in T] for a, r in prof], kind, L, tool=tool)
A, SEE, CY = 13.42, 21.08, -.05   # barrel line, eye of the aimed view (IronEye), middle of the gun
def joined(q): # disjoint cutters as one
    v, f = [], []
    for o in q: f += [tuple(i + len(v) for i in p.vertices) for p in o.data.polygons]; v += [tuple(p.co) for p in o.data.vertices]; bpy.data.objects.remove(o)
    me = bpy.data.meshes.new('cut'); me.from_pydata(v, [], f)
    for t in TMP: me.materials.append(t)
    me.polygons.foreach_set('material_index', [1] * len(f)); o = bpy.data.objects.new('cut', me); sc.collection.objects.link(o); return o
def rounded(x0, z0, x1, z1, r, n=3): return [(cx + r * math.cos(t), cz + r * math.sin(t)) for cx, cz, a in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)) for t in np.radians(np.linspace(a, a + 90, n))]
def optic(L): # a tube on the line of the iron sights: open from behind, so both still work
    B = [.12, 0, 0, 0][L]; n = [32, 18, 12, 8][L]; T = [2 * math.pi * i / n for i in range(n)]; R = lambda pr: [[(a, r * math.cos(t), SEE + r * math.sin(t)) for t in T] for a, r in pr]
    q = [plate([(12.75, 17.05), (17.7, 17.05), (17.7, 18.35), (16.9, 19.33), (13.55, 19.33), (12.75, 18.35)], -1.5, 1.5, 'alu', L, B)]
    if L < 3: q += [plate([(13.4, 16.55), (17., 16.55), (17., 17.75), (13.4, 17.75)], *y, 'alu', L, B) for y in ((-2., -1.35), (1.35, 2.))]
    out = [(11.7, 1.72), (11.75, 2.02), (12.9, 2.02), (13., 1.88), (13.9, 1.88), (14., 1.94), (16.5, 1.94), (16.6, 1.88), (17.4, 1.88), (17.55, 2.12), (18.9, 2.12), (18.95, 1.9)] if L < 2 else [(11.7, 2.), (13., 1.9), (17.4, 1.9), (17.55, 2.1), (18.95, 2.05)]
    if L < 3: q.append(loft(R(out + [(18.95, 1.74), (11.7, 1.74)]), 'alu', L, ring=True)); q.append(face(R([(18.45, 1.76)])[0], 'glass', L, 1))
    else: q.append(loft(R(out), 'alu', L))
    if L < 3:
        m = [20, 12, 8][L]; q.append(loft([[(15.2 + r * math.cos(2 * math.pi * i / m), r * math.sin(2 * math.pi * i / m), z) for i in range(m)] for z, r in ((SEE + 1.8, .78), (SEE + 2.35, .78), (SEE + 2.45, .68))], 'steel', L))
        q.append(turn([(-1.8, .92), (-2.62, .92), (-2.72, .82)], 0, 'steel', L, 'y', (15.2, SEE), m))
    if L < 2:
        q += [turn([(-1.9, .42), (-2.3, .42), (-2.36, .34)], 0, 'steel', L, 'y', (x, 17.15), 6) for x in (14.3, 16.1)]
        q.append(face([(18.1, .07 * math.cos(t), SEE + .07 * math.sin(t)) for t in [2 * math.pi * i / 10 for i in range(10)]], 'dot', L, -1))
    if L == 0:
        for i in range(16):
            t = 2 * math.pi * i / 16; c, s = math.cos(t), math.sin(t); q.append(loft([[(15.2 + r * c - k * s, y, SEE + r * s + k * c) for r, k in ((.88, -.07), (.98, -.05), (.98, .05), (.88, .07))] for y in (-2.56, -1.98)], 'steel', L))
    return q
def face(v, kind, L, x): # one flat face that looks to +X or -X only
    o = make(v, [tuple(range(len(v)))], kind, 0, L)
    if o.data.polygons[0].normal.x * x < 0: o.data.flip_normals()
    return o
def brake(L):
    p = [(54.2, 1.2), (54.24, 1.42), (54.6, 1.5), (54.72, 1.4), (54.95, 1.4), (55.02, 1.56), (58.45, 1.56), (58.6, 1.44), (58.64, .66), (57.9, .6)] if L < 2 else [(54.2, 1.45), (58.5, 1.56), (58.64, 1.4)]
    X = (55.35, 56.42, 57.49); tool = None
    if L < 2:
        c = [loft([[(px, y, z) for px, z in (rounded(x, A - .76, x + .68, A + .72, .2) if L == 0 else rounded(x, A - .76, x + .68, A + .72, .1, 1 + 1))] for y in (-3, 3)], 'hole', 3) for x in X]
        tool = joined(c)
    q = [turn(p, A, 'steel', L, tool=tool)]
    if L < 3: q.append(turn([(57.95, .62), (57.96, .01)] if L < 2 else [(58.65, .6), (58.67, .01)], A, 'hole', L, n=[16, 10, 8][L]))
    if L < 2: q += [loft([[(x + .34 + r * math.cos(t), r * math.sin(t), z) for t in [2 * math.pi * i / 10 for i in range(10)]] for z, r in ((A + 1.5, .2), (A + 1.575, .2))], 'hole', L) for x in X]
    return q
def stop(L):
    p = [(36.95, 10.35), (41.05, 10.35), (41.05, 9.35), (40.8, 9.), (40.35, 8.55), (39.95, 7.55), (39.55, 6.75), (39.05, 6.55), (38.6, 6.8), (38.45, 7.45), (38.3, 8.3), (37.85, 8.9), (36.95, 9.1)] if L < 2 else [(36.95, 10.35), (41.05, 10.35), (41.05, 9.35), (40.35, 8.55), (39.3, 6.55), (38.6, 6.8), (38.3, 8.3), (36.95, 9.1)]
    q = [plate(p, -1.25, 1.25, 'poly', L, .26)]
    if L < 3: q += [plate([(37.15, 9.3), (40.85, 9.3), (40.85, 10.7), (37.15, 10.7)], *y, 'alu', L, .14) for y in ((-1.72, -1.15), (1.15, 1.72))]
    if L < 2: q += [turn([(-1.65, .36), (-1.9, .36), (-1.95, .28)], 0, 'steel', L, 'y', (x, 10.), [14, 8][L]) for x in (37.9, 40.1)]
    if L == 0:
        for i in range(4):
            z = 7.25 + .38 * i; x = float(np.interp(z, [6.8, 7.45, 8.3], [38.6, 38.45, 38.3])); q.append(plate([(x - .1, z), (x + .3, z), (x + .3, z + .17), (x - .1, z + .17)], -1., 1., 'poly', L))
    return q
def silencer(L):
    p = [(48.95, 1.3), (49., 1.62), (49.15, 1.74), (50.7, 1.74), (50.85, 1.66), (51.05, 1.66), (51.3, 2.06), (51.45, 2.12), (52.6, 2.12), (52.68, 2.03), (52.95, 2.03), (53.03, 2.12), (53.5, 2.12), (53.58, 2.03), (53.85, 2.03), (53.93, 2.12), (63.3, 2.12), (63.38, 2.03), (63.65, 2.03), (63.73, 2.12), (64.9, 2.12), (65., 2.02), (65.15, 2.02), (65.25, 2.12), (65.75, 2.12), (65.95, 1.95), (65.95, .66), (65., .6)]
    if L == 1: p = p[:8] + p[15:17] + p[-4:]
    if L > 1: p = [(48.95, 1.7), (51., 1.7), (51.4, 2.12), (65.75, 2.12), (65.95, 1.95)]
    q = [turn(p, A, 'steel', L)]
    if L < 3: q.append(turn([(65.05, .63), (65.06, .01)] if L < 2 else [(65.96, .62), (65.98, .01)], A, 'hole', L, n=[18, 10, 8][L]))
    if L == 0:
        for i in range(12): t = 2 * math.pi * i / 12; c, s = math.cos(t), math.sin(t); q.append(loft([[(x, r * c - k * s, A + r * s + k * c) for r, k in ((1.68, -.2), (1.86, -.14), (1.86, .14), (1.68, .2))] for x in (49.25, 50.6)], 'steel', L, .04))
        for i in range(6): t = 2 * math.pi * i / 6; q.append(loft([[(x, 1.3 * math.cos(t) + .17 * math.cos(u), A + 1.3 * math.sin(t) + .17 * math.sin(u)) for u in [2 * math.pi * j / 8 for j in range(8)]] for x in (65.9, 65.965)], 'hole', L))
    return q
def sec(r, f, w, c=.5):
    r, f = Vector((r[0], 0, r[1])), Vector((f[0], 0, f[1])); l = (f - r).length; e = (f - r) / l
    return [tuple(r + e * a + Vector((0, y, 0))) for a, y in ((0, -w + c), (0, w - c), (c, w), (l - c, w), (l, w - c), (l, -w + c), (l - c, -w), (c, -w))]
def well(L): # a closed collar round the approved lip, so the inside is clean
    o = [sec((12.45, 4.2), (21.32, 6.2), 2.58, .3), sec((12.38, 3.6), (21.42, 5.6), 2.66, .45), sec((12.36, 3.45), (21.46, 5.45), 2.8, .5), sec((12.3, 3.), (21.55, 5.), 2.83, .5), sec((12.2, 2.2), (21.75, 4.35), 3.05, .7), sec((12.15, 1.45), (21.95, 3.65), 3.12, .75), sec((12.22, 1.15), (21.9, 3.35), 3.05, .72)]
    i = [sec((12.62, 1.2), (21.5, 3.3), 2.72, .5), sec((12.85, 3.), (21.05, 4.8), 1.8, .25), sec((12.75, 4.3), (21., 6.1), 1.8, .25)]
    q = [loft(o + i if L < 2 else [o[0], o[4], o[6], i[0], i[2]], 'alu', L, .05, ring=True)]
    if L < 2: q.append(turn([(-2.7, .36), (-3.06, .36), (-3.12, .28)], 0, 'steel', L, 'y', (20.4, 4.25), [14, 8][L]))
    return q
# lines of the approved magazine: z of the rear edge, u from the rear 0 to the front 1
zr = np.array([3.15, 1.4, -.5, -2.6, -4.9, -7.4, -9.95]); pr = np.polyfit(zr, [13.11, 13.26, 13.47, 13.81, 14.29, 14.99, 15.71], 2); zf = np.array([3.15, 1.55, -.1, -1.75, -3.6, -5.6, -7.62]); pf = np.polyfit(zf, [20.82, 21., 21.32, 21.64, 22.14, 22.72, 23.32], 2); pz = np.polyfit(zr, zf, 2)
def pt(z, u): f = np.polyval(pz, z); a = np.array((np.polyval(pr, z), z)); return a + (np.array((np.polyval(pf, f), f)) - a) * u
DY, DZ, DX, ZC, TOP, W, H = -4.15, -2.2, -.25, -5.4, 1.1, 1.62, 2.
TURN = Matrix.Translation((0, DY / 2, ZC)) @ Matrix.Rotation(-math.radians(6.5), 4, 'X') @ Matrix.Translation((0, -DY / 2, -ZC))   # the second magazine opens in a V
def spare(q):
    for o in q: o.data.transform(TURN)
    return q
def floor(L, x=0, y=0, z=0):
    def ring(h, w, c, grow):
        a, b = pt(h, 0), pt(h, 1); l = np.linalg.norm(b - a); e = (b - a) / l; a = a - e * grow; l += 2 * grow
        return [(a[0] + e[0] * s + x, t + y, a[1] + e[1] * s + z) for s, t in ((0, -w + c), (0, w - c), (c, w), (l - c, w), (l, w - c), (l, -w + c), (l - c, -w), (c, -w))]
    S = [(-9.75, 1.62, .05), (-9.85, 1.84, .24), (-10.75, 1.88, .28), (-11., 1.88, .28), (-11.15, 1.72, .12)]; o = loft([ring(h, w, .42, g) for h, w, g in (S if L < 2 else S[1::3])], 'steel', L, .06); o['paint'] = True; return o
def octa(y, h, k, far=False, cz=ZC, cu=.17, ch=.42):
    v = []
    for u, z in ((-k, -h * (1 - ch)), (-k, h * (1 - ch)), (cu - k, h), (1 - cu + k, h), (1 + k, h * (1 - ch)), (1 + k, -h * (1 - ch)), (1 - cu + k, -h), (cu - k, -h)):
        p = pt(cz + z, u); q = Vector((p[0] - .12 * min(1, max(0, -y / abs(DY))), y, p[1])); v.append(tuple(TURN @ q) if far else tuple(q))
    return v
def pair(L): # floors, top of the second magazine and the bolted block; both magazines are the approved mesh
    q = [floor(L)] + spare([floor(L, DX, DY, DZ)])
    a = [np.array((pt(TOP, u)[0] + DX, pt(TOP, u)[1] + DZ)) for u in (0, 1)]; l = np.linalg.norm(a[1] - a[0]); e = (a[1] - a[0]) / l; up = np.array((-e[1], e[0])); lid = lambda s, h: a[0] + e * s + up * h; g = math.atan2(e[1], e[0]); far = []
    far.append(loft([[(lid(s, h)[0], DY + y, lid(s, h)[1]) for s, y in ((.12, -.95), (.6, -1.42), (l - .6, -1.42), (l - .12, -.95), (l - .12, .95), (l - .6, 1.42), (.6, 1.42), (.12, .95))] for h in (-.4, -.03)], 'hole', L))
    if L < 3:
        for s in (-1, 1): far.append(loft([[(lid(t, h)[0], DY + s * y, lid(t, h)[1]) for y, h in ((1.45, -.1), (1.45, .4), (1.1, .68), (.75, .68), (.75, .58), (1.3, .32), (1.3, -.1))] for t in (.4, l - 3.7)], 'steel', L, .04))
        n = [14, 8, 5][L]; C = [(0, .01), (0, .46), (.12, .48), (.17, .4), (.3, .4), (.36, .475), (3.55, .455), (3.95, .33), (4.5, .32)] if L == 0 else [(0, .46), (3.55, .455), (4.5, .32)]; P = [(4.48, .285), (4.85, .27), (5.3, .18), (5.68, .06), (5.72, .01)] if L == 0 else [(4.48, .285), (5.72, .03)]
        for y, h in ((.4, .42), (-.52, .05)):
            c = lid(.6, h)
            for p, k in ((C, 'brass'), (P, 'copper')): far.append(loft([[(c[0] + s * math.cos(g) - r * math.sin(t) * math.sin(g), DY + y + r * math.cos(t), c[1] + s * math.sin(g) + r * math.sin(t)) for t in [2 * math.pi * i / n for i in range(n)]] for s, r in p], k, L))
    q += spare(far)
    R = [octa(W + .42, H - .45, .03), octa(W + .35, H - .1, .075), octa(W + .1, H, .085), octa(-W * .55, H, .085), octa(-W * .95, H * .62, .05), octa(DY + W * .95, H * .62, .05, True), octa(DY + W * .55, H, .085, True), octa(DY - W - .1, H, .085, True), octa(DY - W - .35, H - .1, .075, True), octa(DY - W - .42, H - .45, .03, True)]
    q.append(loft(R if L < 2 else R[1:9] if L == 2 else [R[1], R[8]], 'steel', L, .09))
    for y, s, f in ((W + .36, 1, False), (DY - W - .36, -1, True)):
        if L < 3: q.append(loft([octa(y, .82, -.1, f), octa(y + s * .26, .82, -.1, f), octa(y + s * .36, .7, -.125, f)] if L < 2 else [octa(y, .82, -.1, f), octa(y + s * .36, .76, -.11, f)], 'steel', L, .05))
        bolts = []
        for u in (.25, .75) if L < 3 else ():
            c = pt(ZC, u); at = (c[0] - .12 * f, c[1])
            if L < 2: bolts.append(turn([(y + s * .3, .66), (y + s * .46, .66), (y + s * .5, .6)], 0, 'steel', L, 'y', at, [20, 10][L]))
            bolts.append(turn([(y + s * .45, .47), (y + s * .86, .47), (y + s * .93, .38), (y + s * .93, .22), (y + s * .74, .2)] if L == 0 else [(y + s * .3, .47), (y + s * .93, .42)], 0, 'steel_e', L, 'y', at, 6))
        q += spare(bolts) if f else bolts
        if L < 2: q += [loft([octa(y - s * .05, .12, -.2, f, ZC + d, .02), octa(y + s * .2, .1, -.21, f, ZC + d, .02)], 'steel', L) for d in (-1.3, 1.3)]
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
def whole(src, move=None): # approved faces, sheet and normals; the second magazine loses only the end that would enter the gun
    o, b = keep(src, [True] * len(src.data.polygons))
    if not move: return finish(o, b)
    p, d = pt(TOP, 0), pt(TOP, 1) - pt(TOP, 0); n = Vector((-d[1], 0, d[0])).normalized()
    bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=Vector((p[0], 0, p[1])) * .01, plane_no=n, clear_outer=True); bmesh.ops.triangulate(b, faces=b.faces)
    r = move.to_3x3(); layer = b.loops.layers.float_vector['n']; b.transform(move)
    for f in b.faces:
        for l in f.loops: l[layer] = (r @ l[layer]).normalized()
    return finish(o, b)
def split(src): # the approved flash hider is loose: Standard keeps it, the others change it
    me = src.data; v = np.array([x.co[:] for x in me.vertices]) * 100; _, inv = np.unique(np.round(v * 500).astype(int), axis=0, return_inverse=True); inv = inv.ravel(); p = list(range(inv.max() + 1))
    def find(a):
        while p[a] != a: p[a] = p[p[a]]; a = p[a]
        return a
    for q in me.polygons:
        i = [find(inv[k]) for k in q.vertices]
        for k in i[1:]: p[find(k)] = find(i[0])
    root = np.array([find(a) for a in inv]); hider = {c for c in np.unique(root) if v[root == c][:, 0].min() > 54.1}
    return [root[q.vertices[0]] in hider for q in me.polygons]
def bare(o, group): # hardware and the inside of the sight tube take no finish: they look at one place of the muzzle brake, which is never painted
    k = o['kind']; every = group == 'brake' or (group != 'silencer' and k not in ('alu', 'poly') and not o.get('paint')); a = skin['at']['brake/left']; layer = o.data.uv_layers[skin_uv.NAME].data
    for f in o.data.polygons:
        c = [o.data.vertices[i].co * 100 for i in f.vertices]
        if every or (group == 'optic' and max(math.hypot(v.y - CY, v.z - SEE) for v in c) < 1.8 and abs(f.normal.x) < .5):
            for l in f.loop_indices: layer[l].uv = ((a[0] + 30) / skin_uv.SIZE, (a[1] + 30) / skin_uv.SIZE)
CUT = np.load(OUT + '/../Base/MK4A/levels.npz', allow_pickle=True); HANDLE = ('handle', 'handlearms', 'handlelow', 'handlelowL', 'handleplate')   # as in Pull/split.py
def lever(src, L): # the triangles of the charging handle, in the order of the approved mesh
    of = CUT[f'obj{L}'] == 'body'; c = CUT[f'p{L}'][of].mean(1); me = src.data; own = np.array([np.mean([me.vertices[v].co for v in q.vertices], axis=0) for q in me.polygons]) * 100
    assert len(own) == len(c) and np.abs(own - c).max() < .01, 'triangles in another order'; return [str(k).split('/')[0] in HANDLE for k in CUT[f'chart{L}'][of]]
def join(objs, name):
    c = []
    for o in objs:
        q = o.copy(); q.data = o.data.copy(); sc.collection.objects.link(q); c.append(q)
    bpy.ops.object.select_all(action='DESELECT')
    for o in c: o.hide_viewport = o.hide_render = False; o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = c[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name
    assert [m.name for m in o.data.materials] == ['M_MK4A', 'M_MK4A_Parts'], (name, [m.name for m in o.data.materials]); assert [u.name for u in o.data.uv_layers] == ['UVMap', 'Skin'], (name, [u.name for u in o.data.uv_layers]); return o
report, made, skin = {}, [], None
for L in range(4):
    body, mag = bpy.data.objects[f'MK4A_body_L{L}'], bpy.data.objects[f'MK4A_mag_L{L}']; h = split(body); print('HIDER', L, sum(h), 'of', len(h))
    gun, hider = finish(*keep(body, [not x for x in h])), finish(*keep(body, h)); straight = whole(mag); lv = lever(body, L); print('LEVER', L, sum(lv)); free = finish(*keep(body, [not (a or b) for a, b in zip(h, lv)]))
    second = whole(mag, Matrix.Scale(.01, 4) @ Matrix.Translation((0, CY, 0)) @ TURN @ Matrix.Translation((DX, DY - CY, DZ)) @ Matrix.Scale(100, 4))
    new = {n: fn(L) for n, fn in dict(optic=optic, brake=brake, stop=stop, silencer=silencer, well=well, pair=pair).items()}
    for k, q in new.items():
        print('PART', L, k, sum(len(o.data.polygons) for o in q))
        for o in q: o.data.transform(Matrix.Scale(.01, 4) @ Matrix.Translation((0, CY, 0)))
    bpy.context.view_layer.update(); skin = skin or skin_uv.plan(new)   # the second UV, for skins: LOD0 decides, the others follow
    for k, q in new.items():
        for o in q: skin_uv.apply(o, skin, k); bare(o, k)
    for o in [gun, free, hider, straight, second] + sum(new.values(), []): o.data.uv_layers[0].name = 'UVMap'
    for o in (gun, free, hider, straight, second): skin_uv.empty(o)
    twin = [straight, second] + new['pair']; kit = new['optic'] + new['stop']
    fixed = [[gun, hider], [gun] + kit + new['brake'], [gun] + kit + new['silencer'] + new['well']]
    want = {}
    for i in range(3): want[f'_L{i}'] = fixed[i] + ([straight] if i < 2 else twin); want[f'_L{i}_Fixed'] = fixed[i]; want[f'_L{i}_Open'] = [free] + fixed[i][1:]
    want['_L2_Piece'] = twin
    for s, q in want.items():
        o = join(q, f'SM_MK4A{s}_LOD{L}'); made.append(o); b = [v.co for v in o.data.vertices]
        report[o.name] = len(o.data.polygons); print('MADE', o.name, len(o.data.polygons), 'box', [round(min(c[i] for c in b) * 100, 2) for i in range(3)], [round(max(c[i] for c in b) * 100, 2) for i in range(3)])
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/export/{o.name}.fbx', use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, path_mode='STRIP')
for o in list(bpy.data.objects):
    if o not in made: bpy.data.objects.remove(o)
for o in made: o.hide_viewport = o.hide_render = not o.name.endswith('LOD0')
skin_uv.save(skin, OUT + '/skin.json'); bpy.ops.wm.save_as_mainfile(filepath=OUT + '/levels.blend'); print('BUILT', len(made))

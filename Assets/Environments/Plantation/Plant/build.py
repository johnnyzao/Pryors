"""Six stages of the plantation plant: blender -b --factory-startup --python-exit-code 1 -P build.py. Metres, pivot at the centre of the base of the pot.
Contract of the game: pot 32 cm wide and 24 high, soil at 21, plant up to 89 cm and 29 cm from the middle (pots stand 60 cm apart).
Slot 0 M_PlantationPlant (opaque), slot 1 M_PlantationPlantLeaf (masked, two-sided). Vertex colour R = how much the point sways with the ventilation."""
import bpy, json, math, random
from pathlib import Path
from mathutils import Vector, Matrix
HERE = Path(__file__).resolve().parent; REG = json.loads((HERE/'regions.json').read_text()); N = 1024; UP = Vector((0, 0, 1)); TOP, REACH, SOIL = .885, .287, .208
STAGES = ('Empty', 'Cutting', 'Young', 'Ready', 'Harvested', 'Dry')
bpy.ops.wm.read_factory_settings(use_empty=True)


class Mesh:
    def __init__(self): self.v, self.f, self.uv, self.n, self.c, self.m = [], [], [], [], [], []
    def poly(self, p, n, region, t, sway=0., mat=0):
        x, y, w, h = REG[region]; k = len(self.v); self.v += [tuple(q) for q in p]; self.f.append(tuple(range(k, k + len(p)))); self.m.append(mat); n = n if isinstance(n, list) else [n]*len(p); s = sway if isinstance(sway, list) else [sway]*len(p)
        self.n += [tuple(Vector(a).normalized()) for a in n]; self.uv += [((x + w*a)/N, 1 - (y + h*b)/N) for a, b in t]; self.c += s


def lathe(m, prof, n, region, v, turns=1.):
    """prof: radius and height from top to bottom; v: place of each across the strip."""
    for i in range(n):
        a, b = [2*math.pi*k/n for k in (i, i + 1)]
        for (r0, z0), (r1, z1), v0, v1 in zip(prof, prof[1:], v, v[1:]):
            d = Vector((r1 - r0, z1 - z0)); nr, nz = -d.y, d.x; P = lambda k, r, z: Vector((r*math.cos(k), r*math.sin(k), z)); Q = lambda k: (nr*math.cos(k), nr*math.sin(k), nz)
            m.poly([P(a, r0, z0), P(a, r1, z1), P(b, r1, z1), P(b, r0, z0)], [Q(a), Q(a), Q(b), Q(b)], region, [(i/n*turns, v0), (i/n*turns, v1), ((i + 1)/n*turns, v1), ((i + 1)/n*turns, v0)])


def pot(m, lod, dry):
    n = (24, 14, 8)[lod]; lathe(m, [(.139, .178), (.108, 0)], n, 'pot', (0, 1))
    if lod < 2: lathe(m, [(.1405, .196), (.145, .238), (.148, .24), (.157, .24), (.16, .237), (.157, .182), (.139, .178)], n, 'rim', (0, .1, .16, .30, .36, .92, 1))
    else: lathe(m, [(.1405, .196), (.147, .24), (.16, .24), (.157, .178)], n, 'rim', (0, .16, .34, 1))
    r = .1425; c = Vector((0, 0, SOIL + .004)); ring = [Vector((r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n), SOIL - .002 + (.003*math.sin(i*2.3) if lod == 0 else 0))) for i in range(n)]; T = lambda q: (.5 + q.x/.30, .5 - q.y/.30)
    for i in range(n): a, b = ring[i], ring[(i + 1) % n]; m.poly([c, a, b], UP, 'soildry' if dry else 'soil', [T(c), T(a), T(b)])


def limb(m, pts, r0, r1, n, region):
    L = [0]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + (b - a).length)
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); s = d.cross(Vector((.31, .94, .13))).normalized(); t = d.cross(s); r = r0 + (r1 - r0)*L[i]/L[-1]; rings.append([(p + (s*math.cos(k) + t*math.sin(k))*r, s*math.cos(k) + t*math.sin(k)) for k in (2*math.pi*j/n for j in range(n + 1))])
    w = [max(0, q.z - .25)*.5 for q in pts]
    for i in range(len(pts) - 1):
        for j in range(n): (a, na), (b, nb), (c, nc), (d, nd) = rings[i][j], rings[i][j + 1], rings[i + 1][j + 1], rings[i + 1][j]; m.poly([a, b, c, d], [na, nb, nc, nd], region, [(L[i]/.75, j/n), (L[i]/.75, (j + 1)/n), (L[i + 1]/.75, (j + 1)/n), (L[i + 1]/.75, j/n)], [w[i], w[i], w[i + 1], w[i + 1]])


def leaf(m, at, d, size, kind, bend, roll, lod):
    """Folded along the rib and bent down towards the tip."""
    d = d.normalized(); s = d.cross(UP); s = s.normalized() if s.length > .05 else Vector((1, 0, 0)); s = Matrix.Rotation(roll, 3, d) @ s; rows = ((0, .17), (.30, .5), (.66, .5), (1, .13)) if lod == 0 else ((0, .30), (.5, .5), (1, .26)); wide = size*.47; pts, p, q, last = [], at.copy(), d.copy(), 0
    for t, h in rows:
        q = Matrix.Rotation(-bend*(t - last), 3, s) @ q; p = p + q*size*(t - last); last = t; n = s.cross(q); pts.append((p.copy(), n.copy(), h, t))
    soft = lambda p, n: n*.62 + Vector((p.x, p.y, (p.z - .42)*.6)).normalized()*.38                                          # softer light on the crown
    for (p, n, h, t), (p2, n2, h2, t2) in zip(pts, pts[1:]):
        w, w2 = [max(0, k.z - .25)*.5 + .22*e for k, e in ((p, t), (p2, t2))]; fold = .20*wide
        if lod < 2:
            for g in (-1, 1):
                a, b, c, e = p, p + s*g*h*wide + n*fold*h*2, p2 + s*g*h2*wide + n2*fold*h2*2, p2; na, nb = n - s*g*.35, n2 - s*g*.35; F = [(a, na, (.5, 1 - t), w), (b, na, (.5 + g*h, 1 - t), w), (c, nb, (.5 + g*h2, 1 - t2), w2), (e, nb, (.5, 1 - t2), w2)]
                F = F if g > 0 else F[::-1]; m.poly([k[0] for k in F], [soft(k[0], k[1]) for k in F], 'leaf_' + kind, [k[2] for k in F], [k[3] for k in F], 1)
        else: F = [(p - s*h*wide, n, (.5 - h, 1 - t), w), (p + s*h*wide, n, (.5 + h, 1 - t), w), (p2 + s*h2*wide, n2, (.5 + h2, 1 - t2), w2), (p2 - s*h2*wide, n2, (.5 - h2, 1 - t2), w2)]; m.poly([k[0] for k in F], [soft(k[0], k[1]) for k in F], 'leaf_' + kind, [k[2] for k in F], [k[3] for k in F], 1)


def berry(m, p, r):
    q = [p + Vector(k)*r for k in ((0, 0, 1.15), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, -1.15))]; w = max(0, p.z - .25)*.5
    for i in range(4):
        a, b = q[1 + i], q[1 + (i + 1) % 4]
        for t in ((q[0], a, b), (q[5], b, a)): m.poly(t, [k - p for k in t], 'berry', [(.45, .45), (.55, .45), (.5, .55)], w)


def fits(at, d, size, limit):
    for _ in range(14):
        t = at + d.normalized()*size*.93
        if math.hypot(t.x, t.y) < REACH and t.z < limit: return d
        d = d.normalized() + (Vector((-t.x, -t.y, 0))*1.6 if math.hypot(t.x, t.y) >= REACH else Vector((0, 0, -.35)))
    return d


def plan(stage):
    """Branches and leaves of one stage, the same for every level."""
    r = random.Random(17); limbs, leaves, fruit = [], [], []
    if stage == 'Cutting': stems, high, wide, step, size = 1, .115, .012, .021, .066
    elif stage == 'Young': stems, high, wide, step, size = 3, .335, .10, .040, .088
    else: stems, high, wide, step, size = 6, .615, .19, .034, .107
    dry = stage == 'Dry'
    for i in range(stems):
        az = i*2.399 + r.uniform(-.2, .2); H = high*(1 if i == 0 else r.uniform(.70, .95)); R = wide*(.22 if i == 0 else r.uniform(.72, 1)); foot = Vector((math.cos(az), math.sin(az), 0))*(.014 if stems > 1 else 0) + Vector((0, 0, SOIL - .006)); K = 6; bow = r.uniform(.8, 1.5); pts = []
        for k in range(K + 1): t = k/K; a = az + .25*math.sin(t*3 + i); pts.append(foot + Vector((math.cos(a)*R*t**bow, math.sin(a)*R*t**bow, H*t*(1 - (.13*t*t if dry else 0)))) + Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0))*.006*(0 < k < K))
        r0 = {'Cutting': .0026, 'Young': .0042}.get(stage, .0068 - .0005*i); limbs.append((pts, r0, r0*.38, i, 0)); tw = [(pts, .16 if stems == 1 else .30)]
        def on(P, t): g = t*(len(P) - 1); j = min(int(g), len(P) - 2); return P[j].lerp(P[j + 1], g - j), (P[j + 1] - P[j]).normalized()
        for j, t in enumerate({'Cutting': (), 'Young': (.40, .62)}.get(stage, (.30, .46, .62, .78))):
            p, d = on(pts, t); g = az + (1 if j % 2 else -1)*r.uniform(.8, 1.5); L = r.uniform(.10, .16)*(1.15 - t*.5)*(1 if stems > 3 else .7); e = Vector((math.cos(g), math.sin(g), (.15 if dry else .95)))*L*.72; end = p + fits(p, e, L*.75, TOP - .06).normalized()*L; mid = p.lerp(end, .5) + Vector((0, 0, -.008)); q = [p, mid, end]; limbs.append((q, r0*.42, r0*.2, i, 1)); tw.append((q, .3))
        for P, start in tw:
            L = sum((b - a).length for a, b in zip(P, P[1:])); n = max(2, round(L*(1 - start)/step)); spin = r.uniform(0, 6)
            for k in range(n + 1):
                t = start + (1 - start)*k/n; p, d = on(P, min(t, .999)); end = k == n; spin += math.pi*.72 + r.uniform(-.35, .35); out = Vector((math.cos(spin), math.sin(spin), 0)); inner = math.hypot(p.x, p.y) < .09 and p.z < .5
                keep, luck, kind = r.random(), r.random(), r.random(); low = p.z < .40; z = size*r.uniform(.78, 1.08)*(.82 if end else 1)*(.55 + .45*min(1, k/2 + .3) if stage == 'Cutting' else 1)
                dirn = d*1.2 + UP*.2 if end else out + d*.55 + UP*r.uniform(-.1, .45); c = ('young' if end or kind > .80 else 'mid' if kind > .36 else 'dark'); bend = r.uniform(.35, .95)
                if stage in ('Ready', 'Harvested') and low and luck > .72: c = 'yellow' if luck > .87 else 'turn'; bend = 1.7; dirn = dirn - UP*.5
                if stage == 'Harvested' and not (keep < .055 and not end): continue
                if dry:
                    if keep > .42: continue
                    c = 'dry' if luck > .28 else 'yellow'; dirn = out*.7 - UP*r.uniform(.7, 1.3); bend = r.uniform(.3, 1.6); z *= .86
                elif inner and keep < .35 and stage == 'Ready': continue
                leaves.append((p, fits(p, dirn, z, TOP), z, c, bend, r.uniform(-.5, .5)*(2 if dry else 1), keep))
                if stage == 'Ready' and not end and luck < .17 and len(fruit) < 18: fruit.append(p + out*.011 - UP*.009)
    return limbs, leaves, fruit


def build(stage, lod):
    m = Mesh(); pot(m, lod, stage == 'Dry')
    if stage == 'Empty': return m
    limbs, leaves, fruit = plan(stage)
    for pts, r0, r1, i, side in limbs:
        if lod == 2 and side: continue
        pts = pts if lod == 0 else pts[::2] if not side else pts[::2]; n = (5 if side == 0 else 3, 3, 3)[lod]; limb(m, pts, r0*(1.25 if lod == 2 else 1), r1, n, 'shoot' if stage in ('Cutting', 'Young') else 'stem')
    if stage == 'Harvested' and lod == 0:                                                       # cut ends
        for pts, r0, r1, i, side in limbs:
            if side == 0: e = pts[-1]; d = (e - pts[-2]).normalized(); s = d.orthogonal().normalized()*r1*1.3; t = d.cross(s); m.poly([e + s + d*.002, e + t, e - s - d*.002, e - t], d, 'cane', [(.3, .3), (.6, .3), (.6, .4), (.3, .4)])
    pick = leaves if lod < 2 or len(leaves) < 14 else [l for k, l in enumerate(leaves) if k % 5 not in (1, 3)]
    for p, d, z, c, bend, roll, _ in pick: leaf(m, p, d, z*(1.22 if lod == 2 and len(leaves) >= 14 else 1), c, bend, roll, lod)
    if lod == 0: [berry(m, p, .0062) for p in fruit]
    if stage in ('Young', 'Ready', 'Harvested', 'Dry') and lod < 2: h = .40 if stage == 'Young' else .60; limb(m, [Vector((.045, -.05, SOIL - .01)), Vector((.062, -.062, SOIL + h))], .0042, .0038, 5 if lod == 0 else 3, 'cane')
    return m


def material(name, leaf):
    k = bpy.data.materials.new(name); k.use_nodes = True; t = k.node_tree; b = t.nodes['Principled BSDF']; I = {}
    for s in ('BaseColor', 'Normal', 'ORM'): i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(HERE/f'T_PlantationPlant_{s}.png'), check_existing=True); I[s] = i
    for s in ('Normal', 'ORM'): I[s].image.colorspace_settings.name = 'Non-Color'
    n = t.nodes.new('ShaderNodeNormalMap'); x = t.nodes.new('ShaderNodeSeparateColor'); L = t.links.new; L(I['BaseColor'].outputs[0], b.inputs['Base Color']); L(I['Normal'].outputs[0], n.inputs[1]); L(n.outputs[0], b.inputs['Normal']); L(I['ORM'].outputs[0], x.inputs[0]); L(x.outputs[1], b.inputs['Roughness']); L(x.outputs[2], b.inputs['Metallic'])
    k.use_backface_culling = not leaf
    if leaf: g = t.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .4; L(I['BaseColor'].outputs[1], g.inputs[0]); L(g.outputs[0], b.inputs['Alpha'])
    return k


MATS = [material('M_PlantationPlant', False), material('M_PlantationPlantLeaf', True)]; (HERE/'fbx').mkdir(exist_ok=True); report = {}
for si, stage in enumerate(STAGES):
    for lod in range(3):
        m = build(stage, lod); name = f'SM_PlantationPlant_{stage}_LOD{lod}'; me = bpy.data.meshes.new(name); me.from_pydata(m.v, [], m.f); [me.materials.append(k) for k in (MATS if 1 in m.m else MATS[:1])]; me.polygons.foreach_set('material_index', m.m); me.polygons.foreach_set('use_smooth', [True]*len(m.f)); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', [k for q in m.uv for k in q])
        c = me.color_attributes.new('Sway', 'BYTE_COLOR', 'CORNER'); c.data.foreach_set('color_srgb', [k for q in m.c for k in (min(q, 1), 0, 0, 1)]); me.normals_split_custom_set(m.n); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.export_scene.gltf(filepath=str(HERE/f'{name}.glb'), use_selection=True, export_image_format='WEBP', export_vertex_color='NONE');  bpy.ops.export_scene.fbx(filepath=str(HERE/f'fbx/{name}.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', use_tspace=False, colors_type='SRGB', add_leaf_bones=False, bake_anim=False)
        V = [Vector(v) for v in m.v]; tri = sum(len(f) - 2 for f in m.f); bad = sum(p.area < 1e-9 for p in me.polygons); crown = [v for v in V if v.z > .245] or [Vector((0, 0, 0))]
        report[name] = dict(triangles=tri, leaves=m.m.count(1), high_cm=round(max(v.z for v in V)*100, 1), reach_cm=round(max(math.hypot(v.x, v.y) for v in crown)*100, 1), low_cm=round(min(v.z for v in V)*100, 2), empty_faces=bad, uv_ok=all(0 <= k <= 1 for q in m.uv for k in q)); print('REPORT', name, report[name]); o.location = (si*.75, lod*.9, 0)
(HERE/'report.json').write_text(json.dumps(report, indent=1)); bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'PlantationPlant.blend'))

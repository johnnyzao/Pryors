"""Fixed pieces of the plantation: blender -b --factory-startup --python-exit-code 1 -P build.py. Centimetres, source axes of the furniture: x along the piece, front -y, floor 0.
The mesh tools (M, box, lathe, rod, ...) are the ones of ../Objects/build.py, read from there so that both groups stay equal."""
import bpy, json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; _t = (HERE.parent/'Objects/build.py').read_text().split('\ndef frame(')[0].replace('T_PlantationProps_', 'T_PlantationFixtures_').replace('M_PlantationPropsLamp', 'M_PlantationFixturesLamp'); exec(compile(_t, 'Objects/build.py', 'exec'))
LONG.clear(); LONG.update(green=(300, 14.6), board=(300, 25), galv=(300, 30), ochre=(300, 16), iron=(300, 8), steel=(300, 6), brass=(300, 12), concrete=(300, 8)); EDGE.clear(); EDGE.update(green='b_green', board='b_board', ochre='b_ochre', concrete='b_concrete', iron='b_iron')
full = lambda *f: tuple(k for k in ALL if k not in f)


def quad(m, p, n, region, uv, lamp=False): x, y, w, h = R[region]; m.poly(p, n, [(x + w*a, y + h*b) for a, b in uv], lamp)


def bolt(m, at, axis=1, r=1.1, region='steel'): lathe(m, [(r, -.9), (r, .4)], 6, region, axis, at, ((0, region + '_dot'),)) if LOD == 0 else None


def panel(m):
    box(m, (0, 0, 60), (80, 17, 120), 'board', full('+y', '-z', '-y'), .8); box(m, (0, -9, 60), (74, 2, 112), 'board', full('+y'), .5, {'-y': 'door'}); [box(m, (s*38.5, -8.5, 60), (3, .4, 120), 'board', ('-y',)) for s in (-1, 1)]; [box(m, (0, -8.5, z), (74, .4, 4), 'board', ('-y',)) for z in (2, 118)]
    for x in (-21, 0, 21):
        for z in (42, 78):
            box(m, (x, -10.8, z), (16, 2.2, 22), 'iron', full('+y') if LOD < 2 else ('-y',), .5)
            if LOD < 2: box(m, (x, -12, z - 1), (7, .5, 13), 'black', ('-y', '-x', '+x', '+z', '-z') if LOD == 0 else ('-y',))
            k = len(m.f); box(m, (0, 0, 0), (9.5, 5, 6), 'ochre', full('+y') if LOD < 2 else ('-y', '+z'), .8); m.turn(k, Matrix.Rotation(math.radians(-14), 3, 'X'), (x, -13.6, z - 4.5))
            lathe(m, [(2, -2.6), (2.3, 0)], 10, 'iron', 1, (x, -11, z + 13.8)) if LOD == 0 else None
            lathe(m, [(1.5, -.4), (1.5, 0)], 8, 'glass', 1, (x, -13.4 if LOD == 0 else -10.4, z + 13.8), ((0, 'glass'),))
    if LOD < 2:
        for z in (20, 100): lathe(m, [(1.4, -7), (1.4, 7)], 8, 'iron', 2, (-37.5, -10, z))
        box(m, (33.5, -10.9, 62), (4, 1.8, 9), 'iron', full('+y'), .3); lathe(m, [(1.3, -1.2), (1.3, 0)], 8, 'brass', 1, (33.5, -11.8, 60), ((0, 'brass_dot'),))
    for x in (4, 15):
        rod(m, [(x, 1, 119), (x, 1, 350)], 2.1, 'galv', 8); lathe(m, [(3.4, 0), (3.4, 4)], 8, 'steel', 2, (x, 1, 120), ((1, 'steel_dot'),)) if LOD < 2 else None
    for z in (190, 270): box(m, (9.5, 3.5, z), (20, 8, 2.4), 'steel', full('+y')) if LOD < 2 else None


def tank(m):
    n = sides(22); A = [2*pi*i/n for i in range(n + 1)]
    for i in range(n): a, b = A[i], A[i + 1]; c = lambda t, z: (29*math.cos(t), 29*math.sin(t), z); d = lambda t: (math.cos(t), math.sin(t), 0); quad(m, [c(a, 0), c(b, 0), c(b, 130), c(a, 130)], [d(a), d(b), d(b), d(a)], 'skin', ((i/n, 1), ((i + 1)/n, 1), ((i + 1)/n, 0), (i/n, 0)))
    lathe(m, [(30, 128.5), (30, 131), (28.5, 132), (16, 133)], 22, 'green'); lathe(m, [(17, 132.5), (17, 134.4), (0, 134.8)], 16, 'iron')
    for z in (3, 14, 104): lathe(m, [(29, z), (30, z), (30, z + 5), (29, z + 5)] if LOD == 0 else [(29.8, z), (29.8, z + 5)], 22, 'iron')
    if LOD == 0: [bolt(m, (30*math.cos(t), -30*abs(math.sin(t)), z + 2.5), 1, 1) for z in (14, 104) for t in (1.1, 1.35, pi - 1.35, pi - 1.1)]; [lathe(m, [(1, 0), (1, 1)], 6, 'steel', 2, (13.8*math.cos(t), 13.8*math.sin(t), 134.4), ((1, 'steel_dot'),)) for t in (pi*k/4 for k in range(8))]
    lathe(m, [(4.6, 134.4), (4.6, 136)], 6, 'brass', caps=((1, 'brass_dot'),))
    for z in (150, 236): lathe(m, [(3, z), (4.4, z), (4.4, z + 6), (3, z + 6)] if LOD == 0 else [(4.4, z), (4.4, z + 6)], 8, 'brass') if LOD < 2 else None      # joints of the copper pipe, which the code draws
    lathe(m, [(1.5, 20), (1.5, 102)], 8, 'gauge', 2, (0, -31.4, 0))
    for z in (20, 102): box(m, (0, -31, z), (4.4, 5, 4), 'brass', full('+y'), .0)
    if LOD < 2: rod(m, [(0, -29, 14), (0, -34.6, 14), (0, -36, 9)], 1.6, 'brass', 8); rod(m, [(0, -33, 15), (0, -33, 18)], .7, 'brass', 5); box(m, (0, -33, 18.4), (7, 1.6, 1.2), 'brass')


def vent(m):
    lathe(m, [(37, 34), (37, -4), (40.6, -4), (41, -2.5), (41, 43)] if LOD < 2 else [(37, 6), (37, -4), (41, -4), (41, 43)], 28, 'green', 1); lathe(m, [(0, 7), (37.2, 7)], 28, 'black', 1)
    for s in (-1, 1):
        for t in (-1, 1):
            if LOD < 2: box(m, (s*30.5, 5, t*30.5), (13, 9, 13), 'green', full('+y'), .8)
            bolt(m, (s*33.5, .5, t*33.5), 1, 2.1)
            if LOD < 2: rod(m, [(s*34, 9, t*34), (s*34, 50, t*34)], 1.5, 'steel', 6)
    if LOD < 2:
        for r in (13, 25): lathe(m, [(r - .35, -5.6), (r + .35, -5.6)], 28, 'steel', 1)
        for k in range(4 if LOD == 0 else 2): a = pi/8 + k*pi/(4 if LOD == 0 else 2); rod(m, [(37.5*math.cos(a), -5, 37.5*math.sin(a)), (-37.5*math.cos(a), -5, -37.5*math.sin(a))], .45, 'steel', 4)
    z = [30] + [v + d for v in (52, 78, 104) for d in ((-.8, 0, .8) if LOD == 0 else ())] + [135]; lathe(m, [(16.3 if LOD == 0 and i in (2, 5, 8) else 15.5, v) for i, v in enumerate(z)], 20, 'galv', 2, (0, 24, 0))


def rotor(m):
    N = 3 if LOD == 0 else 1
    for k in range(8):
        t = 2*pi*k/8
        def P(i, r): u = i/N - .5; a = t + u*(.50 if r > 20 else .72); y = -u*(8 if r > 20 else 6) - .8*(1 - 4*u*u)*(N > 1); return Vector((r*math.cos(a), y, r*math.sin(a)))
        for i in range(N): q = [P(i, 7), P(i, 35.2), P(i + 1, 35.2), P(i + 1, 7)]; no = (q[1] - q[0]).cross(q[3] - q[0]).normalized(); no = no if no.y < 0 else -no; quad(m, q, no, 'blade', ((0, i/N), (1, i/N), (1, (i + 1)/N), (0, (i + 1)/N))); quad(m, q, -no, 'blade', ((0, i/N), (1, i/N), (1, (i + 1)/N), (0, (i + 1)/N))) if LOD == 0 else None
    lathe(m, [(0, -4.7), (4, -4.7), (6.5, -3.4), (8, -1), (8, 4.7)] if LOD == 0 else [(0, -4.7), (8, -2), (8, 4.7)], 14, 'brass', 1)


def ladder(m):
    """Way out: the wall is at y 28. The picture of the shaft shines a little, from the day behind the grate."""
    for s in (-1, 1):
        rod(m, [(s*24, 0, 0), (s*24, 0, 349)], 2.5, 'ochre', 8); box(m, (s*24, 0, .6), (9, 10, 1.2), 'iron', full('-z'), .0)
        for z in (70, 290):
            box(m, (s*24, 15, z), (3, 26, 6), 'ochre', full('+y'), .4); box(m, (s*24, 27.4, z), (10, 1.2, 12), 'iron', full('+y'), .3) if LOD < 2 else None; [bolt(m, (s*24, 26.8, z + d), 1, .9) for d in (-4.4, 4.4)]; lathe(m, [(3.2, z - 2.6), (3.2, z + 2.6)], 8, 'iron', 2, (s*24, 0, 0)) if LOD < 2 else None
    for i in range(11):
        z = 28 + i*30; rod(m, [(-24, 0, z), (24, 0, z)], 1.5, 'steel', 6)
        if LOD == 0: [rod(m, [(s*23, 0, z), (s*14 + s*(i*7 % 5), 0, z)], 1.62, 'ochre', 6) for s in (-1, 1)]
    for s in (-1, 1): box(m, (0, -20 + s*39, 348), (84, 6, 4), 'iron', full('+z'), .5); box(m, (s*39, -20, 348), (6, 72, 4), 'iron', full('+z', '-y', '+y'), .5)
    if LOD == 0: [lathe(m, [(1.2, -.8), (1.2, .2)], 6, 'steel', 2, (a, -20 + b, 346), ((0, 'steel_dot'),)) for a in (-39, 0, 39) for b in (-39, 39)]
    quad(m, [(-36, -56, 349.4), (36, -56, 349.4), (36, 16, 349.4), (-36, 16, 349.4)], (0, 0, -1), 'up', ((0, 1), (1, 1), (1, 0), (0, 0)), True)


def ring(m, prof, c, region):
    """Closed frame with round corners. prof: (half side, z) from the inside to the outside, c radius of the outer corner."""
    k = (4, 2, 1)[LOD]; top = max(p[0] for p in prof); x, y, w, h = R[region]; L = 0; tot = sum(math.dist(a, b) for a, b in zip(prof, prof[1:])); D = [(q*pi/2 + pi/2*i/k, q) for q in range(4) for i in range(k + 1)]; D = D + D[:1]
    def P(d, a, z): t, q = d; r = max(0, c - (top - a)); e = a - r; s = ((1, 1), (-1, 1), (-1, -1), (1, -1))[q]; return Vector((s[0]*e + r*math.cos(t), s[1]*e + r*math.sin(t), z))
    for a, b in zip(D, D[1:]):
        g = (P(b, top, 0) - P(a, top, 0)).length; s = 0; u = (L % 180)/300
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            d = math.dist((r0, z0), (r1, z1)); nr, nz = -(z1 - z0)/d, (r1 - r0)/d; N = lambda t: (nr*math.cos(t), nr*math.sin(t), nz); ta, tb = a[0], b[0] + (2*pi if b[0] < a[0] else 0); m.poly([P(a, r0, z0), P(a, r1, z1), P(b, r1, z1), P(b, r0, z0)], [N(ta), N(ta), N(tb), N(tb)], [(x + w*(u + (g/300 if e else 0)), y + h*(.05 + .9*v/tot)) for e, v in ((0, s), (0, s + d), (1, s + d), (1, s))]); s += d
        L += g


def grate(m):
    for s in (-1, 1): box(m, (0, s*56.5, 2), (120, 7, 4), 'concrete', full('-z'), 1.0); box(m, (s*56.5, 0, 2), (7, 106, 4), 'concrete', full('-z', '-y', '+y'), 1.0)
    quad(m, [(-53.5, -53.5, 2), (53.5, -53.5, 2), (53.5, 53.5, 2), (-53.5, 53.5, 2)], (0, 0, 1), 'concrete', ((.1, 0), (.35, 0), (.35, 1), (.1, 1))) if LOD < 2 else None
    quad(m, [(-47, -47, 3), (47, -47, 3), (47, 47, 3), (-47, 47, 3)], (0, 0, 1), 'down', ((0, 1), (1, 1), (1, 0), (0, 0)))
    ring(m, [(46, 3), (46, 7.6), (47, 8.5), (53, 8.5), (54, 7.6), (54, 2)] if LOD < 2 else [(46, 3), (46, 8.5), (54, 8.5), (54, 2)], 11, 'iron')
    for i in range(-4, 5):
        x = i*10.2; box(m, (x, 0, 6), (3, 92.4, 3), 'steel', ('+z', '-x', '+x') if LOD < 2 else ('+z',), .4)
        if LOD == 0: [box(m, (x, s*(46 - (3 + (i*5 % 6))/2), 6), (3.12, 3 + (i*5 % 6), 3.12), 'rust', ('+z', '-x', '+x')) for s in (-1, 1)]
    if LOD < 2:
        for y in (-24, 24): box(m, (-55, y, 6.6), (8, 13, 3), 'iron', full('-z'), .4); rod(m, [(-54, y - 8, 9), (-54, y + 8, 9)], 1.8, 'iron', 8)
        rod(m, bend([(50, -11, 8), (51.5, -11, 9.2), (57, -10, 9), (57, 10, 9), (51.5, 11, 9.2), (50, 11, 8)], 2), 1.1, 'steel', 6); box(m, (54, 30, 7.4), (9, 7, 2.6), 'iron', full('-z'), .4)


for k in ('steel', 'brass'): x, y, w, h = R[k]; R[k + '_dot'] = [x + 60, y + h*.2, 40, h*.6]
PIECES = dict(Panel=panel, Tank=tank, Vent=vent, Rotor=rotor, Ladder=ladder, Grate=grate); OLD = dict(Panel=([80, 25, 120], 2568), Tank=([60, 67, 136], 2288), Vent=([83, 50, 83], 2184), Rotor=([70.6, 9.5, 70.6], 2264), Ladder=([84, 90.5, 350], None), Grate=([120, 120, 8.5], None))
part = int(sys.argv[-1]) if '--' in sys.argv else -1      # 0-2: the files of a third of the pieces. None: report.json, the .blend and the file of the page
report = {}; (HERE/'fbx').mkdir(exist_ok=True); bpy.context.preferences.filepaths.save_version = 0
for i, name in enumerate(PIECES):
    if part >= 0 and i % 3 != part: continue
    for LOD in range(3):
        m = M(); PIECES[name](m); pts, faces, no, uv, mat = [], [], [], [], []
        for p, n, t, lamp in m.f:
            if len(p) < 3: continue
            if sum((p[j] - p[0]).cross(p[(j + 1) % len(p)] - p[0]).dot(sum(n, Vector())) for j in range(1, len(p) - 1)) < 0: p, n, t = p[::-1], n[::-1], t[::-1]
            faces.append(list(range(len(pts), len(pts) + len(p)))); pts += p; no += n; uv += t; mat.append(int(lamp))
        full_ = f'SM_Plantation{name}_LOD{LOD}'; me = bpy.data.meshes.new(full_); me.from_pydata(pts, [], faces); me.materials.append(kit.material); 1 in mat and me.materials.append(glow); me.polygons.foreach_set('material_index', mat); me.polygons.foreach_set('use_smooth', [True]*len(faces)); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', [k for a, b in uv for k in (a/2048, 1 - b/1024)]); me.normals_split_custom_set([v.normalized() for v in no]); o = bpy.data.objects.new(full_, me); bpy.context.scene.collection.objects.link(o)
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        if part >= 0: bpy.ops.export_scene.gltf(filepath=str(HERE/f'{full_}.glb'), use_selection=True, export_image_format='WEBP'); bpy.ops.export_scene.fbx(filepath=str(HERE/f'fbx/{full_}.fbx'), use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False, use_triangles=True, mesh_smooth_type='FACE')
        lo, hi = [min(p[k] for p in pts)*100 for k in range(3)], [max(p[k] for p in pts)*100 for k in range(3)]; report[full_] = dict(triangles=sum(len(f) - 2 for f in faces), cm=[round(b - a, 1) for a, b in zip(lo, hi)], low=[round(v, 1) for v in lo], old_cm=OLD[name][0], old_triangles=OLD[name][1], empty=sum(f.area < 1e-9 for f in me.polygons), uv_out=sum(not (-1 <= a <= 2049 and -1 <= b <= 1025) for a, b in uv)); o.location = (i*2, LOD*3, 0)
if part >= 0: sys.exit()
(HERE/'report.json').write_text(json.dumps(report, indent=1)); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'PlantationFixtures.blend'))

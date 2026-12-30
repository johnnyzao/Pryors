"""blender -b --python-exit-code 1 -P meshes.py: papers, chip, card and number plate of the betting tables, as FBX with three levels.
Table axes: front +X, left of the viewer +Y, centimetres. Every piece uses the units of the approved page, 11 cm each."""
import bpy, math, os, random, json
D = os.path.dirname(os.path.abspath(__file__)); U = 11.; OUT = D + '/fbx'; os.makedirs(OUT, exist_ok=True)
S = bpy.context.scene; S.unit_settings.scale_length = 1; done = {}


class Mesh:
    def __init__(s): s.v, s.f, s.uv, s.n = [], [], [], []
    def poly(s, pts, uvs, ns):
        s.f.append(list(range(len(s.v), len(s.v) + len(pts)))); s.v += pts; s.uv += uvs; s.n += ns
    def save(s, name):
        # The FBX goes in metres through Blender, which mirrors Y on the way to Unreal.
        me = bpy.data.meshes.new(name); me.from_pydata([(x/100, -y/100, z/100) for x, y, z in s.v], [], [f[::-1] for f in s.f])
        me.materials.append(bpy.data.materials.get('M') or bpy.data.materials.new('M')); lay = me.uv_layers.new(name='UVMap'); nn = []
        for p in me.polygons:
            p.use_smooth = True
            for i in p.loop_indices:
                k = me.loops[i].vertex_index; lay.data[i].uv = s.uv[k]; nn.append((s.n[k][0], -s.n[k][1], s.n[k][2]))
        me.normals_split_custom_set(nn)
        o = bpy.data.objects.new(name, me); S.collection.objects.link(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/{name}.fbx', use_selection=True, object_types={'MESH'}, mesh_smooth_type='OFF', use_tspace=False, add_leaf_bones=False, bake_anim=False, apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE')
        done[name] = sum(len(f) - 2 for f in s.f)


unit = lambda v: tuple(c/math.sqrt(sum(q*q for q in v)) for c in v)
# page: x right, y up, z to the viewer -> table: X = z, Y = -x, Z = y
P = lambda x, y, z: (z*U, -x*U, y*U)
W, H = 976*.015, 472*.015
swatch = lambda i, a=.5, b=.5: ((i*128 + 20 + 88*a)/2048, 1 - (958 + 60*b)/1024)


def paper(m, lod):
    nx, ny = [(40, 20), (16, 8), (6, 3)][lod]; rnd = random.Random(7304); jit = {}
    def at(i, j):
        X, Y = (i/nx - .5)*W, (.5 - j/ny)*H; e = max(abs(X)/(W/2), abs(Y)/(H/2)); h = .02 + .5*max(0, e - .9)*(.5 + .5*math.sin(X*2.1 + Y*3))
        if i in (0, nx) or j in (0, ny):
            d = jit.setdefault((i, j), .02 + rnd.random()*.075)
            X -= math.copysign(d, X)*(i in (0, nx)); Y -= math.copysign(d, Y)*(j in (0, ny))
        return X, Y, h
    for i in range(nx):
        for j in range(ny):
            q = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]; ns = []
            for X, Y, h in q:
                g = lambda a, b: .02 + .5*max(0, max(abs(a)/(W/2), abs(b)/(H/2)) - .9)*(.5 + .5*math.sin(a*2.1 + b*3)); n = unit((-(g(X + .05, Y) - g(X - .05, Y))/.1, -(g(X, Y + .05) - g(X, Y - .05))/.1, 1)); ns.append((-n[1], -n[0], n[2]))
            m.poly([P(X, h + .01, -Y) for X, Y, h in q], [((X/W + .5)*1952/2048, 1 - (.5 - Y/H)*944/1024) for X, Y, h in q], ns)


def box(m, c, size, yaw, colour, lod):
    ca, sa = math.cos(yaw), math.sin(yaw)
    for ax in range(3):
        for s in (1, -1):
            if ax == 1 and s < 0: continue
            q = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                v = [0, 0, 0]; v[ax] = s; v[(ax + 1) % 3] = a; v[(ax + 2) % 3] = b*s; v = [v[k]*size[k]/2 for k in range(3)]
                q.append(P(c[0] + v[0]*ca + v[2]*sa, c[1] + v[1], c[2] - v[0]*sa + v[2]*ca))
            n = [0, 0, 0]; n[ax] = s; w = P(n[0]*ca + n[2]*sa, n[1], -n[0]*sa + n[2]*ca); w = unit(w)
            m.poly(orient(q, w), [swatch(colour)]*4, [w]*4)


def orient(q, n):
    a = [q[1][k] - q[0][k] for k in range(3)]; b = [q[2][k] - q[0][k] for k in range(3)]
    x = (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])
    return q if sum(x[k]*n[k] for k in range(3)) > 0 else q[::-1]


def nails(m, lod):
    if lod == 2: return
    k = (10, 6)[lod]
    for x in (-7.05, 0, 7.05):
        for z in (-3.2, 3.6):
            z = max(-3.2, min(3.2, z)) if z < 0 else 3.6
            rings = [(.11, 0), (.085, .032), (0, .05)] if lod == 0 else [(.11, 0), (0, .05)]
            for (r0, h0), (r1, h1) in zip(rings, rings[1:]):
                for i in range(k):
                    a, b = (i*2*math.pi/k, (i + 1)*2*math.pi/k); pt = lambda r, h, t: P(x + math.cos(t)*r, .05 + h, z + math.sin(t)*r)
                    nn = lambda r, t: unit((math.sin(t)*r*9, -math.cos(t)*r*9, 1))
                    q = [(r0, h0, a), (r0, h0, b), (r1, h1, b), (r1, h1, a)] if r1 else [(r0, h0, a), (r0, h0, b), (r1, h1, a)]
                    pts = [pt(*v) for v in q]; o = orient(pts, (0, 0, 1)); ns = [nn(v[0], v[2]) for v in q]; m.poly(o, [swatch(0)]*len(q), ns if o is pts else ns[::-1])


def pencil(m, x, z, r, lod):
    if lod == 2: return
    d = (math.cos(r), -math.sin(r)); s = (math.sin(r), math.cos(r))
    for i in range(6):
        a, b = i*math.pi/3, (i + 1)*math.pi/3; c = (a + b)/2; f = lambda e, t: P(x + d[0]*e*.8 + s[0]*math.cos(t)*.055, .06 + math.sin(t)*.055, z + d[1]*e*.8 + s[1]*math.cos(t)*.055)
        n = P(s[0]*math.cos(c), math.sin(c), s[1]*math.cos(c)); n = unit(n); m.poly(orient([f(-1, a), f(1, a), f(1, b), f(-1, b)], n), [swatch(3)]*4, [n]*4)


def cash(m, x, z, r, n, lod):
    for i in range(n):
        c = (x + math.sin(i*3)*.04, .1 + i*.2, z); t = r + math.sin(i*5)*.06; box(m, c, (1.45, .2, .65), t, 1, lod)
        if lod < 2: box(m, c, (.28, .21, .665), t, 2, lod)


DRESS = {'Roulette': ([(2.55, -4.95, .1, 3), (-2.6, -4.9, -.12, 1)], (2.55, 4.9, .25)), 'Blackjack': ([(2.6, -4.9, .12, 3)], (-2.6, 4.9, -.2)), 'Fight': ([(-2.6, -4.95, -.1, 4)], (2.6, 4.9, .2))}
for name, (notes, pen) in DRESS.items():
    for lod in range(3):
        m = Mesh(); paper(m, lod); nails(m, lod); pencil(m, *pen, lod)
        for q in notes: cash(m, *q, lod)
        m.save(f'SM_BetPaper{name}_L{lod}')

cell = lambda x, y: (x/2048, 1 - y/2048)
for lod in range(3):
    # Chip. The cell of the first one; the game shifts it sideways for the others.
    n = (24, 12, 7)[lod]; m = Mesh(); R, h = .31*U, .0425*U; ang = [i*2*math.pi/n for i in range(n)]
    ring = lambda z: [(math.cos(a)*R, math.sin(a)*R, z) for a in ang]
    m.poly(ring(h), [cell(128 - math.sin(a)*126, 1152 - math.cos(a)*-126) for a in ang], [(0, 0, 1)]*n)
    m.poly(ring(-h)[::-1], [cell(128 + math.sin(a)*126, 1152 + math.cos(a)*126) for a in ang][::-1], [(0, 0, -1)]*n)
    for i in range(n):
        a, b = i*2*math.pi/n, (i + 1)*2*math.pi/n; f = lambda t, z: (math.cos(t)*R, math.sin(t)*R, z); N = lambda t: (math.cos(t), math.sin(t), 0)
        m.poly([f(a, -h), f(b, -h), f(b, h), f(a, h)], [cell(1 + 254*i/n, 1500), cell(1 + 254*(i + 1)/n, 1500), cell(1 + 254*(i + 1)/n, 1300), cell(1 + 254*i/n, 1300)], [N(a), N(b), N(b), N(a)])
    m.save(f'SM_BetChip_L{lod}')
    # Card. Back and edge are fixed, two units to the right on the UV, so only the face changes.
    m = Mesh(); a, b, h = 1.05*U, .75*U, .01*U; q = [(-a, b, h), (-a, -b, h), (a, -b, h), (a, b, h)]; q = orient(q, (0, 0, 1)); uv = lambda v, x0: cell(x0 + 1 + (b - v[1])/(2*b)*144, 1 + (v[0] + a)/(2*a)*254)
    m.poly(q, [uv(v, 0) for v in q], [(0, 0, 1)]*4)
    k = [(x, y, -h) for x, y, _ in q][::-1]; m.poly(k, [(uv(v, 13*146)[0] + 2, uv(v, 0)[1]) for v in k], [(0, 0, -1)]*4)
    if lod == 0:
        for i in range(4):
            c, d = q[i], q[(i + 1) % 4]; n = unit((d[1] - c[1], c[0] - d[0], 0)); e = cell(13*146 + 60, 700); m.poly(orient([c, d, (d[0], d[1], -h), (c[0], c[1], -h)], n), [(e[0] + 2, e[1])]*4, [n]*4)
    m.save(f'SM_BetCard_L{lod}')
    # Number of a hanging plate, facing the front.
    m = Mesh(); a = .43*U; q = orient([(0, a, a), (0, -a, a), (0, -a, -a), (0, a, -a)], (1, 0, 0)); m.poly(q, [cell(1 + (a - v[1])/(2*a)*126, 1537 + (a - v[2])/(2*a)*126) for v in q], [(1, 0, 0)]*4); m.save(f'SM_BetNumber_L{lod}')
json.dump(done, open(OUT + '/triangles.json', 'w'), indent=1); print('TRIANGLES', done)

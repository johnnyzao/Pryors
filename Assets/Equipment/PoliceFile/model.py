"""The folder and its icon.  blender -b --factory-startup --python-exit-code 1 -P model.py [-- icon]
Metres. Lying on the ground, X right, Y up the page, Z up. The pictures come from pictures.py."""
import bpy, math, os, json, sys
from mathutils import Vector, Matrix
H = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/') + '/'
bpy.ops.wm.read_factory_settings(use_empty=True)
D = bpy.data
S = bpy.context.scene
W, HH, TH = .262, .342, .017


def mat(n, file=None, c=(1, 1, 1), rough=.8, metal=0):
    m = D.materials.new(n)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Specular IOR Level'].default_value = .35
    if file:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = D.images.load(H + f'parts/{file}.png')
        m.node_tree.links.new(t.outputs[0], b.inputs['Base Color'])
    return m


M = {n: mat(n, n) for n in ('back', 'inside', 'blank', 'mug', 'cover')}
EDGE = mat('edge', c=(.62, .36, .14))
PAGE = mat('page', c=(.80, .75, .62))
STEEL = mat('steel', c=(.72, .74, .78), rough=.28, metal=1)
# Slot, sheet and rectangle (left, top, width, height) of each material in the game.
SHEET = dict(cover=(1, 512, 1024, 0, 0, 512, 668), mug=(1, 512, 1024, 0, 688, 256, 316), back=(0, 512, 512, 4, 4, 248, 324),
             inside=(0, 512, 512, 260, 4, 248, 324), blank=(0, 512, 512, 4, 340, 160, 160), edge=(0, 512, 512, 215, 420, 0, 0),
             page=(0, 512, 512, 295, 420, 0, 0), steel=(0, 512, 512, 375, 420, 0, 0))


def obj(n, vs, fs, uv, ms, idx, smooth=False):
    me = D.meshes.new(n)
    me.from_pydata([tuple(v) for v in vs], [], fs)
    l = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        p.material_index = idx[p.index]
        p.use_smooth = smooth
        for k, i in enumerate(p.loop_indices):
            l.data[i].uv = uv[p.index][k]
    for m in ms:
        me.materials.append(m)
    o = D.objects.new(n, me)
    S.collection.objects.link(o)
    return o


def leaf(n, w, h, front, back, side, nx=4, ny=5, thick=.0009, lift=lambda u, v: 0, tab=False, at=(0, 0, 0), turn=0):
    """Card with a grid on top, so it can bow. The tab sits on the upper edge."""
    cols = [i / nx for i in range(nx + 1)]
    rows = [j / ny for j in range(ny + 1)]
    vs, fs, uv, ix = [], [], [], []
    for s in (1, 0):
        for v in rows:
            for u in cols:
                x, y = (u - .5) * w, (v - .5) * h
                if u in (0, 1) and v in (0, 1):     # clipped corners
                    y -= math.copysign(.0035, y)
                    x -= math.copysign(.0035, x)
                vs.append((x, y, lift(u, v) + (thick if s else 0)))
    n1 = (nx + 1) * (ny + 1)
    q = lambda i, j: j * (nx + 1) + i
    t = lambda i: (i % n1 % (nx + 1) / nx, i % n1 // (nx + 1) / ny)
    for j in range(ny):
        for i in range(nx):
            f = (q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1))
            g = tuple(k + n1 for k in reversed(f))
            fs += [f, g]
            uv += [[t(k) for k in f], [t(k) for k in g]]
            ix += [0, 1]
    rim = [q(i, 0) for i in range(nx + 1)] + [q(nx, j) for j in range(1, ny + 1)] + [q(i, ny) for i in range(nx - 1, -1, -1)] + [q(0, j) for j in range(ny - 1, 0, -1)]
    for k, a in enumerate(rim):
        b = rim[(k + 1) % len(rim)]
        fs.append((a, a + n1, b + n1, b))
        uv.append([(.5, .02)] * 4)
        ix.append(2)
    if tab:
        a = len(vs)
        y = h / 2 - .002
        z = lift(.6, 1)
        for s in (thick, 0):
            vs += [(x, yy, z + s) for x, yy in ((.022, y), (.030, y + .020), (.098, y + .020), (.106, y))]
        fs += [(a + 3, a + 2, a + 1, a), (a + 4, a + 5, a + 6, a + 7)]
        uv += [[(.9, .86), (.88, .95), (.62, .95), (.6, .86)]] * 2
        ix += [0, 1]
        for k in range(3):
            fs.append((a + k, a + k + 1, a + k + 5, a + k + 4))
            uv.append([(.5, .02)] * 4)
            ix.append(2)
    o = obj(n, vs, fs, uv, [front, back, side], ix)
    o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, 'Z'))
    return o


def clip(x, y, z, turn, size, sides, L=.034):
    """Paper clip over the upper edge of the photograph."""
    a, r = .0048, .00105
    p = [(-a * .45, -.013), (-a * .45, .004), (0, .007), (a * .55, .004), (a * .55, -L * .62), (0, -L * .72), (-a, -L * .62), (-a, .006), (0, .0115), (a, .006), (a, -.014)]
    vs, fs = [], []
    P = [Vector((u, v, 0)) for u, v in p]
    for k, c in enumerate(P):
        w = (P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]).normalized()
        s = Vector((-w.y, w.x, 0))
        for i in range(sides):
            t = 2 * math.pi * i / sides
            vs.append(c + (s * math.cos(t) + Vector((0, 0, 1)) * math.sin(t)) * r)
    for k in range(len(P) - 1):
        for i in range(sides):
            j = (i + 1) % sides
            fs.append((k * sides + i, k * sides + j, (k + 1) * sides + j, (k + 1) * sides + i))
    o = obj('clip', vs, fs, [[(0, 0)] * 4] * len(fs), [STEEL], [0] * len(fs), True)
    o.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Scale(size, 4))
    return o


def build(game):
    """Closed: back with the tab, pages, a cover that does not lie quite flat, and the photograph under its clip."""
    g = [leaf('back', W, HH, M['inside'], M['back'], EDGE, 2, 2, .0014, tab=True)]
    for k, (x, y, turn) in enumerate(((.003, -.002, 1.1), (-.003, .003, -1.3), (.005, .001, .7), (-.002, -.003, -.6), (.002, .004, 1.6))):
        g.append(leaf('page', .240, .327, M['blank'], PAGE, PAGE, 1, 1, TH / 5 * .72, at=(.006 + x, y, .0016 + k * TH / 5), turn=turn))
    bow = lambda u, v: .0022 + TH + .0055 * max(0, u - .45) ** 2 * 4 * (.35 + .65 * (1 - v))
    g.append(leaf('cover', W, HH, M['cover'], M['inside'], EDGE, 6, 4, .0014, lift=bow, at=(0, -.001, 0)))
    g.append(leaf('spine', .003, HH - .008, M['back'], M['back'], EDGE, 1, 1, TH + .002, at=(-W / 2 + .0018, 0, .0008)))
    top = .0022 + TH + .0016
    g.append(leaf('photo', .150, .1855, M['mug'], PAGE, PAGE, 3, 3, .0012, lift=lambda u, v: .004 * (1 - v) ** 2, at=(.004, .052, top + .002), turn=-3.5))
    g.append(clip(-.028, .142, top + .0055, -2, 1.9, 4 if game else 8))
    return g


def model():
    g = build(True)
    slots = [D.materials.new('File'), D.materials.new('Cover')]
    for o in g:
        me = o.data
        chosen = []
        for p in me.polygons:
            slot, w, h, x, y, dx, dy = SHEET[me.materials[p.material_index].name]
            for i in p.loop_indices:
                u, v = me.uv_layers[0].data[i].uv
                me.uv_layers[0].data[i].uv = ((x + u * dx) / w, 1 - (y + (1 - v) * dy) / h)
            chosen.append(slot)
        me.materials.clear()    # also forgets which face had which
        for m in slots:
            me.materials.append(m)
        for p, slot in zip(me.polygons, chosen):
            p.material_index = slot
        o.select_set(True)
    bpy.context.view_layer.objects.active = g[0]
    bpy.ops.object.join()
    o = bpy.context.object
    o.name = o.data.name = 'SM_PoliceFile'
    report = dict(triangles=sum(len(p.vertices) - 2 for p in o.data.polygons), size=[round(v * 100, 2) for v in o.dimensions], slots={m.name: sum(len(p.vertices) - 2 for p in o.data.polygons if p.material_index == i) for i, m in enumerate(o.data.materials)})
    json.dump(report, open(H + 'report.json', 'w'), indent=1)
    print('MODEL', report)
    bpy.ops.export_scene.fbx(filepath=H + 'SM_PoliceFile.fbx', use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z',
                             bake_anim=False, mesh_smooth_type='FACE', path_mode='STRIP')


def icon():
    """Twice from the same place: the drawing, and where each point of the photograph falls."""
    build(False)
    R = S.render
    R.engine = 'CYCLES'
    S.cycles.samples = 40
    S.cycles.use_denoising = True
    R.film_transparent = True
    R.resolution_x = R.resolution_y = 1100
    S.view_settings.view_transform = 'Standard'
    S.view_settings.look = 'Medium High Contrast'
    S.world = D.worlds.new('w')
    S.world.use_nodes = True
    back = S.world.node_tree.nodes['Background']
    back.inputs[0].default_value = (.75, .82, 1, 1)
    back.inputs[1].default_value = .30
    for n, e, loc, c, sz in (('key', 9, (-.45, .75, 1.0), (1, .95, .86), .25), ('rim', 5, (.9, .25, .35), (1, .86, .62), .15)):
        l = D.lights.new(n, 'AREA')
        l.energy, l.color, l.size = e, c, sz
        o = D.objects.new(n, l)
        S.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam = D.cameras.new('c')
    cam.type = 'ORTHO'
    cam.ortho_scale = .50
    c = D.objects.new('c', cam)
    S.collection.objects.link(c)
    S.camera = c
    pitch = math.radians(30)
    d = Vector((.16, -math.sin(pitch), math.cos(pitch))).normalized()
    c.location = d * 2 + Vector((0, .01, .01))
    c.rotation_euler = ((-d).to_track_quat('-Z', 'Y') @ Matrix.Rotation(math.radians(-38), 3, 'Z').to_quaternion()).to_euler()
    R.filepath = H + 'parts/render.png'
    bpy.ops.render.render(write_still=True)
    for m in D.materials:
        t = m.node_tree
        out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
        e = t.nodes.new('ShaderNodeEmission')
        e.inputs[0].default_value = (0, 0, 0, 1)
        t.links.new(e.outputs[0], out.inputs[0])
        if m.name == 'mug':
            sep = t.nodes.new('ShaderNodeSeparateXYZ')
            com = t.nodes.new('ShaderNodeCombineColor')
            com.inputs[2].default_value = 1
            t.links.new(t.nodes.new('ShaderNodeUVMap').outputs[0], sep.inputs[0])
            t.links.new(sep.outputs[0], com.inputs[0])
            t.links.new(sep.outputs[1], com.inputs[1])
            t.links.new(com.outputs[0], e.inputs[0])
    S.view_settings.look = 'None'
    S.view_settings.view_transform = 'Raw'
    S.cycles.use_denoising = False
    S.cycles.samples = 16
    R.image_settings.color_depth = '16'
    R.filepath = H + 'parts/place.png'
    bpy.ops.render.render(write_still=True)


icon() if 'icon' in sys.argv else model()

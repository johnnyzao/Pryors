"""Builds the cash bundle and the light pile of five: blender -b --factory-startup --python-exit-code 1 -P bundle.py

Run textures.py first. Both pieces read the same three maps. Metres, base at zero, note along X.
"""
import bpy, bmesh, math, random
from pathlib import Path
from mathutils import Matrix, Vector
H = Path(__file__).resolve().parent; PILE = H.parent / 'CashTable'
L, W, T = .1207, .07, .018  # the shape of the approved note, 1008 x 584
BAND, THICK, PINCH = .0032, .0009, .0012
OFF, LEAN = -.0098, -.10  # the band runs between the R and the Y, so the crowbar stays in sight; textures.py shades the same place
N = 1024; NOTE, LONG, SHORT, RUBBER = (8, 8, 1016, 592), (8, 604, 1016, 754), (8, 766, 592, 916), (604, 766, 1016, 916)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0


def uv(b, u, v): return (b[0] + 1 + u * (b[2] - b[0] - 2)) / N, 1 - (b[3] - 1 - v * (b[3] - b[1] - 2)) / N


def squeeze(x): return math.exp(-((x - OFF) / .017) ** 2)


def bundle(bm, layer, place, cuts, slabs, turns, top=True, bottom=True, fine=True):
    """Sheets pressed in the middle by a rubber band. Each slab is a few dozen notes, a hair out of line."""
    def face(points, uvs, smooth=False):
        f = bm.faces.new([bm.verts.new(place @ Vector(p)) for p in points]); f.smooth = smooth
        for l, t in zip(f.loops, uvs): l[layer].uv = t
    xs = sorted({-L / 2, L / 2} | {OFF + s * c for c in cuts for s in (-1, 1)})
    for k, (z0, z1, dx, dy, turn) in enumerate(slabs):
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        def at(x, side, z):
            y = side * (W / 2 - .0004 * squeeze(x)); h = T / 2 + (z - T / 2) * (1 - 2 * PINCH / T * squeeze(x)); return (c * x - s * y + dx, s * x + c * y + dy, h)
        for a, b in zip(xs, xs[1:]):
            ua, ub = a / L + .5, b / L + .5
            if top or k < len(slabs) - 1: face([at(a, -1, z1), at(b, -1, z1), at(b, 1, z1), at(a, 1, z1)], [uv(NOTE, ua, 0), uv(NOTE, ub, 0), uv(NOTE, ub, 1), uv(NOTE, ua, 1)], True)
            if bottom or k: face([at(a, 1, z0), at(b, 1, z0), at(b, -1, z0), at(a, -1, z0)], [uv(NOTE, ua, 0), uv(NOTE, ub, 0), uv(NOTE, ub, 1), uv(NOTE, ua, 1)], True)
            for q in (-1, 1):
                p, r = (a, b) if q < 0 else (b, a); up, ur = (v / L + .5 + (.07 * LEAN / L * math.exp(-((v - OFF) / .03) ** 2) if q > 0 else 0) * -1 for v in (p, r))  # the far side meets the same shadow
                face([at(p, q, z0), at(r, q, z0), at(r, q, z1), at(p, q, z1)], [uv(LONG, up, z0 / T), uv(LONG, ur, z0 / T), uv(LONG, ur, z1 / T), uv(LONG, up, z1 / T)], True)
        for q in (-1, 1): e = q * L / 2; face([at(e, -q, z0), at(e, q, z0), at(e, q, z1), at(e, -q, z1)], [uv(SHORT, 0, z0 / T), uv(SHORT, 1, z0 / T), uv(SHORT, 1, z1 / T), uv(SHORT, 0, z1 / T)])
    # Rubber band: a rounded strip around the sheets, slightly askew, as a hand leaves it.
    y, lo, hi, r = W / 2 + .0002, PINCH, T - PINCH, .0012; path = []
    for cy, cz, a0 in ((y - r, lo + r, -90), (y - r, hi - r, 0), (-y + r, hi - r, 90), (-y + r, lo + r, 180)):
        for i in range(turns): a = math.radians(a0 + 90 * i / max(1, turns - 1)); path.append((cy, cz, math.cos(a), math.sin(a)))
    shape = ((-.5, 0), (-.36, 1), (.36, 1), (.5, 0)) if fine else ((-.5, .25), (.5, .25)) 
    def rib(i, j):
        cy, cz, oy, oz = path[i % len(path)]; sx, out = shape[j]; yy = cy + oy * (r + out * THICK); return (OFF + sx * BAND + yy * LEAN, yy, cz + oz * (r + out * THICK))
    n = len(path)
    for i in range(n):
        middle = (path[i][3] + path[(i + 1) % n][3]) / 2
        if (middle > .8 and not top) or (middle < -.8 and not bottom): continue
        for j in range(len(shape) - 1):
            va, vb = j / (len(shape) - 1), (j + 1) / (len(shape) - 1); face([rib(i, j), rib(i, j + 1), rib(i + 1, j + 1), rib(i + 1, j)], [uv(RUBBER, i / n, va), uv(RUBBER, i / n, vb), uv(RUBBER, (i + 1) / n, vb), uv(RUBBER, (i + 1) / n, va)], True)


mat = bpy.data.materials.new('M_CashStack'); mat.use_nodes = True; nodes, links = mat.node_tree.nodes, mat.node_tree.links; p = nodes['Principled BSDF']; tex = {}
for name in ('BaseColor', 'Normal', 'RM'):
    t = tex[name] = nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(H / f'T_CashStack_{name}.png')); t.image.pack()
    if name != 'BaseColor': t.image.colorspace_settings.name = 'Non-Color'
links.new(tex['BaseColor'].outputs[0], p.inputs['Base Color']); s = nodes.new('ShaderNodeSeparateColor'); links.new(tex['RM'].outputs[0], s.inputs[0]); links.new(s.outputs[1], p.inputs['Roughness'])
m = nodes.new('ShaderNodeNormalMap'); links.new(tex['Normal'].outputs[0], m.inputs[1]); links.new(m.outputs[0], p.inputs['Normal'])


def piece(name, build):
    bm = bmesh.new(); build(bm, bm.loops.layers.uv.new('UV')); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    for e in bm.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(3) < math.radians(50)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.calc_loop_triangles()
    v = [x.co for x in me.vertices]; print('CASH_PIECE', name, 'triangles', len(me.loop_triangles), [[round(f(x[i] for x in v) * 100, 2) for i in range(3)] for f in (min, max)]); return o


def one(bm, layer): bundle(bm, layer, Matrix(), (.0022, .008, .018, .034), ((0, .0065, .0004, -.0003, .25), (.0065, .0125, -.0005, .0003, -.3), (.0125, T, .0002, 0, .1)), 4)


def five(bm, layer):
    q = random.Random(412)
    for k in range(5):
        place = Matrix.Translation((q.uniform(-.0016, .0016), q.uniform(-.0011, .0011), T * k)) @ Matrix.Rotation(math.radians(q.uniform(-1.3, 1.3)), 4, 'Z')
        bundle(bm, layer, place, (.006, .024), ((0, T, 0, 0, 0),), 2, k == 4, k == 0, False)


for name, build, folder in (('SM_CashStack', one, H), ('SM_CashBrick', five, PILE)):
    o = piece(name, build); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=str(folder / f'{name}.fbx'), use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', use_tspace=True, path_mode='STRIP')
    bpy.ops.export_scene.gltf(filepath=str(folder / f'{name}.glb'), use_selection=True, export_tangents=True, export_image_format='JPEG', export_jpeg_quality=92)
bpy.ops.wm.save_as_mainfile(filepath=str(H / 'CashStack.blend'), compress=True)

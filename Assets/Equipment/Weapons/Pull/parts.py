"""What split.py and split_levels.py share: the charts that move with the hand, cutting and writing a part."""
import bmesh, bpy, math, os

CHARTS = {'MK4A': ('handle', 'handlearms', 'handlelow', 'handlelowL', 'handleplate'), 'VX9': ('handle',), 'MX7': ('handle',),
          'KA47': ('handle', 'handlefoot', 'carrier'), 'PX9S': ('slidefront', 'slidenose', 'sliderear', 'hood', 'backL', 'backR', 'backT', 'slot', 'slottop', 'sightL', 'sightR', 'sightblockL',
                   'sightblockR', 'sightscrewL', 'sightscrewR', 'sightfloor', 'blade', 'post'),
          'DesertHawk': ('slide', 'slidebackL', 'slidebackR', 'slideface', 'slidefootL', 'slidefootR', 'slotwallL', 'slotwallR', 'slotfront', 'armL', 'armR',
                         'rearsight', 'rearsightfoot', *(f'{n}{s}' for n in ('safeplate', 'safety', 'safeknob', 'safepad') for s in 'LR'),
                         *(f'rib{s}{i}' for s in 'LR' for i in range(12)))}
# The barrel a slide uncovers as it goes back: from and to, height and radius in centimetres. It stays inside the closed slide.
BARREL = {'PX9S': (14.5, 18.7, 6.37, .84), 'DesertHawk': (.4, 4.75, 7.35, 1.0)}
# The block under the barrel between the arms of the slide, seen from the side when they go back: two opposite corners.
BLOCK = {'DesertHawk': ((9., -1.2, 4.6), (17.7, 1.2, 6.4))}


def barrel(o, name, corner, sides=16):
    """Adds the hidden barrel to the open body, painted from one spot of the visible barrel: three points of its UV."""
    if name not in BARREL: return
    back, front, height, radius = BARREL[name]
    b = bmesh.new()
    b.from_mesh(o.data)
    layer = b.loops.layers.uv.active
    slot = next(i for i, m in enumerate(o.data.materials) if m.name == f'M_{name}') if len(o.data.materials) > 1 else 0
    rings = [[b.verts.new((x / 100, radius * math.cos(t) / 100, (height + radius * math.sin(t)) / 100))
              for t in (2 * math.pi * i / sides for i in range(sides))] for x in (back, front)]
    faces = []
    for i in range(sides):
        j = (i + 1) % sides
        faces += [b.faces.new((rings[0][i], rings[1][i], rings[1][j])), b.faces.new((rings[0][i], rings[1][j], rings[0][j]))]
    faces += [b.faces.new((rings[0][0], rings[0][i], rings[0][i + 1])) for i in range(1, sides - 1)]
    if name in BLOCK:
        ends = BLOCK[name]
        v = [b.verts.new(tuple(ends[i >> a & 1][a] / 100 for a in range(3))) for i in range(8)]
        for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
            faces += [b.faces.new([v[i] for i in q[:3]]), b.faces.new([v[i] for i in (q[0], q[2], q[3])])]
    bmesh.ops.recalc_face_normals(b, faces=faces)
    for f in faces:
        f.material_index, f.smooth = slot, False
        for l, uv in zip(f.loops, corner): l[layer].uv = uv
    b.to_mesh(o.data)
    b.free()


def spot(data, level):
    """A small triangle in the middle of the largest triangle of the visible barrel."""
    uv = data[f'uv{level}'][[str(c).split('/')[0] == 'barrel' for c in data[f'chart{level}']]]
    a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    t = uv[abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).argmax()]
    return [tuple(float(x) for x in t.mean(0) + (p - t.mean(0)) * .3) for p in t]


def cut(source, keep, name):
    """A copy of the object with only some of its triangles, attributes untouched."""
    o = source.copy()
    o.data = source.data.copy()
    o.name = name
    bpy.context.scene.collection.objects.link(o)
    b = bmesh.new()
    b.from_mesh(o.data)
    b.faces.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[f for f, k in zip(list(b.faces), keep) if not k], context='FACES')
    b.to_mesh(o.data)
    b.free()
    return o


def write(o, folder, stem):
    o.hide_viewport = o.hide_render = False
    o.hide_set(False)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=os.path.join(folder, stem + '.fbx'), use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False,
                             mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, path_mode='STRIP')

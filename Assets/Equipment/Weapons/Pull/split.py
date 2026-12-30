"""The charging handle as a part of its own, so the reload can pull it. The model, its UV and its sheets stay as approved.

    blender -b <weapon>/final.blend -P split.py -- <NAME> <weapon>/levels.npz <output folder>

Writes SM_<NAME>_Open, the body without it, and SM_<NAME>_Handle at the four levels, on the axes of the approved import. The farthest level of
the handle is the one before it when the weapon has none.
"""
import bpy, os, sys
import numpy as np

CHARTS = {'MK4A': ('handle', 'handlearms', 'handlelow', 'handlelowL', 'handleplate')}
NAME, LEVELS, OUT = sys.argv[sys.argv.index('--') + 1:][:3]
os.makedirs(OUT, exist_ok=True)
data = np.load(LEVELS, allow_pickle=True)


def cut(source, keep, name):
    """A copy of the object with only some of its triangles, attributes untouched."""
    import bmesh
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


def write(o, stem):
    o.hide_viewport = o.hide_render = False
    o.hide_set(False)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, stem + '.fbx'), use_selection=True, axis_forward='-Y', axis_up='Z', bake_anim=False,
                             mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, path_mode='STRIP')


last = None
for level in range(4):
    body = bpy.data.objects[f'{NAME}_body_L{level}']
    moving = np.array([str(c).split('/')[0] in CHARTS[NAME] for c in data[f'chart{level}'][data[f'obj{level}'] == 'body']])
    centres = data[f'p{level}'][data[f'obj{level}'] == 'body'].mean(1)
    assert len(moving) == len(body.data.polygons), (level, len(moving), len(body.data.polygons))
    own = np.array([np.mean([body.data.vertices[v].co for v in p.vertices], axis=0) for p in body.data.polygons]) * 100
    assert np.abs(own - centres).max() < .01, 'triangles in another order'
    write(cut(body, ~moving, f'open{level}'), f'SM_{NAME}_Open_LOD{level}')
    if moving.any(): last = cut(body, moving, f'handle{level}')
    write(last, f'SM_{NAME}_Handle_LOD{level}')
    print('SPLIT', NAME, level, len(moving) - moving.sum(), len(last.data.polygons))

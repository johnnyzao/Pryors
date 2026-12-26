"""blender -b -P export.py: the four pieces of kerb.glb as FBX, each at its own zero."""
from pathlib import Path
import bpy
D = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(D/'kerb.glb'))
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    o.location = (0, 0, 0); print('KERB', o.name, o.rotation_mode, tuple(o.dimensions))
    bpy.ops.export_scene.fbx(filepath=str(D/(o.name.split('.')[0].replace('_LOD', '_L') + '.fbx')), use_selection=True, object_types={'MESH'}, mesh_smooth_type='OFF',
                             add_leaf_bones=False, bake_anim=False, apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', bake_space_transform=False)

"""Shorten the two rail end rings in both furnished and stock stair meshes."""
from pathlib import Path
import bpy
root = Path(__file__).resolve().parents[1]
for base in ('Third/fbx/SM_ThirdAccess_BanditParts','Kitchen/bays/SM_ThirdBay'):
    for lod in (0,1):
        path = root / f'{base}_LOD{lod}.fbx'
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(path), colors_type='LINEAR')
        counts = [0,0]
        for obj in bpy.context.scene.objects:
            world = obj.matrix_world
            inverse = world.inverted()
            for v in obj.data.vertices:
                p = world @ v.co
                if abs(p.x+6.88) > .04:
                    continue
                for i,(y,z,delta) in enumerate(((7.7,.95,.34),(12.6,-2.111,-.36))):
                    if abs(p.y-y)<.04 and abs(p.z-z)<.04:
                        p.y += delta
                        v.co = inverse @ p
                        counts[i] += 1
        print(path,counts)
        if not any(counts):
            continue
        assert min(counts)>0
        bpy.ops.export_scene.fbx(filepath=str(path),object_types={'MESH'},mesh_smooth_type='OFF',use_tspace=False,add_leaf_bones=False,bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',colors_type='LINEAR')

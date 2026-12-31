import bpy as b,bmesh
from pathlib import Path
root=Path(__file__).resolve().parent
src=root.parents[1]/'Second/fbx'
for lod in range(3):
 b.ops.wm.read_factory_settings(use_empty=True)
 b.ops.import_scene.fbx(filepath=str((src/f'SM_SecondInterior_OldLitter_LOD{lod}.fbx').resolve()),colors_type='LINEAR')
 o=next(o for o in b.context.scene.objects if o.type=='MESH')
 bm=bmesh.new();bm.from_mesh(o.data);bm.transform(o.matrix_world)
 q=[v for v in bm.verts if -17.04<v.co.x<-15.56 and 7.89<v.co.y<8.87 and .755<v.co.z<.92]
 if q:
  print('PAPER',lod,len(q),[(round(min(v.co[i] for v in q),3),round(max(v.co[i] for v in q),3)) for i in range(3)])
  assert all(t in q for v in q for e in v.link_edges for t in e.verts)
  for v in q:v.co+=__import__('mathutils').Vector((-.69,2.31,.14))
 bm.transform(o.matrix_world.inverted());bm.to_mesh(o.data);bm.free()
 b.ops.export_scene.fbx(filepath=str(root/'fbx'/f'SM_SecondPaper_LOD{lod}.fbx'),object_types={'MESH'},mesh_smooth_type='OFF',use_tspace=False,add_leaf_bones=False,bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',colors_type='LINEAR')

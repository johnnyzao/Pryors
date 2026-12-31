import bpy,bmesh,json
from pathlib import Path
from mathutils import Vector
H=Path.cwd()/'Assets/Environments/Homes'
D=H/'Dressing/Fixture';D.mkdir(exist_ok=True)
for lod in range(3):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.fbx(filepath=str(H/'Second/fbx'/f'SM_SecondFurnish_OldHouse_LOD{lod}.fbx'))
 for ob in bpy.context.selected_objects:
  if ob.type!='MESH':continue
  bm=bmesh.new();bm.from_mesh(ob.data);kill=[]
  for f in bm.faces:
   p=ob.matrix_world@f.calc_center_median()
   if not(-11.25<p.x<-10.73 and 10.28<p.y<11.02 and p.z<.84):kill.append(f)
  bmesh.ops.delete(bm,geom=kill,context='FACES')
  bm.to_mesh(ob.data);bm.free()
  for v in ob.data.vertices:v.co=ob.matrix_world.inverted()@(ob.matrix_world@v.co-Vector((-10.975,11,0)))
  print('WC',len(ob.data.polygons))
 bpy.ops.export_scene.fbx(filepath=str(D/f'SM_HomeWashroom_LOD{lod}.fbx'),use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE')
(D/'targets.json').write_text(json.dumps({'SM_HomeWashroom':['Second','SecondFurnish_OldHouse',True]}))

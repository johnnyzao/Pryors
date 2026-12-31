"""Build separate room groups with a cooker bay. All coordinates are in the FBX source frame."""
import bpy as b,bmesh
from pathlib import Path
root=Path(__file__).resolve().parent
(root/'bays').mkdir(exist_ok=True)
for house,key,bounds in [
 ('First','FirstRooms_Room',(3.12,5.79,-.02,.68)),
 ('Third','ThirdAccess_BanditParts',(-19.72,-19.03,2.18,2.87)),
 ('Fourth','FourthHouse_FourthParts',(-14.02,-13.33,25.84,26.52)),
 ('Brick','Brick_Props',(4.61,7.27,18.03,18.73))]:
 for lod in range(3):
  b.ops.wm.read_factory_settings(use_empty=True)
  src=root.parent/house/'fbx'/f'SM_{key}_LOD{lod}.fbx'
  b.ops.import_scene.fbx(filepath=str(src),colors_type='LINEAR')
  o,=[o for o in b.context.scene.objects if o.type=='MESH']
  original=o.matrix_world.copy()
  bm=bmesh.new();bm.from_mesh(o.data);bm.transform(original)
  a,c,r,s=bounds
  def inside(f):
   x,y,z=f.calc_center_median()
   return a<x<c and r<y<s and -.01<z<1.24
  old=len(bm.faces)
  if house in ('First','Brick'):
   cut=5.1 if house=='First' else 5.025
   selected=[f for f in bm.faces if inside(f)]
   geom=set(selected)
   for f in selected:geom.update(f.edges);geom.update(f.verts)
   bmesh.ops.bisect_plane(bm,geom=list(geom),dist=.00001,plane_co=(cut,0,0),plane_no=(1,0,0))
   def remove(f):
    x,y,z=f.calc_center_median()
    return inside(f) and (x>cut if house=='First' else x<cut or (x<5.32 and z>.90))
  else:remove=inside
  remove_faces=[f for f in bm.faces if remove(f)]
  assert remove_faces,(house,lod)
  bmesh.ops.delete(bm,geom=remove_faces,context='FACES')
  bm.transform(original.inverted());bm.to_mesh(o.data);bm.free()
  print('BAY',key,lod,old,len(o.data.polygons))
  b.ops.export_scene.fbx(filepath=str(root/'bays'/f'SM_{house}Bay_LOD{lod}.fbx'),object_types={'MESH'},mesh_smooth_type='OFF',use_tspace=False,add_leaf_bones=False,bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',colors_type='LINEAR')

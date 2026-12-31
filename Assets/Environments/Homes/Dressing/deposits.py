"""Use the bathtub's actual inner faces. The local mask follows the sloped enamel."""
from pathlib import Path
import bpy,json,math,bmesh
from mathutils import Vector
H=Path.cwd()/'Assets/Environments/Homes'
D=Path(__file__).parent/'Patina';(D/'fbx').mkdir(exist_ok=True,parents=True)
tris={}
for lod in range(3):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.fbx(filepath=str(H/'Second/fbx'/f'SM_SecondFurnish_HomeBath_LOD{lod}.fbx'))
 ob=bpy.context.selected_objects[0]
 pts=[(ob.matrix_world@v.co-Vector((-11.95,10,0)))*100 for v in ob.data.vertices]
 V=[];F=[];U=[]
 for f in ob.data.polygons:
  vs=[pts[i] for i in f.vertices]
  mid=sum(vs,Vector())/len(vs)
  if f.normal.z<.05 or min(p.z for p in vs)>24 or mid.z>36 or abs(mid.x)>33 or abs(mid.y)>85:continue
  F.append(list(range(len(V),len(V)+len(vs))))
  for p in vs:
   V.append((p.x*.01,p.y*.01,(p.z+.11)*.01));U.append((.5+p.x/90,.5+p.y/200))
 print('INNER',lod,len(F),min(z for x,y,z in V),max(z for x,y,z in V),flush=True)
 tag=f'SM_HomePatina_Enamel_L{lod}';m=bpy.data.meshes.new(tag);m.from_pydata(V,[],F);uv=m.uv_layers.new()
 for i,v in enumerate(U):uv.data[i].uv=v
 m.materials.append(bpy.data.materials.new('Tide'))
 o=bpy.data.objects.new(tag,m);bpy.context.scene.collection.objects.link(o)
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
 bpy.ops.export_scene.fbx(filepath=str(D/'fbx'/(tag+'.fbx')),use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE')
 tris[tag]=sum(len(f)-2 for f in F)
(D/'prop.json').write_text(json.dumps(dict(id='HomePatina',family='HomePatina',content='Homes/Dressing',meshes={'_Enamel':dict(collision=[])}),indent=2))
(D/'fbx/triangles.json').write_text(json.dumps(tris,indent=2))
for lod in range(3):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.fbx(filepath=str(H/'Kitchen/Supper/fbx'/f'SM_SecondPaper_LOD{lod}.fbx'))
 for ob in bpy.context.selected_objects:
  if ob.type!='MESH':continue
  bm=bmesh.new();bm.from_mesh(ob.data);kill=[]
  for f in bm.faces:
   p=ob.matrix_world@f.calc_center_median()
   if -5.15<p.x<-3.97 and 2.12<p.y<3.16 and p.z<.9:kill.append(f)
  print('CARTON',lod,len(kill),flush=True)
  bmesh.ops.delete(bm,geom=kill,context='FACES');bm.to_mesh(ob.data);bm.free()
 bpy.ops.export_scene.fbx(filepath=str(D/f'SM_ClearPassage_LOD{lod}.fbx'),use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE')
(D/'targets.json').write_text(json.dumps({'SM_ClearPassage':['Kitchen','SecondPaper',True]}))

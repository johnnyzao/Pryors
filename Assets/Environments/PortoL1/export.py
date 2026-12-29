"""Run in the packed L1 Blender scene. Keep the four replicated furniture actors separate."""
from pathlib import Path
import bpy as b,json
out=Path(__file__).resolve().parent
src=Path(b.data.filepath).parent
d=json.loads((src/'geometry.json').read_text())
skip={'Desk','LargeSafe','Wardrobe','AlarmPanel'}
for o in list(b.context.scene.objects):
 if o.type!='MESH' or o.hide_render or o.name in skip:
  b.data.objects.remove(o,do_unlink=True)
  continue
 if o.name.startswith('KitchenChair') and o.location.y>4:
  o.location.y=5.56
 o.select_set(True)
 if o.data.users>1:o.data=o.data.copy()
b.context.view_layer.objects.active=b.data.objects['Floor']
b.ops.object.convert(target='MESH')
b.ops.object.join()
obj=b.context.object
obj.name='SM_PortoL1'
b.ops.object.transform_apply(location=True,rotation=True,scale=True)
boxes=[]
for n,x,y,z,w,l,h in d['boxes']:
 if n in skip:continue
 if n.startswith('KitchenChair') and y>4:y=5.56
 boxes.append([n,x,y,z,w,l,h])
 b.ops.mesh.primitive_cube_add(size=1,location=(x,y,z))
 o=b.context.object;o.name='UCX_SM_PortoL1_%03d'%(len(boxes)-1);o.dimensions=(w,l,h)
 b.ops.object.transform_apply(location=False,rotation=False,scale=True)
edges=json.loads((src/'apron.json').read_text())
for j,pts in enumerate(edges):
 me=b.data.meshes.new('Slope')
 me.from_pydata(pts,[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
 ob=b.data.objects.new('UCX_SM_PortoL1_%03d'%(len(boxes)+j),me)
 b.context.scene.collection.objects.link(ob)
# Unreal's left-handed coordinates invert the exported Y axis.
for o in b.context.scene.objects:
 o.location.y*=-1
 for v in o.data.vertices:v.co.y*=-1
 o.data.flip_normals()
 o.data.update()
for m in obj.data.materials:
 if m:m.name=m.name.replace(' ','_')
(out/'fit.json').write_text(json.dumps(dict(boxes=boxes,slopes=edges,slots=[m.name for m in obj.data.materials]),indent=1))
b.ops.export_scene.fbx(filepath=str(out/'SM_PortoL1.fbx'),object_types={'MESH'},use_mesh_modifiers=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP',axis_forward='-Y',axis_up='Z')
print('L1 export',len(boxes)+len(edges),[m.name for m in obj.data.materials])

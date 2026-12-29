"""Run in Blender with Expanded/H1.blend open. Build the Porto static selection only."""
import bpy as b, json, math, sys
from pathlib import Path
from mathutils import Matrix, Vector
D=Path(__file__).resolve().parent
a=json.loads((D/'assembly.json').read_text())
fit=json.loads((D/'fit.json').read_text())
exclude=('Approach','Riser','Threshold','DrawerChest','Wardrobe','SmallSafe')
b.ops.object.select_all(action='DESELECT')
objects=[]
for o in b.context.scene.objects:
 if o.type!='MESH' or o.name.startswith(exclude):continue
 if o.name.startswith(('Foundation','Footing')):
  o.location.z=-.34
  o.scale.z*=2.8
 objects.append(o)
assert not any(o.name.startswith(exclude) for o in objects)
for side,heights in zip([-1,1],fit['ends']):
 verts=[];faces=[]
 for i,h in enumerate(heights):
  x=-2.2+i*.2
  verts.extend([(x,3.5*side,0),(x,5.5*side,h),(x,5.5*side,-.45),(x,3.5*side,-.45)])
  if i:
   j=i*4
   for k in range(4):
    p=(k+1)%4
    f=[j-4+k,j+k,j+p,j-4+p]
    faces.append(f if side==1 else f[::-1])
 faces.extend([[0,1,2,3],[91,90,89,88]] if side==1 else [[3,2,1,0],[88,89,90,91]])
 me=b.data.meshes.new('Slope');me.from_pydata(verts,[],faces);me.update()
 o=b.data.objects.new('Slope',me);b.context.scene.collection.objects.link(o);objects.append(o)
 uv=me.uv_layers.new()
 for f in me.polygons:
  for i in f.loop_indices:
   x,y,z=verts[me.loops[i].vertex_index]
   uv.data[i].uv=((y if abs(f.normal.x)>.5 else x)/2,(y if abs(f.normal.z)>.5 else z)/2)
 me.materials.append(b.data.materials['H1_sidewalk'])
b.context.view_layer.update()
for o in objects:o.select_set(True)
b.context.view_layer.objects.active=objects[0]
b.ops.object.convert(target='MESH')
b.ops.object.join()
o=b.context.object
b.ops.object.transform_apply(location=True,rotation=True,scale=True)
o.name='SM_H1'
o.data.transform(Matrix.Diagonal((1,-1,1,1)))
o.data.flip_normals()
o.data.update()
b.ops.object.material_slot_remove_unused()
for m in list(o.data.materials):
 base=m.name.split('.')[0]
 if base!=m.name:
  for slot in o.material_slots:
   if slot.material==m:slot.material=b.data.materials[base]
b.ops.object.material_slot_remove_unused()
names=[m.name for m in o.data.materials]
print('SLOTS',names)
print('BOUNDS',o.dimensions)
b.ops.export_scene.fbx(filepath=str(D/'SM_H1.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',bake_anim=False,path_mode='STRIP')


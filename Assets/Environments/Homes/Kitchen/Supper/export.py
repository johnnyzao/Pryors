"""Three levels for the approved study objects with a shared set of maps. Source in centimetres."""
import bpy as b,math,json
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parent
tiles=json.loads((root/'regions.json').read_text())
folder=root/'fbx';folder.mkdir(exist_ok=True)
stats={}
meshes={}
for name,suffix in [('Meter','Meter'),('Stew','Pan'),('Supper','Table'),('Supper','Glasses'),('Supper','Shards')]:
 b.ops.wm.open_mainfile(filepath=str(root/'finishes'/f'{name}.blend'))
 b.context.view_layer.update()
 studies=[o for o in b.context.scene.objects if o.type=='MESH']
 mat=b.data.materials.new('M_HomeSupper')
 meshes['_'+suffix]={'collision':[]}
 if suffix=='Glasses':meshes['_'+suffix]['glass']='M_HomeTumblerGlass'
 for lod in range(3):
  points=[];faces=[];uvs=[]
  for o in studies:
   k=o.data.materials[0].name
   if name=='Supper' and suffix!=('Shards' if o.name.startswith('FloorFragment') else 'Glasses' if k=='Pane' else 'Table'):continue
   if o.type!='MESH' or (len(o.data.vertices)>90 and k=='Steel'):continue
   if lod and max(o.dimensions)<(.021 if lod==1 else .043):continue
   if suffix=='Table' and lod==2 and k=='Fold' and o.location.z>.002:continue
   x,y,w,h=tiles[k]
   def face(ps,uv):
    good=[]
    for i,p in enumerate(ps):
     if all((p-ps[j]).length>.000012 for j in good):good.append(i)
    if len(good)<3:return
    faces.append(list(range(len(points),len(points)+len(good)))[::-1])
    for i in good:
     a,c,z=ps[i];points.append((a,-c,z+(.76 if suffix=='Shards' else 0)))
    uvs.extend([((x+w*uv[i][0])/2048,1-(y+h*(1-uv[i][1]))/2048) for i in reversed(good)])
   m=o.data;uv=m.uv_layers.active
   if len(m.vertices)%57==0 and len(m.vertices)>57:
    cols=len(m.vertices)//57
    step=([4,7,14] if suffix=='Shards' else [2,4,7])[lod]
    for i in range(0,56,step):
     for j in range(cols-1):
      a=m.polygons[i*(cols-1)+j];c=m.polygons[(i+step-1)*(cols-1)+j]
      inds=[a.loop_indices[0],c.loop_indices[1],c.loop_indices[2],a.loop_indices[3]]
      face([o.matrix_world@m.vertices[m.loops[l].vertex_index].co for l in inds],[uv.data[l].uv[:] for l in inds])
    if suffix=='Shards':
     for f in m.polygons[-2:]:face([o.matrix_world@m.vertices[i].co for i in f.vertices],[uv.data[i].uv[:] for i in f.loop_indices])
   else:
    for f in m.polygons:
     if f.normal.z<-.99 and name!='Meter':continue
     if lod==2 and name=='Supper' and f.normal.z<.9:continue
     face([o.matrix_world@m.vertices[i].co for i in f.vertices],[uv.data[i].uv[:] for i in f.loop_indices])
  code=f'SM_HomeSupper_{suffix}_L{lod}'
  mesh=b.data.meshes.new(code);mesh.from_pydata(points,[],faces);mesh.materials.append(mat)
  uv=mesh.uv_layers.new()
  for a,v in zip(uv.data,uvs):a.uv=v
  ob=b.data.objects.new(code,mesh);b.context.scene.collection.objects.link(ob)
  b.ops.object.select_all(action='DESELECT');ob.select_set(True);b.context.view_layer.objects.active=ob
  b.ops.export_scene.fbx(filepath=str(folder/f'{code}.fbx'),use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',use_tspace=False,add_leaf_bones=False,bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE')
  stats[code]=sum(len(f)-2 for f in faces)
  print('LEVEL',code,stats[code])
(root/'prop.json').write_text(json.dumps(dict(id='HomeSupper',content='Homes/Kitchen',family='HomeSupper',size_cm=[140,85,76],meshes=meshes,lod_screen=[1,.14,.045]),indent=2))
(folder/'triangles.json').write_text(json.dumps(stats,indent=2))


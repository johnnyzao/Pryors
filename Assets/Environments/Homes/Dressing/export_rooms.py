"""Export the approved packed scene in local centimetre pivots and three levels."""
from pathlib import Path
import bpy,json,math,bmesh
from mathutils import Vector
D=Path(__file__).parent/'Sets'
D.mkdir(exist_ok=True);(D/'fbx').mkdir(exist_ok=True)
S=bpy.context.scene
origins={'Laundry':(-600,-220,0),'Supplies':(-421,-597,0),'Freezer':(-840,-600,0),'Wardrobe':(-600,-620,0),'Drawer':(-536,-1047,0),'Floor':(-629,-887,0),'Shirt':(-500,-843,64),'Hooks':(-1240,-299,0),'Shoes':(-928,-555,0),'Mat':(-1080,-172,0),'Roll':(-1108,-1091,80),'Brush':(-1153,-848,88)}
boxes={'Laundry':[(-34,-37,43,61,62,86),(176,-29,86,60,46,172),(-100,-50,13,39,33,26),(112,-29,72,35,6,142)],'Supplies':[(0,26,99,100,45,198),(-10,85,16,48,35,31)],'Freezer':[(0,40,47,94,67,94),(38,95,21,34,16,42)],'Shoes':[(-19,0,29,30,100,58)],'Wardrobe':[(-80,-82,100,20,41,194),(45,-82,100,30,18,194)],'Drawer':[(3,20,43,102,34,78)]}
names=['wood','wood2','rust','linen','canvas','denim','ink','leather','stone','white','towel','steel','teal','glass','olive','mustard','paper','mould','dirt','mirror','soap']
def group(room,x,y,z):
 if room=='Laundry':return 'Laundry'
 if room=='Pantry':
  if x<-700:return 'Freezer'
  if -447<x<-418 and -570<y<-547 and 100<z<149:return None
  return 'Supplies'
 if room=='Bedroom':
  if y<-1000:return 'Drawer'
  if y>-735:return 'Wardrobe'
  if z<15:return 'Floor'
  if z>=62 and x>-540:return 'Shirt'
 if room=='Entry':
  if x<-1180:return 'Hooks'
  if x>-1000:return 'Shoes'
  if z<4:return 'Mat'
 if room=='Bathroom':
  if y<-1050 and z>=80:return 'Roll'
  if y>-880 and 86<z<120:return 'Brush'
def center(o):
 q=o.matrix_world@(sum([Vector(p) for p in o.bound_box],Vector())/8)
 return q.x*100,-q.y*100,q.z*100
parts={k:[] for k in origins}
for name in ['Laundry','Pantry','Bedroom','Entry','Bathroom']:
 for o in bpy.data.collections[name].objects:
  if o.type not in ['MESH','CURVE']:continue
  key=group(name,*center(o))
  if key:parts[key].append(o)
  if o.type=='CURVE':o.data.bevel_resolution=0
  for mod in o.modifiers:
   if mod.type=='BEVEL':mod.show_viewport=False
dg=bpy.context.evaluated_depsgraph_get()
mat=bpy.data.materials.new('HouseAssembly')
spec=dict(id='HomeSet',family='HomeSet',content='Homes/Dressing',meshes={})
tris={}
for groupname,os in parts.items():
 ox,oy,oz=origins[groupname]
 V=[];F=[];M=[]
 for o in os:
  obj=o.evaluated_get(dg);mesh=obj.to_mesh();base=len(V)
  vs=[obj.matrix_world@v.co-Vector((ox/100,-oy/100,oz/100)) for v in mesh.vertices]
  V+=vs
  for p in mesh.polygons:
   F.append([i+base for i in p.vertices]);M.append(names.index(o.data.materials[0].name))
  obj.to_mesh_clear()
 print('ASSEMBLY',groupname,len(os),len(F),[tuple(round(fn(v[i] for v in V)*100,1) for fn in (min,max)) for i in range(3)],flush=True)
 mesh=bpy.data.meshes.new(groupname);mesh.from_pydata(V,[],F)
 for i in names:mesh.materials.append(bpy.data.materials.get(i) or mat)
 for p,k in zip(mesh.polygons,M):p.material_index=k
 raw=bpy.data.objects.new(groupname,mesh);S.collection.objects.link(raw)
 rule=dict(collision=[dict(centre_cm=list(t[:3]),size_cm=list(t[3:])) for t in boxes.get(groupname,[])])
 if groupname=='Mat':rule.update(asset_name='SM_HomeSet_EntryMat',lod_screen=[1.,.72,.19])
 spec['meshes']['_'+groupname]=rule
 for lod,limit in enumerate((4600,1850,640)):
  if groupname in ['Roll','Brush','Mat','Shirt','Floor','Drawer']:limit=(650,310,140)[lod]
  ratio=min(1.,limit/max(1,sum(len(f)-2 for f in F)),[1,.53,.27][lod])
  if groupname=='Mat':
   # Decimation collapses narrow ribs into the mat. Keep complete pieces at each distance.
   ratio=1.
  mod=raw.modifiers.new('Reduce','DECIMATE');mod.ratio=ratio;mod.use_collapse_triangulate=True
  dg.update();m=bpy.data.meshes.new_from_object(raw.evaluated_get(dg));raw.modifiers.remove(mod)
  bm=bmesh.new();bm.from_mesh(m);bmesh.ops.triangulate(bm,faces=list(bm.faces))
  if groupname=='Mat' and lod:
   # The two side bands outlast the 7 mm ribs. At long range only the base remains.
   drop=[v for v in bm.verts if .0201<v.co.z<.0202 or .0236<v.co.z<.0237]
   if lod==2:drop.extend(v for v in bm.verts if .02075<v.co.z<.02085 or v.co.z>.0245)
   bmesh.ops.delete(bm,geom=drop,context='VERTS')
  bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.calc_area()<1.e-9],context='FACES')
  bm.to_mesh(m);bm.free();m.update()
  uv=m.uv_layers.new()
  for p in m.polygons:
   idx=p.material_index;col=idx%5;row=idx//5;axis=max(range(3),key=lambda j:abs(p.normal[j]))
   for li in p.loop_indices:
    pt=m.vertices[m.loops[li].vertex_index].co
    u,v=[pt[i] for i in range(3) if i!=axis]
    uv.data[li].uv=((col+.5+.45*math.sin(1.7*u+.45))*.2,1-(row+.5-.45*math.sin(1.6*v-.5))*.2)
   p.material_index=0
  m.materials.clear();m.materials.append(mat)
  tag='SM_HomeSet_'+groupname+'_L'+str(lod);o=bpy.data.objects.new(tag,m);S.collection.objects.link(o)
  bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
  bpy.ops.export_scene.fbx(filepath=str(D/'fbx'/(tag+'.fbx')),use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE')
  tris[tag]=len(m.polygons)
(D/'prop.json').write_text(json.dumps(spec,indent=2))
(D/'fbx/triangles.json').write_text(json.dumps(tris,indent=2))

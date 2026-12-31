"""Re-cut the approved CRT and build the surface overlays. Blender 4.5."""
from pathlib import Path
import math,bpy,json,random
from mathutils import Vector
D=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(D.parent/'Second/fbx/SM_SecondFurnish_OldRoom_LOD0.fbx'))
bed=bpy.context.selected_objects[0]
local=bed.matrix_world.inverted()
def drape(x,y):
 hits=[]
 for u,v in [(0,0),(-2.6,-2.6),(2.6,-2.6),(-2.6,2.6),(2.6,2.6)]:
  point=Vector(((-360-x+u)*.01,(852+y+v)*.01,1.04))
  ok,p,n,i=bed.ray_cast(local@point,Vector((0,0,-1)))
  if ok:hits.append((bed.matrix_world@p).z*100)
 return max(hits+[53])
spec=dict(id='HomeDressing',family='HomeDressing',content='Homes/Dressing',meshes={})
tris={}
def face(pts,uv):
 F.append(list(range(len(V),len(V)+len(pts))))
 V.extend([(x*.01,-y*.01,z*.01) for x,y,z in reversed(pts)])
 U.extend(list(reversed(uv)))
for part in ['Tube','Screen','Mirror','Shards','Throw','Stains']:
 spec['meshes']['_'+part]=dict(collision=[dict(centre_cm=[0,0,29],size_cm=[74,43,58])] if part=='Tube' else [])
 for l in range(3):
  V=[];F=[];U=[]
  if part=='Tube':
   bpy.ops.import_scene.fbx(filepath=str(D.parent/'Ranch/fbx'/('SM_RanchOldTv_LOD%d.fbx'%l)))
   a=bpy.context.selected_objects[0];m=a.data
   for f in m.polygons:
    pts=[a.matrix_world@m.vertices[i].co for i in f.vertices]
    if min(v.z for v in pts)<.2449:continue
    V.extend([(v.x,v.y,v.z-.245) for v in pts])
    F.append(list(range(len(V)-len(pts),len(V))))
    U.extend([(m.uv_layers[0].data[i].uv.x*.5,m.uv_layers[0].data[i].uv.y) for i in f.loop_indices])
  if part in ('Screen','Mirror'):
   w,h=(17.78,20.55) if part=='Screen' else (38.95,81.95)
   x,u,s,t=(.50,.501,.498,.501) if part=='Screen' else (0,.501,.248,.001)
   def corner(y,z):return ((-11.24+.32*(z+1.7) if part=='Screen' else 1.77),y,z+(3.4 if part=='Screen' else 4))
   face([corner(-w,0),corner(w,0),corner(w,h),corner(-w,h)],[(u,t),(u+s,t),(u+s,t+.498),(u,t+.498)])
  if part in ('Shards','Stains'):
   r=random.Random(44)
   for i in range(([24,13,5] if part=='Shards' else [65,34,13])[l]):
    ang=r.uniform(0,6.28);s=r.uniform(1.2,5)
    x,y=r.uniform(-35,35),r.uniform(-23,23)
    n=3 if part=='Shards' else 7
    if n==7:x,y=math.cos(ang)*r.uniform(4,51),math.sin(ang)*r.uniform(2,14)
    u=.509 if n==3 else .753
    face([(x+s*math.cos(ang+j*6.28/n),y+s*.7*math.sin(ang+j*6.28/n),.13+i*.013) for j in range(n)],[(u+.095+.08*math.cos(j*6.28/n),.23+.16*math.sin(j*6.28/n)) for j in range(n)])
  if part=='Throw':
   n=(29,14,8)[l]
   def cloth(i,j):
    u,v=i/n,j/n
    x=91+u*112+6*math.sin(6*v+u*3)+5*v
    y=-107+v*159+5*math.sin(4*u+v*2)
    drop=max(0,-y-73)
    z=drape(x,max(-71,y))+1.05+2.1*abs(math.cos(u*11+v*7))+2*math.sin(u*19-v*15)**2+5*math.sin(v*11+u*3)**6
    return (x,max(y,-73)-min(19,drop*.87)+1.2*math.sin(u*23),z-drop*.95),(.753+u*.242,.004+.49*v)
   for i in range(n):
    for j in range(n):
     p,q=zip(*(cloth(a,b) for a,b in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]));face(p,q);face(p[::-1],q[::-1])
  tag='SM_HomeDressing_'+part+'_L'+str(l)
  m=bpy.data.meshes.new(tag);m.from_pydata(V,[],F);m.materials.append(bpy.data.materials.get('Dressing') or bpy.data.materials.new('Dressing'))
  uv=m.uv_layers.new()
  for i,q in enumerate(U):uv.data[i].uv=q
  o=bpy.data.objects.new(tag,m);bpy.context.scene.collection.objects.link(o)
  bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
  bpy.ops.export_scene.fbx(filepath=str(D/'fbx'/(tag+'.fbx')),use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE')
  tris[tag]=sum(len(f)-2 for f in F)
(D/'fbx/triangles.json').write_text(json.dumps(tris,indent=2))
(D/'prop.json').write_text(json.dumps(spec,indent=2))



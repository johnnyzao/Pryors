import unreal as u,json,math
from pathlib import Path
D=Path(__file__).resolve().parent
A=u.get_editor_subsystem(u.EditorActorSubsystem)
L=u.get_editor_subsystem(u.LevelEditorSubsystem)
lib=u.EditorAssetLibrary
src='/Game/Developers/Tiago/PortoBank/R2PortoLocalTestZone'
mp='/Game/Developers/Tiago/BankDecor12/DetailPortoLocalTestZone'
if not lib.does_asset_exist(mp):
 assert lib.does_asset_exist(src), 'The source R2 map is needed only for a fresh build.'
 assert L.new_level_from_template(mp,src)
else:assert L.load_level(mp)
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().split('.')[0].lower()==mp.lower()
def items():
 for a in A.get_all_level_actors():
  for c in a.get_components_by_class(u.StaticMeshComponent):
   if not c.static_mesh:continue
   inst=isinstance(c,u.InstancedStaticMeshComponent)
   for i in range(c.get_instance_count() if inst else 1):
    t=c.get_instance_transform(i,world_space=True) if inst else c.get_world_transform()
    p=t.translation
    yield a,c,i if inst else -1,t,round(p.x/100,4),round(p.y/100,4),round(p.z/100-55,4)
import collections
tool=D.parents[2]/'.agents/skills/pryors-decor/scripts/import_prop.py'
source=tool.read_text(encoding='utf-8-sig').split('folders = [Path(f)')[0].replace("'/Game/Pryors/Environments/' + S.get('content', 'Interiors')","'/Game/Developers/Tiago/BankDecor12/DetailModels'")
ns={}
exec(compile(source,str(tool),'exec'),ns)
officepath='/Game/Developers/Tiago/BankDecor12/DetailModels/SM_OfficeDetail'
if not lib.does_asset_exist(officepath):ns['piece'](D/'final')
office=lib.load_asset(officepath)
assert office.get_num_lods()==3
u.log('DETAIL office '+str(office.get_bounds()))

for a in A.get_all_level_actors():
 if a.get_actor_label().startswith('DetailPass_'):assert A.destroy_actor(a)
rows=list(items())
mats={c.get_material(0).get_name():c.get_material(0) for a,c,*_ in rows if c.get_material(0)}
meshes={c.static_mesh.get_name():c.static_mesh for a,c,*_ in rows}
meshes['Office']=office
meshes['Sphere']=lib.load_asset('/Engine/BasicShapes/Sphere')
groups=collections.defaultdict(list)
iron='MI_Pharmacy_iron';gold='MI_Union_brass';wood='MI_R2_wood';stone='MI_R2_granite';opal='M_Pharmacy_Tube';slate='MI_Detail_zinc';black='MI_Pharmacy_green'
def put(x,y,z,w,d,h,mat,mesh='Cube',rot=None):
 t=u.Transform()
 t.translation=u.Vector(100*x,100*y,5500+100*z)
 t.scale3d=u.Vector(w,d,h)
 if rot:t.rotation=rot
 groups[mesh,mat].append(t)
def ring(x,y,z,d,h,m):put(x,y,z,d,d,h,m,'Cylinder')
def move(a,c,i,t,x,y,z):
 p=u.Vector(x*100,y*100,5500+z*100)
 if i<0:
  a.modify();assert a.set_actor_location(p,False,True)
 else:
  t.translation=p;c.modify();assert c.update_instance_transform(i,t,True,True,True)
def work(x,y,z,side):
 put(x,y,z,1,1,1,None,'Office',u.Rotator(yaw=90*side).quaternion())
counts=collections.Counter()
# Match the existing arch module and continuous string courses on the back elevation.
for a,c,i,t,x,y,z in rows:
 k=a.get_actor_label();m=c.static_mesh.get_name()
 w,l,h=[round(v,5) for v in t.scale3d.to_tuple()]
 mat=c.get_material(0).get_name() if c.get_material(0) else ''
 if k.startswith('Grand Hall architecture') and 33.4<x<34 and 10.1<z<16.2:
  if abs(y-17.15)<.01 and l>27:
   put(x,0,z,w,6.6,h,mat);counts['courses']+=1
  if 3.31<y<7.9 and l<4:
   put(x,y-5.60833,z,w,l,h,mat,rot=t.rotation);counts['arch']+=1
 if m=='SM_StreetLamp':
  b=c.static_mesh.get_bounds()
  if not counts['street']:u.log('DETAIL lamp '+str(b))
  dx=.98 if b.origin.x>0 else -.98
  ang=math.radians(t.rotation.rotator().yaw)
  X=x+dx*math.cos(ang);Y=y+dx*math.sin(ang)
  ring(X,Y,z+4.516,.368,.039,iron)
  ring(X,Y,z+4.491,.344,.017,gold)
  put(X,Y,z+4.504,.334,.334,.212,opal,'Sphere')
  counts['street']+=1
 if m=='SM_BankLamp':
  desk=next((v for v in rows if round(v[3].scale3d.y,3)==2.52 and abs(v[4]-x)<.5 and abs(v[5]-y)<1.1 and abs(v[6]-z)<.1),None)
  assert desk
  move(a,c,i,t,desk[4]+.389,desk[5]-.622,z)
  counts['lamps']+=1
 if m=='Cube' and l==2.52 and h==.08 and z in [.75,6.75]:
  work(x,y-.548,z+.04,-1)
  counts['office']+=1
 if m=='SM_HomePlant':
  # Nested crowns use the textured leaf geometry at different heights.
  ring(x,y,z+.158*w,.415*w,.299*w,stone)
  ring(x,y,z+.032*w,.424*w,.036*w,iron)
  ring(x,y,z+.296*w,.432*w,.022*w,gold)
  ring(x,y,z+.316*w,.426*w,.019*w,stone)
  for j,offset in enumerate([77,161]):
   if j and w<.8:break
   r=u.Rotator(yaw=t.rotation.rotator().yaw+offset+x*3).quaternion()
   put(x,y,z+.014*w,.96*w,.96*w,(.84 if not j else .68)*w,None,m,r)
  counts['plants']+=1
 if m=='SM_PotHydrangea' and abs(x)<46 and abs(y)<54:
  ring(x,y,z+.012*w,.46*w,.032*w,iron)
  ring(x,y,z+.034*w,.448*w,.012*w,gold)
  counts['flowers']+=1
for side in [-1,1]:
 for x in [11.3,13.7,20.3,22.7]:
  work(x,17*side,1.10,side)
  counts['teller']+=1
put(34,0,13.16,.22,6.6,5.92,wood)
# Preserve original colliders and remove only the superseded visual parts.
remove=collections.defaultdict(list)
for a,c,i,t,x,y,z in rows:
 size=tuple(round(q,4) for q in t.scale3d.to_tuple())
 if i<0 or c.static_mesh.get_name()!='Cube':continue
 if a.get_actor_label().startswith('R2EN_Detail_') and z in [.807,.808,.935,1.155,6.807,6.808,6.935,7.155] and size in [(.37,.14,.026),(.25,.185,.036),(.046,.048,.25),(.51,.048,.305),(.478,.008,.272)]:remove[c].append(i)
 if abs(abs(y)-17)<.05 and z in [1.13,1.32,1.51] and size in [(.53,.27,.06),(.08,.08,.38),(.56,.07,.35),(.5,.012,.29)]:remove[c].append(i)
counts['old']=sum(map(len,remove.values()))
u.log('DETAIL totals '+str(counts))
assert counts['office']==34 and counts['street']==18 and counts['arch']>30
for c,ids in remove.items():
 c.modify()
 for i in sorted(ids,reverse=True):assert c.remove_instance(i)
for j,((mesh,mat),ts) in enumerate(groups.items()):
 a=A.spawn_actor_from_class(u.PryorsScenery,u.Vector())
 a.set_actor_label('DetailPass_%02d'%j)
 c=a.get_editor_property('pieces')
 c.set_static_mesh(meshes[mesh])
 if mat:c.set_material(0,mats[mat])
 c.set_cast_shadow(False)
 c.add_instances(ts,False,True,False)
 assert c.get_instance_count()==len(ts)
assert L.save_current_level()
assert L.load_level(mp)
u.log('DETAIL PASS '+str(len(groups)))

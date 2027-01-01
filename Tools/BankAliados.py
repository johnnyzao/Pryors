"""Apply the approved Aliados EN layer to an existing Court bank, after its hall pass."""
import unreal as u
from pathlib import Path
import collections,json,math
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
out=root/'output/porto-bank/TourR2/AliadosEN'
out.mkdir(parents=True,exist_ok=True)
kit=root/'output/bank-decor-kit/12'
ref=kit/'Aliados/Film'
src='/Game/Developers/Tiago/BankDecor12/AliadosPortoLocalTestZone'
dst='/Game/Developers/Tiago/PortoBank/R2PortoLocalTestZone'
A=u.get_editor_subsystem(u.EditorActorSubsystem)
L=u.get_editor_subsystem(u.LevelEditorSubsystem)
def actors():return A.get_all_level_actors()
def level(path):
    assert L.load_level(path)
    w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert w.get_path_name().split('.')[0].lower()==path.lower()
    return w
def load(path):
    a=u.EditorAssetLibrary.load_asset(path)
    assert a,path
    return a
expected=json.loads((ref/'English.json').read_text())
placement=json.loads((kit/'Unreal/placements.json').read_text())
labels={r[0] for r in placement['actors'] if not r[0].startswith(('B12_12_','B12_13_'))}
level(src)
data=[]
seen=set()
texts={}
for a in actors():
    key=a.get_actor_label()
    if key.startswith('Aliados_sign_'):
        c=a.get_component_by_class(u.TextRenderComponent)
        texts[key]=str(c.get_editor_property('text'))
        data.append((key,a.get_actor_transform(),float(c.get_editor_property('world_size'))))
    elif key in labels or key.startswith('Aliados_'):
        c=a.static_mesh_component
        assert key not in seen
        seen.add(key)
        t=a.get_actor_transform()
        if key.endswith('_WaitingBench'):assert abs(a.get_actor_rotation().yaw)<.01
        mesh=c.static_mesh
        assert 'CoinDisplay' not in mesh.get_name() and 'HeritageSafe' not in mesh.get_name()
        mats=tuple(c.get_material(i).get_path_name() if c.get_material(i) else '' for i in range(c.get_num_materials()))
        data.append((key,t,mesh.get_path_name(),mats,c.get_editor_property('cast_shadow'),str(c.get_collision_profile_name())))
assert labels<=seen and texts==expected and len(texts)==21,(labels-seen,texts)
u.log('BANKEN reference '+str((len(data),len(labels))))
world=level(dst)
assert sum(a.get_actor_label().startswith('Grand Hall ') for a in actors())==89
def classify(p,m):
    x,y,z=p.x/100,p.y/100,p.z/100-55
    if abs(x-10)<2.3 and abs(y)<2.3 and z>6.2 and m in ('SM_StudyRing','Cylinder'):return 'fixture'
    if abs(x-3.45)<.01 and abs(y-22)<2.05 and -.005<z<.1 and m in ('SM_CaveSofa','Cube'):return 'seats'
    if abs(x+55)<1.07 and abs(y-7.15)<.44 and -.01<z<1.1 and m in ('Cube','Cylinder'):return 'bench'
removed=collections.Counter()
previous=False
for a in list(actors()):
    label=a.get_actor_label()
    if label.startswith('R2EN_'):
        previous=True
        assert A.destroy_actor(a)
        continue
    if label.startswith('Grand Hall '):continue
    for c in a.get_components_by_class(u.StaticMeshComponent):
        if not c.static_mesh:continue
        name=c.static_mesh.get_name()
        if isinstance(c,u.InstancedStaticMeshComponent):
            for i in reversed(range(c.get_instance_count())):
                k=classify(c.get_instance_transform(i,world_space=True).translation,name)
                if k:
                    a.modify();c.modify()
                    assert c.remove_instance(i)
                    removed[k]+=1
        elif isinstance(a,u.StaticMeshActor):
            k=classify(a.get_actor_location(),name)
            if k:
                removed[k]+=1
                assert A.destroy_actor(a)
                break
u.log('BANKEN removed '+str(removed))
assert previous or dict(removed)==placement['removed'],removed
groups=collections.defaultdict(list)
direct=0
def solid(t,mesh):
    p=t.translation
    z=(p.z-5500)/100
    h=t.scale3d.z
    if 'SM_HomePlant' in mesh:return z<.1
    if not mesh.endswith(('.Cube','.Cylinder')):return False
    if z-h/2>8 or z-h/2>2.2 and z<6:return False
    # Plinths, cafe chairs and tables, counters, office dividers and reception.
    return (h>=.38 and min(t.scale3d.x,t.scale3d.y)>=.09) or (h>=1.45 and max(t.scale3d.x,t.scale3d.y)>1) or (.72<z<.8 and t.scale3d.x>1 and '.Cylinder' in mesh) or (abs(z-.475)<.01 and '.Cylinder' in mesh)
def config(c,path,mats,shadow):
    c.set_static_mesh(load(path))
    for j,m in enumerate(mats):
        if m:c.set_material(j,load(m))
    c.set_cast_shadow(shadow)
for row in data:
    key,t=row[:2]
    if key in expected:
        a=A.spawn_actor_from_class(u.TextRenderActor,t.translation,t.rotation.rotator())
        a.set_actor_label('R2EN_'+key)
        c=a.get_component_by_class(u.TextRenderComponent)
        c.set_text(expected[key])
        c.set_horizontal_alignment(u.HorizTextAligment.EHTA_CENTER)
        c.set_world_size(row[2])
        c.set_text_render_color(u.Color(238,207,149,255))
        continue
    path,mats,shadow,profile=row[2:]
    if key in labels or solid(t,path):
        a=A.spawn_actor_from_class(u.StaticMeshActor,t.translation,t.rotation.rotator())
        a.set_actor_label('R2EN_'+key)
        c=a.static_mesh_component
        config(c,path,mats,shadow)
        a.set_actor_scale3d(t.scale3d)
        c.set_collision_profile_name(profile if key in labels else 'BlockAll')
        direct+=1
    else:
        groups[path,mats,shadow].append(t)
for i,((path,mats,shadow),ts) in enumerate(groups.items()):
    a=A.spawn_actor_from_class(u.PryorsScenery,u.Vector())
    a.set_actor_label('R2EN_Detail_%03d'%i)
    c=a.get_editor_property('pieces')
    config(c,path,mats,shadow)
    c.add_instances(ts,False,True,False)
    assert not c.is_query_collision_enabled() and c.get_instance_count()==len(ts)
u.log('BANKEN batches '+str((len(groups),sum(map(len,groups.values())),direct)))
def free(a,b,r=40):
    return not u.SystemLibrary.capsule_trace_single(world,u.Vector(*a),u.Vector(*b),r,92,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
def validate():
    signs={a.get_actor_label()[5:]:str(a.get_component_by_class(u.TextRenderComponent).get_editor_property('text')) for a in actors() if a.get_actor_label().startswith('R2EN_Aliados_sign_')}
    assert signs==expected
    assert {a.get_actor_label()[5:] for a in actors() if a.get_actor_label().startswith('R2EN_B12_')}==labels
    tests=[]
    for s in [-1,1]:
        for y in [1305,1425]:tests.append(free((4200,y*s,6196),(3570,y*s,6196)))
        for z in [4896,5596,6196]:tests.append(free((3450,s*1850,z),(3850,s*1850,z)))
    for y in [-150,0,150]:tests.append(free((-4100,y,5596),(2000,y,5596)))
    tests.extend([free((1700,0,5596),(1700,1360,5596)),free((1700,1360,5596),(3650,1360,5596)),free((3570,-1850,6196),(3570,1360,6196))])
    u.log('BANKEN paths '+str(tests))
    assert all(tests)
    frames=[list(map(float,x.split(',')[:3])) for x in (ref/'tour.csv').read_text().splitlines()]
    def point(j):
        x,y,z=frames[j]
        return x,y,z-62
    for name,(i,n) in json.loads((ref/'cuts.json').read_text()).items():
        bad=[j-i for j in range(i,i+n-1,4) if not free(point(j),point(min(j+4,i+n-1)))]
        u.log('BANKEN camera '+name+' '+str(bad))
    (out/'Signs.json').write_text(json.dumps(signs,indent=2))
starts=[a for a in actors() if isinstance(a,u.PlayerStart)]
u.log('BANKEN starts '+str([(a.get_actor_label(),a.get_actor_location().to_tuple()) for a in starts]))
assert len(starts)>=9
validate()
assert L.save_current_level()
world=level(dst)
validate()
u.log('BANKEN saved and reloaded 21 signs')

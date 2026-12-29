"""Apply the approved furniture after porto_squares. Dry run unless a reserved fingerprint is supplied."""
import hashlib
import os
from pathlib import Path
import unreal as u

root=Path(__file__).resolve().parents[1]
file=root/'Content/Pryors/Maps/PortoGaia.umap'
level='/Game/Pryors/Maps/PortoGaia'
def fingerprint():
    return str(file.stat().st_mtime_ns)+':'+hashlib.sha256(file.read_bytes()).hexdigest()
token=os.getenv('PORTO35_SAVE')
before=fingerprint()
assert not token or token==before
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
assert levels.load_level(level)
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith(level+'.')
old=[a for a in actors.get_all_level_actors() if a.actor_has_tag('Porto35')]
others={a.get_name() for a in actors.get_all_level_actors() if not a.actor_has_tag('Porto35')}
if old:assert actors.destroy_actors(old)
locations=[
 ('Corujeira',29500,-54800,4494,0),
 ('Corujeira',32500,-54800,4494,180),
 ('Cathedral',33250,-54800,4494,0),
 ('Pedro',-7800,-19000,679,0),
 ('Carlos',-12900,-50400,4452,180)]
removed=[]
for a in actors.get_all_level_actors():
    if not a.actor_has_tag('PortoSquares'):continue
    kind=a.get_actor_label().removeprefix('Porto Square 03 ')
    if kind not in ('Bench','StreetLamp','contact'):continue
    c=a.get_editor_property('pieces')
    for i in reversed(range(c.get_instance_count())):
        t=c.get_instance_transform(i,True)
        v=t.translation
        for n,x,y,z,yaw in locations[:3]:
            if abs(v.x-x)>.1 or abs(v.y-y)>.1:continue
            if kind=='contact':
                assert abs(t.scale3d.z-(5 if n=='Cathedral' else .82))<.01
            else:assert kind==('StreetLamp' if n=='Cathedral' else 'Bench')
            assert c.remove_instance(i)
            removed.append((kind,x))
u.log('P35 replacements '+str(removed))
assert len(removed)==6 or (old and not removed)
args=(u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
def floor(x,y,z):
    hit=u.SystemLibrary.line_trace_single(world,u.Vector(x,y,z+75),u.Vector(x,y,z-75),*args)
    assert hit,(x,y,z)
    return hit.to_tuple()[5].z
for n,x,y,z,yaw in locations:
    base=floor(x,y,z)
    assert abs(base-z)<8,(n,base,z)
    mesh=u.load_asset('/Game/Pryors/Environments/Interiors/Porto35/SM_Porto'+n)
    assert mesh and mesh.get_material(0).get_name()=='M_Porto35'
    a=actors.spawn_actor_from_object(mesh,u.Vector(x,y,base-1),u.Rotator(yaw=yaw))
    a.set_actor_label('Porto35 '+n+' '+str(x))
    a.set_editor_property('tags',['FozWorld','Porto35'])
    c=a.static_mesh_component
    c.set_collision_profile_name('BlockAll')
    assert c.is_query_collision_enabled()
    r={'Corujeira':46,'Cathedral':264,'Pedro':182,'Carlos':216}[n]
    hit=u.SystemLibrary.line_trace_single(world,u.Vector(x,y,base+r+90),u.Vector(x,y,base+8),*args)
    assert hit,(n,'missing body')
    u.log('P35 placed '+str((n,x,y,base,hit.to_tuple()[5].z)))
    # Sweep the public approach with a standing capsule parallel to the frontage.
    offset=(1 if yaw==0 else -1)*({'Corujeira':102,'Cathedral':85,'Pedro':130,'Carlos':200}[n])
    start=u.Vector(x+offset,y-120,base+105)
    end=u.Vector(x+offset,y+120,base+105)
    blocked=u.SystemLibrary.capsule_trace_single(world,start,end,35,90,*args)
    assert not blocked,(n,x,'blocked approach',blocked)
assert others=={a.get_name() for a in actors.get_all_level_actors() if not a.actor_has_tag('Porto35')}
actors.select_nothing()
assert before==fingerprint()
if token:
    assert levels.save_current_level()
    u.log('P35 saved '+fingerprint())
    assert levels.load_level(level)
    assert len([a for a in actors.get_all_level_actors() if a.actor_has_tag('Porto35')])==5
u.log('P35 PASS '+('root' if token else 'isolated'))

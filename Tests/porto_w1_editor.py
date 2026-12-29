"""Run inside a fresh queued editor. All changes to the opened level are transient."""
from pathlib import Path
import math,json,unreal as u
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
out=root/'output/porto-W1-build/Integration'
out.mkdir(parents=True,exist_ok=True)
u.SystemLibrary.execute_console_command(None,'Editor.AsyncStaticMeshCompilation 0')
for path in ['/Game/Pryors/Art/PortoGaia/River/SM_RiverGround'+str(i) for i in range(3)]+['/Game/Pryors/Environments/Interiors/PortoW1/SM_W1_'+key for key in ('Building','Entry')]:
    asset=u.EditorAssetLibrary.load_asset(path)
    assert asset and asset.get_num_triangles(0)>0,path
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert editor.load_level('/Game/Pryors/Maps/PortoGaia')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
origin=u.Vector(47421.9,-46106.7,4185.2)
yaw=-5.16083507
c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
def point(x,y,z):
    return u.Vector(origin.x+c*x-s*y,origin.y+s*x+c*y,origin.z+z)
ground={}
for actor in actors.get_all_level_actors():
    for component in actor.get_components_by_class(u.StaticMeshComponent):
        model=component.get_editor_property('static_mesh')
        if model and model.get_name().startswith('SM_RiverGround'):
            ground[model.get_name()]=dict(enabled=actor.get_actor_enable_collision(),queries=component.is_query_collision_enabled(),location=list(actor.get_actor_location().to_tuple()),profile=str(component.get_collision_profile_name()),triangles=model.get_num_triangles(0))
u.log('W1_MAP ground='+str(ground))
(out/'ground.json').write_text(json.dumps(ground,indent=2))
removed=[]
for a in actors.get_all_level_actors():
    if not isinstance(a,u.PryorsScenery):continue
    comp=a.get_editor_property('pieces')
    mesh=comp.get_editor_property('static_mesh')
    if not mesh or mesh.get_path_name()!='/Engine/BasicShapes/Cube.Cube':continue
    for i in reversed(range(comp.get_instance_count())):
        t=comp.get_instance_transform(i,True)
        d=t.translation-origin
        x,y,z=d.x*c+d.y*s,-d.x*s+d.y*c,d.z
        if abs(x)>1051 or abs(y)>1004:continue
        scale=t.scale3d
        def size(w,h,l):
            return max(abs(scale.x-w),abs(scale.y-h),abs(scale.z-l))<.01
        body=max(abs(x),abs(y),abs(z-587.2))<1 and size(21,20,16.156)
        roof=max(abs(x),abs(abs(y)-500),abs(z-1460))<1 and size(10.38415,21.35,.24)
        pane=size(1.2,.12,1.85) and abs(abs(y)-1002)<1 and any(abs(x+875-j*350)<1 for j in range(6)) and any(abs(z-185-j*335)<1 for j in range(4))
        if body or roof or pane:
            removed.append([x,y,z,scale.x,scale.y,scale.z])
            assert comp.remove_instance(i)
u.log('W1_MAP transient removed='+str(len(removed)))
K=u.SystemLibrary
channel=getattr(u.TraceTypeQuery,"ECC_VISIBILITY",u.TraceTypeQuery.TRACE_TYPE_QUERY1)
debug=u.DrawDebugTrace.NONE
def floor(x,y):
    h=K.line_trace_single(world,point(x,y,25),point(x,y,-150),channel,False,[],debug,True)
    return None if not h else round(h.to_tuple()[5].z,3)
profile=[(x,y,floor(x,y)) for x in (-1050,0,1050) for y in (-1050,-1000,-950,0,1000)]
for piece in ['Building','Entry']:
    mesh=u.load_asset('/Game/Pryors/Environments/Interiors/PortoW1/SM_W1_'+piece)
    assert mesh,piece
    actor=actors.spawn_actor_from_class(u.StaticMeshActor,origin,u.Rotator(yaw=yaw),True)
    assert actor,piece
    comp=actor.get_component_by_class(u.StaticMeshComponent)
    comp.set_static_mesh(mesh)
    comp.set_collision_profile_name('BlockAll')
    comp.set_collision_enabled(u.CollisionEnabled.QUERY_AND_PHYSICS)
    actor.set_actor_enable_collision(True)
    actor.set_actor_location_and_rotation(origin,u.Rotator(yaw=yaw),False,True)
    assert comp.is_query_collision_enabled()
    if piece=='Building':
        assert len(mesh.get_editor_property('body_setup').get_editor_property('agg_geom').get_editor_property('box_elems'))==99
    u.log(f'W1_MAP {piece} position={actor.get_actor_location()} bounds={actor.get_actor_bounds(False)}')
sill=[(x,y,floor(x,y)) for x in (-120,0,120) for y in [-1050,-1002,-998,-975,-946,-944,-930,-720,0,350,730] if y not in (0,350) and not (x==0 and y==730)]
checks=[]
for lane,middle,half,horizontal in [(0,-720,490,False),(-205,0,732,True),(-680,0,732,True),(504,0,190,False),(-504,0,190,False),(430,465,270,False),(-430,465,270,False),(736,615,180,True),(736,-615,180,True)]:
    for off in (-50,50):
        for sign in (-1,1):
            def at(v):
                return point(v,lane+off,107) if horizontal else point(lane+off,v,107)
            h=K.capsule_trace_single(world,at(middle-half*sign),at(middle+half*sign),40,92,channel,False,[],debug,True)
            checks.append([lane,off,sign,bool(h)])
report=dict(ground=ground,removed=removed,terrain=profile,floor=sill,lanes=checks)
(out/'transient.json').write_text(json.dumps(report,indent=2))
u.log('W1_MAP checks='+str(len(checks))+' blocked='+str([r for r in checks if r[-1]])+' sill='+str(sill))
assert all(ground['SM_RiverGround'+str(i)]['queries'] and ground['SM_RiverGround'+str(i)]['enabled'] for i in range(3))
assert all(z is not None for x,y,z in profile if y==-1050)
assert len(removed) in (0,51) and not any(r[-1] for r in checks)
assert all(z is not None and abs(z-4185.2)<3 for x,y,z in sill)
u.log('W1_MAP_PASS')


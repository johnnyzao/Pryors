"""Load PortoGaia, rehearse A1 transiently and probe both sides. Never save the level."""
import math
import unreal as u

assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Pryors/Maps/PortoGaia')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
origin=u.Vector(30099.05,-42311.95,4187.)
yaw=2.621565627
c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
def point(x,y,z):
    return u.Vector(origin.x+c*x-s*y,origin.y+s*x+c*y,origin.z+z)

found=[]
for actor in actors.get_all_level_actors():
    if not isinstance(actor,u.PryorsScenery):
        continue
    comp=actor.get_editor_property('pieces')
    mesh=comp.get_editor_property('static_mesh')
    if not mesh or mesh.get_path_name()!='/Engine/BasicShapes/Cube.Cube':
        continue
    for i in reversed(range(comp.get_instance_count())):
        t=comp.get_instance_transform(i,True)
        d=t.translation-origin
        x,y,z=d.x*c+d.y*s,-d.x*s+d.y*c,d.z
        if abs(x)>1151 or abs(y)>1004:
            continue
        def size(a,b,h):
            return max(abs(t.scale3d.x-a),abs(t.scale3d.y-b),abs(t.scale3d.z-h))<.01
        body=max(abs(x),abs(y),abs(z-408.85))<1 and size(23,20,12.941)
        roof=max(abs(x),abs(abs(y)-500),abs(z-1120.9))<1 and size(10.384,23.35,.24)
        pane=(abs(abs(y)-1002)<1 and size(1.2,.12,1.85)
              and min(abs(x+1150-(j+.5)*2300/6) for j in range(6))<1
              and min(abs(z-180.9-335*j) for j in range(3))<1)
        if body or roof or pane:
            found.append((comp,i))
u.log('A1_PROBE shell='+str(len(found)))
assert len(found) in (0,39)
for comp,i in found:
    assert comp.remove_instance(i)
args=(u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
def floor(x,y):
    hit=u.SystemLibrary.line_trace_single(world,point(x,y,65),point(x,y,-180),*args)
    assert hit,(x,y)
    return hit.to_tuple()[5].z-origin.z
for x in (1150,-1150):
    u.log('A1_PROBE terrain '+str((x,[floor(x,y) for y in (1000,167,0,-167,-1000)])))
for part in ('Hall','Ramp'):
    model=u.load_asset('/Game/Pryors/Environments/Interiors/PortoA1/SM_A1'+part)
    assert model,part
    a=actors.spawn_actor_from_object(model,origin,u.Rotator(yaw=yaw),True)
    assert a
    a.static_mesh_component.set_collision_profile_name('BlockAll')
    assert a.static_mesh_component.is_query_collision_enabled()
    u.log(f'A1_PROBE {part} triangles={model.get_num_triangles(0)}')
checks=views=0
for y in (-55,55):
    line=[(x,floor(x,y)) for x in range(1300,-551,-10)]
    u.log('A1_PROBE lane '+str((y,line[14:17],line[73:76],line[-1])))
    assert abs(line[-1][1])<.5 and abs(line[15][1]+93.63+.04*y)<1
    for (x,z),(q,w) in zip(line,line[1:]):
        assert abs(z-w)<3,(x,y,z,w)
        start,end=point(x,y,z+98),point(q,y,w+98)
        for p,r in ((start,end),(end,start)):
            hit=u.SystemLibrary.capsule_trace_single(world,p,r,40,92,*args)
            assert not hit,(x,y,hit)
            checks+=1
        if x%30==0:
            for sign in (-1,1):
                for shoulder in (-1,1):
                    for back,width,rise in ((195,62,12),(90,64,4)):
                        eye=point(x,y,z+162)
                        lens=point(x+sign*back,y+shoulder*width,z+162+rise)
                        assert not u.SystemLibrary.sphere_trace_single(world,eye,lens,14,*args),(x,y,sign,shoulder,back)
                        views+=1
for side in (-1,1):
    path=[(450,0),(450,770*side),(-240,770*side),(-240,0),(-590,0),(-590,500*side),(-954,500*side),(-954,0)]
    for p,q in zip(path,path[1:]):
        for a,b in ((p,q),(q,p)):
            assert not u.SystemLibrary.capsule_trace_single(world,point(*a,98),point(*b,98),40,92,*args),(a,b)
            checks+=1
u.log(f'A1_PROBE PASS capsules={checks} camera_spheres={views} transient=true')

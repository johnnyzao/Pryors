"""Read-only Porto level check. Spawn one transient shell and discard the world on exit."""
import unreal as u, math,json
from pathlib import Path
src=Path(__file__).resolve().parents[1]/'Assets/Environments/H1'
u.SystemLibrary.execute_console_command(None,'Editor.AsyncStaticMeshCompilation 0')
ground=[]
for layer in range(3):
    part=u.EditorAssetLibrary.load_asset('/Game/Pryors/Art/PortoGaia/River/SM_RiverGround'+str(layer))
    assert part and part.get_num_triangles(0)>0
    ground.append(part)
mesh=u.EditorAssetLibrary.load_asset('/Game/Pryors/Environments/H1/SM_H1')
assert mesh and mesh.get_num_triangles(0)>0
assert len(mesh.get_editor_property('body_setup').get_editor_property('agg_geom').get_editor_property('box_elems'))==129
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Pryors/Maps/PortoGaia')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
rot=u.Rotator(roll=0,pitch=0,yaw=-9.292)
def point(x,y,z):
    a=math.radians(-9.292)
    return u.Vector(6039.4+x*math.cos(a)-y*math.sin(a),-38703.9+x*math.sin(a)+y*math.cos(a),4492.2+z)
def hit(x,y):
    h=u.SystemLibrary.line_trace_single(world,point(x,y,80),point(x,y,-150),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
    assert h,(x,y)
    return h.to_tuple()[5].z-4492.2
fit=json.loads((src/'fit.json').read_text())
errors=[]
for x,y,z in fit['samples']:
    actual=hit(100*x,100*y)
    errors.append(abs(actual-100*z))
    if abs(actual-100*z)>1:u.log_warning(f'H1 grade mismatch {x} {y} {actual} expected {100*z}')
u.log(f'H1 GROUND samples={len(errors)} max_error_cm={max(errors)}')
actor=actors.spawn_actor_from_object(mesh,point(0,0,0),rot,True)
assert actor
try:
    for x in [-100,-80,0,80,100]:
        heights=[hit(x,y) for y in range(-560,561,10)]
        jump=max(abs(i-j) for i,j in zip(heights,heights[1:]))
        u.log(f'H1 WALK x={x} rear={heights[0]} centre={heights[56]} front={heights[-1]} max_step={jump}')
        assert jump<3 and abs(heights[56])<.2
    for x,y,X,Y in [(-80,-550,-80,550),(80,-550,80,550),(0,-65,-437,-65),(0,65,-437,65),(0,185,410,185),(0,-185,410,-185)]:
        for i,j,k,l in [(x,y,X,Y),(X,Y,x,y)]:
            h=u.SystemLibrary.capsule_trace_single(world,point(i,j,96),point(k,l,96),40,92,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
            assert not h,(i,j,k,l,h)
    for lane in (-80,80):
        for side in (-1,1):
            for back,offset,dz in [(195,62,12),(90,64,4)]:
                for direction in (-1,1):
                    for y in range(-540,541,30):
                        eye=point(lane,y,165)
                        aim=point(lane+side*offset,y-direction*back,165+dz)
                        h=u.SystemLibrary.sphere_trace_single(world,eye,aim,14,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
                        assert not h,(lane,side,back,y)
    assert max(errors)<1
    u.log('H1 PROBE PASS')
finally:
    actors.destroy_actor(actor)

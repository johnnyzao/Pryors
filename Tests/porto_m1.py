"""Trace the imported mansion in the real Porto level without saving the map."""
import math
import unreal as u
u.SystemLibrary.execute_console_command(None,'Editor.AsyncStaticMeshCompilation 0')
terrain=[u.EditorAssetLibrary.load_asset('/Game/Pryors/Art/PortoGaia/River/SM_RiverGround'+str(i)) for i in range(3)]
assert all(t and t.get_num_triangles(0)>0 for t in terrain)
mesh=u.EditorAssetLibrary.load_asset('/Game/Pryors/Environments/M1/SM_M1')
assert mesh and mesh.get_num_triangles(0)>0
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Pryors/Maps/PortoGaia')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
rot=u.Rotator(roll=0,pitch=0,yaw=.299)
a=math.radians(.299)
def point(x,y,z):
    return u.Vector(25094.4+x*math.cos(a)-y*math.sin(a),76516.9+x*math.sin(a)+y*math.cos(a),4500+z)
channel=u.TraceTypeQuery.TRACE_TYPE_QUERY1
def height(x,y,top=80,complex_hit=False):
    hit=u.SystemLibrary.line_trace_single(world,point(x,y,top),point(x,y,-150),channel,complex_hit,[],u.DrawDebugTrace.NONE,True)
    assert hit,(x,y,top)
    return hit.to_tuple()[5].z-4500
grade=[height(x,y) for x in (-1850,-125,0,125,1850) for y in (-950,-900,-875,875,900,950)]
u.log(f'M1 terrain samples={len(grade)} min={min(grade)} max={max(grade)}')
assert max(map(abs,grade))<1
actor=actors.spawn_actor_from_class(u.StaticMeshActor,point(0,0,0),rot,True)
assert actor
try:
    component=actor.static_mesh_component
    component.set_static_mesh(mesh)
    component.set_collision_profile_name('BlockAll')
    actor.set_actor_location_and_rotation(point(0,0,0),rot,False,True)
    assert len(mesh.get_editor_property('body_setup').get_editor_property('agg_geom').get_editor_property('box_elems'))==190
    for x in (-90,0,90):
        for sign in (-1,1):
            values=[height(x,y*sign) for y in range(860,941,5)]
            u.log(f'M1 threshold {x} {sign} {values}')
            assert max(abs(p-q) for p,q in zip(values,values[1:]))<1 and abs(values[0]-2)<.3
    for lane in (-60,60):
        for z in (2,362):
            for start,end in [((lane,-970 if z==2 else -790),(lane,970 if z==2 else 790)),((-1740,lane),(1740,lane))]:
                for p,q in [(start,end),(end,start)]:
                    hit=u.SystemLibrary.capsule_trace_single(world,point(*p,z+95),point(*q,z+95),40,92,channel,False,[],u.DrawDebugTrace.NONE,True)
                    assert not hit,(p,q,z,hit)
        for side in (-1,1):
            for back,offset,dz in [(195,62,12),(90,64,4)]:
                for direction in (-1,1):
                    for y in range(-960,961,30):
                        eye=point(lane,y,167)
                        aim=point(lane+side*offset,y-direction*back,167+dz)
                        hit=u.SystemLibrary.sphere_trace_single(world,eye,aim,14,channel,False,[],u.DrawDebugTrace.NONE,True)
                        assert not hit,(lane,side,back,y,direction)
        for i in range(19):
            x=165+30*i
            y=-460+lane
            expected=2+18*(i+1)
            simple=height(x,y,expected+80)
            visual=height(x,y,expected+80,True)
            u.log(f'M1 stair {i} {simple} {visual}')
            assert abs(simple-expected)<.5 and abs(visual-expected)<.5
    u.log('M1 PORTO PROBE PASS')
finally:
    actors.destroy_actor(actor)

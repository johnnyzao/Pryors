"""Read-only PortoGaia placement, slope, two-lane and shoulder probes for L1."""
import math
import unreal as u
u.SystemLibrary.execute_console_command(None,'Editor.AsyncStaticMeshCompilation 0')
for index in range(3):
    part=u.EditorAssetLibrary.load_asset('/Game/Pryors/Art/PortoGaia/River/SM_RiverGround'+str(index))
    assert part and part.get_num_triangles(0)>0
mesh=u.EditorAssetLibrary.load_asset('/Game/Pryors/Environments/PortoL1/SM_PortoL1')
assert mesh and mesh.get_num_triangles(0)>0
assert len(mesh.get_editor_property('body_setup').get_editor_property('agg_geom').get_editor_property('convex_elems'))==189
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Pryors/Maps/PortoGaia')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
rot=u.Rotator(roll=0,pitch=0,yaw=154.080)
def p(x,y,z):
    a=math.radians(154.080)
    return u.Vector(-29539.5+x*math.cos(a)-y*math.sin(a),-70905.8+x*math.sin(a)+y*math.cos(a),4502+z)
query=[u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True]
def top(x,y,start=80):
    hit=u.SystemLibrary.line_trace_single(world,p(x,y,start),p(x,y,-150),*query)
    if not hit:return -999.
    return hit.to_tuple()[5].z-4502
samples=[(x,y) for x in range(-1200,1201,50) for y in (-1000,-650,850,1000)]
samples.extend((x,y) for x in (-1200,-1000,1000,1200) for y in range(-1000,1001,50))
samples.extend((x,y+dy) for y in (-1000,-933,-810,-650,850,1000) for x in (-100,-50,0,50,100) for dy in (-25,0,25))
ground=[top(x,y) for x,y in samples]
u.log(f'L1_GROUND samples={len(ground)} range={min(ground)}..{max(ground)}')
u.log(f'L1_GROUND_MISSES {sum(z==-999 for z in ground)}')
actor=actors.spawn_actor_from_class(u.StaticMeshActor,p(0,0,0),rot,True)
assert actor
try:
    component=actor.get_component_by_class(u.StaticMeshComponent)
    component.set_static_mesh(mesh)
    component.set_collision_profile_name('BlockAll')
    actor.set_actor_enable_collision(True)
    actor.set_actor_location_and_rotation(p(0,0,0),rot,False,True)
    heights=[top(x,y,250) for x,y in [(700,-966),(700,966),(950,450),(-950,450)]]
    u.log(f'L1_AXES gate rear library bed={heights}')
    u.log(f'L1_OTHER_AXES {[top(x,y,250) for x,y in [(-700,-966),(-700,966),(950,-450),(-950,-450)]]}')
    assert heights[0]>180 and heights[1]<2 and heights[2]>190 and heights[3]<180,heights
    maximum=0
    for x in (-90,-50,0,50,90):
        z=[top(x,y) for y in range(-1050,1051,10)]
        maximum=max(maximum,max(abs(i-j) for i,j in zip(z,z[1:])))
        assert max(abs(h) for h in z[11:-11])<.5,(x,min(z),max(z))
    u.log(f'L1_THRESHOLDS maximum change per 10 cm={maximum}')
    assert maximum<1
    sweeps=0
    for side in (-1,1):
        for lane in (-50,50):
            for x,y,X,Y in [(lane,-1050,lane,1050),(0,-36+lane,485*side,-36+lane),(485*side+lane,-36,485*side+lane,370)]:
                for a,b,c,d in [(x,y,X,Y),(X,Y,x,y)]:
                    hit=u.SystemLibrary.capsule_trace_single(world,p(a,b,96),p(c,d,96),40,92,*query)
                    assert not hit,(a,b,c,d,hit)
                    sweeps+=1
    views=0
    for lane in (-50,50):
        for side in (-1,1):
            for back,offset,dz in [(195,62,12),(90,64,4)]:
                for direction in (-1,1):
                    for y in range(-1000,1001,25):
                        hit=u.SystemLibrary.sphere_trace_single(world,p(lane,y,165),p(lane+side*offset,y-direction*back,165+dz),14,*query)
                        assert not hit,(lane,y,side,back,direction)
                        views+=1
    assert max(abs(z+2) for z in ground)<1
    u.log(f'L1_PROBE PASS sweeps={sweeps} shoulder_rays={views}')
finally:
    actors.destroy_actor(actor)

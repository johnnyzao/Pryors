"""Run through the Unreal test queue. No level is saved."""
import math
import unreal as ue

mesh = ue.EditorAssetLibrary.load_asset('/Game/Pryors/Environments/PortoH2/SM_PortoH2')
assert mesh
assert ue.get_editor_subsystem(ue.LevelEditorSubsystem).load_level('/Game/Pryors/Maps/PortoGaia')
world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
angle = math.radians(14.440)
channel = ue.TraceTypeQuery.TRACE_TYPE_QUERY1
args = (channel, False, [], ue.DrawDebugTrace.NONE, True)


def point(x, y, z):
    return ue.Vector(-36799 + x*math.cos(angle) - y*math.sin(angle),
                     71169.8 + x*math.sin(angle) + y*math.cos(angle), 4502 + z)


def grade(x, y):
    hit = ue.SystemLibrary.line_trace_single(world, point(x,y,75), point(x,y,-150), *args)
    assert hit, (x, y)
    return hit.to_tuple()[5].z - 4502


samples = [(x,y) for x in range(-800,801,50) for y in (-750,-650,650,750)]
samples += [(x,y) for x in (-800,800) for y in range(-650,651,50)]
samples += [(x,s*y) for x in (-140,0,140) for s in (-1,1) for y in (500,620,640,660,700,800)]
samples += [(x,y) for x in range(-700,701,100) for y in range(-600,601,100)]
ground = [grade(x,y)+2 for x,y in samples]
ue.log(f'H2_TERRAIN n={len(samples)} min={min(ground)} max={max(ground)} relative to 4500 cm')
assert max(map(abs,ground))<1
actor = actors.spawn_actor_from_object(mesh, point(0,0,0), ue.Rotator(yaw=14.44), True)
assert actor
try:
    paths = []
    for x in (-100,-55,0,55,100):
        z = [grade(x,y) for y in range(-750,751,5)]
        jump = max(abs(a-b) for a,b in zip(z,z[1:]))
        ue.log(f'H2_TRANSITION lane={x} front={z[0]} centre={z[150]} rear={z[-1]} max_step={jump}')
        assert jump<2.1 and abs(z[150])<.2
        paths.append(((x,-750),(x,750)))
    for s in (-1,1):
        for t in (-1,1):
            for lane in (-55,55):
                y = t*360+lane
                paths.append(((0,y),(410*s,y)))
    for a,b in paths:
        for start,end in ((a,b),(b,a)):
            hit = ue.SystemLibrary.capsule_trace_single(world,point(*start,96),point(*end,96),40,92,*args)
            assert not hit, (start,end,hit)
    n = 0
    for lane in (-55,55):
        for side in (-1,1):
            for back,offset,dz in ((195,62,12),(90,64,4)):
                for direction in (-1,1):
                    for y in range(-720,721,30):
                        eye = point(lane,y,165)
                        target = point(lane+side*offset,y-direction*back,165+dz)
                        hit = ue.SystemLibrary.sphere_trace_single(world,eye,target,14,*args)
                        assert not hit, (lane,side,back,y,hit)
                        n += 1
    ue.log(f'H2_PROBE PASS paths={2*len(paths)} camera={n}')
finally:
    actors.destroy_actor(actor)

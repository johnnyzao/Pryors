"""Run with -ExecutePythonScript. The only map save is the Porto16 trial."""
from pathlib import Path
import importlib.util
import sys
import unreal as u

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('guindais_installer',Path(__file__).resolve().parents[1]/'Tools/porto16.py')
wall = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wall)

SRC = '/Game/Pryors/Maps/PortoGaia'
DST = '/Game/Pryors/Maps/Porto16/PortoGaia'
ARGS = (u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
point = wall.point


def load(path):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(path)
    return u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()


def routes(world):
    floors = []
    tracks = [[(x,y) for x in range(-14,15)] for y in (-3.15,4.,6.5,9.)]
    tracks += [[(x,y) for y in range(-3,5)] for x in (-14.,14.)]
    for track in tracks:
        previous = None
        for x,y in track:
            floor = u.SystemLibrary.line_trace_single(world,point(x,y,6),point(x,y,-6),*ARGS)
            assert floor,(x,y)
            z = floor.to_tuple()[4].z
            floors.append(round(z,1))
            p = point(x,y,(z+128)/100-37.5)
            if previous is not None:
                hit = u.SystemLibrary.capsule_trace_single(world,previous,p,42,96,*ARGS)
                assert not hit,(x,y,hit.to_tuple())
            previous = p
    u.log(f'PORTO16 routes PASS {len(floors)} samples, floor range {min(floors)} to {max(floors)} cm')
    return floors


def verify(world):
    actors = [a for a in wall.ACT.get_all_level_actors() if a.actor_has_tag(wall.TAG)]
    assert len(actors)==1
    comp = actors[0].static_mesh_component
    assert comp.is_query_collision_enabled()
    mesh = comp.static_mesh
    assert mesh==wall.LIB.load_asset(wall.MESH)
    assert all(comp.get_material(i) for i in range(2))
    counts = [mesh.get_num_triangles(i) for i in range(3)]
    assert counts[0]>counts[1]>counts[2]>0,counts
    for x,depth in [(-11,1.94),(11,1.94),(.3,1.06)]:
        for side in (-1,1):
            hit = u.SystemLibrary.line_trace_single(world,point(x,side*3,3.8),point(x,0,3.8),*ARGS)
            assert hit and (hit.to_tuple()[4]-point(x,side*depth,3.8)).length()<2,(x,side,hit)
    for station in range(-12,13):
        x = station+.13
        depth = 1.94 if abs(x)>9.06 else 1.06
        for side in (-1,1):
            y = side*(depth+.15)
            floor = u.SystemLibrary.line_trace_single(world,point(x,y,5),point(x,y,-4),*ARGS)
            assert floor,(x,y)
            z = floor.to_tuple()[4].z/100-37.5+.09
            hit = u.SystemLibrary.line_trace_single(world,point(x,y,z),point(x,0,z),*ARGS)
            assert hit and (hit.to_tuple()[4]-point(x,side*depth,z)).length()<2,(x,y,z,hit)
    for i in range(12):
        x = -8.305+i*1.51-.3765
        hit = u.SystemLibrary.line_trace_single(world,point(x,-.25,14),point(x,-.25,3),*ARGS)
        assert hit and abs(hit.to_tuple()[4].z-point(x,-.25,6.331+i*.18).z)<2,(i,hit)
    u.log('PORTO16 faces and walk PASS')


def check_loaded(world):
    """Read-only check for the joint review after the central map reload."""
    verify(world)
    floors = routes(world)
    u.log('PORTO16 JOINT PASS')
    return floors


if __name__=='__main__':
    u.SystemLibrary.execute_console_command(None,'Editor.AsyncStaticMeshCompilation 0')
    world = load(SRC)
    baseline = routes(world)
    wall.build()
    assert u.EditorLoadingAndSavingUtils.save_map(world,DST)
    world = load(DST)
    assert '/Porto16/' in world.get_path_name()
    wall.install()
    wall.install()
    assert u.EditorLoadingAndSavingUtils.save_map(world,DST)
    world = load(DST)
    verify(world)
    assert routes(world)==baseline
    u.log('PORTO16 RELOAD PASS')

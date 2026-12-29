"""Install the approved Santa Catarina chestnut cart after street surfaces."""
import math
import os
from pathlib import Path
import runpy
import unreal as ue

TAG = "Porto32"
MESH = "/Game/Pryors/Environments/Interiors/ChestnutCart/SM_ChestnutCart"
YAW = math.atan2(-5, 70.5)
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
TRACE = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], ue.DrawDebugTrace.NONE, False)


def import_models():
    if ue.EditorAssetLibrary.does_asset_exist(MESH):
        mesh = ue.EditorAssetLibrary.load_asset(MESH)
        if mesh and ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem).get_lod_count(mesh) == 3:
            return
    root = Path(__file__).resolve().parents[1]
    previous = os.environ.get("PRYORS_PROP")
    try:
        os.environ["PRYORS_PROP"] = str(root / "Assets/Environments/Porto/ChestnutCart/final")
        runpy.run_path(str(root / ".agents/skills/pryors-decor/scripts/import_prop.py"))
    finally:
        if previous is None:
            os.environ.pop("PRYORS_PROP", None)
        else:
            os.environ["PRYORS_PROP"] = previous


def point(front, side, height):
    c, s = math.cos(YAW), math.sin(YAW)
    return ue.Vector(22623 + front*c - side*s, -61000 + front*s + side*c, height)


def owned():
    return [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)]


def floor(world, x, y):
    hit = ue.SystemLibrary.line_trace_single(world, point(x,y,4560), point(x,y,4440), *TRACE)
    assert hit, (x, y)
    return hit.to_tuple()[5].z


def place():
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    mesh = ue.EditorAssetLibrary.load_asset(MESH)
    assert mesh and world and "Porto" in world.get_path_name()
    for actor in owned():
        assert ACTORS.destroy_actor(actor)
    heights = [floor(world,x,y) for x in (-30,30) for y in (-80,80)]
    assert max(heights)-min(heights) < 2, heights
    z = sum(heights)/len(heights)
    actor = ACTORS.spawn_actor_from_class(ue.StaticMeshActor, point(0,0,z), ue.Rotator(yaw=math.degrees(YAW)))
    actor.set_actor_label("Porto32_ChestnutCart")
    actor.set_editor_property("tags", [ue.Name(TAG), ue.Name("FozWorld")])
    component = actor.static_mesh_component
    component.set_static_mesh(mesh)
    component.set_collision_profile_name("BlockAll")
    ACTORS.select_nothing()
    ue.log(f"PORTO32 heights={heights} pivot={actor.get_actor_location()}")
    return len(owned())


def verify(world):
    actor, = owned()
    comp = actor.static_mesh_component
    assert comp.is_query_collision_enabled() and comp.static_mesh == ue.EditorAssetLibrary.load_asset(MESH)
    assert [comp.static_mesh.get_num_triangles(i) for i in range(3)] == [2330,1158,266]
    z = actor.get_actor_location().z
    assert (actor.get_actor_location()-point(0,0,z)).length() < 1 and abs(z-4500)<60
    trace = ue.SystemLibrary.capsule_trace_single
    for x in (140, 195, 250, 295, -145):
        for y in (-240,0,240):
            assert abs(floor(world,x,y)-z)<20
        hit = trace(world, point(x,-260,z+110), point(x,260,z+110),42,96,*TRACE)
        assert not hit, (x, hit.to_tuple())
    for side in (-180,180):
        assert not trace(world,point(-145,side,z+110),point(295,side,z+110),42,96,*TRACE)
    for side in (-65,0,65):
        hit = trace(world,point(145,side,z+103),point(0,side,z+103),42,96,*TRACE)
        assert hit and abs(hit.to_tuple()[5].z-z)<100, side
    ue.log("PORTO32 PASS 3 LODs, counter blocking, front aisle, rear and ends clear")

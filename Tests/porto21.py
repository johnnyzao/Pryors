"""Unreal Python commandlet test. Never save the shared level."""
import os
from pathlib import Path
import sys
import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Tools"))
import porto_21_maria_pia as bridge

EDITOR = ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
MAP = "/Game/Pryors/Maps/PortoGaia"
TEST = "/Game/Pryors/Maps/Porto21/PortoGaia"
ARGS = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], ue.DrawDebugTrace.NONE, True)


def point(x, y, z):
    return ue.Vector(x * 100, y * 100, z * 100)


def validate():
    world = EDITOR.get_editor_world()
    actors = [a for a in bridge.ACTORS.get_all_level_actors() if a.actor_has_tag(bridge.TAG)]
    assert len(actors) == 1
    actor = actors[0]
    assert actor.static_mesh_component.is_query_collision_enabled()
    center, extent = actor.get_actor_bounds(False)
    ue.log(f"PORTO21 center={center} extent={extent}")
    assert abs(center.x - 55500) + extent.x <= 900.1
    assert abs(center.y) + extent.y <= 16700.1
    trace = ue.SystemLibrary.line_trace_single
    for y in (-130, -70, 0, 70, 130):
        hit = trace(world, point(555, y, 48), point(555, y, 43), *ARGS)
        assert hit and abs(hit.to_tuple()[5].z - 4500) < 40, y
    for y, z in ((-188, 5.2), (188, 5.2), (0, 3), (0, 12)):
        for offset in (-1.6, 0, 1.6):
            start = point(542, y + offset, z)
            end = point(568, y + offset, z)
            hit = ue.SystemLibrary.capsule_trace_single(world, start, end, 42, 96, *ARGS)
            assert not hit, (y, offset, hit.to_tuple())
        if y:
            for x in (546, 555, 564):
                floor = trace(world, point(x, y, 6), point(x, y, 3), *ARGS)
                assert floor and abs(floor.to_tuple()[5].z - 400) < 30, (x, y)
    ue.log("PORTO21_CLEARANCE_PASS")


def dry_run():
    """Run on the coordinator's loaded world. The caller owns all map saves."""
    others = {a.get_name() for a in bridge.ACTORS.get_all_level_actors()
              if not a.actor_has_tag(bridge.TAG)}
    bridge.place()
    bridge.place()
    assert others == {a.get_name() for a in bridge.ACTORS.get_all_level_actors()
                      if not a.actor_has_tag(bridge.TAG)}
    validate()
    bridge.ACTORS.select_nothing()
    ue.log("PORTO21_DRY_PASS")


if __name__ == "__main__":
    bridge.import_bridge()
    editor = ue.EditorLoadingAndSavingUtils
    world = editor.load_map(MAP)
    assert world
    stage = os.getenv("PORTO21_STAGE") == "1"
    if stage:
        assert editor.save_map(world, TEST)
        assert editor.load_map(TEST)
    dry_run()
    if stage:
        assert editor.save_map(EDITOR.get_editor_world(), TEST)
        assert editor.load_map(TEST)
        validate()
        ue.log("PORTO21_NATIVE_PASS")

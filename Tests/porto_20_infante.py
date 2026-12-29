"""Queued Unreal Python commandlet. Save only a private Porto trial level."""
import importlib.util
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('infante', root / 'Tools/porto_20_infante.py')
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)
editor = u.EditorLoadingAndSavingUtils
assert bridge.import_mesh(), 'Use -ExecutePythonScript to stage the span'
world = editor.load_map(bridge.LEVEL)
assert world and editor.save_map(world, bridge.TRIAL)
world = editor.load_map(bridge.TRIAL)
bridge.install(low=False)
bridge.install(low=False)
assert editor.save_map(world, bridge.TRIAL)
world = editor.load_map(bridge.TRIAL)
group = [a for a in bridge.actors.get_all_level_actors() if a.actor_has_tag(bridge.TAG)]
assert len(group) == 3, group
query = u.TraceTypeQuery.TRACE_TYPE_QUERY1
draw = u.DrawDebugTrace.NONE


def line(a, b):
    return u.SystemLibrary.line_trace_single(world, u.Vector(*a), u.Vector(*b),
                                            query, False, [], draw, True)


for offset in (-835, -525, -175, 175, 525, 835):
    x = 40000 + offset
    floor = 4515 if abs(offset) > 700 else 4500
    for y in range(-14600, 14601, 200):
        assert line((x, y, floor+3), (x, y, floor-3)), (x, y, floor)
    if floor == 4515:
        hit = u.SystemLibrary.capsule_trace_single(world, u.Vector(x, -14600, floor+95),
              u.Vector(x, 14600, floor+95), 42, 90, query, False, [], draw, True)
    else:
        hit = u.SystemLibrary.box_trace_single(world, u.Vector(x, -14400, floor+110),
              u.Vector(x, 14400, floor+110), u.Vector(110, 250, 105),
              u.Rotator(), query, False, [], draw, True)
    assert not hit, (offset, hit)
    for side in (-1, 1):
        assert line((x, side*14600, 4580), (x, side*14900, 4580)), (x, side)
for side in (-1, 1):
    for y in range(-14500, 14501, 500):
        assert line((40000+side*900, y, 4590), (40000+side*1050, y, 4590)), (side, y)
    assert not u.SystemLibrary.box_trace_single(world, u.Vector(38500, side*16973, 610),
        u.Vector(41500, side*16973, 610), u.Vector(100, 105, 195),
        u.Rotator(), query, False, [], draw, True), side
assert not u.SystemLibrary.box_trace_single(world, u.Vector(37000, 0, 900),
    u.Vector(43000, 0, 900), u.Vector(350, 3500, 850),
    u.Rotator(), query, False, [], draw, True)
u.log('PORTO20 PASS 882 floor samples, four lanes, two walks, guards, ends, quays and river')

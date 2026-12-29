"""Replace only the scenery shell of lot 476. The coordinator owns the shared save."""
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / 'Assets/Maps/PortoGaia/River'
sys.dont_write_bytecode = True
sys.path.insert(0, str(RIVER / 'Facades'))
import facades

SRC = '/Game/Pryors/Maps/PortoGaia'
DST = '/Game/Pryors/Maps/Porto05/PortoGaia'
MESH = '/Game/Pryors/Environments/SaoBento/SM_SaoBento'
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
LOT = json.loads((RIVER / 'layout.json').read_text(encoding='utf8'))['buildings'][476]
A, B, C = LOT['p'][:3]
assert A == [-188.442, -597.383] and C == [-157.379, -623.077]
assert LOT['kind'] == 'scenery' and LOT['base'] == LOT['low'] == 45
ANGLE = math.atan2(B[1]-A[1], B[0]-A[0])
X, Y = [(p+q)*50 for p,q in zip(A,C)]


def point(x, y, z):
    c, s = math.cos(ANGLE), math.sin(ANGLE)
    return ue.Vector(X+c*x-s*y, Y+s*x+c*y, 4500+z)


def inventory():
    expected = defaultdict(list)
    for name, row in facades.parts(476, LOT):
        expected['Street', name].append(tuple(t*100 for t in row[:3]))
    expected['Porto', 'sand'].append((X, Y, 5147.5))
    for sign in (-1, 1):
        p = point(0, sign*500, 1460)
        expected['Porto', 'terracotta'].append((p.x, p.y, p.z))
        count = int(math.dist(A, B)/3.5)
        for j in range(count):
            for floor in range(4):
                p = point(((j+.5)/count-.5)*3500, sign*1002, 185+335*floor)
                expected['Porto', 'shade'].append((p.x, p.y, p.z))
    found = defaultdict(list)
    counts = Counter()
    for actor in ACTORS.get_all_level_actors():
        if not isinstance(actor, ue.PryorsScenery):
            continue
        fields = actor.get_actor_label().split()
        key = tuple(fields[:2])
        if len(fields) != 4 or key not in expected:
            continue
        comp = actor.get_editor_property('pieces')
        for i in range(comp.get_instance_count()):
            p = comp.get_instance_transform(i, world_space=True).translation
            if abs(p.x-X) > 2050 or abs(p.y-Y) > 1450:
                continue
            if any(math.dist((p.x,p.y,p.z), q) < 1 for q in expected[key]):
                found[actor].append(i)
                counts[key] += 1
    ue.log(f'PORTO05 inventory {counts}')
    for family in ('Street', 'Porto'):
        seen = {k:v for k,v in counts.items() if k[0] == family}
        target = {k:len(v) for k,v in expected.items() if k[0] == family}
        if family == 'Porto' and ('Porto','shade') not in seen:
            target.pop(('Porto','shade'))
        assert not seen or seen == target, (seen, target)
    return found


def owned():
    return [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag('Porto05')]


def place():
    mesh = ue.EditorAssetLibrary.load_asset(MESH)
    assert isinstance(mesh, ue.StaticMesh)
    bounds = mesh.get_bounding_box()
    for axis, limit in [('x',1750), ('y',1000)]:
        assert -limit <= getattr(bounds.min,axis) < getattr(bounds.max,axis) <= limit
    previous = owned()
    batches = inventory()
    assert len(previous) <= 1
    assert previous or any(a.get_actor_label().startswith('Porto sand ') for a in batches)
    if previous:
        assert ACTORS.destroy_actors(previous)
    for actor, indices in batches.items():
        comp = actor.get_editor_property('pieces')
        actor.modify()
        comp.modify()
        for i in reversed(indices):
            assert comp.remove_instance(i)
    station = ACTORS.spawn_actor_from_class(ue.StaticMeshActor, point(0,0,0),
                                            ue.Rotator(yaw=math.degrees(ANGLE)))
    station.set_actor_label('Porto05_SaoBento')
    station.set_editor_property('tags', [ue.Name('Porto05'), ue.Name('FozWorld')])
    station.static_mesh_component.set_static_mesh(mesh)
    station.static_mesh_component.set_collision_profile_name('BlockAll')
    ACTORS.select_nothing()
    return len(owned())


def verify(world):
    actors = owned()
    assert len(actors) == 1 and not inventory()
    mesh = actors[0].static_mesh_component.static_mesh
    assert mesh == ue.EditorAssetLibrary.load_asset(MESH)
    assert all(mesh.get_material(i) for i in range(len(mesh.get_editor_property('static_materials'))))
    args = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], ue.DrawDebugTrace.NONE, False)
    trace = ue.SystemLibrary.line_trace_single
    for x in range(-1600, 1601, 100):
        hit = trace(world, point(x,1120,150), point(x,1120,-100), *args)
        assert hit and abs(hit.to_tuple()[5].z-4500) < 25, (x,hit)
    for y in (1080, 1180):
        hit = ue.SystemLibrary.capsule_trace_single(world, point(-1700,y,120),
                                                    point(1700,y,120), 42,96,*args)
        assert not hit, (y,hit.to_tuple())
    for x in (-760, 0, 219, 760):
        hit = ue.SystemLibrary.capsule_trace_single(world, point(x,1150,115),
                                                    point(x,730,115), 42,96,*args)
        assert not hit, (x,hit.to_tuple())
        for y in (730,850,970):
            hit = trace(world, point(x,y,120), point(x,y,-100), *args)
            assert hit and abs(hit.to_tuple()[5].z-4500) < 25, (x,y,hit)
    for x in (-1400, 0, 219, 1400):
        hit = trace(world, point(x,1150,150), point(x,0,150), *args)
        assert hit and hit.to_tuple()[5].z > 4600, x
        expected = point(x, 780 if abs(x)>1000 else 645, 150)
        assert math.dist(hit.to_tuple()[5].to_tuple(), expected.to_tuple()) < 4, (x,hit)
        ue.log(f'PORTO05 barrier {x} {hit.to_tuple()[5]}')
    ue.log('PORTO05 PASS 45 ground samples, four approaches, two pavement sweeps and four facade barriers')


def stage():
    editor = ue.EditorLoadingAndSavingUtils
    world = editor.load_map(SRC)
    assert world and inventory()
    assert editor.save_map(world, DST)
    world = editor.load_map(DST)
    assert world.get_path_name().startswith(DST+'.')
    assert place() == place() == 1
    assert editor.save_map(world, DST)
    verify(editor.load_map(DST))


if __name__ == '__main__':
    stage()

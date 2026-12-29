"""Replace only the scenery shell of lot 236. The coordinator owns the shared save."""
import json
import math
import os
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
MESH = '/Game/Pryors/Environments/Clerigos/SM_Clerigos'
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
LOT = json.loads((RIVER / 'layout.json').read_text(encoding='utf8'))['buildings'][236]
A, B, C = LOT['p'][:3]
assert A == [-360.391, -626.618] and C == [-334.306, -599.35]
assert LOT['kind'] == 'scenery' and LOT['base'] == LOT['low'] == 45
ANGLE = math.atan2(B[1]-A[1], B[0]-A[0])
X, Y = [(p+q)*50 for p,q in zip(A,C)]


def point(x, y, z):
    c, s = math.cos(ANGLE), math.sin(ANGLE)
    return ue.Vector(X+c*x-s*y, Y+s*x+c*y, 4500+z)


def inventory():
    expected = defaultdict(list)
    for name, row in facades.parts(236, LOT):
        expected['Street', name].append(tuple(t*100 for t in row[:3]))
    expected['Porto', 'sand'].append((X, Y, 5147.5))
    for sign in (-1, 1):
        p = point(0, sign*500, 1460)
        expected['Porto', 'terracotta'].append((p.x, p.y, p.z))
        count = int(math.dist(A, B)/3.5)
        for j in range(count):
            for floor in range(4):
                p = point(((j+.5)/count-.5)*3200, sign*1002, 185+335*floor)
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
            if abs(p.x-X) > 2050 or abs(p.y-Y) > 2050:
                continue
            if any(math.dist((p.x,p.y,p.z), q) < 1 for q in expected[key]):
                found[actor].append(i)
                counts[key] += 1
    ue.log(f'PORTO03 inventory {counts}')
    for family in ('Street', 'Porto'):
        seen = {k:v for k,v in counts.items() if k[0] == family}
        target = {k:len(v) for k,v in expected.items() if k[0] == family}
        if family == 'Porto' and ('Porto','shade') not in seen:
            target.pop(('Porto','shade'))
        assert not seen or seen == target, (seen, target)
    return found


def owned():
    return [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag('Porto03')]


def import_model():
    import runpy
    if not ue.EditorAssetLibrary.does_asset_exist(MESH):
        runpy.run_path(str(ROOT / 'Assets/Environments/Clerigos/import_unreal.py'), run_name='__main__')


def place():
    import_model()
    mesh = ue.EditorAssetLibrary.load_asset(MESH)
    assert isinstance(mesh, ue.StaticMesh)
    bounds = mesh.get_bounding_box()
    for axis, limit in [('x',1600), ('y',1000)]:
        assert -limit <= getattr(bounds.min,axis) < getattr(bounds.max,axis) <= limit
    previous = owned()
    batches = inventory()
    assert len(previous) <= 1
    reserved = json.loads((RIVER / 'game.json').read_text(encoding='utf8'))['reserved']
    assert previous or 236 in reserved or any(a.get_actor_label().startswith('Porto sand ') for a in batches)
    if previous and not batches and previous[0].static_mesh_component.static_mesh == mesh:
        return 1
    if previous:
        assert ACTORS.destroy_actors(previous)
    for actor, indices in batches.items():
        comp = actor.get_editor_property('pieces')
        actor.modify()
        comp.modify()
        for i in reversed(indices):
            assert comp.remove_instance(i)
    landmark = ACTORS.spawn_actor_from_class(ue.StaticMeshActor, point(0,0,0),
                                            ue.Rotator(yaw=math.degrees(ANGLE)))
    landmark.set_actor_label('Porto03_Clerigos')
    landmark.set_editor_property('tags', [ue.Name('Porto03'), ue.Name('FozWorld')])
    landmark.static_mesh_component.set_static_mesh(mesh)
    landmark.static_mesh_component.set_collision_profile_name('BlockAll')
    ACTORS.select_nothing()
    return len(owned())


def verify(world=None):
    world = world or ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    actors = owned()
    assert len(actors) == 1 and not inventory()
    mesh = actors[0].static_mesh_component.static_mesh
    assert mesh == ue.EditorAssetLibrary.load_asset(MESH)
    assert all(mesh.get_material(i) for i in range(len(mesh.get_editor_property('static_materials'))))
    args = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], ue.DrawDebugTrace.NONE, False)
    trace = ue.SystemLibrary.line_trace_single
    assert math.dist(actors[0].get_actor_location().to_tuple(),point(0,0,0).to_tuple()) < 1
    for y in (-855,855):
        hit = ue.SystemLibrary.capsule_trace_single(world, point(-1480,y,112),
                                                    point(1480,y,112),42,96,*args)
        assert not hit, (y,hit)
        for x in range(-1400,1401,200):
            hit = trace(world,point(x,y,120),point(x,y,-100),*args)
            assert hit and abs(hit.to_tuple()[5].z-4500)<25, (x,y,hit)
    for x in (-1190,-310,672):
        hit = trace(world,point(x,855,150),point(x,0,150),*args)
        assert hit and hit.to_tuple()[5].z>4600, x
    for i in range(8):
        x=1301+32*i
        hit=trace(world,point(x,0,240),point(x,0,-20),*args)
        assert hit and abs(hit.to_tuple()[5].z-(4628-16*i))<2, i
    ue.log('PORTO03 PASS two paths, 30 ground samples, three walls, eight steps')


if (os.getenv('PORTO_BATCH_OUT') and not os.getenv('PORTO_BATCH_SAVE')
        and '3' in (os.getenv('PORTO_BATCH_IDS','') + ',' + os.getenv('PORTO_BATCH_EXTRA','')).split(',')):
    # The combined trial prepares its selected modules before opening the level.
    import_model()

if __name__ == '__main__':
    world = ue.EditorLoadingAndSavingUtils.load_map(SRC)
    assert world and place()==1 and place()==1
    verify(world)

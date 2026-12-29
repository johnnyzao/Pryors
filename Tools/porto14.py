"""Install the chapel on Porto scenery lot 357. Only the isolated test saves."""
from collections import Counter, defaultdict
import json
import math
import os
from pathlib import Path
import runpy
import sys

import unreal as u

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / 'Assets/Maps/PortoGaia/River'
sys.dont_write_bytecode = True
sys.path.insert(0, str(RIVER / 'Facades'))
import facades

SOURCE = '/Game/Pryors/Maps/PortoGaia'
STAGE = '/Game/Pryors/Maps/Porto14/PortoGaia'
MESH = '/Game/Pryors/Environments/Porto14/SM_Chapel'
ACT = u.get_editor_subsystem(u.EditorActorSubsystem)
LOT = json.loads((RIVER / 'layout.json').read_text(encoding='utf8'))['buildings'][357]
A, B, C = LOT['p'][:3]
assert A == [244.334, -680.435] and C == [269.72, -657.207]
assert LOT['kind'] == 'scenery' and LOT['base'] == 45 and not LOT['accessible']
ANGLE = math.atan2(B[1]-A[1], B[0]-A[0])


def point(x, y, z):
    """Centimetres from the chapel pivot, 1 m front and 60 cm side setback."""
    c, s = math.cos(ANGLE), math.sin(ANGLE)
    x, y = x-50, y+340
    return u.Vector(50*(A[0]+C[0])+c*x-s*y, 50*(A[1]+C[1])+s*x+c*y, 4500+z)


def inventory():
    expected = defaultdict(list)
    for key, row in facades.parts(357, LOT):
        expected[key].append(tuple(t*100 for t in row[:3]))
    found = defaultdict(list)
    counts = Counter()
    centre = point(50, -340, 0)
    roofs = [point(50, y-340, 0) for y in (-500, 500)]
    for actor in ACT.get_all_level_actors():
        if not isinstance(actor, u.PryorsScenery):
            continue
        fields = actor.get_actor_label().split()
        street = actor.actor_has_tag('PortoStreetV3')
        if len(fields) != 4 or fields[0] != ('Street' if street else 'Porto'):
            continue
        key = fields[1]
        if key not in (expected if street else ('salmon', 'terracotta')):
            continue
        comp = actor.get_editor_property('pieces')
        for i in range(comp.get_instance_count()):
            p = comp.get_instance_transform(i, world_space=True).translation
            if abs(p.x-centre.x) > 1450 or abs(p.y-centre.y) > 1750:
                continue
            if street:
                match = any(math.dist((p.x,p.y,p.z), q) < 0.5 for q in expected[key])
            else:
                match = any(math.hypot(p.x-q.x,p.y-q.y) < 1 for q in
                            (roofs if key == 'terracotta' else [centre]))
            if match:
                found[actor].append(i)
                counts[key] += 1
    u.log(f'PORTO14 inventory {counts}')
    shell = Counter(salmon=1, terracotta=2)
    full = shell + Counter({k:len(v) for k,v in expected.items()})
    if counts and counts not in (shell, full):
        raise RuntimeError(f'Incomplete scenery on lot 357, expected {full} or {shell}')
    return found


TRACE = (u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], u.DrawDebugTrace.NONE, False)


def survey(world, check=False):
    for x,y in [(-1450,-600),(-1450,0),(-1450,760),(-1150,760),(0,760),(1200,760)]:
        hit = u.SystemLibrary.line_trace_single(world,point(x,y,180),point(x,y,-400),*TRACE)
        u.log(f'PORTO14 ground {x},{y} {hit.to_tuple()[4] if hit else None}')
        if check:
            assert hit and abs(hit.to_tuple()[4].z-4500) < 24, (x,y,hit)


def load(path):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(path)
    return u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()


def owned():
    return [actor for actor in ACT.get_all_level_actors() if actor.actor_has_tag('Porto14')]


def install():
    """Run before the V3 pass. Do not write to the caller's level package."""
    mesh = u.EditorAssetLibrary.load_asset(MESH)
    if not mesh:
        raise RuntimeError(f'Missing chapel mesh {MESH}')
    batches = inventory()
    previous = owned()
    if not batches and not previous:
        raise RuntimeError('No matching scenery or previous chapel on lot 357')
    if previous:
        assert ACT.destroy_actors(previous)
    for actor, indices in batches.items():
        comp = actor.get_editor_property('pieces')
        actor.modify()
        comp.modify()
        for i in reversed(indices):
            assert comp.remove_instance(i)
    chapel = ACT.spawn_actor_from_class(u.StaticMeshActor,point(0,0,0),
                                        u.Rotator(yaw=math.degrees(ANGLE)))
    chapel.set_actor_label('Porto14_Chapel')
    chapel.set_editor_property('tags',[u.Name('Porto14')])
    comp = chapel.static_mesh_component
    comp.set_static_mesh(mesh)
    comp.set_collision_profile_name('BlockAll')
    ACT.select_nothing()
    u.log(f'PORTO14 installed {chapel.get_actor_bounds(False)}')
    return chapel


place = install


def verify(world):
    assert not inventory()
    chapel, = owned()
    comp = chapel.static_mesh_component
    assert comp.static_mesh == u.EditorAssetLibrary.load_asset(MESH)
    assert all(comp.get_material(i) for i in range(comp.get_num_materials()))
    for start,end in [((-1450,-600),(-1450,760)),((-1450,760),(1300,760))]:
        hit = u.SystemLibrary.capsule_trace_single(world,point(*start,125),
                                                  point(*end,125),42,96,*TRACE)
        assert not hit, (start,end,hit.to_tuple())
    for start,end in [((-1450,0),(-1050,0)),((0,760),(0,400)),((1000,760),(1000,400))]:
        hit = u.SystemLibrary.line_trace_single(world,point(*start,125),point(*end,125),*TRACE)
        assert hit and comp in hit.to_tuple(), (start,hit)
    for y in (-423.5,155.5):
        hit = u.SystemLibrary.line_trace_single(world,point(-1277,y,90),point(-1277,y,-40),*TRACE)
        assert hit and comp in hit.to_tuple() and abs(hit.to_tuple()[4].z-4515) < 2, (y,hit)
    survey(world, check=True)
    u.log('PORTO14 PASS shell replacement, reload, two paths and facade contact')


if __name__ == '__main__':
    mode = os.getenv('PORTO14_MODE', 'inspect')
    if mode == 'verify':
        verify(load(STAGE))
    else:
        world = load(SOURCE)
        survey(world)
        assert inventory()
        if mode == 'stage' and u.EditorAssetLibrary.does_asset_exist(STAGE) and (
                ROOT / 'output/porto14/staged.txt').exists():
            verify(load(STAGE))
        elif mode == 'stage' or (mode == 'survey' and u.get_editor_subsystem(u.StaticMeshEditorSubsystem)):
            if not u.EditorAssetLibrary.does_asset_exist(MESH):
                runpy.run_path(str(ROOT / 'Assets/Environments/Porto14/import_chapel.py'))
                assert u.EditorAssetLibrary.does_asset_exist(MESH)
                report = ROOT / 'output/porto14/import-ok.txt'
                report.parent.mkdir(parents=True, exist_ok=True)
                report.write_text(MESH, encoding='utf8')
            save = u.EditorLoadingAndSavingUtils.save_map
            assert save(world,STAGE)
            world = load(STAGE)
            assert '/Porto14/' in world.get_path_name()
            install()
            install()
            assert save(world,STAGE)
            verify(load(STAGE))
            (ROOT / 'output/porto14/staged.txt').write_text(STAGE, encoding='utf8')

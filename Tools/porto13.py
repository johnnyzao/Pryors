"""Carmo, lot 237. place() never saves the caller's world."""
import json
import math
import os
from pathlib import Path
import sys
from collections import Counter, defaultdict
import unreal as u

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / 'Assets/Maps/PortoGaia/River'
sys.dont_write_bytecode = True
sys.path.insert(0, str(RIVER / 'Facades'))
sys.path.insert(0, str(ROOT / 'Tools'))
import facades

LOT = json.loads((RIVER / 'layout.json').read_text(encoding='utf8'))['buildings'][237]
A, B, C = LOT['p'][:3]
ANGLE = math.atan2(B[1]-A[1], B[0]-A[0])
ACT = u.get_editor_subsystem(u.EditorActorSubsystem)
SRC = '/Game/Pryors/Maps/PortoGaia'
DST = '/Game/Pryors/Maps/Porto13/PortoGaia'
MESH = '/Game/Pryors/Maps/PortoGaia/Carmo/SM_Carmo'


def point(x, y, z):
    c, s = math.cos(ANGLE), math.sin(ANGLE)
    return u.Vector(50*(A[0]+C[0])+c*x-s*y, 50*(A[1]+C[1])+s*x+c*y, LOT['base']*100+z)


def inventory():
    expected = defaultdict(list)
    for name, row in facades.parts(237, LOT):
        expected[name].append(tuple(t*100 for t in row[:3]))
    found = defaultdict(list)
    counts = Counter()
    for actor in ACT.get_all_level_actors():
        if not isinstance(actor, u.PryorsScenery):
            continue
        fields = actor.get_actor_label().split()
        street = actor.actor_has_tag('PortoStreetV3')
        if len(fields)!=4 or fields[0]!=('Street' if street else 'Porto'):
            continue
        name = fields[1]
        if name not in (expected if street else ('salmon','terracotta')):
            continue
        comp = actor.get_editor_property('pieces')
        for i in range(comp.get_instance_count()):
            p = comp.get_instance_transform(i,world_space=True).translation
            if abs(p.x+31420)>1750 or abs(p.y+59587)>1250:
                continue
            if street:
                match = any(math.dist((p.x,p.y,p.z),q)<.3 for q in expected[name])
            else:
                match = any(math.hypot(p.x-q.x,p.y-q.y)<1 for q in
                            [point(0,y,0) for y in ((0,) if name=='salmon' else (-500,500))])
            if match:
                found[actor].append(i)
                counts[name]+=1
    target = Counter({k:len(v) for k,v in expected.items()})
    u.log(f'CARMO inventory {counts} V3={target}')
    if counts:
        assert counts['terracotta']==2 and counts['salmon']==1
        counts.subtract(terracotta=2,salmon=1)
        assert not +counts or +counts==target
    return found


def survey(world):
    for x,y in [(-1650,0),(-1650,920),(-1450,1100),(0,1100),(1500,1100)]:
        hit = u.SystemLibrary.line_trace_single(world,point(x,y,150),point(x,y,-250),
            u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
        u.log(f'CARMO ground {x},{y} {hit.to_tuple()[4] if hit else None}')


def place():
    mesh = u.EditorAssetLibrary.load_asset(MESH)
    assert mesh and len(mesh.get_editor_property('body_setup').get_editor_property('agg_geom').get_editor_property('box_elems'))==8
    batches = inventory()
    previous = [a for a in ACT.get_all_level_actors() if a.actor_has_tag('Porto13')]
    assert batches or any(a.get_actor_label()=='Porto13_Church' for a in previous)
    if previous:
        assert ACT.destroy_actors(previous)
    for actor, indices in batches.items():
        comp = actor.get_editor_property('pieces')
        actor.modify()
        comp.modify()
        for i in reversed(indices):
            assert comp.remove_instance(i)

    def spawn(cls, label, x, y, z):
        actor = ACT.spawn_actor_from_class(cls, point(x,y,z), u.Rotator(yaw=math.degrees(ANGLE)))
        actor.set_actor_label('Porto13_'+label)
        actor.set_editor_property('tags',[u.Name('Porto13')])
        return actor

    church = spawn(u.StaticMeshActor,'Church',0,0,0)
    church.static_mesh_component.set_static_mesh(mesh)
    church.static_mesh_component.set_collision_profile_name('BlockAll')
    spawn(u.TargetPoint,'CarmoPanel',0,1000,90)

    ACT.select_nothing()
    u.log(f'CARMO placed {church.get_actor_bounds(False)}')
    return church


install = place


def verify(world):
    assert not inventory()
    owned = [a.get_actor_label() for a in ACT.get_all_level_actors() if a.actor_has_tag('Porto13')]
    assert sorted(owned)==['Porto13_CarmoPanel','Porto13_Church'], owned
    args = (u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
    for a,b in [((-1700,0),(-1700,1180)),((-1700,1180),(1550,1180))]:
        hit = u.SystemLibrary.capsule_trace_single(world,point(*a,125),point(*b,125),42,96,*args)
        assert not hit, (a,b,hit.to_tuple())
    for x,y,z in [(-1500,0,15),(-1450,0,30),(-1390,0,45)]:
        hit = u.SystemLibrary.line_trace_single(world,point(x,y,100),point(x,y,-80),*args)
        u.log(f'CARMO tread {x} {hit.to_tuple() if hit else None}')
        assert hit and abs(hit.to_tuple()[5].z-point(x,y,z).z)<2, (x,hit)
    for a,b in [((-1600,0),(-1200,0)),((0,1200),(0,800))]:
        assert u.SystemLibrary.line_trace_single(world,point(*a,120),point(*b,120),*args)
    u.log('CARMO routes steps barriers PASS')


def load_level(path):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(path)
    return u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()


if __name__ == '__main__':
    u.SystemLibrary.execute_console_command(None,'Editor.AsyncStaticMeshCompilation 0')
    editor = u.EditorLoadingAndSavingUtils
    refresh = os.getenv('CARMO_STAGE')=='refresh' and u.EditorAssetLibrary.does_asset_exist(DST)
    world = load_level(DST if refresh else SRC)
    assert world
    survey(world)
    if os.getenv('CARMO_STAGE')=='verify':
        verify(load_level(DST))
    elif os.getenv('CARMO_STAGE'):
        import import_carmo
        import_carmo.run()
        if not refresh:
            assert editor.save_map(world,DST)
        world = load_level(DST)
        assert world and '/Porto13/' in world.get_path_name()
        place()
        place()
        import porto_30_panel
        if u.EditorAssetLibrary.does_asset_exist(porto_30_panel.PANEL):
            porto_30_panel.install()
        assert editor.save_map(world,DST)
        verify(load_level(DST))
    else:
        assert inventory()

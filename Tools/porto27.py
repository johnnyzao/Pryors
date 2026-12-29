"""Replace only lot 253 after V3. Central calls place() on its loaded level."""
from collections import Counter, defaultdict
import json
import math
import os
from pathlib import Path
import sys

import unreal as u

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / 'Assets/Maps/PortoGaia/River'
sys.path.insert(0, str(RIVER / 'Facades'))
sys.dont_write_bytecode = True
import facades

LOT = json.loads((RIVER / 'layout.json').read_text(encoding='utf8'))['buildings'][253]
A, B, C = LOT['p'][:3]
YAW = math.atan2(A[1]-B[1], A[0]-B[0])
SRC = '/Game/Pryors/Maps/PortoGaia'
DEST = '/Game/Pryors/Maps/Porto27/PortoGaia'
TAG = 'Porto27'
ACTORS = u.get_editor_subsystem(u.EditorActorSubsystem)
LEVELS = u.get_editor_subsystem(u.LevelEditorSubsystem)


def point(x, y, z):
    c, s = math.cos(YAW), math.sin(YAW)
    return u.Vector(50*(A[0]+B[0])+c*x-s*y, 50*(A[1]+B[1])+s*x+c*y,
                    LOT['base']*100+z)


def inventory():
    expected = defaultdict(list)
    for name, params in facades.parts(253, LOT):
        expected[name].append(tuple(t*100 for t in params[:3]))
    found = defaultdict(list)
    counts = Counter()
    for actor in ACTORS.get_all_level_actors():
        if not isinstance(actor, u.PryorsScenery):
            continue
        fields = actor.get_actor_label().split()
        street = actor.actor_has_tag('PortoStreetV3')
        if len(fields) != 4 or fields[0] != ('Street' if street else 'Porto'):
            continue
        name = fields[1]
        if name not in (expected if street else ('oat', 'terracotta')):
            continue
        comp = actor.get_editor_property('pieces')
        for i in range(comp.get_instance_count()):
            pos = comp.get_instance_transform(i, world_space=True).translation
            if abs(pos.x+28046)>1600 or abs(pos.y+53634)>1600:
                continue
            if street:
                match = any(math.dist((pos.x,pos.y,pos.z), p)<0.2 for p in expected[name])
            else:
                match = any(math.dist((pos.x,pos.y), (p.x,p.y))<1 for p in
                            ([point(0,1000,0)] if name=='oat' else [point(0,y,0) for y in (500,1500)]))
            if match:
                found[actor].append(i)
                counts[name] += 1
    target = Counter({name:len(items) for name,items in expected.items()})
    target.update(oat=1, terracotta=2)
    u.log(f'PORTO27 found={counts} expected={target}')
    if counts and counts != target:
        raise RuntimeError('Lot 253 is incomplete or changed')
    return found


def owned():
    return [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)]


def spawn(cls, name, x, y, z, yaw=0):
    a = ACTORS.spawn_actor_from_class(cls, point(x,y,z), u.Rotator(yaw=math.degrees(YAW)+yaw))
    a.set_actor_label(TAG+'_'+name)
    a.set_editor_property('tags', [u.Name(TAG),u.Name('FozWorld')])
    return a


def place():
    """Operate in memory only. Refuse partial shells and missing dependencies."""
    rows = json.loads((RIVER.parent/'Porto27/placements.json').read_text())
    rows.insert(0, ('/Game/Pryors/Maps/Porto27/SM_Porto27_Tavern',0,0,0,0,1,1,1,True))
    meshes = {r[0]:u.EditorAssetLibrary.load_asset(r[0]) for r in rows}
    assert all(isinstance(m,u.StaticMesh) for m in meshes.values()), meshes
    previous = owned()
    batches = inventory()
    assert batches or any(a.get_actor_label()=='Porto27_Tavern' for a in previous)
    if previous:
        assert ACTORS.destroy_actors(previous)
    for actor, indices in batches.items():
        comp = actor.get_editor_property('pieces')
        actor.modify()
        comp.modify()
        for i in reversed(indices):
            assert comp.remove_instance(i)
    shell = spawn(u.StaticMeshActor,'Tavern',0,0,0)
    shell.static_mesh_component.set_static_mesh(meshes[rows[0][0]])
    shell.static_mesh_component.set_collision_profile_name('BlockAll')
    groups = defaultdict(list)
    for path,x,y,z,yaw,sx,sy,sz,solid in rows[1:]:
        groups[path,solid].append(u.Transform(location=u.Vector(x,y,z),
                                  rotation=u.Rotator(yaw=yaw),scale=u.Vector(sx,sy,sz)))
    for (path,solid), transforms in groups.items():
        a = spawn(u.PryorsScenery,path.split('/')[-1],0,0,0)
        c = a.get_editor_property('pieces')
        c.set_static_mesh(meshes[path])
        # Solid furniture has simple boxes in the building's BodySetup.
        # Keep the existing shared meshes and their collision profiles untouched.
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        c.set_cull_distances(3500,4500)
        c.add_instances(transforms,False,False,False)
        assert c.get_instance_count()==len(transforms)
        u.log(f'PORTO27 {path} instances={len(transforms)} solid={solid}')
    for x in (-645,-215):
        for y in (323,707):
            light = spawn(u.PointLight,f'Pendant_{x}_{y}',x,y,232).get_component_by_class(u.PointLightComponent)
            light.set_mobility(u.ComponentMobility.MOVABLE)
            light.set_cast_shadows(False)
            light.set_editor_property('intensity_units',u.LightUnits.LUMENS)
            light.set_intensity(420)
            light.set_attenuation_radius(460)
            light.set_editor_property('use_temperature',True)
            light.set_temperature(3600)
    ACTORS.select_nothing()
    assert len(owned()) == len(groups)+5
    return len(groups)+5


def verify(world):
    assert not inventory()
    actors = owned()
    shell, = [a for a in actors if a.get_actor_label()=='Porto27_Tavern']
    assert len([a for a in actors if isinstance(a,u.PointLight)])==4
    expected = Counter(r[0].split('/')[-1] for r in json.loads(
        (RIVER.parent/'Porto27/placements.json').read_text()))
    actual = {a.get_actor_label()[len(TAG)+1:]:a.get_editor_property('pieces').get_instance_count()
              for a in actors if isinstance(a,u.PryorsScenery)}
    assert actual==expected and len(actors)==len(actual)+5, actual
    trace = u.SystemLibrary
    args = (u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
    for x in (-460,-420,-380):
        hit = trace.capsule_trace_single(world,point(x,-120,105),point(x,740,105),42,96,*args)
        if hit:
            raise RuntimeError(f'Obstructed route at {x}: {hit.to_tuple()}')
    for y in (-100,60,180,360,540,720):
        hit = trace.line_trace_single(world,point(-420,y,60),point(-420,y,-60),*args)
        assert hit, y
        height = hit.to_tuple()[4].z - LOT['base']*100
        u.log(f'PORTO27 floor y={y} height={height}')
        assert -12 < height < 12
    for x,y in [(-420,900),(-840,-100)]:
        hit = trace.line_trace_single(world,point(x,400,80),point(x,y,80),*args)
        assert hit and shell.static_mesh_component in hit.to_tuple(), (x,y)
    for x,y in [(-718,293),(-125,516),(-647,759)]:
        hit = trace.line_trace_single(world,point(x,y,140),point(x,y,15),*args)
        assert hit and shell.static_mesh_component in hit.to_tuple(), (x,y)
    u.log('PORTO27 route and barriers PASS')


if __name__ == '__main__':
    mode = os.environ.get('PORTO27_MODE','survey')
    editor = u.EditorLoadingAndSavingUtils
    world = editor.load_map(DEST if mode=='verify' else SRC)
    assert world
    if mode=='survey':
        assert inventory()
    elif mode=='stage':
        assert editor.save_map(world,DEST)
        world = editor.load_map(DEST)
        count = place()
        assert place()==count
        assert editor.save_map(world,DEST)
        u.log(f'PORTO27 staged {count}')
        verify(editor.load_map(DEST))
    elif mode=='verify':
        verify(world)

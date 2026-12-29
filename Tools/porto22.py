"""Install Casa da Musica in lot 241. Only the coordinator saves PortoGaia."""
from collections import Counter, defaultdict
import json
import math
import os
from pathlib import Path
import sys

import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / 'Assets/Maps/PortoGaia/River'
sys.dont_write_bytecode = True
sys.path.insert(0, str(RIVER / 'Facades'))
import facades

LOT = json.loads((RIVER / 'layout.json').read_text(encoding='utf8'))['buildings'][241]
A, B, C = LOT['p'][:3]
assert LOT['kind'] == 'scenery' and A == [-263.738, -669.04] and C == [-286.695, -696.843]
ANGLE = math.atan2(B[1]-C[1], B[0]-C[0])
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
MESH = '/Game/Pryors/Art/PortoGaia/CasaDaMusica/SM_CasaDaMusica'
TAG = 'Porto22'
# IsTwin checks the map name suffix to enable Porto's gameplay population.
COPY = '/Game/Developers/Porto22_PortoGaia'


def point(x, y, z):
    c, s = math.cos(ANGLE), math.sin(ANGLE)
    return ue.Vector(50*(A[0]+C[0])+c*x-s*y, 50*(A[1]+C[1])+s*x+c*y, LOT['base']*100+z)


def inventory():
    """Match only the original instances, including the optional legacy shutters."""
    expected = defaultdict(list)
    for name, params in facades.parts(241, LOT):
        expected[name].append(tuple(t*100 for t in params[:3]))
    legacy = {'sand': [point(0, 0, 480)], 'terracotta': [point(x, 0, 1125) for x in (-500, 500)],
              'shade': [point(x, y, 185+335*k) for x in (-1002, 1002)
                        for y in range(-1312, 1314, 375) for k in range(3)]}
    found = defaultdict(list)
    counts = Counter()
    for actor in ACTORS.get_all_level_actors():
        if not isinstance(actor, ue.PryorsScenery):
            continue
        fields = actor.get_actor_label().split()
        street = actor.actor_has_tag('PortoStreetV3')
        if len(fields) != 4 or fields[0] != ('Street' if street else 'Porto'):
            continue
        name = fields[1]
        if name not in (expected if street else legacy):
            continue
        comp = actor.get_editor_property('pieces')
        for i in range(comp.get_instance_count()):
            p = comp.get_instance_transform(i, world_space=True).translation
            if abs(p.x+27522)>2100 or abs(p.y+68294)>2100:
                continue
            targets = expected[name] if street else [(v.x,v.y,v.z) for v in legacy[name]]
            if any(math.dist((p.x,p.y,p.z), q) < 1 for q in targets):
                counts[name] += 1
                found[actor].append(i)
    ue.log(f'PORTO22 inventory {counts}')
    for group in (expected, legacy):
        complete = Counter({name:len(items) for name,items in group.items()})
        actual = Counter({name:counts[name] for name in group})
        if +actual and actual != complete:
            raise RuntimeError(f'Incomplete lot 241 group {actual} vs {complete}')
    return found


def owned():
    return [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)]


def place():
    mesh = ue.EditorAssetLibrary.load_asset(MESH)
    assert isinstance(mesh, ue.StaticMesh)
    bounds = mesh.get_bounding_box()
    for axis, limit in [('x',1000), ('y',1500)]:
        assert -limit <= getattr(bounds.min,axis) < getattr(bounds.max,axis) <= limit
    old = owned()
    assert len(old) <= 1
    for actor, indices in inventory().items():
        comp = actor.get_editor_property('pieces')
        actor.modify()
        comp.modify()
        for i in reversed(indices):
            assert comp.remove_instance(i)
    actor = old[0] if old else ACTORS.spawn_actor_from_class(
        ue.StaticMeshActor, point(0,0,0), ue.Rotator(yaw=math.degrees(ANGLE)))
    actor.set_actor_label('Porto22_CasaDaMusica')
    actor.set_editor_property('tags', [TAG, 'FozWorld'])
    comp = actor.static_mesh_component
    comp.set_static_mesh(mesh)
    comp.set_collision_profile_name('BlockAll')
    ACTORS.select_nothing()
    return 1


def verify():
    assert not inventory()
    actor, = owned()
    assert actor.static_mesh_component.static_mesh == ue.EditorAssetLibrary.load_asset(MESH)
    world = actor.get_world()
    args = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],ue.DrawDebugTrace.NONE,False)
    for x,y in [(0,-1550),(1100,-1300),(1100,0),(1100,1250)]:
        hit = ue.SystemLibrary.line_trace_single(world,point(x,y,80),point(x,y,-65),*args)
        assert hit and abs(hit.to_tuple()[4].z-4500)<30, (x,y)
    for a,b in [((1100,1250),(1100,-1600)),((1100,-1600),(0,-1600))]:
        hit = ue.SystemLibrary.capsule_trace_single(world,point(*a,125),point(*b,125),42,96,*args)
        assert not hit, (a,b,hit.to_tuple() if hit else '')
    hit = ue.SystemLibrary.line_trace_single(world,point(1150,0,300),point(0,0,300),*args)
    assert hit and actor.static_mesh_component in hit.to_tuple(), hit.to_tuple() if hit else 'missing wall'
    heights = []
    for y in range(-1250,-679,20):
        floor = ue.SystemLibrary.line_trace_single(world,point(0,y,245),point(0,y,-40),*args)
        assert floor, y
        h = floor.to_tuple()[4].z - 4500
        if heights:
            assert -3 <= h-heights[-1] <= 25, (y,h,heights[-1])
        heights.append(h)
        clear = ue.SystemLibrary.capsule_trace_single(world,point(0,y,h+125),point(0,y,h+126),40,92,*args)
        assert not clear, (y,clear.to_tuple() if clear else '')
    ue.log(f'PORTO22 stair profile {heights}')
    assert abs(heights[-1]-heights[0]-186)<20
    ue.log('PORTO22 PASS pavement, approach, wall and replacement')


if __name__ == '__main__':
    editor = ue.EditorLoadingAndSavingUtils
    world = editor.load_map('/Game/Pryors/Maps/PortoGaia')
    assert world
    if os.environ.get('PORTO22_STAGE') == '1':
        assert editor.save_map(world,COPY)
        world = editor.load_map(COPY)
        assert world and COPY in world.get_path_name()
        place()
        place()
        assert editor.save_map(world,COPY)
        assert editor.load_map(COPY)
        verify()
    else:
        inventory()
        for x,y in [(0,-1550),(1100,0),(1100,-1300),(0,0)]:
            hit = ue.SystemLibrary.line_trace_single(world,point(x,y,80),point(x,y,-100),
                ue.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],ue.DrawDebugTrace.NONE,False)
            ue.log(f'PORTO22 floor {x},{y} {hit.to_tuple()[4] if hit else None}')

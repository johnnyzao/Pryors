"""Serra do Pilar, Gaia lot 295. The central installer owns the map save."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import sys

import unreal as u

RIVER = Path(__file__).resolve().parents[1] / 'Assets/Maps/PortoGaia/River'
sys.dont_write_bytecode = True
sys.path.insert(0, str(RIVER / 'Facades'))
import facades

LOT = json.loads((RIVER / 'layout.json').read_text(encoding='utf8'))['buildings'][295]
assert LOT['p'][:3] == [[221.436,303.3],[179.436,303.3],[179.436,330.3]]
TAG = 'Porto02'
MESH = '/Game/Pryors/Environments/SerraPilar/SM_SerraPilar'
ACT = u.get_editor_subsystem(u.EditorActorSubsystem)
TRACE = (u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], u.DrawDebugTrace.NONE, True)


def point(x, y, z):
    return u.Vector(20043.6+x, 31680+y, 3292.8+z)


def inventory():
    # Match the generated positions, including trims beyond the parcel edges.
    expected = defaultdict(list)
    for name, params in facades.parts(295, LOT):
        expected[name].append(tuple(t*100 for t in params[:3]))
    found = defaultdict(list)
    counts = Counter()
    for actor in ACT.get_all_level_actors():
        if not isinstance(actor, u.PryorsScenery):
            continue
        fields = actor.get_actor_label().split()
        street = actor.actor_has_tag('PortoStreetV3')
        if len(fields) != 4 or fields[0] != ('Street' if street else 'Porto'):
            continue
        key = fields[1]
        if key not in (expected if street else ('ivory', 'terracotta', 'shade')):
            continue
        comp = actor.get_editor_property('pieces')
        for i in range(comp.get_instance_count()):
            p = comp.get_instance_transform(i, world_space=True).translation
            x, y = p.x-20043.6, p.y-31680
            if abs(x)>2250 or abs(y)>1500:
                continue
            if street:
                if not any(math.dist((p.x,p.y,p.z), q)<1 for q in expected[key]):
                    continue
            elif key == 'shade':
                # The V3 builder counts the hidden panes against surviving bodies.
                if abs(abs(y)-1352.7)>1 or not any(abs(x-175-350*j)<1 for j in range(-6,6)):
                    continue
                if not any(abs(p.z-3477.8-335*j)<1 for j in range(3)):
                    continue
            elif abs(x)>1 or abs(abs(y)-(675 if key=='terracotta' else 0))>1:
                continue
            counts[key] += 1
            found[actor].append(i)
    for group in (Counter(ivory=1, terracotta=2, shade=72), Counter({k:len(v) for k,v in expected.items()})):
        if counts & group and any(counts[k]!=v for k,v in group.items()):
            raise RuntimeError(f'Incomplete original lot 295: {counts}')
    u.log(f'PORTO02 original lot {counts}')
    return found


def owned():
    return [a for a in ACT.get_all_level_actors() if a.actor_has_tag(TAG)]


def place():
    mesh, cube, granite = [u.EditorAssetLibrary.load_asset(path) for path in
        (MESH, '/Engine/BasicShapes/Cube', '/Game/Pryors/Art/Town/PortoV3/M_PortoGranite')]
    assert mesh and cube and granite
    bounds = mesh.get_bounding_box()
    u.log(f'PORTO02 bounds {bounds.min} {bounds.max}')
    assert all(abs(v.x)<2100 and abs(v.y)<1350 for v in (bounds.min,bounds.max))
    batches = inventory()
    old = owned()
    assert batches or old, 'Missing lot 295'
    if old:
        assert ACT.destroy_actors(old)
    for actor, indices in batches.items():
        comp = actor.get_editor_property('pieces')
        actor.modify()
        comp.modify()
        for i in reversed(indices):
            assert comp.remove_instance(i)

    def spawn(name, asset, pos, yaw=0):
        a = ACT.spawn_actor_from_class(u.StaticMeshActor, pos, u.Rotator(yaw=yaw))
        a.set_actor_label(TAG+'_'+name)
        a.set_editor_property('tags', [TAG, 'FozWorld'])
        c = a.static_mesh_component
        c.set_static_mesh(asset)
        c.set_collision_profile_name('BlockAll')
        return a

    church = spawn('SerraPilar', mesh, point(0,0,0), 180)
    for i in range(church.static_mesh_component.get_num_materials()):
        if mesh.get_material(i).get_name() == 'M_PJ_Limestone':
            church.static_mesh_component.set_material(i, u.EditorAssetLibrary.load_asset(
                '/Game/Pryors/Environments/PurpleJeweller/Building/M_PJ_Plaster'))
    def stone(name, x, y, width, depth, top):
        bottom = -690
        a = spawn(name, cube, point(x,y,(bottom+top)/2))
        a.set_actor_scale3d(u.Vector(width/100, depth/100, (top-bottom)/100))
        a.static_mesh_component.set_material(0,granite)

    stone('Terrace',0,-68,4160,2544,0)
    for i in range(4):
        stone(f'Step{i}',800,1222+36*i,520,36,-17*(i+1))
    ACT.select_nothing()


def verify(world):
    u.SystemLibrary.execute_console_command(world,'AssetCompilingManager.FinishAllCompilation')
    assert len(owned())==6 and not inventory()
    for a in owned():
        c = a.static_mesh_component
        assert c.is_query_collision_enabled()
        assert all(c.get_material(i) for i in range(c.get_num_materials()))
        origin, half = a.get_actor_bounds(False)
        assert abs(origin.x-20043.6)+half.x<=2100 and abs(origin.y-31680)+half.y<=1350
    for x in (675,800,925):
        h = u.SystemLibrary.line_trace_single(world,point(x,1360,80),point(x,1360,-180),*TRACE)
        assert h
        drop = 3292.8-h.to_tuple()[4].z
        u.log(f'PORTO02 step x={x} drop={drop}')
        assert abs(drop-68)<24
        for i in range(4):
            y = 1222+36*i
            hit = u.SystemLibrary.line_trace_single(world,point(x,y,60),point(x,y,-150),*TRACE)
            assert hit and abs(hit.to_tuple()[4].z-(3292.8-17*(i+1)))<1
        assert not u.SystemLibrary.capsule_trace_single(world,point(x,1380,52),point(x,1180,129),36,88,*TRACE)
    assert u.SystemLibrary.capsule_trace_single(world,point(800,1200,105),point(800,400,105),36,88,*TRACE)
    for y in (-1160, 1170):
        assert not u.SystemLibrary.capsule_trace_single(
            world,point(-1940,y,105),point(1940,y,105),36,88,*TRACE)
    for x in (-1500,0,1500):
        assert u.SystemLibrary.capsule_trace_single(
            world,point(x,-1160,105),point(x,-1350,105),36,88,*TRACE)
    u.log('PORTO02 verified')

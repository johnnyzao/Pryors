"""Place the Porto window displays in a loaded level. The caller owns the save."""
from collections import Counter, defaultdict
import gzip
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAG = 'PortoShopFronts'
PLAN = HERE / 'fronts.json.gz'
INTERIOR = '/Game/Pryors/Environments/Interiors/'
MARKET = INTERIOR + 'CornerMarket/'
FOZ = '/Game/Pryors/Art/Foz/'
IRON = '/Game/Pryors/Environments/PortoBridge/M_Bridge_Iron'
FRAME = 'CanopyFrame'
DISPLAYS = json.loads((HERE.parents[2] / 'Environments/CornerMarket/Displays/manifest.json')
                      .read_bytes())['pieces']
SIZES = {'ShopShelf': (48, 110, 182), 'Bookcase': (34, 94, 195),
         'WoodCrate': (90, 115, 90),
         **{k[3:]: v['size_cm'] for k, v in DISPLAYS.items() if v['boxes']}}
SHOP = (11, 38, 74.3, 110.7, 147.1)
BOOKS = (10, 44.5, 79, 113.5, 148)


def sites():
    return json.loads(gzip.decompress(PLAN.read_bytes()))


def mesh(key):
    if key == FRAME:
        return '/Engine/BasicShapes/Cube'
    if key.startswith('Awning'):
        return FOZ + 'SM_Street_' + key
    if key.startswith('Books'):
        return '/Game/Pryors/Art/Town/SM_Room_' + key
    return (MARKET if key.startswith('Market') else INTERIOR) + 'SM_' + key


def position(site, forward, across, z):
    # Fixtures look along local +X. The V3 bay and the canopy look along +Y.
    a = math.radians(site['yaw'])
    c, s = math.cos(a), math.sin(a)
    x, y = site['wall'][:2]
    return x+c*forward-s*across, y+s*forward+c*across, z


def furniture(site):
    trade = site['kind']
    if trade == 'Produce':
        front = 'MarketFruit'
    elif trade == 'Juice' and site['plinth'] and not site.get('compact'):
        front = 'MarketCooler'
    elif trade == 'Groceries' and site['plinth'] and not site.get('compact'):
        front = 'MarketBay'
    else:
        front = 'MarketWindow'
    side = 'Bookcase' if trade == 'Books' else 'ShopShelf'
    if trade in ('Produce', 'Juice') and not site['plinth'] and site['lot'] % 3:
        side = 'WoodCrate'
    depth = 81 if site['plinth'] else 89 + site['lot'] % 5 - 2
    return [(front, depth, 0), (side, 67 if side == 'WoodCrate' else 41, -172*site['hand'])]


def stock(trade, key, seed):
    """Local contacts in centimetres. Leave a few gaps in the back rows."""
    if key == 'Bookcase':
        for i, z in enumerate(BOOKS):
            yield 'Books' + str((seed+i) % 4), 0, 0, z
    elif key == 'WoodCrate':
        for j in range(2):
            yield 'MarketRow' + str((seed+j) % 4), -15+j*34, 0, 89.5
    elif key == 'ShopShelf':
        for i, z in enumerate(SHOP):
            if trade == 'Wine':
                bottle = ('Whisky', 'Rum', 'Wine', 'Gin', 'Rum')[i]
                for j in range(6):
                    yield 'ShelfGoods_' + bottle, 10-(j % 2)*3, (j-2.5)*16, z
            elif trade in ('Juice', 'Coffee') and i in (0, 2, 4):
                goods = ('Orange', 'Water') if trade == 'Juice' else ('Tea', 'Coffee')
                for j in range(6):
                    # The 23.5 cm milk carton clears the 24 cm bottom opening.
                    item = 'Milk' if trade == 'Juice' and i == 0 else goods[(j//3+i//2) % 2]
                    yield 'MarketGoods_' + item, 12, (j-2.5)*16, z
            else:
                # The bottom board has only 24 cm of headroom.
                row = 1+seed % 3 if i == 0 else (seed+i) % 4
                yield 'MarketRow' + str(row), 0, 0, z
    elif trade == 'Books':
        for i in range(4):
            yield 'Books' + str((seed+i) % 4), 3, 47 if i % 2 else -47, 60 if i < 2 else 100
    else:
        families = {
            'Produce': ('Apple', 'Pear', 'Tangerine', 'Cabbage'),
            'Wine': ('Red', 'Wine', 'Whisky', 'Rum'),
            'Coffee': ('Coffee', 'Tea', 'Coffee', 'Oats'),
            'Groceries': ('Beans', 'Pasta', 'Rice', 'Oil'),
            'Juice': ('Orange', 'Water', 'Milk', 'Orange'),
        }
        goods = families[trade]
        for i, (x, y, z) in enumerate(DISPLAYS['SM_'+key]['slots_cm']):
            if trade == 'Produce':
                index = (i % 9)//3 + seed
            else:
                if x < 0 and (seed+i) % 5 == 0:
                    continue
                index = (i % 8)//2 + i//16 + seed
            item = goods[index % len(goods)]
            prefix = 'ShelfGoods_' if trade == 'Wine' and item != 'Red' else 'MarketGoods_'
            yield prefix+item, x, y, z


def canopy(site):
    # Foz has a two-sided sloping roof and a vertical hem, but open ends.
    # Keep the original rear attachment. A shallower fall exposes the
    # underside to the foot camera and lifts the hem above the brackets.
    angle, mid = site['yaw'], -54*site['hand']
    sx, sy, sz = 1.03, .90, .38
    rear = max(site['floor']) + 264 if site['plinth'] else site['wall'][2] + 284
    height = rear + 57*(.90-sz)
    colour = (site['lot']//3 + (site['hand'] == 1)) % 3
    yield 'Awning'+str(colour), *position(site, -1, mid, height), angle-90, sx, sy, sz
    reach, fall = 152*sy, 48*sz
    width = 357*sx
    # Steel edge sections cap the 6 cm source gap. Neither their upper
    # nor lower faces share a plane with the cloth. Both braces meet the
    # beam within its thickness and start 1 cm inside the supporting wall.
    for sign in (-1, 1):
        y = mid + sign*width/2
        yield (FRAME, *position(site, reach/2-1, y, height+30*sz), angle,
               math.hypot(reach-.7, fall*(reach-.7)/reach)/100, .034, .043,
               -math.degrees(math.atan2(fall, reach)))
        run = reach*.82
        joint = height + 54*sz - fall*.82 - 1
        yield (FRAME, *position(site, run/2-1, y, joint-17), angle,
               math.hypot(run, 34)/100, .025, .025, math.degrees(math.atan2(34, run)))
    # The short face of this bar stays behind the single-sided front hem.
    yield FRAME, *position(site, reach-3.7, mid, height+.4), angle, .041, width/100, .034, 0


def pieces(site):
    angle, seed = site['yaw'], site['lot']
    yield from canopy(site)
    for (key, depth, offset), floor in zip(furniture(site), site['floor']):
        yield key, *position(site, depth, offset, floor), angle, 1, 1, 1
        for item, x, y, z in stock(site['kind'], key, seed):
            yield item, *position(site, depth+x, offset+y, floor+z), angle, 1, 1, 1


def batches(rows):
    groups = defaultdict(list)
    for site in rows:
        for key, *pose in pieces(site):
            groups[key, site['bank']].append(pose)
    return groups


def stop(key):
    return 9600 if key == FRAME or key.startswith('Awning') else 7200 if key in SIZES else 3600


def check_space(world, site, ignored):
    import unreal as ue
    lib = ue.SystemLibrary
    trace = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, ignored, ue.DrawDebugTrace.NONE, False)

    def at(x, y, z):
        return ue.Vector(*position(site, x, y, z))

    def ground(x, y, z):
        hit = lib.line_trace_single(world, ue.Vector(x, y, z+42), ue.Vector(x, y, z-42), *trace)
        if hit:
            return hit.to_tuple()[5].z - z

    for (key, u, v), z in zip(furniture(site), site['floor']):
        depth, width, _ = SIZES[key]
        for dx in (-depth/2, depth/2):
            for dy in (-width/2, width/2):
                delta = ground(*position(site, u+dx, v+dy, z))
                if delta is None or not -1 <= delta <= 5.5:
                    return 'floor'
    z = min(site['floor'])
    mid = -54*site['hand']
    # Sweep from just above the paving to the canopy, clear of the host wall.
    if lib.box_trace_single(world, at(78, mid, z+26), at(78, mid, z+325),
                            ue.Vector(68, 187, 14), ue.Rotator(yaw=site['yaw']), *trace):
        return 'existing'
    # Both wall brackets must have backing in the current level.
    for end in (-103, 103):
        if not lib.line_trace_single(world, at(22, mid+end, z+241), at(-20, mid+end, z+241), *trace):
            return 'wall'
    prior = None
    for x, y, h in site['walk']:
        delta = ground(x, y, h)
        if delta is None or abs(delta) > 10:
            return 'paving'
        point = ue.Vector(x, y, h+delta+108)
        if prior is not None and lib.capsule_trace_single(world, prior, point, 42, 94, *trace):
            return 'passage'
        prior = point


def owned(world):
    import unreal as ue
    editor = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    assert world == ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name().endswith('PortoGaia')
    return editor, [a for a in editor.get_all_level_actors() if a.actor_has_tag(TAG)]


def place(world):
    import unreal as ue
    editor, old = owned(world)
    accepted = []
    rejected = {}
    for site in sites():
        reason = check_space(world, site, old)
        if reason:
            rejected[site['lot']] = reason
        else:
            accepted.append(site)
    ue.log(f'{TAG} excluded {rejected}')
    assert {s['bank'] for s in accepted} == {'Ribeira', 'Gaia'}, rejected
    groups = batches(accepted)
    assets = {k: ue.EditorAssetLibrary.load_asset(mesh(k)) for k, _ in groups}
    assert all(assets.values()), [k for k, v in assets.items() if not v]
    iron = ue.EditorAssetLibrary.load_asset(IRON)
    assert iron, IRON
    if old:
        assert editor.destroy_actors(old)
    for (key, bank), rows in sorted(groups.items()):
        actor = editor.spawn_actor_from_class(ue.PryorsScenery, ue.Vector(), ue.Rotator())
        actor.set_actor_label(f'{TAG} {key} {bank}')
        tags = ['FozWorld', TAG]
        if key.startswith('Awning'):
            tags.extend(f'FrontLot{s["lot"]}' for s in accepted
                        if s['bank'] == bank and next(pieces(s))[0] == key)
        actor.set_editor_property('tags', tags)
        c = actor.get_editor_property('pieces')
        c.set_static_mesh(assets[key])
        if key == FRAME:
            c.set_material(0, iron)
        c.set_cast_shadow(key in SIZES or key.startswith('Awning'))
        if key in SIZES:
            actor.set_actor_enable_collision(True)
            c.set_collision_profile_name('BlockAll')
            c.set_collision_enabled(ue.CollisionEnabled.QUERY_AND_PHYSICS)
        else:
            c.set_collision_profile_name('NoCollision')
        c.set_cull_distances(int(.8*stop(key)), stop(key))
        transforms = [ue.Transform(location=ue.Vector(x, y, z),
                                   rotation=ue.Rotator(yaw=a, pitch=pitch[0] if pitch else 0),
                                   scale=ue.Vector(w, d, h)) for x, y, z, a, w, d, h, *pitch in rows]
        c.add_instances(transforms, False, False, False)
    editor.select_nothing()
    return verify(world)


def verify(world):
    import unreal as ue
    _, actors = owned(world)
    lots = [int(str(tag).removeprefix('FrontLot')) for a in actors
            for tag in a.get_editor_property('tags') if str(tag).startswith('FrontLot')]
    rows = [s for s in sites() if s['lot'] in lots]
    assert len(rows) == len(lots) > 0
    assert {s['bank'] for s in rows} == {'Ribeira', 'Gaia'}
    required = batches(rows)
    counts = Counter()
    for actor in actors:
        _, key, bank = actor.get_actor_label().split()
        poses = required.pop((key, bank))
        c = actor.get_editor_property('pieces')
        assert c.get_instance_count() == len(poses), key
        assert c.get_editor_property('static_mesh').get_path_name().split('.')[0] == mesh(key), key
        if key == FRAME:
            assert c.get_material(0).get_path_name().split('.')[0] == IRON
        assert c.get_num_materials() and all(c.get_materials()), key
        assert bool(c.is_query_collision_enabled()) == (key in SIZES), key
        assert bool(c.get_editor_property('cast_shadow')) == (key in SIZES or key.startswith('Awning'))
        assert c.get_editor_property('instance_end_cull_distance') == stop(key)
        for j, p in enumerate(poses):
            t = c.get_instance_transform(j, world_space=True)
            assert math.dist(t.translation.to_tuple(), p[:3]) < .12, (key, j)
            assert abs(math.remainder(t.rotation.rotator().yaw-p[3], 360)) < .025, (key, j)
            assert abs(t.rotation.rotator().pitch-(p[7] if key == FRAME else 0)) < .025, (key, j)
            assert math.dist(t.scale3d.to_tuple(), p[4:7]) < .002, (key, j)
        counts[key] += len(poses)
    assert not required, list(required)
    for site in rows:
        reason = check_space(world, site, actors)
        assert not reason, (site['lot'], reason)
        for (key, u, v), z in zip(furniture(site), site['floor']):
            p = position(site, u, v, z+SIZES[key][2])
            hit = ue.SystemLibrary.line_trace_single(
                world, ue.Vector(p[0], p[1], p[2]+10), ue.Vector(p[0], p[1], p[2]-15),
                ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], ue.DrawDebugTrace.NONE, False)
            assert hit, ('Missing contact', site['lot'], key)
    result = dict(lots=sorted(lots), shops=len(rows), batches=len(actors), instances=sum(counts.values()),
                  streets=len({s['street'] for s in rows}), passages=len(rows), contacts=2*len(rows),
                  banks=dict(Counter(s['bank'] for s in rows)), trades=dict(Counter(s['kind'] for s in rows)),
                  meshes=dict(sorted(counts.items())))
    ue.log(f'{TAG} verified {result}')
    return result

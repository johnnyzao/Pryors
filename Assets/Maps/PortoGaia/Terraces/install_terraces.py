"""Install on the coordinator's loaded level. Never open or save the map here."""
from collections import Counter, defaultdict
import gzip
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = HERE / 'terraces.json.gz'
REVIEW = HERE.parents[3] / 'output/porto-terraces'
TAG = 'PortoTerraces'
BASE = '/Game/Pryors/Environments/'
MESHES = {
    'Table': BASE + 'Interiors/SM_Table',
    **{k: BASE + 'Matine/SM_' + k for k in ('PlasticChair', 'PlasticChairRed', 'PlasticTable')},
    **{k: BASE + 'Homes/Kitchen/SM_' + k for k in ('HomeSupper_Table', 'HomeSupper_Glasses')},
    **{k: BASE + 'Interiors/CornerMarket/SM_' + k for k in ('MarketGoods_Water', 'MarketGoods_Red')},
}
BLOCKING = {'Table', 'PlasticTable', 'PlasticChair', 'PlasticChairRed'}


def write_review(groups, installed=False):
    """PortoFootReview places a standing player at ground height in centimetres."""
    REVIEW.mkdir(exist_ok=True, parents=True)
    footprints, poses, names = [], [], []
    for group in groups:
        centres = [t[0][1:3] for t in group['tables']]
        for x, y in centres:
            footprints.append(dict(x=x, y=y, radius=126, name=group['name']))
        x, y, z = group['walk'][1]
        tx, ty = [sum(v)/len(v) for v in zip(*centres)]
        angle = math.degrees(math.atan2(ty-y, tx-x))
        poses.append(f'X={x} Y={y} Z={z} Yaw={angle:.2f} Pitch=-10')
        names.append(group['name'])
    if not installed:
        (REVIEW/'footprints.json').write_text(json.dumps(footprints, indent=1), encoding='utf8')
    (REVIEW/'poses.txt').write_text('\n'.join(poses)+'\n', encoding='utf8')
    (REVIEW/'names.json').write_text(json.dumps(names, indent=1), encoding='utf8')


def plan():
    return json.loads(gzip.decompress(PLAN.read_bytes()))


def scale(kind):
    # The approved kitchen settings fit the 135 x 80 cm timber top at 90%.
    return .9 if kind.startswith('HomeSupper_') else 1.


def trace_args(u, ignore=()):
    return u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, list(ignore), u.DrawDebugTrace.NONE, False


def floor(u, world, x, y, z, ignore=()):
    hit = u.SystemLibrary.line_trace_single(world, u.Vector(x, y, z+70),
                                            u.Vector(x, y, z-70), *trace_args(u, ignore))
    return hit.to_tuple()[5].z if hit else None


def walkable(u, world, group):
    """Keep the original pedestrian corridor clear, including after reload."""
    previous = None
    for x, y, z in group['walk']:
        level = floor(u, world, x, y, z)
        if level is None or abs(z-level) > 10:
            return False
        point = u.Vector(x, y, level+108)
        if previous is not None and u.SystemLibrary.capsule_trace_single(
                world, previous, point, 45, 94, *trace_args(u)):
            return False
        previous = point
    return True


def existing_points(u, actors):
    """Existing non-blocking street furniture and tree roots also reserve space."""
    names = {'SM_' + k for k in ('Bench', 'Bollard', 'LitterBin', 'Planter', 'StreetLamp',
                                  'PortoCorujeira', 'PortoCathedral', 'Oak', 'Pine', 'Olive',
                                  'Cork', 'Birch', 'Rosemary', 'Shrub', 'PlasticTable', 'Table')}
    cells = defaultdict(list)
    for actor in actors:
        if actor.actor_has_tag(TAG):
            continue
        for component in actor.get_components_by_class(u.StaticMeshComponent):
            mesh = component.get_editor_property('static_mesh')
            if not mesh or mesh.get_name() not in names:
                continue
            if isinstance(component, u.InstancedStaticMeshComponent):
                points = (component.get_instance_transform(i, world_space=True).translation
                          for i in range(component.get_instance_count()))
            else:
                points = [component.get_world_transform().translation]
            for p in points:
                cells[p.x//300, p.y//300].append((p.x, p.y))
    return cells


def fits(u, world, group, existing, ignore):
    for table in group['tables']:
        _, x, y, z, _ = table[0]
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                points = existing.get((x//300+dx, y//300+dy), ())
                if any(math.hypot(x-a, y-b) < 238 for a, b in points):
                    return 'existing'
        if u.SystemLibrary.box_trace_single(
                world, u.Vector(x, y, z+28), u.Vector(x, y, z+196), u.Vector(122, 122, 14),
                u.Rotator(yaw=table[0][4]), *trace_args(u, ignore)):
            return 'obstacle'
        for kind, a, b, h, _ in table:
            if kind not in BLOCKING:
                continue
            actual = floor(u, world, a, b, h, ignore)
            if actual is None or abs(actual-h) > 3.5:
                return 'floor'
    if not walkable(u, world, group):
        return 'path'
    return None


def batches(groups):
    result = defaultdict(list)
    for group in groups:
        for table in group['tables']:
            for part in table:
                result[group['bank'], part[0]].append(part)
    return result


def place(world):
    """Rebuild only tagged HISM batches. Run after the shops, before the final save."""
    import unreal as u
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    all_actors = actors.get_all_level_actors()
    previous = [a for a in all_actors if a.actor_has_tag(TAG)]
    existing = existing_points(u, all_actors)
    accepted, omitted = [], {}
    for group in plan():
        reason = fits(u, world, group, existing, previous)
        if reason:
            omitted[group['name']] = reason
        else:
            accepted.append(group)
    u.log(f'{TAG} omitted {omitted}')
    require_coverage(accepted)
    assets = {k: u.EditorAssetLibrary.load_asset(path) for k, path in MESHES.items()}
    for key, asset in assets.items():
        assert asset and asset.get_material(0), MESHES[key]
    for actor in previous:
        assert actors.destroy_actor(actor), actor
    for (bank, kind), parts in batches(accepted).items():
        actor = actors.spawn_actor_from_class(u.PryorsScenery, u.Vector(), u.Rotator())
        actor.set_actor_label(f'{TAG} {bank} {kind}')
        actor.set_editor_property('tags', ['FozWorld', TAG])
        c = actor.get_editor_property('pieces')
        c.set_static_mesh(assets[kind])
        solid = kind in BLOCKING
        c.set_cast_shadow(solid)
        actor.set_actor_enable_collision(solid)
        c.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
        if solid:
            c.set_collision_enabled(u.CollisionEnabled.QUERY_AND_PHYSICS)
        c.set_cull_distances(*( (12000, 15000) if solid else (3200, 4300) ))
        size = scale(kind)
        transforms = [u.Transform(location=u.Vector(x, y, z), rotation=u.Rotator(yaw=a),
                                  scale=u.Vector(size, size, size)) for _, x, y, z, a in parts]
        c.add_instances(transforms, False, False, False)
        assert c.get_instance_count() == len(parts), kind
    result = verify(world)
    assert result['groups'] == len(accepted)
    write_review(accepted, installed=True)
    return result


def require_coverage(groups):
    for bank in ('Ribeira', 'Gaia'):
        sites = [g for g in groups if g['bank'] == bank]
        assert sites and any(g['name'].startswith('Quay') for g in sites), (TAG, bank, 'quay')
        assert any(g['name'].startswith('Street') for g in sites), (TAG, bank, 'street')
        assert any(g['name'] in ('Domingos', 'Batalha', 'BatalhaSouth', 'Marinha', 'Magalhaes')
                   for g in sites), (TAG, bank, 'square')


def verify(world):
    """Recover complete groups by world positions. Loading order is irrelevant."""
    import unreal as u
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    own = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    positions, keys, counts = defaultdict(list), set(), Counter()
    for actor in own:
        _, bank, kind = actor.get_actor_label().split()
        assert (bank, kind) not in keys, ('Duplicate terrace batch', bank, kind)
        keys.add((bank, kind))
        c = actor.get_editor_property('pieces')
        assert c.get_editor_property('static_mesh').get_path_name().split('.')[0] == MESHES[kind]
        assert c.get_num_materials() and all(c.get_material(i) for i in range(c.get_num_materials()))
        assert bool(c.get_editor_property('cast_shadow')) == (kind in BLOCKING)
        assert bool(c.is_query_collision_enabled()) == (kind in BLOCKING)
        assert c.get_instance_count() > 0
        counts[kind] += c.get_instance_count()
        for j in range(c.get_instance_count()):
            t = c.get_instance_transform(j, world_space=True)
            p, a, d = t.translation, t.rotation.rotator(), t.scale3d
            assert max(abs(v-scale(kind)) for v in (d.x, d.y, d.z)) < .001
            assert abs(a.pitch)+abs(a.roll) < .02
            positions[bank, kind].append((p.x, p.y, p.z, a.yaw))

    def consume(bank, part):
        kind, x, y, z, angle = part
        rows = positions[bank, kind]
        for i, row in enumerate(rows):
            if math.dist((x, y, z), row[:3]) < .08:
                assert abs(math.remainder(angle-row[3], 360)) < .03, (kind, x, y)
                rows.pop(i)
                return True
        return False

    accepted = []
    for group in plan():
        matches = [consume(group['bank'], p) for table in group['tables'] for p in table]
        if not any(matches):
            continue
        assert all(matches), ('Partial terrace', group['name'])
        assert walkable(u, world, group), ('Blocked terrace path', group['name'])
        for table in group['tables']:
            for kind, x, y, z, _ in table:
                if kind not in BLOCKING:
                    continue
                hit = u.SystemLibrary.line_trace_single(
                    world, u.Vector(x, y, z+100), u.Vector(x, y, z+20), *trace_args(u))
                assert hit, ('Missing terrace contact', group['name'], kind, x, y)
        accepted.append(group)
    assert not any(positions.values()), 'Unrecognised terrace instances'
    require_coverage(accepted)
    result = dict(batches=len(own), groups=len(accepted), sites=[g['name'] for g in accepted],
                  banks=dict(Counter(g['bank'] for g in accepted)), pieces=dict(counts),
                  instances=sum(counts.values()), tables=counts['PlasticTable'] + counts['Table'],
                  chairs=counts['PlasticChair'] + counts['PlasticChairRed'],
                  contact_probes=sum(counts[k] for k in BLOCKING), walks=len(accepted))
    u.log(f'{TAG} verified {result}')
    return result

"""Fit the surveyed lanes to the caller's loaded world. The coordinator owns the map save."""
from collections import Counter, defaultdict
import gzip
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parents[3] / 'output/porto-lanes'
TAG = 'PortoLanes'
BOX = '/Engine/BasicShapes/Cube'
MATERIAL = {'Stone': '/Game/Pryors/Art/Town/PortoV3/M_PortoGranite',
            'Cap': '/Game/Pryors/Environments/PortoBridge/M_Bridge_Granite',
            'Channel': '/Game/Pryors/Art/Town/PortoV3/M_PortoGranite',
            'Iron': '/Game/Pryors/Environments/PortoBridge/M_Bridge_Iron'}
SOLIDS = {'Stone', 'Cap'}


def plan():
    return json.loads(gzip.decompress((HERE / 'lanes.json.gz').read_bytes()))


def write_review(sites):
    REVIEW.mkdir(exist_ok=True, parents=True)
    lines = ['X={} Y={} Z={} Yaw={} Pitch={}'.format(*g['pose']) for g in sites]
    (REVIEW / 'poses.txt').write_text('\n'.join(lines)+'\n', encoding='utf8')
    (REVIEW / 'ids.json').write_text(json.dumps([g['id'] for g in sites], indent=1), encoding='utf8')


def batches(sites):
    groups = defaultdict(list)
    for site in sites:
        for kind, *part in site['parts']:
            groups[site['bank'], kind].append(part)
    return groups


def coverage(sites):
    assert any(g['id'] == 'Lane450_451' for g in sites), 'Missing Rua das Flores'
    assert {g['bank'] for g in sites} == {'Ribeira', 'Gaia'}, 'Missing bank'


def trace(u, ignore):
    return u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, list(ignore), u.DrawDebugTrace.NONE, False


def floor(u, world, x, y, z, ignore):
    hit = u.SystemLibrary.line_trace_single(world, u.Vector(x, y, z+60), u.Vector(x, y, z-60),
                                           *trace(u, ignore))
    return hit.to_tuple()[5].z if hit else None


def fits(u, world, site, ignore, installed=False):
    # Survey the original paving underneath each section even on subsequent calls.
    for x, y, z, top in site['probes']:
        h = floor(u, world, x, y, z, ignore)
        if h is None or abs(z-h) > 2.2:
            return 'support'
        if installed:
            new = floor(u, world, x, y, top, ())
            if new is None or abs(new-top) > 1.5:
                return 'surface'
        elif u.SystemLibrary.line_trace_single(
                world, u.Vector(x, y, h+4), u.Vector(x, y, top+15), *trace(u, ignore)):
            return 'solid'
    previous = None
    skipped = () if installed else ignore
    for x, y, z in site['walk']:
        h = floor(u, world, x, y, z, skipped)
        if h is None or abs(h-z) > 5:
            return 'grade'
        current = u.Vector(x, y, h+111)
        if previous is not None and u.SystemLibrary.capsule_trace_single(
                world, previous, current, 45, 94, *trace(u, skipped)):
            return 'route'
        previous = current


def place(world):
    import unreal as u
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    accepted, omitted = [], {}
    for site in plan():
        reason = fits(u, world, site, old)
        if reason:
            omitted[site['id']] = reason
        else:
            accepted.append(site)
    u.log(f'{TAG} omitted {omitted}')
    coverage(accepted)
    mesh = u.EditorAssetLibrary.load_asset(BOX)
    materials = {kind: u.EditorAssetLibrary.load_asset(path) for kind, path in MATERIAL.items()}
    assert mesh and all(materials.values())
    for a in old:
        assert actors.destroy_actor(a)
    for (bank, kind), rows in batches(accepted).items():
        actor = actors.spawn_actor_from_class(u.PryorsScenery, u.Vector(), u.Rotator())
        actor.set_actor_label(f'{TAG} {bank} {kind}')
        actor.set_editor_property('tags', ['FozWorld', TAG] + [
            g['id'] for g in accepted if g['bank'] == bank and any(p[0] == kind for p in g['parts'])])
        c = actor.get_editor_property('pieces')
        c.set_static_mesh(mesh)
        c.set_material(0, materials[kind])
        solid = kind in SOLIDS
        c.set_cast_shadow(solid)
        actor.set_actor_enable_collision(solid)
        c.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
        if solid:
            c.set_collision_enabled(u.CollisionEnabled.QUERY_AND_PHYSICS)
        else:
            c.set_cull_distances(4500, 6200)
        transforms = [u.Transform(location=u.Vector(x, y, z), rotation=u.Rotator(yaw=a, pitch=p),
                                  scale=u.Vector(w, d, h)) for x, y, z, a, p, w, d, h in rows]
        c.add_instances(transforms, False, False, False)
        assert c.get_instance_count() == len(rows)
    report = verify(world)
    assert report['sites'] == [g['id'] for g in accepted]
    write_review(accepted)
    return report


def verify(world):
    import unreal as u
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    own = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    selected = {str(tag) for actor in own for tag in actor.get_editor_property('tags')
                if str(tag).startswith('Lane')}
    accepted = [g for g in plan() if g['id'] in selected]
    assert len(accepted) == len(selected)
    coverage(accepted)
    todo = batches(accepted)
    counts = Counter()
    for actor in own:
        _, bank, kind = actor.get_actor_label().split()
        rows = todo.pop((bank, kind))
        c = actor.get_editor_property('pieces')
        assert c.get_editor_property('static_mesh').get_path_name().split('.')[0] == BOX
        assert c.get_material(0).get_path_name().split('.')[0] == MATERIAL[kind]
        assert bool(c.is_query_collision_enabled()) == (kind in SOLIDS)
        assert bool(c.get_editor_property('cast_shadow')) == (kind in SOLIDS)
        assert c.get_instance_count() == len(rows)
        for i, row in enumerate(rows):
            t = c.get_instance_transform(i, world_space=True)
            p, a, d = t.translation, t.rotation.rotator(), t.scale3d
            assert math.dist((p.x, p.y, p.z), row[:3]) < .08, (bank, kind, i)
            assert abs(math.remainder(a.yaw-row[3], 360)) < .04 and abs(a.pitch-row[4]) < .04
            assert abs(a.roll) < .04 and math.dist((d.x, d.y, d.z), row[5:]) < .002
        counts[kind] += len(rows)
    assert not todo
    for site in accepted:
        reason = fits(u, world, site, own, installed=True)
        assert not reason, (site['id'], reason)
    report = dict(sites=[g['id'] for g in accepted], instances=sum(counts.values()), batches=len(own),
                  banks=dict(Counter(g['bank'] for g in accepted)), pieces=dict(counts),
                  profiles=dict(Counter(g['style'] for g in accepted)), walks=len(accepted),
                  contacts=sum(len(g['probes']) for g in accepted), grates=sum(g['grates'] for g in accepted))
    u.log(f'{TAG} verified {report}')
    return report

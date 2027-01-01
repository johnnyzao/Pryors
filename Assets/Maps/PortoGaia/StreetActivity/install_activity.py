"""Fit complete service scenes in the loaded PortoGaia world. The caller owns the save."""
from collections import Counter, defaultdict
import gzip
import json
import math
from pathlib import Path
import sys

import unreal as ue

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'StreetLinks'))
import install_links as streets

TAG = 'PortoStreetActivity'
PLAN = json.loads(gzip.decompress((HERE / 'activity.json.gz').read_bytes()))
MODELS = PLAN['models']
ACTORS = streets.ACTORS
SYSTEM = ue.SystemLibrary

# These approved props originally used separate collision in the basement
# and at home. Only model the crate body, low pallets, pail, hose and cart
# where they actually obstruct movement. The loose boots remain cosmetic.
# Box centres and sizes in local centimetres, +X forward.
BOXES = {
    'CaveCrate': [(0, 0, 43.5, 84, 104, 87)],
    'CavePallets': [(0, 0, 16.3, 62, 96, 32.6)],
    'CaveBucket': [(0, 0, 14, 28, 28, 28)],
    'CaveHose': [(12, 0, 28, 14, 53, 56)],
    'CaveBoots': [],
    'RanchCart': [(0, 0, 73, 240, 110, 18), (-118.5, 0, 102, 3, 104, 40),
                  *((0, y, 103, 240, 4, 42) for y in (-53, 53)),
                  *((x, y, 53, 94, 10, 106) for x in (-80, 80) for y in (-69, 69))],
}
CONTACT = 'Contact'
SMALL = {'CaveHose', 'CaveBucket', 'CaveBoots'}


def offset(part, forward, right, up):
    _, x, y, z, angle = part
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return ue.Vector(100*x + forward*c - right*s, 100*y + forward*s + right*c, 100*z + up)


def fit(world, group, trace, furniture):
    if furniture.overlaps(group):
        return 'existing furniture'
    for part in group['parts']:
        ref = MODELS[part[0]]
        x, y, _ = ref['low']
        u, v, h = ref['high']
        cx, cy = (x+u)*.5, (y+v)*.5
        # Probe both sides of each contact, not just the pivot.
        for i, j in ((x, y), (x, v), (u, y), (u, v), (cx, cy)):
            hit = SYSTEM.line_trace_single(world, offset(part, i, j, 32),
                                           offset(part, i, j, -25), *trace)
            if not hit or not -.65 <= hit.to_tuple()[5].z - 100*part[3] <= 2.5:
                return 'ground ' + part[0]
        extent = ue.Vector((u-x)/2+4, (v-y)/2+4, 5)
        if SYSTEM.box_trace_single(world, offset(part, cx, cy, 10), offset(part, cx, cy, h+2),
                                   extent, ue.Rotator(yaw=part[4]), *trace):
            return 'obstacle ' + part[0]
    previous = None
    for x, y, z in group['walk']:
        hit = SYSTEM.line_trace_single(world, ue.Vector(100*x, 100*y, 100*z+54),
                                       ue.Vector(100*x, 100*y, 100*z-54), *trace)
        if not hit or abs(hit.to_tuple()[5].z - 100*z) > 10:
            return 'walk ground'
        point = ue.Vector(100*x, 100*y, hit.to_tuple()[5].z+108)
        if previous is not None and SYSTEM.capsule_trace_single(world, previous, point, 42, 94, *trace):
            return 'walk obstacle'
        previous = point


def survey(world, own):
    assert world.get_name().endswith('PortoGaia'), 'Load the PortoGaia map first'
    assert streets.owned(streets.DETAIL_TAG), 'Install street furniture before service scenes'
    trace = (*streets.TRACE[:2], own, *streets.TRACE[3:])
    furniture = streets.StreetClearance(streets.street_points())
    batches = defaultdict(list)
    accepted, omitted = [], {}
    for group in PLAN['groups']:
        reason = fit(world, group, trace, furniture)
        if reason:
            omitted[group['name']] = reason
            continue
        accepted.append(group)
        for part in group['parts']:
            key, x, y, z, angle = part
            bank = 'Ribeira' if y < 0 else 'Gaia'
            batches[key, bank].append((offset(part, 0, 0, 0), angle, (1., 1., 1.)))
            for a, b, d, w, l, h in BOXES.get(key, ()):
                batches[CONTACT, bank].append((offset(part, a, b, d), angle, (w/100, l/100, h/100)))
    for sign in (-1, 1):
        rows = [g for g in accepted if sign*g['parts'][0][2] > 0]
        assert len(rows) >= 8 and any(g['name'].startswith('Quay') for g in rows), omitted
    return batches, accepted, omitted


def path(key):
    return streets.BOX if key == CONTACT else MODELS[key]['mesh']


def shadow(key):
    return key != CONTACT and key not in SMALL


def place(world):
    old = streets.owned(TAG)
    batches, accepted, omitted = survey(world, old)
    meshes = {key: ue.EditorAssetLibrary.load_asset(path(key)) for key in {k for k, _ in batches}}
    assert all(meshes.values()), [key for key, mesh in meshes.items() if not mesh]
    new = []
    try:
        for (key, bank), rows in sorted(batches.items()):
            actor = ACTORS.spawn_actor_from_class(ue.PryorsScenery, ue.Vector(), ue.Rotator())
            assert actor, key
            new.append(actor)
            actor.set_actor_label(f'{TAG} {key} {bank}')
            actor.set_editor_property('tags', ['FozWorld', TAG])
            component = actor.get_editor_property('pieces')
            component.set_static_mesh(meshes[key])
            component.set_cast_shadow(shadow(key))
            if key == CONTACT:
                component.set_editor_property('hidden_in_game', True)
            if key not in BOXES:
                actor.set_actor_enable_collision(True)
                component.set_collision_profile_name('BlockAll')
                component.set_collision_enabled(ue.CollisionEnabled.QUERY_AND_PHYSICS)
            else:
                component.set_collision_profile_name('NoCollision')
            if key in SMALL:
                component.set_cull_distances(8500, 12000)
            transforms = [ue.Transform(location=p, rotation=ue.Rotator(yaw=a), scale=ue.Vector(*scale))
                          for p, a, scale in rows]
            component.add_instances(transforms, False, False, False)
        check_batches(new, batches)
    except Exception:
        if new:
            ACTORS.destroy_actors(new)
        raise
    if old:
        assert ACTORS.destroy_actors(old)
    ACTORS.select_nothing()
    result = verify(world)
    assert result['omitted'] == omitted and len(result['accepted']) == len(accepted)
    return result


def check_batches(actors, batches):
    pending = dict(batches)
    for actor in actors:
        label, key, bank = actor.get_actor_label().split()
        assert label == TAG and actor.actor_has_tag('FozWorld')
        expected = list(pending.pop((key, bank)))
        c = actor.get_editor_property('pieces')
        mesh = c.get_editor_property('static_mesh')
        assert mesh.get_path_name().split('.')[0] == path(key)
        if key != CONTACT:
            assert c.get_num_materials() == 1 and c.get_material(0).get_name() == MODELS[key]['material'], key
            assert mesh.get_num_lods() == 3 and [mesh.get_num_triangles(i) for i in range(3)] == MODELS[key]['tris'], key
        assert bool(c.get_editor_property('hidden_in_game')) == (key == CONTACT), key
        assert bool(c.get_editor_property('cast_shadow')) == shadow(key), key
        assert bool(c.is_query_collision_enabled()) == (key not in BOXES), key
        assert c.get_instance_count() == len(expected), (key, bank)
        for i in range(c.get_instance_count()):
            pose = c.get_instance_transform(i, world_space=True)
            xyz, rot = pose.translation.to_tuple(), pose.rotation.rotator()
            row = min(expected, key=lambda r: math.dist(r[0].to_tuple(), xyz))
            expected.remove(row)
            p, angle, scale = row
            assert math.dist(p.to_tuple(), xyz) < .15 and math.dist(scale, pose.scale3d.to_tuple()) < .001
            assert max(abs(rot.roll), abs(rot.pitch), abs(math.remainder(rot.yaw-angle, 360))) < .02
    assert not pending, list(pending)


def verify(world):
    actors = streets.owned(TAG)
    batches, accepted, omitted = survey(world, actors)
    check_batches(actors, batches)
    counts, banks = Counter(), Counter()
    probes = 0
    for group in accepted:
        assert streets.walkable(world, group), ('Walk blocked', group['name'])
        banks['Ribeira' if group['parts'][0][2] < 0 else 'Gaia'] += 1
        for part in group['parts']:
            key = part[0]
            counts[key] += 1
            if key == 'CaveBoots':
                continue
            x, y = {'Hoist': (-67, 0), 'Drums': (28.5, 5), 'CaveHose': (12, 0)}.get(key, (0, 0))
            hit = SYSTEM.line_trace_single(world, offset(part, x, y, MODELS[key]['high'][2]+8),
                                           offset(part, x, y, 8), *streets.TRACE)
            assert hit, ('Missing contact', group['name'], key)
            probes += 1
    result = dict(accepted=[g['name'] for g in accepted], omitted=omitted, banks=dict(banks),
                  batches=len(actors), groups=len(accepted), instances=sum(counts.values()), pieces=dict(counts),
                  contacts=sum(len(rows) for (key, _), rows in batches.items() if key == CONTACT),
                  probes=probes, roads=sorted({g['road'] for g in accepted}))
    ue.log(f'{TAG} verified {result}')
    return result

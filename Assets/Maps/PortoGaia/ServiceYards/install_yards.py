"""Fit the authored hiding places in the loaded Porto map. The caller owns the save."""
from collections import Counter
import json
import math
from pathlib import Path

import unreal as ue
import install_links as streets

TAG = 'PortoServiceYards'
PLAN = json.loads(Path(__file__).with_name('yards.json').read_bytes())
PARTS = '/Game/Pryors/Environments/Interiors/SM_Dumpster_'
# Local offsets from APryorsDumpster::Use and the four authored wheel centres, cm.
LANDINGS = ((135, 0), (135, 90), (135, -90), (85, 165), (85, -165))
WHEELS = [(x, y) for x in (-30, 30) for y in (-62, 62)]


def check_space(world, row, ignored, furniture):
    x, y, z, angle = row['pose']
    if furniture.overlaps({'parts': [('Dumpster', x, y)]}):
        return 'existing'
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    trace = (*streets.TRACE[:2], ignored, *streets.TRACE[3:])

    def at(u, v, h):
        return ue.Vector(100*x + u*c - v*s, 100*y + u*s + v*c, 100*z + h)

    def floor(u, v):
        hit = ue.SystemLibrary.line_trace_single(world, at(u, v, 35), at(u, v, -35), *trace)
        if hit:
            return hit.to_tuple()[5].z - 100*z

    for u, v in WHEELS:
        h = floor(u, v)
        if h is None or not -.4 <= h <= 1.5:
            return 'wheels'
    # One clear box for the opened lid, the climb and all five possible exits.
    # It starts 10 cm above the paving and ends 3.2 m above the pivot.
    if ue.SystemLibrary.box_trace_single(world, at(70, 0, 25), at(70, 0, 305),
                                         ue.Vector(165, 235, 15), ue.Rotator(yaw=angle), *trace):
        return 'obstacle'
    for u, v in LANDINGS:
        h = floor(u, v)
        if h is None or abs(h) > 4:
            return 'landing'
        if ue.SystemLibrary.line_trace_single(world, at(0, 0, 95), at(u, v, h+95), *trace):
            return 'sight'
    if not streets.walkable(world, row):
        return 'approach'


def components(actor):
    result = {c.get_name(): c for c in actor.get_components_by_class(ue.StaticMeshComponent)}
    assert set(result) == {'Body', 'Lid'}, actor.get_actor_label()
    return result


def place():
    assert streets.owned(streets.DETAIL_TAG), 'Install street details before service yards'
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    meshes = {key: ue.EditorAssetLibrary.load_asset(PARTS + key) for key in ('Body', 'Lid')}
    assert all(meshes.values())
    old = streets.owned(TAG)
    furniture = streets.StreetClearance(streets.street_points())
    rejected = {}
    accepted = []
    for row in PLAN:
        reason = check_space(world, row, old, furniture)
        if reason:
            rejected[str(row['lot'])] = reason
        else:
            accepted.append(row)
    assert min(sum(sign*r['pose'][1] > 0 for r in accepted) for sign in (-1, 1)) >= 4, rejected
    if old:
        assert streets.ACTORS.destroy_actors(old)
    for row in accepted:
        x, y, z, angle = row['pose']
        actor = streets.ACTORS.spawn_actor_from_class(
            ue.PryorsDumpster, ue.Vector(100*x, 100*y, 100*z), ue.Rotator(yaw=angle))
        actor.set_actor_label(f"{TAG} {row['lot']}")
        actor.set_editor_property('tags', ['FozWorld', TAG])
        # BeginPlay loads these same two assets. Bind them now so editor probes
        # also see the actual body, hinge, materials and blocking volumes.
        for key, component in components(actor).items():
            component.set_static_mesh(meshes[key])
    streets.ACTORS.select_nothing()
    result = verify(world)
    assert len(result['lots']) + len(rejected) == len(PLAN)
    result['omitted'] = rejected
    return result


def verify(world):
    pending = {f"{TAG} {row['lot']}": row for row in PLAN}
    furniture = streets.StreetClearance(streets.street_points())
    lots, banks = [], Counter()
    for actor in streets.owned(TAG):
        assert isinstance(actor, ue.PryorsDumpster)
        row = pending.pop(actor.get_actor_label())
        x, y, z, angle = row['pose']
        p, r = actor.get_actor_location(), actor.get_actor_rotation()
        assert math.dist((p.x, p.y, p.z), (100*x, 100*y, 100*z)) < .1
        assert max(abs(r.pitch), abs(r.roll), abs(math.remainder(r.yaw-angle, 360))) < .001
        assert math.dist(actor.get_actor_scale3d().to_tuple(), (1, 1, 1)) < .001
        for key, component in components(actor).items():
            mesh = component.get_editor_property('static_mesh')
            assert mesh.get_path_name().split('.')[0] == PARTS + key
            assert component.is_query_collision_enabled()
            assert component.get_num_materials() and all(component.get_materials())
        reason = check_space(world, row, [actor], furniture)
        assert not reason, (row['lot'], reason)
        assert ue.SystemLibrary.line_trace_single(
            world, ue.Vector(p.x, p.y, p.z+150), ue.Vector(p.x, p.y, p.z+80), *streets.TRACE)
        lots.append(row['lot'])
        banks['Ribeira' if y < 0 else 'Gaia'] += 1
    assert min(banks['Ribeira'], banks['Gaia']) >= 4
    result = dict(lots=sorted(lots), banks=dict(banks), approaches=len(lots),
                  landings=len(lots)*len(LANDINGS))
    ue.log(f'{TAG} verified {result}')
    return result

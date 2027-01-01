"""Run place() after V3 in the coordinator's loaded level. Never saves a map."""
from pathlib import Path
from collections import defaultdict
import math
import sys
import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())
sys.path[:0] = [str(HERE), str(ROOT/'Tools')]
import build_porto_gaia as city
from laundry import ART, TAG, anchors
import home_lines as homes


def supports():
    walls, openings = set(), set()
    rows = list(anchors())
    for actor in city.actors.get_all_level_actors():
        if not isinstance(actor, u.PryorsScenery):
            continue
        fields = actor.get_actor_label().split()
        if len(fields) != 4:
            continue
        c = actor.get_editor_property('pieces')
        if not c.get_editor_property('visible'):
            continue
        wall = fields[0] == 'Porto' and c.is_query_collision_enabled()
        detail = actor.actor_has_tag('PortoStreetV3') and fields[1] in ('Window1','Balcony')
        if not wall and not detail:
            continue
        for lot, model, centre, kind, expected, target in rows:
            if wall and fields[1] != ('ivory','sand','salmon','oat','pearl')[lot%5]:
                continue
            if detail and fields[1] != kind:
                continue
            for j in range(c.get_instance_count()):
                t = c.get_instance_transform(j, world_space=True)
                p = t.translation
                xy = (p.x/100, p.y/100)
                if wall and t.scale3d.z >= 1 and math.dist(centre, xy) < .09:
                    walls.add(lot)
                    break
                if detail and math.dist((*xy, p.z/100), expected[:3]) < .01:
                    if (abs(t.rotation.rotator().yaw - expected[-1]) < .05 and
                            math.dist(t.scale3d.to_tuple(), expected[3:6]) < .005):
                        openings.add(lot)
                        break
    return [r for r in rows if r[0] in walls & openings]


def verify(rows):
    found = set()
    for a in city.actors.get_all_level_actors():
        if not a.actor_has_tag(TAG):
            continue
        c = a.get_editor_property('pieces')
        assert c.get_instance_count() == 1 and not c.is_query_collision_enabled()
        assert c.get_material(0).get_name() == 'M_Laundry'
        model = c.get_editor_property('static_mesh').get_name()[3:]
        assert model not in found
        found.add(model)
        t = c.get_instance_transform(0,world_space=True)
        x,y,z,yaw = next(r[-1] for r in rows if r[1] == model)
        assert math.dist(t.translation.to_tuple(), (100*x,100*y,100*z)) < .2
        assert abs(t.rotation.rotator().yaw-yaw) < .05
    assert found == {r[1] for r in rows}
    u.log('PORTO29 verified '+str(sorted(found)))


def place():
    rows = supports()
    material = city.load(ART+'M_Laundry')
    meshes = {r[1]:city.load(ART+'SM_'+r[1]) for r in rows}
    old = [a for a in city.actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    if old:
        assert city.actors.destroy_actors(old)
    for lot, model, _, _, _, (x,y,z,yaw) in rows:
        city.group(f'Porto29 {lot} {model}', meshes[model], material,
                   [city.transform(x,y,z,1,1,1,yaw)], reach_m=85, shadow=True, extra=[TAG])
    city.actors.select_nothing()
    verify(rows)
    return rows


def _home_groups(world):
    """Only add lines where both the wall and its actual V3 opening survived."""
    import install_city_lines as streets
    if world != u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world():
        raise RuntimeError('Laundry requires the active editor world')
    planned = homes.schedule()
    rows = streets.supports(planned)
    if len(rows) != len(planned):
        missing = sorted({r[0] for r in planned} - {r[0] for r in rows})
        raise RuntimeError(f'Missing upper floor laundry supports on lots {missing}')
    groups = defaultdict(list)
    for lot, model, _, kind, _, p in rows:
        bank = 'Gaia' if p[1] > 0 else 'Ribeira'
        groups[f'Porto29 Homes {bank} {model}'].append((lot, model, kind, p))
    # The skyline refit moved some lines. Check against the live locations too.
    for actor in city.actors.get_all_level_actors():
        if not (actor.actor_has_tag(TAG) or actor.actor_has_tag(streets.TAG)):
            continue
        comp = actor.get_editor_property('pieces')
        name = comp.get_editor_property('static_mesh').get_name()[3:]
        for i in range(comp.get_instance_count()):
            q = comp.get_instance_transform(i, world_space=True).translation
            for lot, model, _, _, _, p in rows:
                if math.hypot(p[0]-q.x/100, p[1]-q.y/100) <= (homes.REACH if name == model else 23):
                    raise RuntimeError(f'Existing line too close to lot {lot}')
    return groups


def place_laundry(world):
    """Coordinator entry point for the additional district lines only."""
    groups = _home_groups(world)
    material = city.load(ART+'M_Laundry')
    meshes = {rows[0][1]: city.load(ART+'SM_'+rows[0][1]) for rows in groups.values()}
    old = [a for a in city.actors.get_all_level_actors() if a.actor_has_tag(homes.TAG)]
    if old and not city.actors.destroy_actors(old):
        raise RuntimeError('Could not replace the additional laundry groups')
    for label, rows in sorted(groups.items()):
        poses = [city.transform(x, y, z, 1, 1, 1, yaw) for _, _, _, (x, y, z, yaw) in rows]
        city.group(label, meshes[rows[0][1]], material, poses,
                   reach_m=homes.REACH, shadow=False, extra=[homes.TAG])
    city.actors.select_nothing()
    return _verify_homes(groups)


def verify_laundry(world):
    """Rebuild the support checks after loading the saved level."""
    return _verify_homes(_home_groups(world))


def _verify_homes(groups):
    counts = dict(groups=len(groups), instances=0, triangles=0, balconies=0, Gaia=0, Ribeira=0)
    for actor in city.actors.get_all_level_actors():
        if not actor.actor_has_tag(homes.TAG):
            continue
        label = actor.get_actor_label()
        rows = groups.pop(label)
        c = actor.get_editor_property('pieces')
        mesh = c.get_editor_property('static_mesh')
        if (c.get_instance_count() != len(rows) or c.is_query_collision_enabled()
                or c.get_editor_property('cast_shadow') or not c.get_editor_property('visible')
                or c.get_editor_property('hidden_in_game')
                or c.get_editor_property('instance_end_cull_distance') != homes.REACH*100
                or c.get_material(0).get_path_name() != ART+'M_Laundry.M_Laundry'
                or mesh.get_path_name().split('.')[0] != ART+'SM_'+rows[0][1]):
            raise RuntimeError(f'Invalid laundry batch {label}')
        counts['triangles'] += mesh.get_num_triangles(0)*len(rows)
        for i, (lot, _, kind, (x, y, z, yaw)) in enumerate(rows):
            t = c.get_instance_transform(i, world_space=True)
            rot = t.rotation.rotator()
            if (math.dist(t.translation.to_tuple(), (100*x, 100*y, 100*z)) > .5
                    or math.dist(t.scale3d.to_tuple(), (1, 1, 1)) > .001
                    or abs(math.remainder(rot.yaw-yaw, 360)) > .05
                    or abs(rot.roll)+abs(rot.pitch) > .05):
                raise RuntimeError(f'Displaced laundry on lot {lot}')
            counts['instances'] += 1
            counts['Gaia' if y > 0 else 'Ribeira'] += 1
            counts['balconies'] += int(kind == 'Balcony')
    if (groups or counts['instances'] != homes.LIMIT or counts['groups'] > 12
            or not 0 < counts['triangles'] <= 65000):
        raise RuntimeError(f'Incomplete or over-budget laundry {counts}, missing {list(groups)}')
    return counts

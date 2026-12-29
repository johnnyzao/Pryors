"""Run place() after V3 in the coordinator's loaded level. Never saves a map."""
from pathlib import Path
import math
import sys
import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())
sys.path[:0] = [str(HERE), str(ROOT/'Tools')]
import build_porto_gaia as city
from laundry import ART, TAG, anchors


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

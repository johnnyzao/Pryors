"""Add fitted granite returns to the planted courts that actually exist in the level."""
import math
import sys
from pathlib import Path
from collections import Counter, defaultdict
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'StreetLinks'))
import install_links as streets
import unreal as ue

TAG = 'PortoGardenEdges'
MATERIAL = {'Cap': 'Coping', 'Pier': 'Wall'}


def design():
    # Use world-space contacts rather than assuming all planned gardens were built.
    anchors = set()
    for actor in streets.owned():
        if not actor.get_actor_label().startswith('PortoStreetLinks Wall '):
            continue
        component = actor.get_editor_property('pieces')
        for i in range(component.get_instance_count()):
            p = component.get_instance_transform(i, world_space=True).translation
            anchors.add(tuple(round(v) for v in p.to_tuple()))
    for index, group in enumerate(streets.GROUPS):
        if group['role'] != 'court':
            continue
        soil, *parts = group['parts']
        walls = parts[:4]
        assert soil[0] == 'Soil' and all(p[0] == 'Wall' for p in walls)
        if not all(tuple(round(v*100) for v in p[1:4]) in anchors for p in walls):
            continue
        _, x, y, _, yaw, length, width, _ = soil
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        length += .48
        width += .48
        top = walls[0][3] + walls[0][7]/2
        path = group['walk']
        middle = path[len(path)//2]
        front = 1 if (middle[1]-y)*c - (middle[0]-x)*s > 0 else -1
        height = top - middle[2]
        fall = path[-1][2]-path[0][2]
        end = -1 if fall > 0 else 1
        pieces = []

        def block(kind, u, v, h, a, b, depth):
            pieces.append((kind, x+c*u-s*v, y+s*u+c*v, top+h, yaw, a, b, depth))

        def stones(u, v, span, across, side=False):
            count = max(2, round(span/(1.18 if height < .6 else .91)))
            for j in range(count):
                at = span*((j+.5)/count-.5)
                size = span/count-.006
                block('Cap', u if side else at, at if side else v, .032,
                      across if side else size, size if side else across, .068)

        if height < .60:
            # Broaden the back, away from the original seat and its approach.
            style = 'ledge'
            stones(0, -front*(width/2-.16), length+.05, .43)
            stones(end*(length/2-.12), front*.175, width-.35, .29, True)
        elif height < .88:
            style = 'return'
            stones(0, front*(width/2-.12), length+.05, .29)
            for sign in (-1, 1):
                stones(sign*(length/2-.12), -front*.13, width-.27, .29, True)
        else:
            style = 'buttress' if abs(fall) > .08 else 'corners'
            for sign in (-1, 1):
                stones(0, sign*(width/2-.12), length+.05, .29)
                stones(sign*(length/2-.12), 0, width-.53, .29, True)
            # Finish only the more exposed end on a slope.
            for u in ([end] if style == 'buttress' else [-1, 1]):
                for v in (-1, 1):
                    a, b = u*(length/2-.12), v*(width/2-.12)
                    block('Pier', a, b, -.48, .355, .355, 1.21)
                    block('Cap', a, b, .16, .40, .40, .075)
        yield index, group, style, pieces


def batches():
    rows = defaultdict(list)
    ids, styles = [], Counter()
    for index, group, style, pieces in design():
        ids.append(index)
        styles[style] += 1
        for kind, x, y, z, angle, w, d, h in pieces:
            key = (kind, 'North' if y < 0 else 'South', math.floor(x/300))
            rows[key].append((x, y, z, angle, w, d, h))
    assert len(ids) >= 100
    return rows, ids, dict(styles)


def place(world):
    rows, _, _ = batches()
    for actor in streets.owned(TAG):
        assert streets.ACTORS.destroy_actor(actor)
    for (kind, bank, region), group in rows.items():
        streets.batch(MATERIAL[kind], bank, region, group, tag=TAG)
    streets.ACTORS.select_nothing()
    return verify(world)


def verify(world):
    rows, ids, styles = batches()
    expected = {f'{TAG} {MATERIAL[k]} {bank} {i}': data for (k, bank, i), data in rows.items()}
    for actor in streets.owned(TAG):
        label = actor.get_actor_label()
        data = expected.pop(label)
        c = actor.get_editor_property('pieces')
        assert c.get_instance_count() == len(data) and c.is_query_collision_enabled()
        assert c.get_material(0).get_name() == streets.SURFACES[label.split()[1]].split('/')[-1]
        for i, row in enumerate(data):
            t = c.get_instance_transform(i, world_space=True)
            assert math.dist(t.translation.to_tuple(), [x*100 for x in row[:3]]) < .12
            assert math.dist(t.scale3d.to_tuple(), row[4:]) < .002
            assert abs(math.remainder(t.rotation.rotator().yaw-row[3], 360)) < .02
    assert not expected
    for i in ids:
        assert streets.walkable(world, streets.GROUPS[i]), i
    return dict(sites=ids, styles=styles, instances=sum(map(len, rows.values())), batches=len(rows))

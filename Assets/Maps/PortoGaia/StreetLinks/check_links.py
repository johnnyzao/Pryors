"""Reproduce the two offline bakes and reject blocked or detached approaches."""
from collections import Counter
import gzip
import json

import numpy as np
import shapely as s

from plan_links import Layout, DEST, HERE
from through_routes import bake, footprints



def check_aliados(city, paths, shapes):
    from aliados import bake as fit, boundaries

    recorded = json.loads(gzip.decompress((HERE / 'aliados.json.gz').read_bytes()))
    assert recorded == fit(city, paths), 'City Hall paving requires a fresh bake'
    shape, contacts, apron, beds = boundaries(city, paths)
    sides = [apron, *[lane for _, lane, _ in contacts]]
    sections = []
    triangles = 0
    for key in ('Walk', 'Granite', 'Iron'):
        v = np.asarray(recorded[key]).reshape(-1, 3, 3)/100 + recorded['origin']
        triangles += len(v)
        normal = np.cross(v[:, 1]-v[:, 0], v[:, 2]-v[:, 0])
        assert (normal[:, 2] < 0).all() and (abs(normal[:, :2]/normal[:, 2:]) < .005).all()
        xy = v[:, :, :2].reshape(-1, 2)
        ground = city.floor.sample(xy)
        assert ground is not None and np.max(abs(ground-45)) < .001
        cells = s.polygons(v[:, :, :2])
        section = s.union_all(cells)
        assert abs(s.area(cells).sum()-section.area) < 1e-6
        sections.append(section)
    surface = s.union_all(sections)
    assert surface.geom_type == 'Polygon' and not surface.interiors
    assert shape.symmetric_difference(surface).area < .0001
    assert abs(sum(p.area for p in sections)-surface.area) < 1e-6
    assert triangles < 550 and not city.houses.query(surface, predicate='intersects').size
    for reserved in sides + beds:
        assert surface.intersection(reserved).area < .0001, 'Pavement overlap'
    for other in sides:
        assert surface.boundary.intersection(other.boundary.buffer(.0001)).length > 2.5
    # The outer granite and iron returns each surround the walk. There
    # should be no terminal cuts or exposed cross bands inside the paving.
    walk, granite, iron = sections
    assert surface.boundary.difference(granite.buffer(.0001)).length < .001
    assert iron.geom_type == 'Polygon' and len(iron.interiors) == 1
    assert not walk.intersects(surface.boundary)
    floor = s.union_all([surface, *sides]).buffer(.0001)
    for probe in recorded['probes']:
        line = s.LineString(np.asarray(probe)[:, :2])
        assert floor.covers(line)
        assert not shapes.query(line, predicate='dwithin', distance=.6).size
        assert not city.houses.query(line, predicate='dwithin', distance=.6).size
    return dict(passages=recorded['passages'], probes=len(recorded['probes']),
                triangles=triangles, square_metres=round(surface.area, 2))


def check():
    city = Layout()
    groups = city.make()
    recorded = json.loads(gzip.decompress(DEST.read_bytes()))
    assert recorded == groups, 'Street groups require a fresh bake'
    assert len(groups) > 500 and len({g['role'] for g in groups}) == 4
    places = footprints(groups)
    points = s.STRtree(places)
    local = [s.LineString([p[:2] for p in g['walk']]) for g in groups]
    assert not points.query(local, predicate='dwithin', distance=1.09).size
    assert not city.houses.query(local, predicate='dwithin', distance=1.09).size
    assert not city.protected.query(places, predicate='intersects').size
    a, b = points.query(places, predicate='dwithin', distance=1.18)
    assert (a == b).all(), 'Overlapping groups'
    rows, lots = city.houses.query(places, predicate='intersects')
    expected = {i for i, g in enumerate(groups) if g['role'] == 'lane'}
    assert set(rows) == expected
    assert all(int(j) in groups[i]['lots'] for i, j in zip(rows, lots))
    assert all(set(g['lots']) <= city.active for g in groups)
    assert all(not g['lots'] or len(g['lots']) == 2 for g in groups)
    paths = json.loads(gzip.decompress((HERE / 'paths.json.gz').read_bytes()))
    assert paths == bake(city), 'Through paths require a fresh bake'
    route_ids = {q['group'] for q in paths}
    assert len(paths) == len(route_ids) and route_ids <= expected
    triangles = Counter()
    roads = set()
    lines = []
    for path in paths:
        line = s.LineString([p[:2] for p in path['walk']])
        assert line.is_simple and abs(line.length - path['metres']) < .02
        assert line.length > 20 and path['grade'] <= .28
        assert all(line.distance(previous) > 2.79 for previous in lines)
        assert line.distance(local[path['group']]) < .001
        lines.append(line)
        rim = line.buffer(.98, cap_style='flat', quad_segs=5)
        assert not any(rim.intersects(p) for p in city.restricted)
        assert not city.houses.query(rim, predicate='intersects').size
        assert not points.query(rim, predicate='intersects').size
        start, end = [city.roads[i] for i in path['roads']]
        assert start['name'] != end['name']
        for endpoint, road in zip((line.coords[0], line.coords[-1]), (start, end)):
            gap = s.Point(endpoint).distance(s.LineString(road['p'])) - road['w']*.32
            assert 2.8 < gap < 3.48, (gap, road['name'])
            roads.add(road['name'])
        painted = 0.
        for key in ('Walk', 'Granite'):
            vertices = np.asarray(path[key]).reshape(-1, 3, 3)/100
            faces = np.cross(vertices[:, 1]-vertices[:, 0], vertices[:, 2]-vertices[:, 0])
            assert (faces[:, 2] < 0).all()
            painted += abs(faces[:, 2].sum())*.5
            triangles[path['bank']] += len(vertices)
            samples = vertices.mean(1)
            terrain = city.floor.sample(samples[:, :2])
            assert terrain is not None
            lift = samples[:, 2]-terrain
            assert np.max(abs(lift-.013)) < .001, (key, path['group'], min(lift), max(lift))
        assert abs(rim.area - painted) < .04
    assert min(triangles['Gaia'], triangles['Ribeira']) > 0
    return {
        'aliados': check_aliados(city, paths, points),
        'groups': len(groups),
        'roles': dict(Counter(g['role'] for g in groups)),
        'lots': len({i for g in groups for i in g['lots']}),
        'local_clear_metres': round(sum(line.length for line in local), 2),
        'pieces': dict(Counter(p[0] for g in groups for p in g['parts'])),
        'routes': dict(Counter(q['bank'] for q in paths)),
        'street_names': len(roads),
        'route_metres': round(sum(line.length for line in lines), 2),
        'grade': max(q['grade'] for q in paths),
        'triangles': dict(triangles),
    }


if __name__ == '__main__':
    print(json.dumps(check(), indent=2))

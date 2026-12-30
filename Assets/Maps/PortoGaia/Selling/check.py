"""Check the six buyers against the current city tables without opening Unreal."""
from itertools import combinations
import gzip
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PORTO = HERE.parent
sys.path[:0] = [str(HERE), str(PORTO / 'StreetLinks')]
import selling as sites
import plan_links as streets
from Districts import plan
import numpy as np
import shapely as s


def baked(name):
    with gzip.open(PORTO / name) as f:
        return json.load(f)


def check():
    layout = streets.Layout()
    game = json.loads((PORTO / 'River/game.json').read_bytes())
    events = [s.Point(a['x'], a['y']) for group in game.values()
              for a in group if isinstance(a, dict) and 'x' in a]
    footprints = [s.Polygon(p) for p in plan.outlines().values() if p]
    groups = baked('StreetLinks/groups.json.gz')
    busy = [s.box(*g['bounds']) for g in groups]
    routes = [s.LineString([p[:2] for p in g['walk']])
              for g in groups + baked('StreetLinks/paths.json.gz')]
    courts = [s.Point(*g['centre']) for g in baked('Districts/Blocks/blocks.json.gz')['sites']]
    assert len(set(i[0] for i in sites.SITES)) == len(sites.SITES) == 6
    for side in (-1, 1):
        bank = [i[1] for i in sites.SITES if i[4]*side > 0]
        assert bank.count(sites.CARGO) == 1 and bank.count(sites.WINDOW) == 2
    distance = min(math.dist(a[3:5], b[3:5]) for a, b in combinations(sites.SITES, 2))
    assert distance > 100, distance
    print('Nearest pair (m)', round(distance, 2))
    for stop in sites.SITES:
        key, kind, street, x, y, z, angle, gap = stop
        pt = lambda a, b: sites.point(stop, a, b)[:2]
        site = s.Polygon([pt(a, b) for a,b in
                          ((-4.45, -4.1),(4.35, -4.1),(4.35, 3.55),(-4.45, 3.55))])
        assert not len(layout.protected.query(site, predicate='intersects')), key
        assert not len(layout.houses.query(site, predicate='dwithin', distance=1.30)), key
        assert min(site.distance(p) for p in busy) > 1.3, key
        assert min(site.distance(p) for p in routes) > 1.55, key
        assert min(site.distance(p) for p in courts) > 25, key
        objective = min(site.distance(p) for p in events)
        landmark = min(site.distance(p) for p in footprints)
        assert min(objective, landmark) > 28, (key, objective, landmark)
        # A long avenue can have several separately fitted segments.
        edge = min(s.LineString(r['p']).distance(s.Point(x,y)) - r['w']/2.
                   for r in layout.roads if r['name'] == street)
        assert abs(edge-gap) < .20, (key, edge, gap)
        # 25 cm grid across the chassis and the tables.
        samples = [pt(a,b) for a in np.linspace(-3.43,3.13,28) for b in np.linspace(-2.70,2.66,23)]
        floor = layout.floor.sample(samples)
        assert floor is not None and max(abs(floor-z)) <= .03, (key, floor)
        for path in sites.paths(stop):
            line = s.LineString([pt(*p) for p in path])
            assert not len(layout.houses.query(line, predicate='dwithin', distance=1.05)), key
            assert min(line.distance(p) for p in busy) > 1.05
            steps = layout.floor.sample(s.get_coordinates(s.segmentize(line, .33)))
            assert steps is not None and max(abs(steps-z)) < .22, (key, steps)
            for box in (s.box(-2.83,-1.14,-1.29,-.56), s.box(-3.43,-2.70,-2.85,-1.16)):
                assert s.LineString(path).distance(box) > .42
        print(key, 'road edge, objective, landmark, maximum support error (m)',
              *(round(n, 4) for n in (edge, objective, landmark, max(abs(floor-z)))))
    print('PASS 4 inventory windows, 2 cargo stops, 12 tables and 24 routes')


if __name__ == '__main__':
    check()

"""Check the service bays against the saved street plan and terrain in metres."""
import json
import math
from pathlib import Path
import sys

import numpy as np
import shapely as s

HERE = Path(__file__).resolve().parent
LINKS = HERE.parent / 'StreetLinks'
sys.path.insert(0, str(LINKS))
from plan_details import footprints, line, reservations, unpack
from plan_links import Layout, RIVER, direction, normal, rect, yaw
from Districts import skyline


def check():
    rows = json.loads((HERE / 'yards.json').read_bytes())
    city = Layout()
    existing, boxes = reservations(city)
    details = unpack(LINKS / 'details.json.gz')
    protected = s.STRtree([*city.protected.geometries, *(s.box(*b).buffer(3) for b in boxes),
                           *(line(row['walk']).buffer(1.14) for row in details)])
    obstacles = s.STRtree([*existing.geometries, *footprints(details)])
    fittings = s.STRtree([s.Point(x, y) for group in unpack(LINKS / 'fronts.json.gz')
                          for _, x, y, *_ in group['parts']])
    bank = np.fromfile(RIVER / 'surfaces.bin', 'u1') == 0
    grass = np.fromfile(RIVER / 'cover.bin', 'u1')[bank]
    lawns = s.STRtree(city.floor.index.geometries[np.flatnonzero(grass)])
    assert len(rows) == len({row['lot'] for row in rows}) == 16
    assert sum(row['pose'][1] < 0 for row in rows) == 8
    gap = min(math.dist(a['pose'][:2], b['pose'][:2]) for a in rows for b in rows if a != b)
    assert gap > 100
    level = []
    for row in rows:
        i, side = row['lot'], row['side']
        lot = city.lots[i]
        assert i in city.active - skyline.PROTECTED and side in (1, 3), i
        assert not lot['accessible'] and not lot['interior'] and lot['kind'] == 'scenery', i
        p, q = np.array(lot['p'][side:side+2])
        t = direction(p, q)
        n = normal(t)
        wall = p + row['along']*t
        x, y, z, angle = row['pose']
        c = np.array([x, y])
        assert math.dist(c, wall + n*1.35) < .001 and abs(angle-yaw(n)) < .001, i
        # Keep the whole climb and exit envelope off routes, furniture and sites.
        pad = rect(c + n*.7, n, 3.3, 4.8)
        assert not protected.query(pad, predicate='intersects').size, i
        assert not lawns.query(pad, predicate='intersects').size, i
        assert not fittings.query(s.Point(wall), predicate='dwithin', distance=2.2).size, i
        assert not obstacles.query(pad, predicate='dwithin', distance=1.5).size, i
        assert all(j == i for j in city.houses.query(pad, predicate='dwithin', distance=1.5)), i
        heights = city.sample(rect(c, n, 1.05, 1.80))
        assert heights is not None and abs(z-min(heights)) < .001 and np.ptp(heights) < .013, i
        wheels = city.floor.sample([c + u*n + v*t for u in (-.3, .3) for v in (-.62, .62)])
        assert wheels is not None and max(abs(wheels-z)) < .015, i
        level.append(np.ptp(wheels))
        exits = city.floor.sample([c + u*n + v*t for u, v in (
            (1.35, 0), (1.35, .9), (1.35, -.9), (.85, 1.65), (.85, -1.65))])
        assert exits is not None and max(abs(exits-z)) < .04, i
        walk = line(row['walk'])
        assert math.dist(walk.coords[0], c + n*1.70) < .001, i
        assert walk.distance(rect(c, n, 1.05, 1.80)) > 1.10, i
        assert not obstacles.query(walk, predicate='dwithin', distance=1.15).size, i
        assert not city.houses.query(walk, predicate='dwithin', distance=1.15).size, i
        assert not any(shape.intersects(walk) for shape in city.restricted), i
        end = s.Point(walk.coords[-1])
        assert any(abs(line(road['p']).distance(end) - road['w']*.32 - 3.2) < .001
                   for road in city.roads if road['name'] == row['street']), i
        xyz = np.asarray(row['walk'])
        surface = city.floor.sample(xyz[:, :2])
        assert surface is not None and np.max(abs(surface-xyz[:, 2])) < .001, i
        assert np.max(abs(np.diff(surface)) / np.linalg.norm(np.diff(xyz[:, :2], axis=0), axis=1)) < .15, i
    print(len(rows), 'bays on', len({r['street'] for r in rows}), 'streets, shortest separation',
          round(gap, 2), 'm, greatest wheel height spread', round(max(level)*1000, 2), 'mm')


if __name__ == '__main__':
    check()

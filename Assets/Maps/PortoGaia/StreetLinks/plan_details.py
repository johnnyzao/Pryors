"""Fit extra groups into gaps in the existing Porto street plan, in metres."""
from collections import Counter
import gzip
import json
import random
import sys

import numpy as np
import shapely as s

from fronts import unpack
from plan_links import DEST, HERE, Layout, direction, districts, lane, normal
from reservations import blocked, limits
from through_routes import footprints

sys.path.insert(0, str(HERE.parent / 'Stadium/Apron'))
import forecourt
from Selling import selling

OUTPUT = HERE / 'details.json.gz'


def line(points):
    return s.LineString([p[:2] for p in points])


def reservations(city):
    """Keep the original plan intact, including routes added after StreetLinks."""
    groups = unpack(DEST)
    paths = unpack(HERE / 'paths.json.gz')
    morro = unpack(HERE.parent / 'Districts/morro_walk.json.gz')
    apron, approaches, _ = forecourt.layout(lambda x, y, hint: hint)
    occupied = footprints(groups)
    occupied.extend(footprints([dict(parts=[part]) for part in apron + morro['parts']
                                if part[0] not in ('Oak', 'Olive', 'Cork', 'Rosemary', 'Shrub')]))
    protected = list(city.protected.geometries)
    protected.extend(line(row['walk']).buffer(1.14) for row in groups + paths)
    protected.extend(line(route).buffer(1.4) for route in morro['walks'] + approaches)
    protected.extend(line(route).buffer(1.4) for route in unpack(HERE / 'aliados.json.gz')['probes'])
    city.protected = s.STRtree(protected)
    s.prepare(city.protected.geometries)
    outlines = districts.outlines()
    boxes = [limits(city.lots[i]['p']) for i in outlines]
    boxes.extend(limits(p) for p in [*outlines.values(), *selling.exclusions()] if p)
    return s.STRtree(occupied), boxes


def arrangements(kind, south, rng):
    """Orient the wide seats toward the river, keep the steep streets narrow."""
    lamp = 'StreetLamp' if kind in ('avenue', 'ramp') else 'PortoCathedral'
    stone = 'PortoCorujeira'
    seat = stone if south else 'Bench'
    if kind == 'quay':
        rows = [[(seat, -2.05), ('LitterBin', 0), (seat, 2.05)],
                [(lamp, -2.38), (stone, 0), ('Planter', 2.55)],
                [('Bench', 0), ('LitterBin', 1.8)]]
    elif kind == 'avenue':
        rows = [[('Planter', -2.65), (stone, 0), ('Planter', 2.65)],
                [(lamp, -2.3), (seat, 0), ('LitterBin', 2.1)],
                [('Planter', -1.35), ('Planter', 1.35), (lamp, 3.2)]]
    elif kind == 'ramp':
        rows = [[(lamp, -1.25), ('LitterBin', 1.25)],
                [('Bollard', -2.9), ('Bollard', 0), ('Bollard', 2.9)]]
    else:
        rows = [[(seat, 0), ('Planter', 2.48)],
                [('Planter', -1.05), (lamp, 1.05)],
                [('Bench', -.85), ('LitterBin', 1.05)]]
    rng.shuffle(rows)
    compact = [[(lamp, 0)], [('Bollard', -1.48), ('Bollard', 1.48)]]
    if kind != 'ramp':
        compact.append([('LitterBin', 0)])
    rng.shuffle(compact)
    return rows + compact


def bake():
    city = Layout()
    occupied, boxes = reservations(city)
    for i, road in enumerate(city.roads):
        kind = road['kind']
        if kind not in ('street', 'avenue', 'quay', 'ramp'):
            continue
        axis = line(road['p'])
        south = axis.centroid.y > 0
        for side in (-1, 1):
            if kind == 'quay' and (side > 0) != south:
                continue
            rng = random.Random(7319 * i + 37 + side)
            at = rng.uniform(9, 15)
            previous = None
            while at < axis.length - 9:
                a, b = [np.array(axis.interpolate(at+k).coords[0]) for k in (-.4, .4)]
                t = direction(a, b)
                out = normal(t) * side
                c = (a+b)/2 + out*(road['w']*.32 + rng.uniform(1.66, 1.89))
                at += rng.uniform(3.2, 5.2)
                # Only fill a genuine gap on this side of the road.
                if occupied.query(s.Point(c), predicate='dwithin', distance=10.5).size:
                    continue
                walk = lane(c + out*1.72, t, -4.25, 4.25)
                if (occupied.query(walk, predicate='dwithin', distance=1.12).size
                        or city.protected.query(s.Point(c), predicate='intersects').size):
                    continue
                along = t * rng.choice((-1, 1))
                for row in arrangements(kind, south, rng):
                    signature = tuple(k for k, _ in row)
                    if signature == previous:
                        continue
                    parts = [city.prop(k, c + along*u, -out if k == 'StreetLamp' or kind == 'quay'
                                       else out) for k, u in row]
                    if any(part is None for part in parts):
                        continue
                    area = s.union_all([part[0] for part in parts])
                    candidate = dict(lots=[], bounds=area.bounds, walk=walk.coords)
                    if blocked(candidate, set(), boxes):
                        break
                    if city.submit(kind, [], area, walk, [part[1] for part in parts]):
                        city.groups[-1]['road'] = i
                        previous = signature
                        at += rng.uniform(12, 21) if kind != 'ramp' else rng.uniform(16, 25)
                        break
    return city.groups


if __name__ == '__main__':
    result = bake()
    print(len(result), 'groups on', len({g['road'] for g in result}), 'road sections')
    print(Counter(g['role'] for g in result))
    print(Counter(p[0] for g in result for p in g['parts']))
    if '--check' in sys.argv:
        assert result == unpack(OUTPUT), 'Street details require a fresh bake'
    else:
        OUTPUT.write_bytes(gzip.compress(json.dumps(result, separators=(',', ':')).encode(), mtime=0))

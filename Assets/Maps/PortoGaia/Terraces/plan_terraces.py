"""Fit complete cafe groups to the existing Porto plans. Desktop Python only."""
from collections import Counter
import gzip
import json
import math
from pathlib import Path
import random
import sys

import numpy as np
import shapely as s

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE.parent / 'StreetLinks'))
from plan_details import line, reservations, unpack, footprints
from plan_links import Layout, direction, normal, rect, lane, yaw
import porto_squares
from install_terraces import PLAN, MESHES, write_review


def square_obstacles():
    """Include the original tree surrounds, planting and unlit street furniture."""
    for _, _, _, _, objects in porto_squares.geometry():
        for kind, poses in objects.items():
            for x, y, _, _, scale in poses:
                radius = math.hypot(*scale[:2])/2 if kind == 'Box' else {
                    'Bench': 1.0, 'Bollard': .15, 'StreetLamp': .25
                }.get(kind, 1.2)
                yield s.Point(x/100, y/100).buffer(radius)
    yield s.Point(286.5, -536).buffer(3.55)  # Batalha kiosk, including the apron


def frontage(city, lot):
    a, b = np.array(city.lots[lot]['p'][:2])
    return (a+b)/2, direction(b, a)


def frame(angle):
    a = math.radians(angle)
    return np.array([math.cos(a), math.sin(a)])


def setting(city, at, heading, kind, square, rng, red):
    """Dimensions are measured in metres here, centimetres in the editor plan.

    D = served dining table, W = timber, P = pair, R = round, T = three seats.
    """
    t = frame(heading)
    n = normal(t)
    timber = kind in ('D', 'W')
    top = .76 if timber else .735
    parts = []

    def add(key, pos, angle, z):
        parts.append([key, *[round(float(v)*100, 2) for v in [*pos, z]], round(float(angle), 3)])

    def feet(key, pos, angle, dx, dy):
        z = city.floor.sample(s.get_coordinates(rect(pos, frame(angle), dx, dy))[:4])
        if z is None or np.ptp(z) > .022:
            return False
        # A square has a separate 15 mm paving layer above the collision plane.
        add(key, pos, angle, min(z) + (.015 if square else 0) - .001)
        return True

    if timber:
        if not feet('Table', at, heading+90, .80, 1.35):
            return None
        seats = [(at + t*dx + n*side*rng.uniform(.71, .75), heading-90*side)
                 for side in (-1, 1) for dx in (-.34, .34)]
    else:
        if not feet('PlasticTable', at, heading, .45, .45):
            return None
        angles = {'P': [4, 179], 'R': [0, 90, 180, 270], 'T': [9, 128, 248]}[kind]
        seats = []
        for a in angles:
            angle = heading+a+rng.uniform(-4, 4)
            seats.append((at + frame(angle)*rng.uniform(.76, .81), angle+180))
    for pos, angle in seats:
        key = 'PlasticChairRed' if red else 'PlasticChair'
        if not feet(key, pos, angle+rng.uniform(-7, 7), .48, .50):
            return None
    surface = parts[0][3]/100 + top
    if kind == 'D':
        turn = heading + rng.choice((0, 180))
        for key in ('HomeSupper_Table', 'HomeSupper_Glasses'):
            add(key, at, turn, surface)
    elif rng.random() < (.63 if kind == 'P' else .85):
        add(rng.choice(('MarketGoods_Water', 'MarketGoods_Red')),
            at + t*rng.uniform(-.19, -.04) + n*rng.uniform(-.24, .24),
            heading+rng.uniform(-65, 65), surface)
        if rng.random() < .48:
            add('MarketGoods_Water', at + t*.18 + n*rng.uniform(-.16, .16),
                heading+rng.uniform(90, 220), surface)
    return parts


class Survey:
    def __init__(self):
        self.city = city = Layout()
        occupied, boxes = reservations(city)
        details = unpack(HERE.parent / 'StreetLinks/details.json.gz')
        self.furniture = s.STRtree([*occupied.geometries, *footprints(details),
                                    *square_obstacles()])
        protected = list(city.protected.geometries)
        protected.extend(line(g['walk']).buffer(1.14) for g in details)
        protected.extend(s.box(*bounds).buffer(3) for bounds in boxes)
        self.squares = [s.Polygon(item['p']) for item in city.map['squares']]
        # Identify existing buffers by geometry instead of depending on their order.
        self.hosts = {}
        for key, shape in [(i+1, p.buffer(3)) for i, p in enumerate(self.squares)] + [
                (lot, city.poly[lot].buffer(4.5)) for lot in (253, 360)]:
            self.hosts[key] = protected.index(shape)
        self.protected = s.STRtree(protected)
        self.groups = []
        self.reserved = []

    def offer(self, name, centre, axis, side, pattern, host=None):
        """One entire terrace or nothing. A clear path runs along the serving side."""
        row_count = len(pattern)
        width = max(map(len, pattern))
        square = host in (2, 3, 5, 6)
        span = 2.96*(width-1) + 2.56
        depth = 3.48*(row_count-1) + 2.52
        area = rect(centre, axis, span, depth)
        path = lane(centre + normal(axis)*side*(depth/2+1.23), axis,
                    -span/2-.65, span/2+.65)
        envelope = area.union(path.buffer(1.1))
        if square and not self.squares[host-1].contains(envelope):
            return False
        if set(self.protected.query(area, predicate='intersects')) - {self.hosts.get(host)}:
            return False
        if any(envelope.distance(prev) < 1.15 for prev in self.reserved):
            return False
        if self.furniture.query(area, predicate='dwithin', distance=1.15).size:
            return False
        if self.furniture.query(path, predicate='dwithin', distance=1.10).size:
            return False
        if self.city.houses.query(path, predicate='dwithin', distance=1.1).size:
            return False
        if set(self.city.houses.query(area, predicate='dwithin', distance=2.15)) - {host}:
            return False
        route = s.get_coordinates(s.segmentize(path, 1.25))
        z = self.city.floor.sample(route)
        if z is None or max(abs(np.diff(z))) > .17:
            return False
        rng = random.Random(name)
        tables = []
        # A cafe usually orders one chair finish. Keep the red version local.
        red = name in ('BatalhaSouth', 'Quay37_3', 'Quay00_2', 'Street49_2',
                       'Street12_4', 'Street11_1', 'Street48_3', 'Street53_1')
        for j, row in enumerate(pattern):
            for k, kind in enumerate(row):
                position = (centre + axis*((k-(len(row)-1)/2)*2.96 + rng.uniform(-.06, .06))
                            + normal(axis)*((j-(row_count-1)/2)*3.48 + rng.uniform(-.035, .035)))
                parts = setting(self.city, position, yaw(axis) + rng.uniform(-5, 5),
                                kind, square, rng, red)
                if parts is None:
                    return False
                tables.append(parts)
        walk = np.round(np.column_stack((route, z))*100, 2).tolist()
        self.reserved.append(envelope)
        self.groups.append(dict(name=name, bank='Gaia' if centre[1] > 0 else 'Ribeira',
                                walk=walk, tables=tables))
        return True

    def cafes(self):
        for lot, name, x, row in [(360, 'Vilar', -3.2, 'PTDWP'), (253, 'Tavern', 4.1, 'WDT')]:
            origin, t = frontage(self.city, lot)
            door = 10.4 if lot == 360 else -4.2
            assert abs(door-x) - ((len(row)-1)*1.48 + 1.28) > 2.4
            assert self.offer(name, origin + t*x - normal(t)*2.02, t, -1, [row], lot), name

    def plazas(self):
        # Offset from each plaza centre in east/south metres. Leave Sao Domingos'
        # diagonal, Batalha's centre and the Gaia planted islands untouched.
        for host, name, x, y, angle, side, rows in [
                (2, 'Domingos', 15, 7, 90, 1, ['WDP', 'TRP']),
                (3, 'Batalha', 22.9, -9.0, 90, -1, ['PTDR']),
                (3, 'BatalhaSouth', 22.9, 9.0, 90, -1, ['PTR']),
                (5, 'Marinha', 11, -9, 90, 1, ['DWWT', 'TPR']),
                (6, 'Magalhaes', -10, -13, 0, -1, ['PRTD', 'WWP'])]:
            c = self.squares[host-1].centroid
            assert self.offer(name, np.array([c.x+x, c.y+y]), frame(angle), side, rows, host), name

    def pavements(self):
        for idx in (0, 37, 12, 49, 53, 27, 33, 57, 20, 15, 34, 32, 11, 48, 39, 2):
            road = self.city.roads[idx]
            river = road['kind'] == 'quay'
            axis = line(road['p'])
            sides = [1 if idx == 37 else -1] if river else [-1, 1]
            # Try several gaps per street, with long breaks between cafes.
            attempts = [(d, side) for d in np.arange(14, axis.length-12, 2.65) for side in sides]
            rng = random.Random(217 + idx)
            rng.shuffle(attempts)
            count = 0
            for d, side in attempts:
                if count >= (6 if river else 4 if axis.length > 500 else 1):
                    break
                p, q = (np.array(axis.interpolate(d+i).coords[0]) for i in (-.5, .5))
                t = direction(p, q)
                c = (p+q)/2 + normal(t)*side*(road['w']*.32 + 2.18)
                if any(np.linalg.norm(c-np.array(p.centroid.coords[0])) < 83 for p in self.reserved):
                    continue
                name = ('Quay' if river else 'Street') + f'{idx:02d}_{count+1}'
                row = rng.choice(('PTR', 'DWP', 'PTP', 'WTP', 'TRP'))
                if self.offer(name, c, t, side, [row]):
                    count += 1


def bake():
    survey = Survey()
    survey.cafes()
    survey.plazas()
    survey.pavements()
    groups = survey.groups
    for key in MESHES.values():
        assert (ROOT/'Content'/key.removeprefix('/Game/')).with_suffix('.uasset').is_file(), key
    for bank in ('Ribeira', 'Gaia'):
        selected = [g for g in groups if g['bank'] == bank]
        assert len(selected) >= 8 and any(g['name'].startswith('Quay') for g in selected)
    print(Counter(g['bank'] for g in groups), 'groups')
    print(Counter(p[0] for g in groups for table in g['tables'] for p in table))
    return groups


if __name__ == '__main__':
    result = bake()
    if '--check' in sys.argv:
        assert result == json.loads(gzip.decompress(PLAN.read_bytes())), 'Stale terraces'
    else:
        PLAN.write_bytes(gzip.compress(json.dumps(result, separators=(',', ':')).encode(), mtime=0))
    write_review(result)

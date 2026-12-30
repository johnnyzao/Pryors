"""Fit street furniture and open masonry returns to the two Porto banks.

Run in desktop Python with NumPy and Shapely 2.2. The Unreal installer consumes
the baked groups, so neither dependency is needed in the editor or the game.
Coordinates are east, south, height in metres. A prop faces local +X in Unreal.
"""
from collections import Counter, defaultdict
import gzip
import json
import math
from pathlib import Path
import random
import sys

import numpy as np
import shapely as s
from shapely.affinity import rotate, scale

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RIVER = HERE.parent / 'River'
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / 'Tools'), str(RIVER / 'Facades'), str(HERE.parent)]
from Districts import plan as districts
import facades
import porto_streets

DEST = HERE / 'groups.json.gz'
# Dedicated scenery, site replacements, garden and bridge approaches.
SPECIAL = {39, 79, 81, 88, 90, *range(213, 220), 229, 236, 237, 241, 253, 260, 262,
           288, 295, 357, 360, 422, 453, 458, 459, 464, 467, 468, 469, 470,
           471, 474, 475, 476}
# Footprints on the ground, forward x across. The tall lamp arm projects over
# the pavement. Its 24 cm base is the only part in the walking envelope.
FEET = {'Bench': (.62, 1.80), 'PortoCorujeira': (.49, 2.48),
        'StreetLamp': (.24, .24), 'PortoCathedral': (.26, .26),
        'Planter': (.60, 1.40), 'LitterBin': (.48, .48), 'Bollard': (.16, .16)}


def normal(t):
    return np.array([-t[1], t[0]])


def direction(a, b):
    d = np.asarray(b) - a
    return d / np.linalg.norm(d)


def yaw(t):
    return math.degrees(math.atan2(t[1], t[0]))


def rect(c, t, length, width):
    x, y = t * (length / 2), normal(t) * (width / 2)
    return s.Polygon([c-x-y, c+x-y, c+x+y, c-x+y])


def lane(c, t, start, end):
    return s.LineString([c + t * start, c + t * end])


class Ground:
    """Use the source triangle planes, including the 06 kerb profile."""
    def __init__(self):
        data = json.loads((RIVER / 'terrain.json').read_bytes())
        raw = np.asarray(data['positions']).reshape(-1, 3)[:, [0, 2, 1]]
        base = raw[np.asarray(data['indices']).reshape(-1, 3)]
        layers = np.fromfile(RIVER / 'surfaces.bin', 'u1')
        with (RIVER / 'streets.bin').open('rb') as f:
            streets = [np.fromfile(f, '<f4', int.from_bytes(f.read(4), 'little') * 9)
                       .reshape(-1, 3, 3) for _ in range(6)]
        self.tri = np.concatenate([base[layers == 0], *streets])
        self.index = s.STRtree(s.polygons(self.tri[:, :, :2]))

    def sample(self, points):
        pts = np.asarray(points)
        i, j = self.index.query(s.points(pts), predicate='intersects')
        if len(set(i)) != len(pts):
            return None
        a = self.tri[j]
        n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
        if (abs(n[:, 2]) < 1e-10).any():
            return None
        z = np.zeros(len(pts))
        z[i] = a[:, 0, 2] - ((pts[i] - a[:, 0, :2]) * n[:, :2]).sum(1) / n[:, 2]
        return z if min(z) >= 3.75 else None


class Layout:
    def __init__(self):
        self.map = json.loads((RIVER / 'layout.json').read_bytes())
        game = json.loads((RIVER / 'game.json').read_bytes())
        self.lots = self.map['buildings']
        self.poly = [s.Polygon(b['p']) for b in self.lots]
        self.houses = s.STRtree(self.poly)
        scenery = {int(key.split('/')[0]) for key in facades.DOORS}
        scenery = {i for i in scenery if self.lots[i]['kind'] == 'scenery'}
        self.active = (facades.active_lots(scenery, game['reserved']) - SPECIAL
                       - set(districts.outlines()))
        self.roads = self.map['roads']
        road, _, _, _, _, tables, crossings = porto_streets.design(self.map)
        clear = [road.buffer(.78), tables.buffer(3.2), crossings.buffer(3.2)]
        clear.extend(s.Polygon(a['p']).buffer(3) for a in self.map['squares'])
        clear.extend(s.LineString(r['p']).buffer(.5 * r['w'] + 2.5)
                     for r in self.roads + self.map['access']
                     if r['kind'] in ('lower', 'upper', 'access', 'stairs'))
        clear.extend(p.buffer(4.5) for i, p in enumerate(self.poly) if i not in self.active)
        clear.extend(s.Point(a['x'], a['y']).buffer(6) for k in ('lojas', 'caixas', 'paragens',
                     'entradas', 'cais') for a in game[k])
        clear.extend(s.Point(*p[:2]).buffer(5) for group in
                     json.loads((RIVER / 'arrivals.json').read_bytes()) for p in group['slots'])
        clear.extend(s.Polygon(p).buffer(4.5) for p in districts.outlines().values() if p)
        # Additional occupied envelopes outside the building polygons.
        sx, sy, _, az = districts.STADIUM
        clear.extend([s.box(-506, -430, -460, 457), s.box(381, -194, 419, 194),
                      s.box(535, -190, 575, 190), s.box(-159, 266, -12, 368),
                      s.box(75, -332, 161, -205), s.box(112, -363, 144, -332),
                      s.box(298, -574, 322, -562), s.Point(226.23, -610).buffer(6),
                      s.Point(-255, -724).buffer(19), s.Point(31, -728).buffer(22),
                      s.Point(*districts.JUNCTION[:2]).buffer(24),
                      # 128 sides, the stadium walk and a clear passing lane.
                      rotate(scale(s.Point(sx, sy).buffer(1, quad_segs=32), *districts.STADIUM_RADII),
                             az).buffer(4.5 + 2.5)])
        self.restricted = list(clear)
        # Clear an eight-metre approach to every V3 threshold.
        for i in sorted(self.active):
            for kind, (x, y, _, _, _, _, angle) in facades.parts(i, self.lots[i]):
                if kind == 'Door0':
                    a = math.radians(angle)
                    clear.append(lane(np.array([x, y]), np.array([-math.sin(a), math.cos(a)]),
                                      0, 8).buffer(1.55))
        self.protected = s.STRtree(clear)
        self.floor = Ground()
        self.groups = []
        self.cells = defaultdict(list)

    @staticmethod
    def cells_for(poly):
        x, y, u, v = [math.floor(k / 12) for k in poly.bounds]
        for i in range(x, u+1):
            for j in range(y, v+1):
                yield i, j

    def free(self, area, walk, hosts, margin):
        if len(self.protected.query(area, predicate='intersects')):
            return False
        for i in self.houses.query(area, predicate='dwithin', distance=margin):
            if i not in hosts:
                return False
        if len(self.houses.query(walk, predicate='dwithin', distance=1.10)):
            return False
        for key in self.cells_for(area.union(walk).buffer(2)):
            for other, path in self.cells[key]:
                if (area.distance(other) < 1.2 or area.distance(path) < 1.10
                        or other.distance(walk) < 1.10):
                    return False
        return area.distance(walk) >= 1.10

    def submit(self, role, hosts, area, walk, parts, margin=2.1):
        if not parts or not self.free(area, walk, hosts, margin):
            return False
        route = s.get_coordinates(s.segmentize(walk, 1.4))
        z = self.floor.sample(route)
        if z is None or max(abs(np.diff(z)) / np.linalg.norm(np.diff(route, axis=0), axis=1)) > .28:
            return False
        for key in self.cells_for(area.union(walk)):
            self.cells[key].append((area, walk))
        self.groups.append(dict(role=role, lots=hosts,
                                bounds=[round(x, 3) for x in area.bounds],
                                walk=np.round(np.column_stack((route, z)), 3).tolist(),
                                parts=[[k, *[round(float(x), 5) for x in values]]
                                       for k, *values in parts]))
        return True

    def sample(self, area):
        corners = s.get_coordinates(area.exterior)[:4]
        return self.floor.sample([*corners, corners.mean(0)])

    def prop(self, kind, c, face):
        area = rect(c, face, *FEET[kind])
        z = self.sample(area)
        if z is None or np.ptp(z) > (.036 if kind in ('StreetLamp', 'Bollard') else .055):
            return None
        return area, (kind, *c, min(z) - .008, yaw(face), 1, 1, 1)

    def gateways(self):
        """Return the plinth around an open lane. Keep an unobstructed side route."""
        for side in (0, 2):
            edges = np.asarray([b['p'][side:side+2] for b in self.lots])
            axes = np.asarray([direction(a, b) for a, b in edges])
            for i in sorted(self.active):
                point, t = edges[i, 1], axes[i]
                n = normal(t)
                along, across = (edges[:, 0] - point) @ t, (edges[:, 0] - point) @ n
                near = np.where((axes @ t > .94) & (along > 3.15) &
                                (along < 18) & (abs(across) < 3.8))[0]
                if not len(near):
                    continue
                j = int(near[np.argmin(along[near])])
                if j not in self.active:
                    continue
                rng = random.Random(9127*i + 1613*j + side)
                flipped = rng.choice((True, False))
                a, b = (edges[j, 0], point) if flipped else (point, edges[j, 0])
                forward = -axes[j] if flipped else t
                inward = -normal(axes[j]) if flipped else -n
                gap = (b-a) @ forward
                # Set the wall into the reveal, away from doors and windows.
                corner = a + inward * rng.uniform(.7, 1.55)
                opening = min(4.6, 2.44 + max(0, gap-5) * .22)
                reach = min(gap - opening, rng.uniform(2.6, 5.4))
                if reach < .64:
                    continue
                width = rng.choice((.32, .40, .46))
                length = reach + .03
                c = corner + forward * ((reach - .03)/2)
                area = rect(c, forward, length+.06, width+.16)
                z = self.sample(area)
                if z is None or np.ptp(z) > .52:
                    continue
                h = rng.choice((.77, .97, 1.07, 1.31, 1.53))
                low, top = min(z)-.16, max(z)+h
                pieces = [('Wall', *c, (low+top)/2, yaw(forward), length, width, top-low),
                          ('Coping', *c, top+.045, yaw(forward), length+.046, width+.064, .09)]
                if length > 1.33:
                    pier = corner + forward*(reach-.23)
                    head = top + rng.uniform(.16, .34)
                    pieces.extend([('Wall', *pier, (low+head)/2, yaw(forward), .44, width+.10, head-low),
                                   ('Coping', *pier, head+.052, yaw(forward), .50, width+.16, .104)])
                walkway = lane(corner + forward*(reach + opening/2), inward, -3.4, 6.25)
                if self.poly[j].distance(area) < 2.30:
                    continue
                self.submit('lane', [i, j], area, walkway, pieces, margin=1.6)

    def bed(self, c, t, face, rng, deep):
        """Stone surround, recessed soil and rooted V2 planting on a flat top."""
        length = rng.uniform(3.75, 5.2) if deep else rng.uniform(2.7, 4.25)
        width = rng.uniform(2.45, 2.95) if deep else rng.uniform(1.45, 2.02)
        area = rect(c, t, length, width)
        z = self.sample(area)
        if z is None or np.ptp(z) > .33:
            return False
        low, top = min(z) - .12, max(z) + rng.choice((.44, .62, .83, 1.02))
        soil = top - .095
        edge = .24
        parts = [('Soil', *c, (soil+low)/2, yaw(t), length-2*edge, width-2*edge, soil-low)]
        for sign in (-1, 1):
            parts.append(('Wall', *(c + face*sign*(width-edge)/2), (top+low)/2, yaw(t),
                          length, edge, top-low))
            parts.append(('Wall', *(c + t*sign*(length-edge)/2), (top+low)/2, yaw(t),
                          edge, width-2*edge, top-low))
        tree = deep or rng.random() < .66
        if tree:
            scale = rng.uniform(1.1, 1.42) if deep else rng.uniform(.94, 1.23)
            species = rng.choice(('Olive', 'Oak', 'Oak', 'Cork') if deep else ('Olive', 'Oak', 'Oak'))
            if species == 'Cork':
                scale = min(scale, 1.12)
            parts.append((species, *(c - t * length * .13), soil-.025, rng.uniform(0, 360), *([scale]*3)))
        for sign in ((1,) if tree else (-1, 1)):
            scale = min((width-2*edge)*.60, rng.uniform(.55, .81))
            parts.append((rng.choice(('Rosemary', 'Shrub')), *(c + t * length * .23 * sign),
                          soil-.025, rng.uniform(0, 360), *([scale]*3)))
        gap = width / 2
        if deep:
            seat = self.prop(rng.choice(('Bench', 'PortoCorujeira')), c + face*(gap+.56), face)
            if seat:
                area = area.union(seat[0])
                parts.append(seat[1])
                gap += 1
        return self.submit('court' if deep else 'treepit', [], area,
                           lane(c + face*(gap+1.50), t, -length/2-.8, length/2+.8),
                           parts, margin=3.4 if tree else 2.1)

    def pavements(self):
        """Stagger lights, seats and planted stone across opposite footways."""
        for i, r in enumerate(self.roads):
            if r['kind'] not in ('avenue', 'street', 'ramp', 'quay'):
                continue
            road = s.LineString(r['p'])
            for sign in (-1, 1):
                rng = random.Random(37 * i + sign + 4)
                wide = r['kind'] in ('avenue', 'quay')
                at = rng.uniform(11, 28)
                lamps = 'StreetLamp' if wide or r['kind'] == 'ramp' else 'PortoCathedral'
                previous = None
                while at < road.length - 10:
                    p, q = [np.asarray(road.interpolate(at+k).coords[0]) for k in (-.6, .6)]
                    t = direction(p, q)
                    face = normal(t) * sign
                    curb = (p+q)/2 + face*(r['w']*.32)
                    at += rng.uniform(13, 30) if wide else rng.uniform(16, 36)
                    # Near the water, keep to the dry bank and away from the quays.
                    if r['kind'] == 'quay' and (curb[1] > 0) != (sign > 0):
                        continue
                    if previous != 'bed' and rng.random() < (.55 if wide else .25):
                        if self.bed(curb + face*2.35, t, face, rng, False):
                            previous = 'bed'
                            continue
                    options = [[(lamps, 0)], [('Bench', 0), ('LitterBin', 1.95)],
                               [(lamps, -2.35), ('PortoCorujeira', 0)],
                               [('Planter', -1.6), ('Bench', .48), ('Planter', 2.5)],
                               [('Bollard', -1.68), ('Bollard', 1.68)],
                               [('PortoCorujeira', 0), ('Planter', 2.48)],
                               [('Planter', 0), ('LitterBin', 1.4), (lamps, -1.85)]]
                    chair = rng.choice(('Bench', 'PortoCorujeira'))
                    options += [[(chair, -1.98), (chair, 1.98), ('LitterBin', 0)],
                                [('Planter', -1.3), ('Planter', 1.3)]]
                    selection = rng.choices(options, weights=(6, 3, 3, 2, 2, 2, 3, 2, 1))[0]
                    for row in (selection, rng.choice(options), [(lamps, 0)], [('Bollard', -1.6), ('Bollard', 1.6)]):
                        signature = tuple(k for k, _ in row)
                        if signature == previous:
                            continue
                        c = curb + face*rng.uniform(1.53, 1.90)
                        places = [self.prop(k, c+t*offset, -face if k == 'StreetLamp' else face)
                                  for k, offset in row]
                        if any(p is None for p in places):
                            continue
                        area = s.union_all([p[0] for p in places])
                        route = lane(c + face*1.72, t, -3.7, 3.7)
                        if self.submit('footway', [], area, route, [p[1] for p in places]):
                            previous = signature
                            break

    def courts(self):
        """Plant the deeper spaces behind the housing rows, clear of the street."""
        for i in sorted(self.active):
            a, b = np.asarray(self.lots[i]['p'][2:4])
            t = direction(a, b)
            out = normal(t)
            rng = random.Random(i*377+12)
            for f in rng.sample([.25, .48, .73], 3):
                c = a + (b-a)*f + out*rng.uniform(6.5, 11)
                if self.bed(c, t, -out, rng, True):
                    break

    def make(self):
        self.gateways()
        self.pavements()
        self.courts()
        return self.groups


def summary(groups):
    print('Groups', len(groups), dict(Counter(g['role'] for g in groups)))
    for bank, sign in [('Ribeira', -1), ('Gaia', 1)]:
        rows = [g for g in groups if sign*g['bounds'][1] > 0]
        print(bank, dict(Counter(g['role'] for g in rows)),
              dict(Counter(p[0] for g in rows for p in g['parts'])))


if __name__ == '__main__':
    result = Layout().make()
    summary(result)
    DEST.write_bytes(gzip.compress(json.dumps(result, separators=(',', ':')).encode(), mtime=0))

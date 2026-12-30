"""Find open passages from pavement to pavement and measure grades on the way."""
from collections import defaultdict
import gzip
import json
from heapq import heappop, heappush

import numpy as np
import shapely as s

from plan_links import FEET, direction, rect, Layout, DEST, HERE


def footprints(groups):
    shapes = []
    for group in groups:
        parts = []
        for kind, x, y, z, angle, w, d, h in group['parts']:
            if kind in ('Oak', 'Olive', 'Cork', 'Rosemary', 'Shrub'):
                continue
            a = np.radians(angle)
            t = np.array([np.cos(a), np.sin(a)])
            parts.append(rect(np.array([x, y]), t, *FEET.get(kind, (w, d))))
        shapes.append(s.union_all(parts))
    return shapes


class Routes:
    """Visibility graph. A lane must connect two different streets, with no U-turn."""
    def __init__(self, city):
        self.floor = city.floor
        self.groups = city.groups
        self.roads = city.roads
        self.pts = []
        self.stops = {}
        self.gates = {}
        self.edges = defaultdict(list)
        self.clear = 1.03
        areas = city.poly + footprints(city.groups) + city.restricted[3:]
        self.obstacles = s.STRtree(areas)
        self.crossings = s.union_all(city.restricted[:3]).buffer(self.clear)
        s.prepare(self.crossings)
        # Local corridors always use the surveyed points at the plinth mouths.
        for i, g in enumerate(city.groups):
            if g['role'] != 'lane':
                continue
            self.gates[i] = len(self.pts), len(self.pts)+1
            self.pts.extend([g['walk'][0][:2], g['walk'][-1][:2]])
        for i, r in enumerate(city.roads):
            if r['kind'] not in ('avenue', 'street', 'ramp', 'quay'):
                continue
            line = s.LineString(r['p'])
            for side in (-1, 1):
                rim = line.offset_curve(side * (r['w']*.32 + 3.40))
                for d in np.arange(2.4, rim.length, 3.65):
                    self.stops[len(self.pts)] = i
                    self.pts.append(rim.interpolate(d).coords[0])
        for i in sorted(city.active):
            corners = np.asarray(city.lots[i]['p'][:4])
            for j, p in enumerate(corners):
                u, v = direction(corners[j-1], p), direction(corners[(j+1) % 4], p)
                self.pts.extend([p+(u+v)*1.61, p+(u+v)*3.25])
        self.pts = np.array(self.pts)
        points = s.points(self.pts)
        bad = self.obstacles.query(points, predicate='dwithin', distance=self.clear)[0]
        keep = ~s.intersects(self.crossings, points)
        keep[bad] = False
        nodes = np.flatnonzero(keep)
        # Direct links between two pavements are irrelevant to passage routing.
        transit = np.asarray([i for i in nodes if i not in self.stops])
        rows, cols = s.STRtree(points[nodes]).query(points[transit], predicate='dwithin', distance=23)
        a, b = transit[rows], nodes[cols]
        pair = np.unique(np.sort(np.stack([a[a != b], b[a != b]], axis=1), axis=1), axis=0)
        lines = s.linestrings(self.pts[pair])
        blocked = self.obstacles.query(lines, predicate='dwithin', distance=self.clear)[0]
        ok = ~s.intersects(self.crossings, lines)
        ok[blocked] = False
        for (u, v), length in zip(pair[ok], s.length(lines[ok])):
            if length > .01:
                self.edges[u].append((v, length))
                self.edges[v].append((u, length))

    def approaches(self, root, other):
        """Stop at a pavement. Charge for turns to prefer legible longer sight lines."""
        origin, axis = self.pts[root], direction(self.pts[other], self.pts[root])
        queue = [(0., root, (root,))]
        reached = {root: 0.}
        found = {}
        while queue:
            cost, key, seq = heappop(queue)
            if cost > reached[key] or cost > 95.:
                continue
            if key in self.stops:
                stop = self.stops[key]
                found.setdefault(self.roads[stop]['name'], (cost, stop, seq))
                if len(found) == 4:
                    break
                continue
            for k, length in self.edges[key]:
                price = cost + length + 2.4
                if price >= reached.get(k, 96.):
                    continue
                offset = self.pts[k]-origin
                if offset @ axis < -1.35:
                    continue
                if key == root and offset @ axis < -.14*length:
                    continue
                reached[k] = price
                heappush(queue, (price, k, seq+(k,)))
        return found

    def measure(self, path):
        points = self.pts[list(path)]
        line = s.LineString(points)
        if not line.is_simple or line.length < 20:
            return None
        xy = s.get_coordinates(s.segmentize(line, .75))
        heights = self.floor.sample(xy)
        if heights is None:
            return None
        grade = np.diff(heights) / np.linalg.norm(np.diff(xy, axis=0), axis=1)
        if max(abs(grade)) > .28:
            return None
        return dict(metres=round(line.length, 2), grade=round(float(max(abs(grade))), 4),
                    plan=points.round(4).tolist(), walk=np.column_stack((xy, heights)).round(4).tolist())

    def search(self):
        chosen = []
        for i, (a, b) in self.gates.items():
            left, right = self.approaches(a, b), self.approaches(b, a)
            choices = sorted((u[0]+v[0], u, v) for n, u in left.items()
                             for m, v in right.items() if m != n)
            for _, (_, start, first), (_, end, last) in choices:
                route = self.measure(first[::-1] + last)
                if route:
                    route.update(group=i, roads=[start, end])
                    chosen.append(route)
                    break
        return chosen


def clip(floor, surface):
    """Split at every ground triangle. UV tangents stay in the shared XY frame."""
    ids = floor.index.query(surface, predicate='intersects')
    polygons = floor.index.geometries[ids]
    cuts = s.intersection(polygons, surface)
    triangles, parents = s.get_parts(s.constrained_delaunay_triangles(cuts),
                                    return_index=True)
    xy = s.get_coordinates(s.orient_polygons(triangles, exterior_cw=True))
    xy = xy.reshape(-1, 4, 2)[:, :3]
    base = floor.tri[ids[parents]]
    n = np.cross(base[:, 1]-base[:, 0], base[:, 2]-base[:, 0])
    d = xy-base[:, :1, :2]
    z = base[:, :1, 2] - (d*n[:, None, :2]).sum(2)/n[:, 2:3]
    xyz = np.dstack((xy, z+.013))
    stored = (xyz*100).round(2).astype('<f4')
    areas = np.cross(stored[:, 1]-stored[:, 0], stored[:, 2]-stored[:, 0])[:, 2]
    valid = areas < -.035
    assert abs(float(areas[valid].sum())/-20000 - surface.area) < .02
    return stored[valid].reshape(-1, 3).astype(float).round(2).tolist()


def bake(world):
    """Select independent cuts with one granite band at each street mouth."""
    routes = Routes(world).search()
    chosen = []
    lines = []
    for route in sorted(routes, key=lambda a: (a['grade'], a['metres'])):
        line = s.LineString(route.pop('plan'))
        if any(s.distance(line, other) < 2.8 for other in lines):
            continue
        outer = line.buffer(.98, cap_style='flat', quad_segs=5)
        assert not any(outer.intersects(poly) for poly in world.restricted)
        inner = outer.buffer(-.14, quad_segs=5)
        for at in (1.25, line.length-1.25):
            a, b = [line.interpolate(at+k).coords[0] for k in (-.05, .05)]
            band = rect(line.interpolate(at).coords[0], direction(np.array(a), b), .24, 2.25)
            inner = inner.difference(band)
        route['Walk'] = clip(world.floor, inner)
        route['Granite'] = clip(world.floor, outer.difference(inner))
        route['bank'] = 'Ribeira' if line.centroid.y < 0 else 'Gaia'
        lines.append(line)
        chosen.append(route)
    return sorted(chosen, key=lambda q: q['group'])


if __name__ == '__main__':
    world = Layout()
    world.groups = json.loads(gzip.decompress(DEST.read_bytes()))
    import aliados
    paths = bake(world)
    junction = aliados.bake(world, paths)
    fitted = json.dumps(junction, separators=(',', ':')).encode()
    (HERE / 'aliados.json.gz').write_bytes(gzip.compress(fitted, mtime=0))
    data = json.dumps(paths, separators=(',', ':')).encode()
    (HERE / 'paths.json.gz').write_bytes(gzip.compress(data, mtime=0))
    print(len(paths), 'pavement routes', round(sum(q['metres'] for q in paths)), 'm')
    for bank in ('Ribeira', 'Gaia'):
        selected = [q for q in paths if q['bank'] == bank]
        print(bank, len(selected), sum(len(q[k]) for q in selected
                                      for k in ('Walk', 'Granite')) // 3, 'triangles')

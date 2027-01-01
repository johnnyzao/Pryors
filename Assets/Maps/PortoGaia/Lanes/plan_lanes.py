"""Fit lane edges to existing Porto walls and survey a continuous route between the mouths."""
from collections import Counter
import gzip
import json
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
CITY = HERE.parent
ROOT = CITY.parents[2]
OUT = ROOT / 'output/porto-lanes'
sys.path[:0] = [str(ROOT / 'output/porto-street-details-31/deps'), str(CITY / 'StreetLinks')]
import shapely as s
from plan_links import Layout, direction, normal, rect, yaw, RIVER
from plan_details import line, footprints, unpack, reservations


def cm(points):
    return np.round(np.asarray(points) * 100, 3).tolist()


def reserve(city):
    existing, _ = reservations(city)
    details = unpack(CITY / 'StreetLinks/details.json.gz')
    objects = [*existing.geometries, *footprints(details)]
    clear = [*city.protected.geometries, *(line(g['walk']).buffer(1.1) for g in details)]
    grass = np.fromfile(RIVER / 'cover.bin', 'u1')[np.fromfile(RIVER / 'surfaces.bin', 'u1') == 0]
    clear.extend(city.floor.index.geometries[np.flatnonzero(grass)])
    for row in json.loads((CITY / 'ServiceYards/yards.json').read_bytes()):
        x, y, _, angle = row['pose']
        n = np.array([math.cos(math.radians(angle)), math.sin(math.radians(angle))])
        objects.append(rect(np.array([x, y]), n, 1.06, 1.8))
        clear.extend((rect(np.array([x, y]) + n*.7, n, 3.3, 4.8), line(row['walk']).buffer(.66)))
    for g in unpack(CITY / 'StreetActivity/activity.json.gz')['groups']:
        objects.extend(s.Point(x, y).buffer(1.02) for _, x, y, *_ in g['parts'])
        clear.append(line(g['walk']).buffer(1.05))
    for g in unpack(CITY / 'Terraces/terraces.json.gz'):
        objects.extend(s.Point(row[0][1]/100, row[0][2]/100).buffer(1.26) for row in g['tables'])
        clear.append(line(np.asarray(g['walk'])/100).buffer(1.05))
    adjacent = unpack(CITY / 'ShopFronts/fronts.json.gz') + unpack(CITY / 'Forecourts/sites.json.gz')
    objects.extend(line(r['p']).buffer(5) for r in city.roads if r['kind'] == 'stairs')
    for g in adjacent:
        objects.append(s.Polygon(np.asarray(g['polygon'])[:, :2]/100))
        clear.append(line(np.asarray(g['walk'])/100).buffer(1.05))
    return s.STRtree(objects + clear), s.STRtree(objects + city.poly + city.restricted)


def gaps(city):
    """Consider pairs of side walls with a useful overlap, including nonparallel lots."""
    seen = set()
    lots = {i: np.array(city.lots[i]['p'][:4]) for i in sorted(city.active)
            if not (city.lots[i]['interior'] or city.lots[i]['accessible'])}
    for i, (a, b, c, _) in lots.items():
        along, t = direction(a, b), direction(b, c)
        for j in city.houses.query(s.Point(b), predicate='dwithin', distance=15):
            j = int(j)
            pair = tuple(sorted((i, j)))
            if j not in lots or i == j or pair in seen:
                continue
            p, q, r, h = lots[j]
            if direction(p, q) @ along < 0:
                p, q, r, h = r, h, p, q
            width, offset = (p-b) @ along, (p-b) @ t
            if not (3.15 < width < 13 and abs(offset) < 6 and direction(p, q) @ along > .99):
                continue
            end = min((c-b) @ t, (h-b) @ t)
            if end - max(offset, 0) < 9 or (h-c) @ along < 3.1:
                continue
            seen.add(pair)
            yield pair, [(b, c, p, h), (p, h, b, c)]


def route(city, obstacles, origin, t, n, start, end, gap, strips):
    """Find a smooth path through existing staggered gateway walls and past yard bins."""
    longitudinal = np.linspace(start - .9, end + .9, math.ceil((end-start+1.8)/.55)+1)
    lateral = np.arange(.95, gap - .65, .18)
    xy = origin + longitudinal[:, None, None]*t + lateral[None, :, None]*n
    points = s.points(xy.reshape(-1, 2))
    cost = np.zeros(xy.shape[:2])
    for tree, clearance in ((obstacles, .90), (s.STRtree(strips), .77)):
        cost.flat[tree.query(points, predicate='dwithin', distance=clearance)[0]] = np.inf
    cost += (lateral - gap/2)**2
    delta = (lateral[:, None] - lateral)**2
    step = np.where(delta > .40**2, np.inf, delta*70)
    parent = []
    for k in range(1, len(cost)):
        choices = cost[k-1, :, None] + step
        parent.append(choices.argmin(axis=0))
        cost[k] += choices.min(axis=0)
    if not np.isfinite(cost[-1]).any():
        return
    seq = [cost[-1].argmin()]
    for previous in reversed(parent):
        seq.append(previous[seq[-1]])
    way = xy[np.arange(len(xy)), seq[::-1]]
    axis = line(way)
    if obstacles.query(axis, predicate='dwithin', distance=.84).size or min(axis.distance(g) for g in strips) < .74:
        return
    z = city.floor.sample(way)
    if z is None or max(abs(np.diff(z))/np.linalg.norm(np.diff(way, axis=0), axis=1)) > .21:
        return
    return np.column_stack([way, z])


# Width of the top including its lip, channel width and rise, all in metres.
FLORES_PLINTH = ((.24, 3.38), (8.62, 11.32))
PROFILES = {'Flores': (1.32, .21, .12), 'Kerb': (1.25, .20, .105),
            'Apron': (1.45, 0, .08), 'Setts': (.73, .20, .055),
            'Plinth': (.24, .21, .33), 'Gutter': (.17, .24, .105)}


def build(city, origin, t, n, start, end, style, seed, gap):
    width, drain, rise = PROFILES[style]
    length = end-start
    angle = yaw(t)
    depth = min(2 if style == 'Flores' else 1.4+.22*(seed % 4), length*.23)
    if style == 'Plinth':
        depth = .62
        rise = .26+.025*(seed % 5)
    middle = length-2*depth
    split = max(3, round(middle / (.54 if style == 'Flores' else .72 + .12*(seed % 4))))
    cuts = np.r_[start, np.linspace(start+depth, end-depth, split+1), end]
    strips = [rect(origin + t*((start+end)/2) + n*((width+drain)/2), t, length, width+drain)]
    if style == 'Flores':
        for a, b in FLORES_PLINTH:
            strips.append(rect(origin+t*((a+b)/2)+n*(gap-.10), t, b-a, .2))
    at = lambda a, b: origin + np.asarray(a)[..., None]*t + np.asarray(b)[..., None]*n
    coords = np.array([.1, width*.6, width-.04, width+drain*.5, width+drain])
    grid = at(cuts[:, None], coords[None, :])
    levels = city.floor.sample(grid.reshape(-1, 2))
    if levels is None:
        return
    levels = levels.reshape(grid.shape[:2])
    if np.ptp(levels, axis=1).max() > .052 or max(abs(np.diff(levels[:, 2]))/np.diff(cuts)) > .14:
        return
    # Interpolate endpoints along the real wall. A low slope returns to grade at each mouth.
    high = levels[:, :3].max(axis=1) + rise
    high[[0, -1]] = levels[[0, -1], :3].max(axis=1) + (rise-.055 if style == 'Plinth' else .008)
    if style == 'Apron' and length > 10:
        k = len(cuts)//2
        high[k-1:k+2] = levels[k-1:k+2, :3].max(axis=1)+.01
    parts, support, grates = [], [], 0

    def slab(kind, a, b, left, right, u, v, h):
        slope = math.atan2(v-u, b-a)
        centre = at((a+b+h*math.sin(slope))/2, (left+right)/2)
        z = (u+v-h*math.cos(slope))/2
        size = (math.hypot(b-a, v-u), right-left, h)
        parts.append([kind, *cm([*centre, z]), round(angle, 5), round(math.degrees(slope), 5),
                      *[round(float(x), 6) for x in size]])

    grout = .002
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        u, v = high[k:k+2]
        if style == 'Plinth':
            slab('Stone', a, b-grout, .02, width-.03, u-.053, v-.053, .46)
            slab('Cap', a, b-grout, .02, width, u, v, .056)
        elif style == 'Gutter':
            slab('Cap', a, b-grout, .02, width, u, v, .21)
        else:
            lip = .18 if style != 'Setts' else .145
            slab('Stone', a, b-grout, .02, width-lip, u, v, .21)
            slab('Cap', a, b-grout, width-lip+grout, width, u+.002, v+.002, .22)
        if drain:
            p, q = levels[k:k+2, 3:].max(axis=1) + .011
            slab('Channel', a, b-grout, width+grout, width+drain, p, q, .085)
        xy = at((a+b)/2, width*.70)
        ground = city.floor.sample([xy])
        if ground is None or abs(ground[0]-levels[k:k+2, 1].mean()) > .019:
            return
        support.append(cm([*xy, ground[0], (u+v)/2]))

    if drain:
        slots = [2.4, 9.1, 15.6] if style == 'Flores' else (
            [start+length*.31, end-length*.22] if length > 13 and seed % 3 else [start+length*(.32+.08*(seed % 5))])
        for x in slots:
            centre = width + drain/2
            half = drain/2-.022
            def iron(a, b, lo, hi):
                h1, h2 = np.interp([a, b], cuts, levels[:, 3:].max(axis=1))+.024
                slab('Iron', a, b, centre+lo, centre+hi, h1, h2, .016)
            for side in (-half, half):
                iron(x-.27, x+.27, side-.011, side+.011)
            for j in range(11):
                iron(x-.258+j*.049, x-.236+j*.049, -half, half)
            grates += 1
    if style == 'Flores':
        for a, b in FLORES_PLINTH:
            slab('Stone', a, b, gap-.17, gap-.02, 45.43, 45.43, .56)
            slab('Cap', a, b, gap-.20, gap-.02, 45.49, 45.49, .063)
    return strips, parts, support, grates


def survey(city, blocked, obstacles, pair, walls):
    seed = pair[0]*137 + pair[1]*271
    special = pair == (450, 451)
    window = s.MultiPoint(walls[0]).convex_hull.buffer(3.5)
    def nearby(tree):
        hits = tree.query(window, predicate='intersects')
        return s.STRtree(tree.geometries[hits])
    blocked, obstacles = nearby(blocked), nearby(obstacles)
    styles = ['Kerb', 'Apron', 'Plinth', 'Setts', 'Gutter']
    first = seed % len(styles)
    for style in (['Flores'] if special else styles[first:]+styles[:first]):
        width = sum(PROFILES[style][:2])
        for a, b, p, q in walls[::-1] if special or seed % 2 else walls:
            t = direction(a, b)
            n = normal(t)
            if (p-a) @ n < 0:
                n = -n
            gap = (p-a) @ n
            if min(gap, (q-a) @ n) - width < 2.45:
                continue
            start = max(0, (p-a) @ t)
            end = min((q-a) @ t, (b-a) @ t)
            if special and a[0] < -32:
                continue
            for m1, m2 in ([(.075, 1.77)] if special else [(.32, .32), (.35, 3), (3, .35), (3, 3)]):
                low, top = start+m1, end-m2
                if top-low < 7:
                    continue
                area = rect(a+t*((low+top)/2)+n*(width/2), t, top-low, width)
                if blocked.query(area, predicate='dwithin', distance=.038).size:
                    continue
                result = build(city, a, t, n, low, top, style, seed, gap)
                if result is None:
                    continue
                strips, parts, support, grates = result
                if any(blocked.query(r, predicate='dwithin', distance=.035).size for r in strips):
                    continue
                way = route(city, obstacles, a, t, n, start, end, gap, strips)
                if way is None:
                    continue
                target = a + t*(low+.38*(top-low)) + n*(width*.7)
                pose = [*cm(way[0]), round(yaw(target-way[0, :2]), 3), -12]
                if special:
                    pose = [-3140.3, -46698.5, 4499.1, -99, -9]
                shape = s.union_all(strips).convex_hull
                return dict(id=f'Lane{pair[0]}_{pair[1]}', lots=list(pair), bank='Gaia' if a[1] > 0 else 'Ribeira',
                            style=style, polygon=cm(shape.exterior.coords)[:-1], walk=cm(way), pose=pose,
                            grates=grates, probes=support, parts=parts)


def bake():
    city = Layout()
    blocked, obstacles = reserve(city)
    sites = []
    for pair, walls in sorted(gaps(city), key=lambda x: (x[0] != (450, 451), x[0])):
        site = survey(city, blocked, obstacles, pair, walls)
        if pair == (450, 451):
            assert site, 'The service lane must remain open'
        if site:
            shape = s.Polygon(site['polygon'])
            if any(shape.distance(s.Polygon(g['polygon'])) < 350 or
                   shape.distance(line(g['walk'])) < 95 or
                   line(site['walk']).distance(s.Polygon(g['polygon'])) < 95 for g in sites):
                continue
            sites.append(site)
    print(len(sites), Counter(g['style'] for g in sites), Counter(g['bank'] for g in sites),
          sum(len(g['parts']) for g in sites), [g['id'] for g in sites[:4]])
    assert sites and sites[0]['style'] == 'Flores'
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'footprints.json').write_text(json.dumps([{k: g[k] for k in ('id', 'lots', 'polygon', 'walk')}
                                                     for g in sites]), encoding='utf8')
    path = HERE / 'lanes.json.gz'
    if '--check' in sys.argv:
        assert sites == unpack(path), 'Update the lane survey for the current surroundings'
    else:
        path.write_bytes(gzip.compress(json.dumps(sites, separators=(',', ':')).encode(), mtime=0))


if __name__ == '__main__':
    bake()

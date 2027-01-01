"""Fit V3 entrances to clear side walls. Desktop Python with NumPy and Shapely."""
from collections import Counter, defaultdict
import gzip
import json
import math
from pathlib import Path
import sys

import numpy as np
import shapely as s

HERE = Path(__file__).resolve().parent
CITY = HERE.parent
OUT = HERE.parents[3] / 'output'
PROOF = OUT / 'porto-forecourts'
sys.path.insert(0, str(CITY / 'ShopFronts'))
from plan_shops import Layout, obstacles, unpack, skyline, normal, rect, lane, shops

DEPTH = CITY / 'Districts/Depth'
SURVEY = DEPTH / 'Survey'
LINKS = CITY / 'StreetLinks'


def load(name):
    return json.loads(name.read_bytes())


def barriers(city):
    occupied, grass = obstacles(city)
    keep = list(occupied.geometries)

    def exclude(rows):
        for r in rows:
            keep.append(s.Polygon(np.asarray(r['polygon'])[:, :2]/100))
            keep.append(s.LineString(np.asarray(r['walk'])[:, :2]/100).buffer(1.05))

    exclude(shops.sites())
    for folder in ('porto-hill-links', 'porto-lanes'):
        path = OUT / folder / 'footprints.json'
        if path.exists():
            exclude(load(path))
    for group in unpack(CITY / 'StreetActivity/activity.json.gz')['groups']:
        keep.append(s.LineString(group['walk']).buffer(1.2))
        keep.extend(s.Point(x, y).buffer(1.2) for _, x, y, *_ in group['parts'])
    for terrace in unpack(CITY / 'Terraces/terraces.json.gz'):
        keep.extend(s.Point(x/100, y/100).buffer(1.26)
                    for (_, x, y, *_), *_ in terrace['tables'])
        keep.append(s.LineString(np.asarray(terrace['walk'])[:, :2]/100).buffer(1.1))
    return s.STRtree(keep), grass


def designs():
    # Landing edges, depth, door centre, clear stair width, tread counts,
    # planting width and return beyond the front edge, in centimetres.
    return {
        'Torres':  (-420, 420, 240, 140, 260, 8, 7, 280, 95),
        'Cloister': (-382, 228, 223, 52, 205, 6, 6, 0, 0),
        'Loggia':  (-286, 286, 213, 94, 0, 0, 6, 218, 53),
        'Parvis':  (-340, 340, 202, 0, 264, 5, 0, 0, 0),
        'Return':  (-215, 215, 192, 34, 0, 0, 4, 0, 0),
        'Garden':  (-205, 205, 173, -41, 214, 4, 0, 195, 86),
        'Landing': (-181, 181, 159, 0, 195, 3, 0, 0, 0),
        'Stoop':   (-143, 143, 135, 0, 224, 2, 0, 0, 0),
        'Sill':    (-128, 128, 99, 0, 214, 1, 0, 126, 8),
        'Step':    (-125, 125, 94, 0, 218, 1, 0, 0, 0),
    }


def fit(city, keep, grass, face, front, fittings, profile, hand, shift):
    lot, side = face['lot'], face['side']
    left, right, depth, door, width, nf, ns, bed, extra = designs()[profile]
    tread = 33 if lot == 93 else (31, 33, 35)[lot % 3]
    edge = 32 if lot == 93 else tread
    cheek = 32 if lot == 93 else 27 if nf > 1 or ns else 15
    start, end = left-ns*edge, right+bed
    reach = depth + max(extra, nf*tread)
    if max(abs(shift+hand*start), abs(shift+hand*end)) > face['width']*50-58:
        return
    x, y, yaw = skyline.plan.axes(lot)
    yaw += side*90
    a = math.radians(yaw)
    axis = np.array([math.cos(a), math.sin(a)])
    normal_axis = normal(axis)
    wall = np.array([x, y]) + axis*shift/100 + normal_axis*face['depth']/2
    t = axis*hand

    def point(u, v):
        return wall + t*u/100 + normal_axis*v/100

    def floor(pairs):
        h = city.floor.sample([point(u, v) for u, v in pairs])
        return None if h is None else h*100

    centre = (start+end)/2
    area = rect(point(centre, reach/2), t, (end-start+18)/100, (reach+18)/100)
    walk = lane(point(centre, reach+155), t, (start-centre)/100-.68, (end-centre)/100+.68)
    if (not city.free(area, walk, [lot], 2.4)
            or keep.query(area, predicate='dwithin', distance=1.05).size
            or keep.query(walk, predicate='dwithin', distance=1.07).size
            or grass.query(area, predicate='intersects').size
            or city.restricted[0].intersects(walk.buffer(.53))):
        return
    if ns:
        sidewalk = lane(point(start-148, 0), normal_axis, .96, (reach+155)/100)
        if (keep.query(sidewalk, predicate='dwithin', distance=1.03).size
                or set(city.houses.query(sidewalk, predicate='dwithin', distance=1.03)) - {lot}
                or city.restricted[0].intersects(sidewalk.buffer(.52))):
            return
        walk = s.LineString([*sidewalk.coords, *walk.coords[1:]])
    route = s.get_coordinates(s.segmentize(walk, .89))
    ground = city.floor.sample(route)
    if ground is None or max(abs(np.diff(ground))) > .14:
        return
    pad = floor([(u, v) for u in (left, door, right, end)
                 for v in (9, depth/2, depth, reach)])
    if pad is None or np.ptp(pad) > 102:
        return
    fronts = [(door+j*width, depth+tread*nf+2) for j in (-.48, 0, .48)]
    sides = [(start-2, j*(depth-cheek)) for j in (.06, .5, .94)]
    ends = floor((fronts if nf else []) + (sides if ns else []))
    if ends is None:
        return
    levels = [ends[1]+(nf+1)*16.7] if nf else []
    if ns:
        levels.append(ends[-2]+(ns+1)*16.7)
    h = 4252.5 if lot == 93 else round(float(np.mean(levels)), 2)
    if h < max(pad)+10 or h+310 > 100*face['top']-44:
        return
    rf = (h-ends[1])/(nf+1) if nf else 0
    rs = (h-ends[-2])/(ns+1) if ns else 0
    for n, rise, foot in ((nf, rf, ends[:3]), (ns, rs, ends[-3:])):
        if n and (not 13.4 <= rise <= 19.2 or max(abs(foot-foot[1])) > 6.2):
            return
    # Match the actual side openings, incl. StreetLinks basement windows and vents.
    holes = []
    for key, px, py, z, az, *_ in front:
        if abs(math.remainder(az-yaw, 360)) > .01:
            continue
        u = 100*((np.array([px, py])-wall) @ t)
        if key in ('Drop', 'Shoe', 'Pipe') and start-32 < u < end+32:
            return
        if key.startswith(('Window', 'Vent', 'Door', 'Balcony')):
            if start-97 < u < end+97 and z*100 < h+52:
                return
            if z*100 < h+333:
                holes.append(u)
    if any(start-22 < hand*(100*p-shift) < end+22 for p in fittings):
        return
    if any(abs(u-door) < 225 for u in holes):
        return
    windows = []
    choices = [-585, 415] if lot == 93 else [door-303, door+303, door-552]
    for u in choices:
        if (start+45 <= u <= end-92 and (not bed or u <= right+7)
                and abs(u+hand*shift) < face['width']*50-132
                and not any(abs(u-other) < 220 for other in holes+windows)):
            windows.append(u)
    if lot == 93:
        assert len(windows) == 2, windows
    bottom = round(min(*pad, *ends)-34, 2)
    stops = []
    for i, count in enumerate([nf, ns]):
        if not count:
            continue
        rise = rs if i else rf
        for j in range(count, -1, -1):
            distance = (j-.5)*(edge if i else tread)
            u, v = ((left-distance, (depth-cheek)/2) if i else (door, depth+distance))
            stops.append([*np.round(point(u, v)*100, 2).tolist(), round(h-j*rise, 2)])
    return dict(lot=lot, side=side, bank=face['bank'], street=face['region'], style=profile,
                wall=np.round(wall*100, 3).tolist(), yaw=round(yaw, 6), hand=hand,
                shape=designs()[profile], cheek=cheek, tread=tread, edge=edge, windows=windows,
                base=bottom, height=h, front_rise=round(rf, 4), side_rise=round(rs, 4),
                floor=round(float(min(pad)), 2), stops=stops,
                contacts=np.round([[*point(u,v)*100,z] for (u,v),z in zip(
                    (fronts if nf else []) + (sides if ns else []), ends)], 2).tolist(),
                polygon=np.round(100*s.get_coordinates(area)[:4], 2).tolist(),
                walk=np.round(100*np.column_stack((route, ground)), 2).tolist())


def plan():
    city = Layout()
    keep, grass = barriers(city)
    faces = load(SURVEY/'sites.json') + load(SURVEY/'courts.json')
    primary = {(r['lot'], r['side']) for r in faces}
    regions = s.STRtree([city.poly[r['lot']] for r in faces])
    for i in sorted(city.active):
        row = city.lots[i]
        a, b, c = row['p'][:3]
        x, y, _ = skyline.plan.axes(i)
        for side in (1, 3):
            if (i, side) in primary:
                continue
            nearest = faces[regions.nearest(s.Point(x, y))]
            faces.append(dict(lot=i, side=side, bank='Gaia' if y>0 else 'Ribeira',
                              region=nearest['region'], width=math.dist(b, c), depth=math.dist(a,b),
                              top=row['base']+3.35*row['floors']+.55, laundry=[]))
    floors = skyline.select()
    fronts = {r['lot']: r['parts'] for r in unpack(LINKS/'fronts.json.gz')}
    pipes = defaultdict(list)
    for lot, side, pos in load(SURVEY/'pipes.json'):
        pipes[lot,side].append(pos)
    avoid = skyline.PROTECTED | {401, 450, 451} | {r['lot'] for r in load(CITY/'ServiceYards/yards.json')}
    avoid.update(r['lot'] for r in shops.sites())
    selected, counts = [], Counter()
    used = set()
    for face in sorted(faces, key=lambda f: (f['lot'] != 93,
                       (f['lot'], f['side']) not in primary, -f.get('clearance',0), f['lot'])):
        i, side = face['lot'], face['side']
        row = city.lots[i]
        if (i not in city.active or i in avoid or i in used or side not in (1,3)
                or face['laundry'] or row['accessible'] or row['interior']
                or 'cellar' in row['name'].lower() or (i == 93 and side != 1)):
            continue
        face['top'] = row['base']+3.35*floors.get(i, row['floors'])+.55
        front = [(key,*p) for group,key,p in skyline._pieces(i, floors.get(i, row['floors']))
                 if group == 'Street'] + fronts.get(i, [])
        styles = list(designs())[1:]
        styles.sort(key=lambda k: (counts[k]+styles_order(k)*1.5, (styles_order(k)+i)%9))
        if i == 93:
            styles = ['Torres']
        for profile in styles:
            match = None
            for shift in ([0] if i == 93 else (0, 273, -273, 507, -507)):
                for hand in ([1] if i == 93 else ((1,-1) if i%2 else (-1,1))):
                    match = fit(city,keep,grass,face,front,pipes[i,side],profile,hand,shift)
                    if match:
                        break
                if match:
                    break
            if match:
                area = s.Polygon(np.asarray(match['polygon'])/100)
                path = s.LineString(np.asarray(match['walk'])[:,:2]/100)
                if any(np.linalg.norm(np.subtract(match['wall'], g['wall'])) < 2200 for g in selected):
                    break
                for key in city.cells_for(area.union(path)):
                    city.cells[key].append((area, path))
                counts[profile] += 1
                selected.append(match)
                used.add(i)
                break
    assert 93 in used and len({g['bank'] for g in selected}) == 2
    return selected


def styles_order(k):
    return list(designs()).index(k)


def spaced(rows):
    """Keep earlier survey priorities and never expand an agreed reservation."""
    kept = []
    for row in rows:
        if not any(row['style'] == other['style'] and
                   math.dist(row['wall'], other['wall']) < 5000 for other in kept):
            kept.append(row)
    return kept


def pose(row):
    if row['lot'] == 93:
        return 'X=-52784.3 Y=45882.3 Z=4069.3 Yaw=108.65 Pitch=3'
    # Look back from the clear outer crossing, favouring the open end of a return.
    track = row['walk']
    left, right, depth, door, _, nf, ns, *_ = row['shape']
    n = math.radians(row['yaw'])
    c, s = math.cos(n), math.sin(n)
    u = door*row['hand']
    ox, oy = row['wall']
    tx, ty = ox+c*u-s*depth*.45, oy+s*u+c*depth*.45
    front = [p for p in track if (p[1]-oy)*c-(p[0]-ox)*s >= depth+nf*row['tread']+145]
    x,y,z = front[0] if ns or row['lot']%2==0 else front[-1]
    yaw = math.degrees(math.atan2(ty-y,tx-x))
    pitch = min(3, -6+1.15*max(nf,ns))
    return f'X={x} Y={y} Z={z} Yaw={yaw:.3f} Pitch={pitch:.2f}'


def write(sites):
    PROOF.mkdir(parents=True, exist_ok=True)
    sites = spaced(sites)
    data = json.dumps(sites, separators=(',', ':')).encode()
    (HERE/'sites.json.gz').write_bytes(gzip.compress(data, mtime=0))
    ids = [r['lot'] for r in sites]
    (PROOF/'ids.json').write_text(json.dumps(ids), encoding='utf-8')
    (PROOF/'poses.txt').write_text(''.join(pose(g)+'\n' for g in sites), encoding='utf-8')
    (PROOF/'footprints.json').write_text(json.dumps([dict(id=g['lot'], lot=g['lot'],
        side=g['side'], polygon=g['polygon'], walk=g['walk']) for g in sites]), encoding='utf-8')
    print(len(sites), Counter(r['style'] for r in sites), Counter(r['bank'] for r in sites))


if __name__ == '__main__':
    write(plan())

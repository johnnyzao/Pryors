"""Fit street displays to surveyed V3 ground-floor bays. Desktop Python only."""
from collections import Counter
import gzip
import json
import math
from pathlib import Path
import sys

import numpy as np
import shapely as s

HERE = Path(__file__).resolve().parent
CITY = HERE.parent
LINKS = CITY / 'StreetLinks'
OUT = HERE.parents[3] / 'output/porto-shops'
sys.path.insert(0, str(LINKS))
from plan_details import footprints, line, reservations, unpack
from plan_links import Layout, RIVER, lane, normal, rect, yaw
from Districts import skyline
from facades import parts
import install_shops as shops

TRADES = ('Produce', 'Books', 'Groceries', 'Wine', 'Coffee', 'Juice')


def obstacles(city):
    existing, boxes = reservations(city)
    details = unpack(LINKS / 'details.json.gz')
    yards = json.loads((CITY / 'ServiceYards/yards.json').read_bytes())
    city.protected = s.STRtree([
        *city.protected.geometries, *(s.box(*b).buffer(3) for b in boxes),
        *(line(row['walk']).buffer(1.14) for row in details + yards),
        *(s.Point(*row['pose'][:2]).buffer(5) for row in yards)])
    bank = np.fromfile(RIVER / 'surfaces.bin', 'u1') == 0
    grass = np.fromfile(RIVER / 'cover.bin', 'u1')[bank]
    return (s.STRtree([*existing.geometries, *footprints(details)]),
            s.STRtree(city.floor.index.geometries[np.flatnonzero(grass)]))


def fits(city, occupied, lawns, lot, wall, t, n, hand, base):
    # One low counter under the window, one recessed shelf against the pier.
    # Leave an uninterrupted two-metre path in front of the deepest cabinet.
    mid = wall + t * hand * .54
    area = rect(mid + n * .70, t, 3.74, 1.40)
    walk = lane(mid + n * 2.54, t, -2.95, 2.95)
    if not city.free(area, walk, [lot], 2.1):
        return
    if (occupied.query(area, predicate='dwithin', distance=1.10).size or
            occupied.query(walk, predicate='dwithin', distance=1.05).size or
            lawns.query(area, predicate='intersects').size or
            city.restricted[0].intersects(walk.buffer(.28))):
        return
    route = s.get_coordinates(s.segmentize(walk, 1))
    heights = city.floor.sample(route)
    if heights is None or max(abs(np.diff(heights))) > .15:
        return
    center = city.floor.sample([wall + n*.8])
    if center is None:
        return
    plinth = base-center[0] > 2.6
    floor = []
    for c, width, depth in [(wall + n*(.81 if plinth else .89), 2., .45 if plinth else .92),
                            (wall + t*hand*1.72 + n*.41, 1.10, .48)]:
        level = city.sample(rect(c, t, width, depth))
        if level is None or np.ptp(level) > .038:
            return
        floor.append(round(float(min(level)) * 100 - .35, 2))
    # On a tall exposed plinth, place the canopy below the lowest corbel.
    # At a normal window it goes above the stone cornice.
    relief = base*100 - max(floor)
    if not (-18 <= relief <= 48 or 264 <= relief <= 430):
        return
    return dict(polygon=np.round(100*s.get_coordinates(area)[:4], 2).tolist(),
                walk=np.round(100*np.column_stack((route, heights)), 2).tolist(),
                floor=floor, plinth=bool(plinth))


def candidates(city):
    occupied, lawns = obstacles(city)
    depth = CITY / 'Districts/Depth'
    sites = json.loads((depth / 'Survey/sites.json').read_bytes())
    relief = {(g['lot'], g['side']): g['parts'] for g in unpack(depth / 'street.json.gz')}
    exclusions = skyline.PROTECTED | {401}
    for site in sites:
        i, side = site['lot'], site['side']
        lot = city.lots[i]
        if (i not in city.active or i in exclusions or side not in (0, 2)
                or site['laundry'] or not site['doors'] or lot['accessible']
                or lot['interior'] or 'cellar' in lot['name'].lower()):
            continue
        x, y, angle = skyline.plan.axes(i)
        angle += side*90
        t = np.array([math.cos(math.radians(angle)), math.sin(math.radians(angle))])
        n = normal(t)
        width = site['width']
        origin = np.array([x, y]) + n * site['depth'] / 2
        fittings = [(name, (np.array([a, b])-origin)@t, z)
                    for name, a, b, z, *_ in relief.get((i, side), ())]
        for key, (px, py, pz, _, _, _, az) in parts(i, lot):
            if (not key.startswith('Window') or key == 'Window3' or
                    abs(pz-lot['base']-.87) > .001 or abs(math.remainder(az-angle, 360)) > .01):
                continue
            wall = np.array([px, py]) - n * .025
            at = (wall - origin) @ t
            for hand in (-1, 1):
                mid = at + .54 * hand
                if (abs(mid) + 1.87 > width/2 - .7 or
                        min(abs(mid-d) for d in site['doors']) < 3.5 or
                        any(abs(mid-u) < 2.12 and kind in ('Shoe', 'Drop') or
                            abs(mid-u) < 3.54 and kind == 'Corbels' and h-lot['base'] < 4
                            for kind, u, h in fittings)):
                    continue
                fit = fits(city, occupied, lawns, i, wall, t, n, hand, lot['base'])
                if fit:
                    yield dict(lot=i, side=side, bank=site['bank'], street=site['region'],
                               window=key, hand=hand, yaw=round(yaw(n), 5),
                               wall=[*np.round(wall*100, 2).tolist(), round(lot['base']*100, 2)],
                               **fit)


def select():
    city = Layout()
    chosen = []
    for f in sorted(candidates(city), key=lambda row: row['plinth']):
        if any(f['lot'] == r['lot'] or math.dist(r['wall'][:2], f['wall'][:2]) < 3600 for r in chosen):
            continue
        # Mix nearby streets. Keep shallow counters below a high window.
        eligible = TRADES[1:] if f['plinth'] else TRADES
        nearby = [r for r in chosen if math.dist(r['wall'][:2], f['wall'][:2]) < 16000]
        f['kind'] = min(eligible, key=lambda k: (
            sum(1 for r in nearby if r['kind'] == k),
            sum(1 for r in chosen if r['kind'] == k and r['bank'] == f['bank']),
            (TRADES.index(k) + f['lot']) % len(TRADES)))
        chosen.append(f)
    for row in chosen:
        fit_contacts(city, row)
    return chosen


def fit_contacts(city, row):
    for i, (key, u, v) in enumerate(shops.furniture(row)):
        depth, width, _ = shops.SIZES[key]
        contact = [shops.position(row, u+x, v+y, 0)[:2]
                   for x in (-depth/2, depth/2) for y in (-width/2, width/2)]
        surface = city.floor.sample(np.array(contact)/100)*100
        if np.ptp(surface) > 3.8 and key in ('MarketCooler', 'MarketBay'):
            row['compact'] = True
            return fit_contacts(city, row)
        assert np.ptp(surface) < 4, (row['lot'], key, surface)
        row['floor'][i] = round(float(min(surface)) - .35, 2)


def pose(f):
    x, y, z = f['walk'][1 if f['hand'] > 0 else -2]
    px, py, _ = shops.position(f, 80, -45*f['hand'], 0)
    angle = math.degrees(math.atan2(py-y, px-x))
    return f'X={x} Y={y} Z={z} Yaw={angle:.3f} Pitch=-5'


def review(rows):
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / 'sites.json').write_text(json.dumps(rows, indent=1))
    by_trade = {}
    for f in sorted(rows, key=lambda row: not row['plinth']):
        by_trade.setdefault((f['kind'], f['bank']), f)
    ordered = list(by_trade.values()) + [r for r in rows if r not in by_trade.values()]
    (OUT / 'poses.txt').write_text(''.join(pose(f)+'\n' for f in ordered))
    (OUT / 'lots.txt').write_text(''.join(str(f['lot'])+'\n' for f in ordered))


if __name__ == '__main__':
    rows = select()
    review(rows)
    if '--write' in sys.argv:
        shops.PLAN.write_bytes(gzip.compress(json.dumps(rows, separators=(',', ':')).encode(), mtime=0))
    assert rows == shops.sites(), 'Shop positions need refitting'
    print(len(rows), Counter(r['bank'] for r in rows), Counter(r['kind'] for r in rows))

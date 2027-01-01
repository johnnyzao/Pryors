"""Fit the six light laundry variants to street elevations in the district survey."""
from collections import Counter, defaultdict
import gzip
import json
import math
import sys

from city_lines import EXCLUDED, NEW, RAIL, RIVER, anchors

sys.path.insert(0, str(RIVER.parents[3]))
from Assets.Maps.PortoGaia.Districts import skyline

DEPTH = RIVER.parent / 'Districts/Depth'
LIMIT = 96
REACH = 85
TAG = 'Porto29Homes'


def candidates(taken):
    """Match only measured road faces. Courts and unmeasured alleys stay clear."""
    reserved = json.loads((RIVER / 'game.json').read_bytes())['reserved']
    avoid = skyline.PROTECTED.union(EXCLUDED, taken, reserved, skyline.plan.outlines(),
                                    skyline.facades.RUNTIME_SITES, (89, 273, 401))
    pipes = defaultdict(list)
    for lot, side, pos in json.loads((DEPTH / 'Survey/pipes.json').read_bytes()):
        pipes[lot, side].append(pos)
    guards = defaultdict(list)
    for site in json.loads(gzip.decompress((DEPTH / 'street.json.gz').read_bytes())):
        for key, x, y, z, *_ in site['parts']:
            if key in ('Rail', 'Corbels', 'Drop'):
                guards[site['lot'], site['side']].append((key, x, y, z))

    for site in json.loads((DEPTH / 'Survey/sites.json').read_bytes()):
        lot, side = site['lot'], site['side']
        b = skyline.plan.LOTS[lot]
        if (lot in avoid or side % 2 or site['laundry'] or b['interior'] or b['accessible']
                or b['kind'] != 'scenery' or 'cellar' in b['name'].lower()):
            continue
        cx, cy, yaw = skyline.plan.axes(lot)
        yaw += 90 * side
        dx, dy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for kind, t in skyline.facades.parts(lot, b):
            x, y, z, _, _, height, angle = t
            if kind not in ('Window1', 'Balcony') or abs(yaw - angle) > .001 or height != 1:
                continue
            if z < b['base'] + 3.449 or z > site['top'] - 2.85:
                continue
            # Reserve the full vertical envelope even above the highest ground sample.
            wall = kind == 'Window1'
            if z - max(site['ground']) < (4.05 if wall else 3.42):
                continue
            u = (x-cx)*dx + (y-cy)*dy
            if abs(u) + 1.85 > site['width']/2 or any(abs(u-p) < 1.6 for p in pipes[lot, side]):
                continue
            if -510 < x < -465 and 160 < abs(y) < 425:
                continue
            if any(math.hypot(x-a, y-bx) < 3 and (key == 'Drop' or abs(z-h) < 2)
                   for key, a, bx, h in guards[lot, side]):
                continue
            offset = .025 if wall else 0
            yield site['region'], lot, (cx, cy), kind, t, (x+dy*offset, y-dx*offset, z, angle)


def schedule():
    """Fill the largest remaining gaps, spreading the first choices across streets."""
    existing = list(anchors()) + skyline.clotheslines()
    taken = {lot: (model, p) for lot, model, _, _, _, p in existing}
    choices = list(candidates(taken))
    result, streets, use = [], set(), Counter()
    while len(result) < LIMIT:
        best = None
        for street, lot, centre, kind, t, p in choices:
            if lot in taken:
                continue
            distances = [(math.dist(p[:2], q[:2]), m) for m, q in taken.values()]
            gap = min(distances)[0]
            if gap <= 23:
                continue
            models = {m for m in NEW if (m in RAIL) == (kind == 'Balcony')}
            models.difference_update(m for d, m in distances if d <= REACH)
            if not models:
                continue
            model = min(models, key=lambda m: (use[m] * (2 if m == 'LaundryPegs' else 1), m))
            rank = (street not in streets, gap)
            if best is None or rank > best[0]:
                best = rank, street, (lot, model, centre, kind, t, p)
        if best is None:
            break
        _, street, row = best
        lot, model, _, _, _, p = row
        streets.add(street)
        taken[lot] = model, p
        use[model] += 1
        result.append(row)
    if len(result) != LIMIT or set(use) != NEW:
        raise RuntimeError(f'Recheck surveyed laundry openings: {len(result)} lines, {dict(use)}')
    return sorted(result)


if __name__ == '__main__':
    rows = schedule()
    meshes = json.loads((RIVER / 'Laundry/Variants/kit.json').read_bytes())
    print('Models', dict(Counter(r[1] for r in rows)))
    print('Banks', dict(Counter('Gaia' if r[-1][1] > 0 else 'Ribeira' for r in rows)))
    print('Additional source triangles', sum(len(meshes[r[1]]) for r in rows))

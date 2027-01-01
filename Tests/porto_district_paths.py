"""Check Porto's two pedestrian networks against the gameplay data.

Run with NumPy and Shapely 2.2. Pass --inventory for a survey of the loaded
level. This is a conservative plan test, followed by native sweeps in the
landmark installer. It cannot certify headroom, stairs or moving doors.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys

import numpy as np
import shapely as s

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'Source/Pryors/Gameplay'
PORTO = ROOT / 'Assets/Maps/PortoGaia'
sys.path[:0] = [str(PORTO / p) for p in ('Districts', 'StreetLinks', 'Stadium/Apron')]
import access
import courts
import forecourt
import fronts
import plan
from plan_links import DEST, Ground, RIVER, facades, normal, rect
from through_routes import footprints
import porto_north

RADIUS = .60
LAYOUT = json.loads((RIVER / 'layout.json').read_bytes())
GAMEPLAY = json.loads((RIVER / 'game.json').read_bytes())
LOTS = {i: s.Polygon(b['p']) for i, b in enumerate(plan.LOTS)}
RESERVED = set(GAMEPLAY['reserved']) | set(facades.RUNTIME_SITES)


def direction(yaw):
    return np.array(plan.offset(yaw, 1, 0))


def table():
    """Read the actual C++ site positions, including each arrival's crate."""
    header = (GAME / 'PryorsTwinData.h').read_text(encoding='utf8')
    result = {}
    for key, source in [('Sites', 'sitios'), ('Entries', 'entradas'), ('Loot', 'caixas'),
                        ('Quays', 'cais'), ('Shops', 'lojas'), ('Parking', 'paragens')]:
        data = header.split('Twin' + key + '[]={', 1)[1].split('};', 1)[0]
        rows = {}
        src = {p.get('id', j): p for j, p in enumerate(GAMEPLAY[source])}
        for j, row in enumerate(re.findall(r'\{([^{}]+)\}', data)):
            name, *numbers = row.split(',')
            i = j + (key == 'Entries') if name.startswith('TEXT') else int(name)
            x, y, z, yaw, *loot = map(float, numbers)
            pose = src[i]
            assert math.dist((x, y, z), [pose[k] for k in ('x', 'y', 'z')]) < .009, (key, i)
            assert abs(math.remainder(yaw-pose['yaw'], 360)) < .001
            if loot:
                box = GAMEPLAY['caixas'][pose.get('caixa', i)]
                assert math.dist(loot, [box[k] for k in ('x', 'y', 'z')]) < .009
            rows[i] = x, y, z, yaw
        assert rows.keys() == src.keys(), key
        result[key] = rows
    return result


def rectangle(x, y, yaw, width, depth):
    return rect(np.array([x, y]), direction(yaw), width, depth)


def inventory_contacts(actors):
    for a in actors:
        if not a.get('solid'):
            continue
        tags = a['tags']
        if 'PortoSquares' in tags or 'Porto33' in tags:
            for x, y, z, yaw, w, d, h in a['pts']:
                # Bound the largest V2 trunk in these batches.
                factor = 1 if a['mesh'].endswith('.Cube') else .72
                yield rectangle(x, y, yaw, factor*w, factor*d)
        if 'Porto28' in tags and a['mesh'].endswith('.Cube') and a['scale'][2] >= .30:
            yield rectangle(*a['loc'][:2], a['yaw'], *a['scale'][:2])
        if 'Porto35' in tags:
            x, y, z = a['center']
            w, d, h = a['ext']
            yield s.box(x-w, y-d, x+w, y+d)


def site_network(groups, actors):
    # 215 and 216 were already cleared by the first stadium installer.
    parcels = {i: p for i, p in LOTS.items() if i not in (215, 216) and i not in plan.outlines()}
    changes = {i: s.Polygon(p) for i, p in plan.outlines().items() if p}
    parcels.update(changes)
    rx, ry = plan.STADIUM_RADII
    stadium = s.Polygon([plan.stadium_point(rx*math.cos(t), ry*math.sin(t))
                         for t in np.arange(128)*math.tau/128])
    junction = s.Point(*plan.JUNCTION[:2]).buffer(22)
    furniture = footprints(groups)
    # Only XY dimensions matter here. Sampled heights belong to Unreal.
    approach, paths, _ = forecourt.layout(lambda x, y, hint: hint)
    extras = [dict(parts=approach)]
    for i, routes in courts.ROUTES.items():
        extras.append(dict(parts=[p for p in courts.layout(i) if p[0] not in ('Band', 'Paving')]))
        paths.extend([[courts.point(i, *p) for p in route] for route in routes])
    fixed = [stadium, junction, *footprints(extras), *inventory_contacts(actors)]
    obstacles = list(parcels.values()) + furniture + fixed
    roads = [s.LineString(r['p']) for r in LAYOUT['roads'] + LAYOUT['access']
             if r['kind'] not in ('upper', 'lower', 'stairs')]
    land = s.union_all([s.Polygon(p) for p in LAYOUT['banks']] +
                       [s.LineString(r['p']).buffer(r['w']/2, cap_style='flat')
                        for r in LAYOUT['access']])
    # One connected free-space polygon per bank. No route across water or
    # through an enclosed court qualifies as a street connection.
    free = land.difference(s.union_all(s.buffer(obstacles, RADIUS, quad_segs=8)))
    index = s.STRtree(roads)
    regions = [p for p in s.get_parts(free) if len(index.query(p, predicate='intersects'))]
    assert len(regions) == 2, 'Disconnected street network'
    public = s.union_all(regions)
    s.prepare(public)
    assert all(public.intersects(r) for r in roads)
    for i in RESERVED:
        # Keep every edge usable, even if an interior changes its door layout.
        assert public.covers(LOTS[i].buffer(1).exterior), ('Blocked site perimeter', i)
        assert min(LOTS[i].distance(p) for p in furniture) > 4.49, ('Site reservation', i)
    for p in [*changes.values(), stadium, junction]:
        assert public.covers(p.buffer(1).exterior), ('Blocked landmark perimeter', p.bounds)
    for row in [*groups, *fronts.unpack(DEST.parent / 'paths.json.gz')]:
        assert public.covers(s.LineString([p[:2] for p in row['walk']])), row['walk'][:2]
    for path in paths:
        assert public.covers(s.LineString([p[:2] for p in path])), path[:2]
    return public, parcels, fixed + furniture


def play_space(public, poses, ground, actors):
    deck = [(rectangle(x, y, yaw, w, d), z+h/2) for r in LAYOUT['access']
            for _, x, y, z, w, d, h, yaw, tilt in porto_north.deck(r) if not tilt]
    samples = []
    starts = {a['label']: a for a in actors if a['label'].startswith('Arrival ')}
    for family, points in poses.items():
        if family == 'Sites':
            continue
        for i, (x, y, z, yaw) in points.items():
            samples.append((x, y, z))
            c, t = np.array([x, y]), direction(yaw)
            zones = [s.Point(c)]
            if family == 'Parking':
                # HeistEvents::ParkingFree includes the safe and rear approach.
                zones.append(rect(c-t, t, 7.60, 2.30))
            elif family == 'Shops':
                zones.append(rect(c-.8*t, t, 3.80, 5.40))
            elif family == 'Quays':
                # PryorsPort::AtQuay, PryorsMaps::Exchange and Depot.
                zones.extend([rect(c, t, 5., 3.5),
                              s.LineString([c, c + plan.offset(yaw, .5, 4.2)]),
                              s.LineString([c, c + plan.offset(yaw, -1.5, -6.)])])
            elif family == 'Loot':
                zones.append(s.Point(c).buffer(1.5))
            for zone in zones:
                assert public.covers(zone), (family, i, zone.bounds)
    gates = slots = 0
    for row in json.loads((RIVER / 'arrivals.json').read_bytes()):
        i = row['id']
        x, y, z, yaw = poses['Entries'][i]
        assert math.dist((x, y, z), row['slots'][1][:3]) < .009
        if actors:
            assert math.dist(starts[f'Arrival {i}']['loc'], (x, y, z+1.05)) < .009
        for p in row['slots']:
            samples.append(p[:3])
            slots += 1
        path = [p[:2] for p in row['slots']]
        if row.get('gate'):
            gx, gy, gz, dt = row['gate']
            assert public.covers(rectangle(gx, gy, dt, 2., 2*row['halfWidth'])), ('Gate', i)
            path.append([gx, gy])
            samples.append((gx, gy, gz))
            gates += 1
        assert public.covers(s.LineString(path).buffer(1.75, cap_style='square')), ('Arrival', i)
    terrain = [(x, y, z) for x, y, z in samples
               if not any(poly.covers(s.Point(x, y)) and abs(h-z) < .02 for poly, h in deck)]
    actual = ground.sample([p[:2] for p in terrain])
    assert actual is not None and np.max(np.abs(actual-np.array(terrain)[:, 2])) < .14
    return dict(slots=slots, gates=gates, ground_points=len(samples))


def doorways(public, ground, actors, groups):
    # The source-only case includes a superset of surviving V3 frontages.
    removed = set(plan.outlines()) | {215, 216}
    if actors:
        centres = s.STRtree([p.centroid for p in LOTS.values()])
        active = {int(centres.nearest(s.Point(*p[:2]))) for a in actors
                  if a['label'].startswith('Street Stone_granite ') for p in a['pts']} - removed
        raw = [s.Point(*p[:2]) for a in actors if a['label'].startswith('Street Door0 ')
               for p in a['pts']]
        survey = s.STRtree(raw)
    else:
        active = {int(k.split('/')[0]) for k in facades.DOORS} - RESERVED - removed
    assert all(set(g['lots']) <= active for g in groups)
    assert {q['lot'] for q in fronts.unpack(DEST.parent / 'fronts.json.gz')} <= active
    samples, sills = [], []
    for i in sorted(active):
        for kind, (x, y, z, _, _, _, yaw) in facades.parts(i, plan.LOTS[i]):
            if kind != 'Door0':
                continue
            c, t = np.array([x, y]), direction(yaw)
            if actors:
                assert len(survey.query(s.Point(c), predicate='dwithin', distance=.002)) == 1
            stance = s.LineString([c + normal(t)*d for d in (.72, 1.8)])
            assert public.covers(stance), ('Door approach', i, x, y)
            # V3 surveys each threshold 18 cm off the original wall.
            samples.extend([c + normal(t)*.13 + t*d for d in (-.8, 0, .8)])
            sills.append(z)
    levels = ground.sample(samples).reshape(-1, 3)
    assert np.max(np.ptp(levels, axis=1)) < .24
    assert np.max(abs(levels.min(axis=1)-sills-.04)) < .002
    return dict(v3_lots=len(active), v3_approaches=len(sills))


def interiors(poses, obstacles):
    sim = GAME / 'Modes/Simulation'
    fixed = (sim / 'PryorsPortoExtraLoot.inl').read_text(encoding='utf8')
    sites = (sim / 'PryorsPortoSiteLoot.inl').read_text(encoding='utf8')
    extra = {name: (float(x)/100, float(y)/100, float(z)/100, float(a))
             for name, a, x, y, z in re.findall(
                 r'Pose(\w+)\(FRotator\(0,([\d.\-]+),0\),FVector\(([\d.\-]+),([\d.\-]+),([\d.\-]+)\)', fixed)}
    index = s.STRtree(obstacles)
    sources = {}
    counts = Counter()
    for label, src, coords in re.findall(
            r'Add(?:Table)?\(TEXT\("(\w+)"\),\s*(?:Pose|PryorsMaps::Site\(&World,)(\w+)(?:,FVector::ZeroVector\))?,\s*FVector\(([^)]+)\)',
            sites + fixed):
        x, y, z, yaw = poses[int(src)] if src.isdigit() else extra[src]
        u, v, h = map(float, coords.split(','))
        point = s.Point(np.array([x, y]) + plan.offset(yaw, u/100, v/100))
        lot, = [i for i in RESERVED if LOTS[i].covers(point)]
        assert sources.setdefault(label, lot) == lot, label
        assert not len(index.query(point, predicate='dwithin', distance=1.5)), (label, point)
        counts[label] += 1
    assert len(sources) == len(set(sources.values())) == 35 and min(counts.values()) >= 3
    assert sum(counts.values()) == len(re.findall(r'^\s*Add(?:Table)?\(', sites + fixed, re.M))
    for i, (x, y, z, yaw) in poses.items():
        lot, = [k for k in RESERVED if LOTS[k].contains(s.Point(x, y))]
        assert math.dist((x, y), plan.axes(lot)[:2]) < .002
        if i in (11, 12, 13):
            assert LOTS[lot].covers(s.LineString([(x, y), np.array([x, y])+direction(yaw)*2]))
    return dict(interiors=len(sources), pickup_points=sum(counts.values()))


def landmark_routes(parcels, obstacles):
    # Independent route fixtures for the two market levels from Tools/porto10.py.
    market = [[(0, 1150, 0), (0, -1150, 0)], [(-1000, 0, 0), (1000, 0, 0)],
              [(618.75, 1110, 0), (0, 1110, 0)], [(206.25, -1110, 0), (0, -1110, 0)]]
    for k in (-1, 1):
        market.extend([[(650*k, -550, 0), (650*k, 550, 0)],
                       [(1200*k, -500, 0), (1200*k, -300, 0), (1200*k, 300, 360), (1200*k, 550, 360)],
                       [(1450*k, -750, 360), (1450*k, 750, 360)],
                       [(-1450, 750*k, 360), (1450, 750*k, 360)]])
    shop = json.loads((plan.HERE.parent / 'LiteraryDetail/BookshopHall/interior.json').read_bytes())
    paths = {**access.WALKS, 10: market, 11: [
        [[100*x,100*y,100*z] for x,y,z in route] for route in shop['routes']]}
    assert paths.keys() == plan.SITES.keys()
    gaps = {}
    for site, routes in paths.items():
        lot, sx, sy, sz, dx, dy = plan.SITES[site]
        x, y, angle = plan.axes(lot)
        if site == 14:
            dx, dy = dx-.5, dy+3.4
        u, v = plan.offset(angle, dx, dy)
        x, y = x+u, y+v
        if site == 2:
            angle = 0.  # The terrace paths remain aligned with the world.
        if site == 9:
            angle += 180
        if site == 22:
            x, y, z, angle = plan.MUSIC
            lot = 386
        if site in plan.MOVED:
            x, y, z, angle = plan.MOVED[site]

        def point(a, b, h):
            m, n = plan.offset(angle, a*sx/100, b*sy/100)
            return x+m, y+n

        index = s.STRtree(obstacles + [p for i, p in parcels.items() if i != lot])
        probes = [s.LineString([point(*p) for p in path]) for path in routes]
        probes += [s.Point(*point(*p)) for p in access.STAIRS.get(site, [])]
        gap = min(p.distance(index.geometries[index.nearest(p)]) for p in probes)
        assert gap > RADIUS, ('Landmark approach', site, gap)
        gaps[site] = round(gap, 3)
    return dict(landmark_routes=sum(map(len, paths.values())), stairs=sum(map(len, access.STAIRS.values())),
                external_clearance_m=gaps)


def check_street_details(details, groups):
    """Include every candidate, even when the editor omits some groups."""
    from reservations import StreetClearance

    # A non-blocking plant near the last member rejects the whole group.
    # Include adjacent grid cells on opposite sides of the world origin.
    guard = StreetClearance([(-.2, -.1)])
    pair = dict(parts=[('Bench', 4.2, 1.7), ('LitterBin', 1.6, 1.7)])
    assert guard.overlaps(pair)
    assert not guard.overlaps(dict(parts=[('Bench', 2.2, 2.1)]))

    roads = {i for i, road in enumerate(LAYOUT['roads'])
             if road['kind'] in ('avenue', 'street', 'ramp', 'quay')}
    assert {g['road'] for g in details} == roads, 'Incomplete street survey'
    assert all(g['role'] == LAYOUT['roads'][g['road']]['kind'] for g in details)
    assert sum('road' in g for g in groups) == len(details), 'Reserved street detail'
    parts = footprints([dict(parts=[part]) for g in details for part in g['parts']])
    a, b = s.STRtree(parts).query(parts, predicate='intersects')
    assert (a == b).all(), 'Overlapping street props'
    shapes = footprints(groups)
    tree = s.STRtree(shapes)
    a, b = tree.query(shapes, predicate='dwithin', distance=1.18)
    assert (a == b).all(), 'Overlapping street groups'

    def walks(rows):
        return [s.LineString([p[:2] for p in row['walk']]) for row in rows]

    assert not tree.query(walks(groups), predicate='dwithin', distance=1.09).size, 'Blocked pavement'
    # The granite rim of a through path extends 98 cm from its centreline.
    routes = walks(fronts.unpack(DEST.parent / 'paths.json.gz'))
    assert not tree.query(routes, predicate='dwithin', distance=.98).size, 'Blocked through path'
    return dict(street_details=len(details), street_props=len(parts), road_sections=len(roads))


def check(inventory=None):
    actors = json.loads(inventory.read_bytes()) if inventory else []
    details = fronts.unpack(DEST.parent / 'details.json.gz')
    groups = fronts.unpack(DEST) + details
    # Match the actual installer, including displaced door groups.
    from reservations import blocked, limits
    sys.path.insert(0,str(PORTO/'Selling'))
    import selling
    shapes=plan.outlines()
    boxes=[limits(plan.LOTS[i]['p']) for i in shapes]
    boxes.extend(limits(p) for p in [*shapes.values(),*selling.exclusions()] if p)
    original=len(groups)
    groups=[g for g in groups if not blocked(g,set(shapes),boxes)]
    survey = check_street_details(details, groups)
    poses, ground = table(), Ground()
    public, parcels, obstacles = site_network(groups, actors)
    return dict(inventory=bool(actors), reserved_lots=len(RESERVED),
                **survey,
                gameplay={k: len(v) for k, v in poses.items()}, local_routes=len(groups),reserved_groups=original-len(groups),
                **play_space(public, poses, ground, actors),
                **doorways(public, ground, actors, groups),
                **interiors(poses['Sites'], obstacles),
                **landmark_routes(parcels, obstacles))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', type=Path)
    print(json.dumps(check(parser.parse_args().inventory), indent=2))

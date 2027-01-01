"""Fit the authored service scenes to Porto. Desktop Python with NumPy and Shapely 2.2."""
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
ROOT = HERE.parents[3]
LINKS = CITY / 'StreetLinks'
sys.path.insert(0, str(LINKS))
from plan_details import footprints, line, reservations, unpack
from plan_links import Layout, RIVER, direction, normal, rect, yaw
from Districts import skyline

FILE = HERE / 'activity.json.gz'
OUTPUT = ROOT / 'output/porto-activity'
ENV = ROOT / 'Assets/Environments'

# Along a wall, X points out and Y runs to the right in Unreal. Keep the
# larger kit at the back. A cart, pail or trolley can sit at an angle.
# Local offsets are metres, angles degrees. All models keep their own scale.
SCENES = {
    'Delivery': [('CaveCrate', .74, -.72, 4), ('CavePallets', .52, .48, 0),
                 ('CavePallets', 1.37, .63, 8)],
    'Dispatch': [('CavePallets', .71, -1.32, 90), ('CaveCrate', .69, -.24, 0),
                 ('Drums', .97, 1.22, -13)],
    'Return': [('CaveCrate', .78, 1.10, 87), ('CavePallets', .64, -.21, 179),
               ('CavePallets', .93, -1.46, 74)],
    'Cart': [('RanchCart', 1.02, -.73, 90), ('CaveCrate', .90, 1.51, -83)],
    'Cellar': [('RanchCart', 1.03, .47, -90), ('CavePallets', .83, -1.67, 93)],
    'Storage': [('Drums', .81, -.93, 1), ('CavePallets', .64, .37, 89),
                ('CaveCrate', .88, 1.48, -12)],
    'Unloading': [('CavePallets', .95, -.93, 77), ('CaveCrate', .68, .18, 0),
                  ('CaveBucket', .58, 1.22, 18)],
    'Launch': [('CaveCrate', .78, -.98, 91), ('CavePallets', .71, .16, 5),
               ('CaveBoots', .54, 1.06, 144), ('CaveBucket', .72, 1.61, 6)],
    'Wash': [('CaveHose', .07, -.58, 0), ('CaveBucket', .40, .12, 14),
             ('CaveBoots', .38, .73, 118)],
    'Cleanup': [('CavePallets', .53, -.83, -2), ('CaveBucket', .53, .14, -18),
                ('CaveHose', .07, .85, 0)],
    'Repair': [('Workbench', .61, -.59, 0), ('Welder', .84, 1.38, -23)],
    'Air': [('TyreRack', .46, -.93, 0), ('Compressor', .52, 1.13, -4)],
    'Bodywork': [('PaintShelf', .42, -.93, 0), ('Compressor', .55, .91, 6),
                 ('CaveBucket', 1.22, 1.42, 18)],
    'Wheels': [('TyreRack', .48, .91, 0), ('ToolChest', .86, -1.12, 12)],
    'Service': [('ToolChest', .60, -.99, 0), ('Compressor', .45, .60, 0),
                ('CaveHose', .07, 1.73, 0)],
    'Workshop': [('Workbench', .62, .77, 0), ('Compressor', .55, -1.33, 5)],
    'Paint': [('CaveBucket', .47, -1.65, -12), ('PaintShelf', .41, -.23, 0),
              ('CavePallets', .65, 1.33, -4)],
    'Engine': [('Hoist', 1.06, -1.15, 4), ('ToolChest', .62, .57, 0),
               ('Welder', .91, 1.82, 11)],
    'Packing': [('CavePallets', .61, -1.51, 1), ('Workbench', .62, .53, 0)],
    'Maintenance': [('Welder', .71, -1.16, 18), ('Workbench', .62, .77, 0)],
    'Drain': [('Drums', .84, -.83, -3), ('CaveHose', .07, .36, 0),
              ('CaveBucket', .48, 1.27, -10)],
    'Stock': [('Drums', .85, -1.07, 6), ('PaintShelf', .42, .78, 0)],
    'Returns': [('CaveCrate', .72, -.79, 3), ('CavePallets', .65, .52, -9)],
}

# Closed lot, side, metres from the corner, approach road and activity.
YARDS = [
    (37, 3, 5.3, 29, 'Wheels'), (234, 1, 3.7, 30, 'Repair'),
    (322, 1, 16.5, 12, 'Paint'), (374, 3, 14.1, 12, 'Packing'),
    (375, 3, 16.5, 12, 'Wash'), (377, 1, 15.7, 27, 'Service'),
    (381, 3, 15.7, 11, 'Cleanup'), (420, 1, 15.7, 33, 'Air'),
    (443, 1, 12.5, 20, 'Bodywork'), (447, 1, 7.7, 11, 'Returns'),
    (451, 1, 14.1, 27, 'Wash'), (483, 3, 13.3, 13, 'Engine'),
    (484, 1, 2.9, 31, 'Drain'), (489, 1, 3.7, 26, 'Unloading'),
    (97, 1, 2.9, 49, 'Maintenance'), (103, 1, 2.9, 48, 'Air'),
    (105, 3, 10.1, 56, 'Wash'), (108, 1, 2.9, 48, 'Stock'),
    (112, 3, 22.1, 61, 'Service'), (119, 3, 2.9, 62, 'Workshop'),
    (123, 1, 6.1, 49, 'Paint'), (127, 1, 23.7, 49, 'Returns'),
    (136, 1, 19.7, 48, 'Wheels'), (142, 3, 14.9, 59, 'Cleanup'),
    (144, 3, 9.7, 58, 'Engine'), (145, 1, 5.3, 49, 'Packing'),
    (371, 3, 7.7, 48, 'Drain'), (390, 3, 23.7, 57, 'Bodywork'),
    (425, 3, 18.9, 49, 'Storage'), (437, 3, 23.7, 53, 'Returns'),
    (441, 3, 2.9, 48, 'Wash'),
]

# Easting on each quayside. Avoid the landing stages, sales, ferries and bridges.
QUAYS = [
    (0, -425, 'Delivery'), (0, -309, 'Cart'), (0, 94, 'Launch'),
    (0, 227, 'Dispatch'), (0, 449, 'Return'),
    (1, -386, 'Unloading'), (1, -114, 'Cellar'), (1, 127, 'Return'),
    (1, 282, 'Storage'), (1, 503, 'Delivery'),
]


def models():
    cave = json.loads((ENV / 'Cave/models/models.json').read_bytes())
    ranch = json.loads((ENV / 'Homes/Ranch/plan/props.json').read_bytes())
    data = {}
    for key in sorted({p[0] for row in SCENES.values() for p in row}):
        name = 'SM_' + key
        if key.startswith('Cave'):
            ref = cave[name]
            folder, family = 'Cave', ref['family']
            low, high, tris = ref['low'], ref['high'], ref['tris']
        elif key == 'RanchCart':
            folder, family = 'Homes/Ranch', 'RanchProps'
            low, high = [-135, -72, 0], [164, 81, 127]
            tris = [ranch[f'{name}_LOD{i}'] for i in range(3)]
        else:
            path = ENV / 'Garage' / key
            ref = json.loads((path / 'prop.json').read_bytes())
            folder, family = ref['content'], ref['family']
            w, d, h = ref['size_cm']
            low, high = [-d/2, -w/2, 0], [d/2, w/2, h]
            counts = json.loads((path / 'fbx/triangles.json').read_bytes())
            tris = [counts[f'{name}_L{i}'] for i in range(3)]
        base = f'Pryors/Environments/{folder}/'
        assert (ROOT / 'Content' / (base + name + '.uasset')).is_file()
        material = ROOT / 'Content' / (base + 'M_' + family + '.uasset')
        assert b'UsedWithInstancedStaticMeshes' in material.read_bytes(), key
        data[key] = dict(mesh='/Game/' + base + name, material='M_' + family,
                         low=low, high=high, tris=tris)
    return data


def positions(city):
    yards = json.loads((CITY / 'ServiceYards/yards.json').read_bytes())
    excluded = {89, 273, 401, *skyline.PROTECTED, *(r['lot'] for r in yards)}
    for i, side, along, idx, kind in YARDS:
        lot = city.lots[i]
        assert i in city.active - excluded and side in (1, 3), i
        assert not lot['accessible'] and not lot['interior'] and lot['kind'] == 'scenery'
        p, q = np.array(lot['p'][side:side+2])
        assert 2.85 <= along <= math.dist(p, q) - 2.85
        t = direction(p, q)
        wall, n = p + along*t, normal(t)
        start = wall + 3.35*n
        road = city.roads[idx]
        axis = line(road['p'])
        mid = np.array(axis.interpolate(axis.project(s.Point(start))).coords[0])
        end = mid - direction(start, mid) * (.32*road['w'] + 3.10)
        yield i, idx, kind, wall, n, s.LineString([start, end])
    for bank, x, kind in QUAYS:
        for a, b in zip(city.map['banks'][bank], city.map['banks'][bank][1:]):
            if min(a[0], b[0]) <= x < max(a[0], b[0]):
                t = direction(a, b)
                n = -normal(t)
                edge = a + t * ((x-a[0]) / t[0])
                origin = edge + 2.90*n
                start = origin + n*3.35
                yield 0, (0, 37)[bank], kind, origin, n, s.LineString([start-t*4, start+t*4])
                break
        else:
            raise AssertionError((bank, x))


def bake():
    city = Layout()
    existing, boxes = reservations(city)
    details = unpack(LINKS / 'details.json.gz')
    service = json.loads((CITY / 'ServiceYards/yards.json').read_bytes())
    protected = s.STRtree([*city.protected.geometries, *(s.box(*b).buffer(3) for b in boxes),
        *(line(r['walk']).buffer(1.14) for r in details + service),
        *(s.Point(*r['pose'][:2]).buffer(6.) for r in service)])
    solid = s.STRtree([*existing.geometries, *footprints(details)])
    base = np.fromfile(RIVER / 'surfaces.bin', 'u1') == 0
    grass = np.fromfile(RIVER / 'cover.bin', 'u1')[base]
    lawns = s.STRtree(city.floor.index.geometries[np.where(grass)[0]])
    fittings = s.STRtree([s.Point(x, y) for row in unpack(LINKS / 'fronts.json.gz')
                          for _, x, y, *_ in row['parts']])
    props, groups, used = models(), [], []
    for lot, idx, kind, wall, n, walk in positions(city):
        name = f'Lot{lot}' if lot else f'Quay{idx}_{round(wall[0])}'
        items, parts = [], []
        for key, x, y, degrees in SCENES[kind]:
            c = wall + x*n + y*normal(n)
            a = math.radians(degrees)
            f = n*math.cos(a) + normal(n)*math.sin(a)
            low, high = (np.array(props[key][k])/100 for k in ('low', 'high'))
            u, v, _ = (low+high)*.5
            foot = rect(c + u*f + v*normal(f), f, *(high-low)[:2])
            assert all(old.distance(foot) > .035 for old in items), (name, kind, key, 'contact')
            assert min((s.get_coordinates(foot)-wall) @ n) > .075, (kind, key, 'wall')
            samples = s.get_coordinates(s.segmentize(foot.exterior, .18))
            heights = city.floor.sample([*samples, c])
            assert heights is not None and np.ptp(heights) < .022, (name, kind, key, heights)
            parts.append([key, *np.round([*c, min(heights), yaw(f)], 6)])
            items.append(foot)
        area = s.union_all(items)
        assert not protected.query(area, predicate='intersects').size, (name, 'protected')
        assert not lawns.query(area, predicate='intersects').size, (name, 'grass')
        assert not solid.query(area, predicate='dwithin', distance=1.5).size, (name, 'existing')
        assert not fittings.query(area, predicate='dwithin', distance=.9).size, (name, 'opening')
        assert all(j == lot for j in city.houses.query(area, predicate='dwithin', distance=2.5))
        assert area.distance(walk) >= 1.1 and walk.length > 1., (name, 'walk')
        assert not city.houses.query(walk, predicate='dwithin', distance=1.15).size, name
        assert not solid.query(walk, predicate='dwithin', distance=1.15).size, name
        assert not any(a.intersects(walk) for a in city.restricted), name
        assert all(area.distance(a) > 25 and walk.distance(a) > 1.1 and area.distance(w) > 1.1
                   for a, w in used), (name, 'spacing')
        used.append((area, walk))
        xy = s.get_coordinates(s.segmentize(walk, .8))
        z = city.floor.sample(xy)
        assert z is not None and np.max(abs(np.diff(z))/np.linalg.norm(np.diff(xy, axis=0), axis=1)) < .18
        stop = 0 if lot else len(xy)//2
        look = wall + .7*n - .47*normal(n)
        pose = np.round([*xy[stop]*100, z[stop]*100, yaw(look-xy[stop]), -13], 3)
        groups.append(dict(name=name, role=kind, road=idx, parts=parts, pose=list(pose),
                           walk=np.column_stack([xy, z]).round(5).tolist()))
    assert len({g['name'] for g in groups}) == len(YARDS) + len(QUAYS)
    return dict(models=props, groups=groups)


if __name__ == '__main__':
    result = bake()
    if '--write' in sys.argv:
        FILE.write_bytes(gzip.compress(json.dumps(result, separators=(',', ':')).encode(), mtime=0))
    else:
        assert result == unpack(FILE), 'Stale activity plan'
    groups = result['groups']
    if '--poses' in sys.argv:
        priority = ['Quay0_-309', 'Lot144', 'Quay37_282', 'Lot322', 'Lot112', 'Quay0_94',
                    'Lot437', 'Lot37', 'Quay37_-114', 'Lot443']
        groups.sort(key=lambda g: priority.index(g['name']) if g['name'] in priority else len(priority))
        OUTPUT.mkdir(parents=True, exist_ok=True)
        (OUTPUT / 'poses.txt').write_text(''.join(
            'X={} Y={} Z={} Yaw={} Pitch={}\n'.format(*g['pose']) for g in groups), encoding='ascii')
        (OUTPUT / 'order.txt').write_text(''.join(
            f"{i:03d} {g['name']} {g['role']}\n" for i, g in enumerate(groups)), encoding='ascii')
    print(len(groups), 'groups on', len({g['road'] for g in groups}), 'road sections')
    print(Counter(p[0] for g in groups for p in g['parts']))

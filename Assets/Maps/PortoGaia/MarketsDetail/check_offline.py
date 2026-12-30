"""Verify the district fit against the captured inventory, StreetLinks and runtime reservations."""
import argparse
from collections import Counter
import gzip
import json
import math
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode = True
import detail_markets as details

HERE = details.HERE
ROOT = HERE.parents[3]
OUTPUT = ROOT / 'output/porto-marketsdetail-team29'


def verify(inventory):
    data = details._spec()
    plan = runpy.run_path(str(HERE.parent/'Districts/plan.py'))
    runtime = runpy.run_path(str(HERE.parent/'River/Facades/facades.py'))['RUNTIME_SITES']
    report = {}
    paths = {name: json.loads(gzip.decompress((HERE.parent/'StreetLinks'/(name+'.json.gz')).read_bytes()))
             for name in ('groups', 'fronts', 'paths')}
    assets = list(data['materials'].values())+[p for _,p in details.HOSTS.values()]
    if 'hall' in data:
        assets.extend(data['hall']['materials'].values())
        assert (details.SOURCE/(data['hall']['mesh']+'.fbx')).is_file()
    for path in assets:
        assert (ROOT/'Content'/(path[6:]+'.uasset')).is_file(), path
    assert len(data['meshes']) == 4
    for name,spec in data['meshes'].items():
        directory=details.SOURCE if spec.get('large') else HERE
        assert (directory/(name+'.fbx')).is_file()
    if inventory:
        saved = json.loads(inventory.read_bytes())
        assert not any(details.TAG in actor['tags'] for actor in saved)
    for site, pose in details.fits().items():
        label, mesh = details.HOSTS[site]
        lot, *_, dx, dy = plan['SITES'][site]
        assert lot not in runtime and not any(g['lot'] == lot for g in paths['fronts'])
        assert not any(lot in g['lots'] for g in paths['groups'])
        cx,cy,yaw = plan['axes'](lot)
        if inventory:
            host, = [a for a in saved if a['label'] == label]
            assert host['mesh'].split('.')[0] == mesh and host['solid']
            assert math.dist(host['loc'], [cx, cy, pose['location_cm'][2]/100]) < .001
            assert host['scale'] == [1,1,1] and abs(yaw-host['yaw']) < .001
            if site == 18:
                fixtures = json.loads((HERE.parent/'Porto18/placements.json').read_bytes())
                actual = Counter({a['mesh'].split('.')[0]:len(a['pts'])
                                  for a in saved if 'Porto18' in a['tags'] and 'pts' in a})
                assert Counter(r[0] for r in fixtures) == actual
                report['original_placements'] = len(fixtures)

        size = [m for m in data['meshes'].values() if m['site'] == site]
        assert len(size) == 2 and sum(m['exterior'] for m in size) == 1
        bounds = [[f(m['bounds_cm'][i][axis] for m in size) * pose['scale'][axis] / 100
                   for axis in (0,1)] for i,f in enumerate((min,max))]

        def clearance(pt):
            p = plan['offset'](-yaw, pt[0]-cx, pt[1]-cy)
            return math.hypot(*(max(0, a-b, b-c) for a,b,c in zip(bounds[0], (p[0]-dx,p[1]-dy), bounds[1])))

        # StreetLinks.fronts.supports cannot retain a front without its host.
        # StreetLinks.install_links.blocked excludes groups using replaced lots.
        removed = set(plan['REPLACE'])
        nearest = {
            'fronts':min(clearance(p[1:3]) for e in paths['fronts'] if e['lot'] not in removed for p in e['parts']),
            'groups':min(clearance(p[1:3]) for e in paths['groups'] if not removed.intersection(e['lots']) for p in e['parts'])
        }
        nearest['walks'] = min(clearance(p) for entry in paths['paths'] for p in entry['walk'])
        assert min(nearest.values()) > .9, (label, nearest)
        report[label] = dict(pose=pose, closest_street_links_points_m={k:round(v,3) for k,v in nearest.items()},
                             triangles=sum(m['triangles'] for m in size))
    return report


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--inventory', type=Path, help='Pre-fit Porto inventory JSON')
    result = verify(args.parse_args().inventory)
    OUTPUT.mkdir(exist_ok=True, parents=True)
    (OUTPUT/'placement.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))

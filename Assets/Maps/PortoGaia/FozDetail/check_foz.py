"""Run from the root with desktop Python and NumPy. No editor or level writes."""
import gzip
import hashlib
import json
import math
from pathlib import Path
import runpy
import numpy as np
import detail_foz as adapter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT/'output/porto-fozdetail-team29'
LIVE = ROOT/'output/porto-renew-29'
LINKS = HERE.parent/'StreetLinks'
# Six standard sweeps plus three behind the tower to close the loop.
ROUTES = [
    ((-20,0),(0,0)), ((0,0),(44,0)),
    ((44,0),(48,-3.15)), ((48,-3.15),(54,-3.15)),
    ((44,0),(48,3.15)), ((48,3.15),(54,3.15)),
    ((54,3.15),(56.25,1.52)), ((56.25,1.52),(56.25,-1.52)),
    ((56.25,-1.52),(54,-3.15)),
]


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def read(file):
    raw = file.read_bytes()
    return json.loads(gzip.decompress(raw) if file.suffix == '.gz' else raw)


def inventory():
    level = ROOT/'Content/Pryors/Maps/PortoGaia.umap'
    data = read(LIVE/'inventory.json')
    actor, = [a for a in data if 'Porto25' in a['tags']]
    assert actor['solid'] and actor['mesh'].split('.')[0] == adapter.HOST
    assert actor['scale'] == [1,1,1]
    assert math.dist(actor['loc'],[v/100 for v in adapter.ORIGIN]) < .001
    assert abs(actor['yaw']-math.degrees(adapter.ANGLE)) < .001
    assert adapter.HOST.encode() in level.read_bytes()
    assert not any(adapter.TAG in a['tags'] for a in data)
    water, = [a for a in data if a['label'] == 'Porto wave 0 0']
    sea = water['center'][2]+water['ext'][2]
    assert abs(sea+.05) < .0001 and not water['solid']
    runs = read(LIVE/'baseline/results.json')
    assert all(r['map'] == sha(level) for r in runs.values())
    log = (LIVE/'baseline/doors/play.log').read_text(encoding='utf8',errors='replace')
    assert 'PRYORS_WATER map=PortoGaia height_cm=-5.00 beach=1' in log
    assert 'Bounds.Max.Z' in (ROOT/'Source/Pryors/Visuals/PryorsWater.cpp').read_text(encoding='utf8')
    overlaps = [a['label'] for a in data if all(abs(a['center'][i]-actor['center'][i]) <=
                a['ext'][i]+actor['ext'][i] for i in range(2))]
    assert set(overlaps) == {'RiverGround0',water['label'],actor['label']}, overlaps
    return dict(map_sha256=sha(level), matched_captures=sorted(runs), inventory_sha256=sha(LIVE/'inventory.json'),
                source_sha256=sha(HERE.parent/'Felgueiras/Felgueiras.blend'),
                actor=actor, overlaps=overlaps, water_local_m=round(sea-actor['loc'][2],3))


def streets():
    # Compare each group's AABB on both axes. The easternmost wall is
    # on the opposite bank. Its easting alone does not measure separation.
    districts = runpy.run_path(str(HERE.parent/'Districts/plan.py'))
    assert 25 not in districts['SITES']
    xmax = dict(
        sites=max(x for poly in districts['outlines']().values() for x,y in poly),
        stadium=districts['STADIUM'][0]+max(districts['STADIUM_RADII']),
        junction=districts['JUNCTION'][0],
    )
    c,s = math.cos(adapter.ANGLE),math.sin(adapter.ANGLE)
    site = [(adapter.ORIGIN[0]/100+c*x-s*y,adapter.ORIGIN[1]/100+s*x+c*y)
            for x in (-22,58) for y in (-6,6)]
    west,east = min(x for x,y in site),max(x for x,y in site)
    north,south = min(y for x,y in site),max(y for x,y in site)
    gaps = {name:round(west-x,3) for name,x in xmax.items()}
    for key in ('groups','fronts','paths'):
        separation = []
        for row in read(LINKS/(key+'.json.gz')):
            pts = [p[1:3] for p in row.get('parts',[])]
            pts.extend(p[:2] for p in row.get('walk',[]))
            if key == 'paths':
                pts.extend((p[0]/100,p[1]/100) for slot in ('Walk','Granite') for p in row[slot])
            if key == 'groups':
                pts.extend((row['bounds'][:2],row['bounds'][2:]))
            xs,ys = zip(*pts)
            separation.append(math.hypot(max(west-max(xs),min(xs)-east,0),
                                         max(north-max(ys),min(ys)-south,0)))
        gaps[key] = round(min(separation),3)
    assert min(gaps.values())>20, gaps
    return gaps


def clear(triangles):
    # Slab intersection with each triangle's expanded AABB is conservative.
    # A full 84 x 84 x 192 cm box bounds the swept standing capsule.
    radius = np.array([.42,.42,.96])
    lo = triangles.min(axis=1)-radius
    hi = triangles.max(axis=1)+radius
    for a,b in ROUTES:
        start = np.array([*a,1.12+min(a[0],0)*.89/22])
        delta = np.array([*b,1.12])-start
        enter,exit = np.zeros(len(lo)),np.ones(len(lo))
        for axis,d in enumerate(delta):
            if d == 0:
                outside = (lo[:,axis]>start[axis]) | (hi[:,axis]<start[axis])
                exit[outside] = -1.
            else:
                q = (lo[:,axis]-start[axis])/d
                r = (hi[:,axis]-start[axis])/d
                enter = np.maximum(enter,np.minimum(q,r))
                exit = np.minimum(exit,np.maximum(q,r))
        assert not (enter<=exit).any(), (a,b,triangles[enter<=exit][:2])


def geometry(source):
    meta = adapter._manifest()
    data = read(HERE/'FozMeshes.json.gz')
    assert tuple(data) == adapter.NAMES
    checks = {}
    for name,lods in data.items():
        spec = meta['meshes'][name]
        counts = []
        for j,level in enumerate(lods):
            assert list(level) == list(meta['materials'])
            row = np.array([q for buf in level.values() for q in buf]).reshape(-1,3,8)
            assert np.isfinite(row).all()
            xyz = row[:,:,:3]/100.
            normal = np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
            twice_area = np.linalg.norm(normal,axis=1)
            assert twice_area.min()>2e-7
            assert np.min(np.sum(row[:,:,3:6]*(normal/twice_area[:,None])[:,None,:],axis=2))>.9999
            uv = row[:,:,6:]
            du,dv = uv[:,1]-uv[:,0],uv[:,2]-uv[:,0]
            ratio = np.abs(du[:,0]*dv[:,1]-du[:,1]*dv[:,0])/twice_area
            assert ratio.min()>.97 and ratio.max()<1.61, (name,j,ratio.min(),ratio.max())
            assert np.min(xyz[:,:,0]) >= -22 and np.max(xyz[:,:,0])<=58
            assert np.max(np.abs(xyz[:,:,1]))<5.59
            assert np.min(xyz[:,:,2]) > -5 and np.max(xyz[:,:,2]) < 14.54
            if j == 0:
                bounds = np.array([xyz.min(axis=(0,1)),xyz.max(axis=(0,1))])*100
                assert np.max(np.abs(bounds-spec['bounds_cm']))<.002
            if name == 'SM_FozBreakwater' and j < 2:
                z = source['water_local_m']
                crossing = (xyz[:,:,2].min(axis=1)<z) & (xyz[:,:,2].max(axis=1)>z)
                assert np.any(crossing) and xyz[crossing,:,0].max()>57.
            clear(xyz)
            counts.append(len(row))
        assert counts == spec['triangles'] and counts[0]>counts[1]>counts[2]
        checks[name] = counts
    contacts = read(OUT/'contacts.json')
    assert len(contacts) == 6 and all(not row['loose'] for row in contacts.values())
    return dict(triangles=checks, routes_per_lod=len(ROUTES), contacts=contacts,
                source_bytes=(HERE/'FozDetail.blend').stat().st_size,
                buffer_bytes=(HERE/'FozMeshes.json.gz').stat().st_size,
                buffers_sha256=sha(HERE/'FozMeshes.json.gz'))


def materials():
    library = ROOT/'Assets/Shared/Materials'
    items = {e['id']:e for e in read(library/'catalog.json')}
    for slot,path in adapter._manifest()['materials'].items():
        assert (ROOT/'Content'/(path.removeprefix('/Game/')+'.uasset')).is_file(), slot
    for key in ('Dock07/stone','Dock07/lamp','Dock07/steel'):
        for channel in ('basecolor','normal','dx','orm'):
            item = items[key]['maps'][channel]
            assert sha(library/item['path']) == item['sha256']
    return dict(slots=adapter._manifest()['materials'], hashes_checked=12)


if __name__ == '__main__':
    source = inventory()
    result = dict(source=source,street_bounds_gaps_m=streets(),geometry=geometry(source),materials=materials())
    (OUT/'offline.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result,indent=2))

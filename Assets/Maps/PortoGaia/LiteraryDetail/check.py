"""Read-only checks on the delivery buffers, district plan and nearby paths."""
import argparse
import ast
import gzip
import hashlib
import json
import math
from pathlib import Path
import runpy

import numpy as np
import detail_literary as detail


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DISTRICTS = HERE.parent/'Districts'
PLAN = runpy.run_path(str(DISTRICTS/'plan.py'))
LINKS = HERE.parent/'StreetLinks'


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix=='.gz' else data)


def package(path):
    return ROOT/'Content'/(path.removeprefix('/Game/')+'.uasset')


def position(number, inventory):
    lot,sx,sy,sz,dx,dy = PLAN['SITES'][number]
    x,y,a = PLAN['axes'](lot)
    z = PLAN['LOTS'][lot]['base']
    # Unscaled static mesh pivots from Tools/porto11.py and Tools/porto14.py.
    u,v,h = (-.5,3.4,0.) if number==14 else (0.,0.,.07)
    if inventory:
        q,r = PLAN['offset'](a,u,v)
        assert math.dist(inventory['loc'],(x+q,y+r,z+h)) < .001
        assert abs(inventory['yaw']-a) < .001 and inventory['solid']
        assert inventory['scale']==[1.,1.,1.]
    if number != 14:
        u,v = u*sx,v*sy
    q,r = PLAN['offset'](a,u+dx,v+dy)
    return (x+q,y+r,z+h*sz),a,np.array([sx,sy,sz])


def fixtures():
    src = ast.parse((DISTRICTS/'access.py').read_text(encoding='utf8'))
    walks, approach = None, None
    for node in ast.walk(src):
        if isinstance(node,ast.Assign) and getattr(node.targets[0],'id',None)=='WALKS':
            row, = [v for k,v in zip(node.value.keys,node.value.values) if ast.literal_eval(k)==14]
            walks = ast.literal_eval(row)
        if isinstance(node,ast.BinOp) and isinstance(node.op,ast.Add) and 'routes.json' in ast.unparse(node.left):
            approach = ast.literal_eval(node.right)
    assert walks
    if approach is None:
        # BookshopHall owns all stair, threshold and upper-floor sweeps.
        current = read(HERE/'BookshopHall/interior.json')
        assert len(current['routes']) == len(current['names']) and 'threshold' in current['names']
        return {11: [[[v*100 for v in p] for p in route] for route in current['routes']],14:walks}
    return {11: read(ROOT/'Assets/Environments/Porto11/routes.json')+approach,14:walks}


def fitted_shop(points,scale):
    """Apply the same physical frontage coordinates as BookshopHall.make."""
    xy = points.copy()
    u = points[:,:,0]+212.5
    xy[:,:,0] = np.where(u < -660, -660+(u+660)*772.5/827.5,
                    np.where(u > 660,660+(u-660)*1197.5/1252.5,u))-212.5
    xy[:,:,1] = (points[:,:,1]+1373)/scale[1]
    xy[:,:,2] *= 1.15/scale[2]
    return xy


def routes(points, scale, routes_cm, number):
    # A swept enclosing rectangular box is conservative for the r42/h96 capsule.
    # Split long diagonals and test all intervals, including both endpoints.
    delta = (0,0,7 if number==11 else 0)
    low = (points.min(axis=1)+delta)*scale
    high = (points.max(axis=1)+delta)*scale
    count = 0
    for path in routes_cm:
        p = np.array(path)*scale
        for a,b in zip(p,p[1:]):
            n = max(1,math.ceil(math.dist(a,b)/15))
            for i in range(n):
                x = a+(b-a)*i/n
                y = a+(b-a)*(i+1)/n
                lo = np.minimum(x,y)-[42,42,0]
                hi = np.maximum(x,y)+[42,42,209]
                assert not np.any(((high>=lo)&(low<=hi)).all(axis=1)), (number,lo,hi)
                count += 1
    return count


def envelope(points, number):
    lo,hi = points.min(axis=1),points.max(axis=1)
    if number==11:
        assert np.all((lo[:,1]>=947.99)&(hi[:,1]<=1000))
        assert np.all((hi[:,0]<=-212.5-118)|(lo[:,0]>=-212.5+118)|(lo[:,2]>340))
        # All central work is ahead of the glazing, clear of the walnut leaves.
        centre = (hi[:,0]>-212.5-660)&(lo[:,0]<-212.5+660)
        assert np.all(lo[centre,1]>=965.9)
    else:
        facade = hi[:,0]<-1250
        assert np.all(facade | (lo[:,1]>600))
        assert lo[:,0].min()>-1305 and hi[:,1].max()<640
        for a,b,z in [(-511,-336,342),(37,274,451)]:
            # Exclude original timber, ironwork and all handles up to D=19.
            assert not np.any(facade & (hi[:,0]>=-1269) & (hi[:,1]>=a) &
                              (lo[:,1]<=b) & (lo[:,2]<=z))
        assert np.all(lo[facade,2]>15)


def path_distance(number, position, yaw, scale, paths):
    # The complete outer rectangle of each frontage is wider than the new
    # geometry. The minimum over all walk segments is a lower bound.
    half = np.array([17,10] if number==11 else [13.25,6.6])*scale[:2]
    if number==11 and np.allclose(scale,read(HERE/'BookshopHall/hall.json')['scale']):
        bounds = np.array(read(HERE/'BookshopHall/hall.json')['bounds'])
        half = np.max(np.abs(bounds[:,:2]),axis=0)*scale[:2]
    minimum = float('inf')
    for route in paths:
        pts = [PLAN['offset'](-yaw,x-position[0],y-position[1]) for x,y,*_ in route['walk']]
        p = np.asarray(pts)
        lo,hi = np.minimum(p[1:],p[:-1]),np.maximum(p[1:],p[:-1])
        if len(lo):
            gap = np.maximum(0,np.maximum(lo-half,-hi-half))
            minimum = min(minimum,float(np.linalg.norm(gap,axis=1).min()))
    assert minimum > .42, (number,minimum)
    return round(minimum,3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--survey',type=Path,help='Coordinator folder with inventory and baseline')
    args = parser.parse_args()
    inventory = {}
    report = {}
    if args.survey:
        inventory = {a['label']:a for a in read(args.survey/'inventory.json')}
        saved = read(args.survey/'baseline/results.json')
        hashes = {a['map'].lower() for a in saved.values()}
        assert len(hashes)==1
        report['baseline_sha256'] = hashes.pop()
        report['current_sha256'] = hashlib.sha256((ROOT/'Content/Pryors/Maps/PortoGaia.umap').read_bytes()).hexdigest()
    walks = fixtures()
    fronts = {piece['lot'] for piece in read(LINKS/'fronts.json.gz')}
    paths = read(LINKS/'paths.json.gz')+read(LINKS/'groups.json.gz')
    data = read(HERE/'Literary.json.gz')
    meta = detail.manifest()
    assert data.keys()==meta.keys()==detail.SITES.keys()
    for name,(number,_) in detail.SITES.items():
        src = inventory[f'Porto{number}_{name}'] if inventory else None
        if src:
            assert src['mesh'].split('.')[0]==detail.source(name)
        assert PLAN['SITES'][number][0] not in fronts
        pos,yaw,scale = position(number,src)
        assert package(detail.source(name)).is_file()
        assert all(package(p).is_file() for p in detail.SLOTS[name].values())
        assert len(data[name])==3
        counts, intervals = [], []
        for lod,level in enumerate(data[name]):
            assert list(level)==list(detail.SLOTS[name])
            tri = np.concatenate([np.asarray(row).reshape(-1,3,8) for row in level.values()])
            assert np.isfinite(tri).all()
            points = tri[:,:,:3]
            a,b,c = points.transpose(1,0,2)
            norm = np.cross(b-a,c-a)
            area2 = np.linalg.norm(norm,axis=1)
            assert area2.min()>.0001
            normal = norm/area2[:,None]
            assert ((normal[:,None,:]*tri[:,:,3:6]).sum(axis=2)>.999).all()
            du,dv = (tri[:,1:,6:]-tri[:,:1,6:]).transpose(1,0,2)
            assert np.abs(du[:,0]*dv[:,1]-dv[:,0]*du[:,1]).min()>1e-10
            canonical = {tuple(sorted(map(tuple,t))) for t in points}
            assert len(canonical)==len(points)
            envelope(points,number)
            if number==11 and np.allclose(scale,read(HERE/'BookshopHall/hall.json')['scale']):
                points=fitted_shop(points,scale)
            intervals.append(routes(points,scale,walks[number],number))
            counts.append(len(points))
        assert counts==meta[name]['triangles'] and counts[0]>counts[1]>counts[2]
        report[name] = dict(triangles=counts, intervals_per_lod=intervals,
            origin_m=[round(x,5) for x in pos],yaw_deg=round(yaw,5),scale=scale.tolist(),
            min_walk_gap_m=path_distance(number,pos,yaw,scale,paths))
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()

"""Desktop Python. Inspect the exported triangles and cross-check the current street plans."""
from pathlib import Path
import gzip
import hashlib
import json
import math
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RUN = ROOT / 'output/porto-renew-29'
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE),str(RUN/'py'),str(HERE.parent),str(HERE.parent/'River/Facades')]
import shapely as s
import detail_cafe as cafe
from Districts import plan
import facades


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def check_level(rows, meta, level):
    assert list(rows) == list(meta['materials'])
    seen = set()
    points = []
    for key, values in rows.items():
        data = np.reshape(values,(-1,3,8))
        assert np.isfinite(data).all()
        v,n,uv = data[:,:,:3], data[:,:,3:6], data[:,:,6:]
        normal = np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
        area2 = np.linalg.norm(normal,axis=1)
        assert min(area2)>.05
        assert np.min(np.sum(n*(normal/area2[:,None])[:,None,:],axis=2))>.9999
        tex = np.diff(uv,axis=1)
        jac = np.abs(tex[:,0,0]*tex[:,1,1]-tex[:,1,0]*tex[:,0,1])
        density = jac*np.prod(meta['pitch_cm'][key])/area2
        assert np.min(density)>.99 and np.max(density)<1.01, (key,min(density),max(density))
        if key=='Plinth':
            assert uv[:,:,1].min()>0 and uv[:,:,1].max()<1
        for triangle in v:
            ident = tuple(sorted(map(tuple,triangle)))
            assert ident not in seen,(key,ident)
            seen.add(ident)
        points.append(v)
    assert len(seen) == meta['triangles'][level] == sum(meta['assemblies'][level].values())
    xyz = np.concatenate(points)
    if not level:
        assert np.allclose([xyz.min(axis=(0,1)),xyz.max(axis=(0,1))],meta['bounds_cm'])
    return xyz


def pose(site,lot,host):
    x,y,z = host['loc']
    angle = host['yaw']
    origin = plan.LOTS[lot]
    a,b = origin['p'][:2]
    base = origin['base']
    expected = [(a[0]+b[0])/2,(a[1]+b[1])/2,base+(.03 if site==28 else 0)]
    assert math.dist((x,y,z),expected)<.001
    assert abs(math.remainder(angle-math.degrees(math.atan2(a[1]-b[1],a[0]-b[0])),360))<.001
    assert lot not in facades.RUNTIME_SITES and lot not in plan.REPLACE
    scale = host['scale']
    if site in plan.SITES and 'PortoDistrictFit' not in host['tags']:
        k,sx,sy,sz,dx,dy = plan.SITES[site]
        assert k==lot
        cx,cy,yaw = plan.axes(lot)
        u,v = plan.offset(-yaw,x-cx,y-cy)
        u,v = plan.offset(yaw,u*sx+dx,v*sy+dy)
        x,y,z = cx+u,cy+v,base+(z-base)*sz
        scale = np.multiply(scale,[sx,sy,sz]).tolist()
    return np.array([x,y,z]),angle,np.array(scale)


def check():
    level = ROOT/'Content/Pryors/Maps/PortoGaia.umap'
    inventory = json.loads((RUN/'inventory.json').read_bytes())
    baseline = json.loads((RUN/'baseline/results.json').read_bytes())
    current = sha(level)
    assert all(v['map']==current for v in baseline.values())
    links = HERE.parent/'StreetLinks'
    groups = read(links/'groups.json.gz')
    fronts = read(links/'fronts.json.gz')
    routes = read(links/'paths.json.gz')
    paths = [s.LineString([p[:2] for p in row['walk']]) for row in routes+groups]
    outlines = plan.outlines()
    spec = cafe._manifest()
    data = read(HERE/'CafeMeshes.json.gz')
    result = dict(map_sha256=current,inventory_sha256=sha(RUN/'inventory.json'),
                  baseline=list(baseline),street_groups=len(groups),paths=len(routes),fronts=len(fronts),
                  geometry_sha256=sha(HERE/'CafeMeshes.json.gz'),sites={})
    for name,(tag,mesh) in cafe.HOSTS.items():
        info = spec[name]
        site = int(tag[-2:])
        lot = 253 if site==27 else 360
        host, = [a for a in inventory if tag in a['tags'] and a['label']==tag+'_'+name]
        assert host['mesh'].split('.')[0]==mesh==info['host']
        for ref in info['materials'].values():
            assert (ROOT/'Content'/(ref[6:]+'.uasset')).is_file(),ref
        pos,angle,scale = pose(site,lot,host)
        assert not any(lot in row['lots'] for row in groups)
        assert not any(lot==row['lot'] for row in fronts)
        levels = [check_level(row,info,i) for i,row in enumerate(data[name])]
        assert len(levels)==3 and len(levels[0])>len(levels[1])>len(levels[2])
        local = np.concatenate(levels)*scale/100
        assert min(scale)>0
        low = local[local[:,:,2].min(axis=1)<2.35]
        assert np.min(low[:,:,1])>-.09
        sweep = local[local[:,:,1].min(axis=1)<-.1]
        height = float(sweep[:,:,2].min()) if len(sweep) else None
        assert height is None or height>=2.36
        def world(x,y):
            u,v = plan.offset(angle,x,y)
            return pos[0]+u,pos[1]+v
        # The rect encloses even the canopy tips. The service rear is inside
        # its host and is checked separately against the actual Blender body.
        a,b = float(local[:,:,0].min()),float(local[:,:,0].max())
        f = float(local[:,:,1].min())
        rect = s.Polygon([world(x,y) for x,y in [(a,f),(b,f),(b,1.2),(a,1.2)]])
        group_gap = float(min(rect.distance(s.box(*r['bounds'])) for r in groups))
        path_gap = float(min(rect.distance(path) for path in paths))
        site_gap = float(min(rect.distance(s.Polygon(p)) for k,p in outlines.items() if p and k!=lot))
        assert group_gap>0 and path_gap>1.1 and site_gap>0,(name,group_gap,path_gap,site_gap)
        opening = (-5.23,-3.17) if site==27 else (9.1,11.7)
        door_x = np.mean(opening)*scale[0]
        approach = s.LineString([world(door_x,-3),world(door_x,4)])
        assert all(approach.distance(s.box(*r['bounds']))>1.1 for r in groups)
        result['sites'][name] = dict(lot=lot,host_m=list(pos),yaw=angle,scale=list(scale),
            triangles=info['triangles'],opening_m=round((opening[1]-opening[0])*scale[0],3),
            lowest_overhang_m=round(height,3) if height else None,
            minimum_local_y_below_235cm=round(float(low[:,:,1].min()*100),2),
            clearance_m=dict(street_group=round(group_gap,3),walk_center=round(path_gap,3),
                             other_district=round(site_gap,3)))
    return result


if __name__ == '__main__':
    print(json.dumps(check(),indent=2))


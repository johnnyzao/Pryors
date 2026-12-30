"""Offline clearance and export regression against the current coordinator survey."""
import gzip
import hashlib
import json
from pathlib import Path
import runpy
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
PORTO = HERE.parent
ROOT = HERE.parents[3]
SURVEY = ROOT/'output/porto-renew-29'
OUTPUT = ROOT/'output/porto-guindaisdetail-team29'
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE),str(SURVEY/'py'),str(PORTO/'StreetLinks')]
import shapely as sh
import detail_guindais as api
from plan_links import Ground

PLAN = runpy.run_path(str(PORTO/'Districts/plan.py'))
RIVER = PORTO/'River'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def world(a, p):
    angle = np.deg2rad(a['yaw'])
    c,s = np.cos(angle),np.sin(angle)
    return p @ [[c,s,0],[-s,c,0],[0,0,1]] + a['loc']


def blocks(lo,hi,boxes):
    """Minimum separating-axis distance between detail triangle boxes and reserved solids."""
    gap = float('inf')
    for lower,upper in boxes:
        dist = np.maximum(lower-hi,lo-upper).max(axis=1)
        if dist.min()<=0:
            raise ValueError(('Envelope overlap',lower,upper,lo[dist.argmin()],hi[dist.argmin()]))
        gap = min(gap,float(dist.min()))
    return gap


def motion(tri, car):
    # Project moving parts into the grade frame using all vertices of the
    # seven original FBXs. The offset of each axle is evaluated at its own X.
    grade = tri[:,:,2]-.25*tri[:,:,0]
    below = grade.max(axis=1)<-1.31
    low = min(row['min_grade'] for row in car.values())
    assert low>-1.28 and below.any()
    under = float(low-grade[below].max())/np.hypot(1,.25)
    assert under>.10
    for name,row in car.items():
        a,b = np.array(row['bounds'])
        shift = -1.60 if name.endswith('Down') else 1.60 if name.endswith('Up') else 0
        assert -2.40<=a[0]-shift<=b[0]-shift<=2.40
        assert -1.4<=a[1]<=b[1]<=1.4 and b[2]<=2.65
    above = tri[~below]
    lo, hi = above.min(axis=1),above.max(axis=1)
    # The easing in APryorsFunicular::Pose is zero outside [6,18] m.
    # Three swept boxes enclose both cars continuously including the full
    # passing loop. Use an extra .4 m of travel in Z for the axle origins.
    ride = blocks(lo,hi,[([a-2.4,left-1.4,-3.0],[b+2.4,right+1.4,.25*b+2.65])
                         for a,b,left,right in ((0,6,0,0),(6,18,-.85,2.6),(18,24,0,0))])
    leaves,entry,stairs = [],[],[]
    for x,z,n,drop in ((0,0,8,1.19),(24,6,6,1.22)):
        # Full opening and both leaves, including the obstruction sensor.
        leaves.extend([([x-1.63,1.32,z],[x+1.63,1.52,z+2.25]),
                       ([x-.83,1.28,z+.01],[x+.83,1.56,z+2.25])])
        # Preserve the complete 1.6 m threshold and a turning area leading
        # through a 1.20 m lane on the centre of each flight.
        entry.extend([([x-.80,1.24,z],[x+.80,2.58,z+2.13]),
                      ([x-.70,2.35,z],[x+1.0,3.94,z+2.05])])
        for i in range(n):
            top = z-drop*i/n
            stairs.append(([x+1+.32*i,2.73,top-.24],[x+1+.32*(i+1),3.93,top+2.02]))
    return dict(axle_normal_m=under,car_box_m=ride,leaves_and_sensor_m=blocks(lo,hi,leaves),
                platform_m=blocks(lo,hi,entry),stair_lane_m=blocks(lo,hi,stairs))


def geometry(key, level):
    arrays = []
    for slot,flat in level.items():
        row = np.array(flat).reshape(-1,3,8)
        assert np.isfinite(row).all()
        tri = row[:,:,:3]/100
        edges = tri[:,1:]-tri[:,:1]
        normal = np.cross(edges[:,0],edges[:,1])
        area2 = np.linalg.norm(normal,axis=1)
        assert area2.min()>1.9e-7
        # Unreal triangles must be clockwise when seen from outside.
        assert np.max(np.linalg.norm(normal[:,None,:]/area2[:,None,None]+row[:,:,3:6],axis=2))<.002
        uv = row[:,1:,6:]-row[:,:1,6:]
        ratio = np.abs(np.linalg.det(uv))*(.8 if slot=='Granite' else 1.)**2/area2
        assert max(abs(1-ratio))<.004, (key,slot,min(ratio),max(ratio))
        arrays.append(tri)
    tri = np.concatenate(arrays)
    signatures = {tuple(sorted(map(tuple,t))) for t in tri.round(6)}
    assert len(signatures)==len(tri), (key,'repeated triangle')
    return tri


def surroundings(inventory):
    outlines = PLAN['outlines']()
    assert not {15,16}.intersection(PLAN['SITES'])
    lots = [sh.Polygon(outlines.get(i,b['p'])) for i,b in enumerate(PLAN['LOTS'])]
    data = PLAN['DATA']
    roads = [sh.LineString(r['p']).buffer(.5*r['w']) for r in data['roads']+data['access']
             if r['kind']!='stairs']
    stairs, = [sh.LineString(r['p']).buffer(.5*r['w']) for r in data['roads']
               if r['name']=='Escadas dos Guindais']
    def read(name):
        return json.loads(gzip.decompress((PORTO/'StreetLinks'/f'{name}.json.gz').read_bytes()))
    links = [sh.box(*g['bounds']) for g in read('groups')]
    fronts = [sh.Point(x,y) for g in read('fronts') for _,x,y,*_ in g['parts']]
    paths = [sh.MultiPoint(np.asarray(g['Walk']+g['Granite'])[:,:2]/100).convex_hull for g in read('paths')]
    bridges = []
    cubes = []
    for a in inventory:
        if not a.get('mesh'):
            continue
        if any(tag in a['tags'] for tag in ('PortoBridge','Porto19','Porto20','Porto21')):
            x,y = a['center'][:2]
            w,h = a['ext'][:2]
            bridges.append(sh.box(x-w,y-h,x+w,y+h))
        if a['mesh'].endswith('/Cube.Cube'):
            for x,y,z,yaw,w,h,d in a.get('pts',[]):
                # The 5 km river plane covers both sites in XY. Its vertical
                # clearance is checked separately against the lowest detail.
                if z+abs(d)/2<0:
                    continue
                if abs(x-115)>60+abs(w)+abs(h) or abs(y+320)>80+abs(w)+abs(h):
                    continue
                cubes.append(sh.Polygon([(x+u,y+v) for i in (-1,1) for j in (i,-i)
                              for u,v in [PLAN['offset'](yaw,i*w/2,j*h/2)]]))
    return dict(stairs=[stairs],road_corridors=roads,bridges=bridges,above_datum_blocks=cubes,
                streetlinks=links,front_pivots=fronts,path_hulls=paths,
                lots=[p for p in lots if not p.is_empty])


def ground_data():
    # Keep only neighbouring triangles of the ground, including all six
    # street layers. Use StreetLinks' barycentric sampler for the actual Z.
    data = json.loads((RIVER/'terrain.json').read_bytes())
    vertices = np.asarray(data['positions']).reshape(-1,3)[:, [0,2,1]]
    faces = np.asarray(data['indices']).reshape(-1,3)
    parts = [vertices[faces[np.fromfile(RIVER/'surfaces.bin','u1')==0]]]
    with (RIVER/'streets.bin').open('rb') as f:
        for _ in range(6):
            parts.append(np.fromfile(f,'<f4',int.from_bytes(f.read(4),'little')*9).reshape(-1,3,3))
    def near(tris):
        return tris[((tris[:,:,:2].max(axis=1)>[75,-370]) &
                     (tris[:,:,:2].min(axis=1)<[155,-267])).all(axis=1)]
    ground = Ground.__new__(Ground)
    ground.tri = np.concatenate([near(t) for t in parts])
    ground.index = sh.STRtree(sh.polygons(ground.tri[:,:,:2]))
    return ground


def ground_clearance(ground,tri):
    """Find the smallest vertical gap over all projected triangle intersections.

    Both heights are affine on an overlap. Extremes occur at an enclosed
    vertex or where two projected edges meet, including the long stringers.
    """
    a,b = ground.index.query(sh.box(*tri[:,:,:2].min(axis=1).T,*tri[:,:,:2].max(axis=1).T))
    top,base = tri[a],ground.tri[b]

    def cross(u,v):
        return u[:,0]*v[:,1]-u[:,1]*v[:,0]

    def ratio(value,den):
        return np.divide(value,den,out=np.full_like(value,np.inf),where=abs(den)>1e-12)

    def inside(t):
        return (t>=-1e-8)&(t<=1+1e-8)

    limit = float('inf')
    for vertices,faces,sign in ((top,base,1),(base,top,-1)):
        origin = faces[:,0]
        u,v = faces[:,1]-origin,faces[:,2]-origin
        den = cross(u,v)
        for i in range(3):
            delta = vertices[:,i]-origin
            x,y = ratio(cross(delta,v),den),ratio(cross(u,delta),den)
            valid = inside(x)&inside(y)&(x+y<=1+1e-8)
            z = delta[valid,2]-x[valid]*u[valid,2]-y[valid]*v[valid,2]
            limit = min(limit,np.min(sign*z,initial=np.inf))
    for i in range(3):
        p,u = top[:,i],top[:,(i+1)%3]-top[:,i]
        for j in range(3):
            q,v = base[:,j],base[:,(j+1)%3]-base[:,j]
            den = cross(u,v)
            x,y = ratio(cross(q-p,v),den),ratio(cross(q-p,u),den)
            valid = inside(x)&inside(y)
            z = p[valid,2]+u[valid,2]*x[valid]-q[valid,2]-v[valid,2]*y[valid]
            limit = min(limit,np.min(z,initial=np.inf))
    return float(limit)


def test():
    inv = json.loads((SURVEY/'inventory.json').read_bytes())
    assert not any(api.TAG in a['tags'] for a in inv)
    data = api.manifest()
    models = api.buffers(data)
    map_hash = sha(ROOT/'Content/Pryors/Maps/PortoGaia.umap')
    baseline = json.loads((SURVEY/'baseline/results.json').read_bytes())
    assert baseline and all(photo['map']==map_hash for photo in baseline.values())
    assert all((ROOT/'Content'/(path.removeprefix('/Game/')+'.uasset')).exists()
               for path in api.MATERIALS.values())
    for name,part in data['car'].items():
        assert sha(ROOT/'Assets/Environments/Guindais/Cabin'/(name+'.fbx'))==part['sha256']
    catalog = json.loads((ROOT/'Assets/Shared/Materials/catalog.json').read_bytes())
    sets = {row['id']:row for row in catalog if row['id'] in ('Dock07/steel','Dock07/lamp','Dock07/stone')}
    assert len(sets)==3
    for row in sets.values():
        for channel in ('basecolor','normal','dx','orm'):
            item = row['maps'][channel]
            assert sha(ROOT/'Assets/Shared/Materials'/item['path'])==item['sha256']
    ground = ground_data()
    context = surroundings(inv)
    inputs = [SURVEY/'inventory.json', PORTO/'Districts/plan.py', RIVER/'terrain.json',
              RIVER/'layout.json', RIVER/'streets.bin', RIVER/'surfaces.bin',
              ROOT/'Source/Pryors/Gameplay/Modes/Simulation/PryorsFunicular.cpp',
              *sorted((PORTO/'StreetLinks').glob('*.json.gz'))]
    report = dict(map_sha256=map_hash,baseline=sorted(baseline),
                  inputs={p.relative_to(ROOT).as_posix():sha(p) for p in inputs},
                  counts={k:len(v) for k,v in context.items()},geometry=data['payload_sha256'],
                  sites={})
    hulls = {}
    for key,levels in models.items():
        host, = [a for a in inv if a['label']=='Guindais_'+key]
        tag,mesh = api.HOSTS[key]
        assert host['mesh'].split('.')[0]==mesh and tag in host['tags'] and host['solid']
        assert host['scale']==[1,1,1]
        source = data['hosts'][key]
        assert sha(ROOT/'Assets'/source['file'])==source['sha256']
        sites = report['sites'][key] = dict(loc=host['loc'],yaw=host['yaw'],lods=[])
        pts = []
        for i,level in enumerate(levels):
            tri = geometry(key,level)
            assert not data['meshes'][key][i]['unsupported']
            stats = dict(triangles=len(tri))
            low,high = tri.min(axis=(0,1)),tri.max(axis=(0,1))
            if key=='Line':
                assert low[0]>=-3 and high[0]<=27 and low[1]>=-2.35 and high[1]<=4.15
                stats.update(motion(tri,data['car']))
            else:
                assert low[0]>-13 and high[0]<13 and low[1]>-2 and high[1]<2
                stats['side_route_m'] = blocks(tri.min(axis=1),tri.max(axis=1),[
                    ([-15.,-3.57,-1.],[15.,-2.73,12.]), ([-15.,3.58,-1.],[15.,4.42,12.]),
                    ([-14.42,-3.42,-1.],[-13.58,4.42,12.]), ([13.58,-3.42,-1.],[14.42,4.42,12.])])
            points = world(host,np.unique(tri.reshape(-1,3),axis=0))
            stats['datum_m'] = float(min(points[:,2]))
            assert stats['datum_m']>28
            heights = ground.sample(points[:,:2])
            assert heights is not None
            stats['min_ground_vertex_m'] = float(min(points[:,2]-heights))
            stats['min_ground_surface_m'] = ground_clearance(ground,world(host,tri))
            assert .07<stats['min_ground_surface_m']<=stats['min_ground_vertex_m']+.0001,stats
            pts.append(points[:,:2])
            sites['lods'].append({k:round(float(v),5) for k,v in stats.items()})
        hull = hulls[key] = sh.MultiPoint(np.concatenate(pts)).convex_hull
        distances = {name:round(float(min(sh.distance(hull,items))),4) for name,items in context.items()}
        sites['plan_clearance_m'] = distances
        print(key,sites,flush=True)
        assert min(distances.values())>0
    report['separation_m'] = round(hulls['Line'].distance(hulls['Wall']),4)
    assert report['separation_m']>30
    (OUTPUT/'survey.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('GUINDAIS OFFLINE PASS',report['separation_m'])


if __name__ == '__main__':
    OUTPUT.mkdir(exist_ok=True)
    test()

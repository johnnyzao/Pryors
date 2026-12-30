"""Check exported station triangles and collision in fitted world metres, without Unreal."""
from pathlib import Path
import gzip
import json
import math
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent/'Pryors.uproject').is_file())
CITY = ROOT / 'Assets/Maps/PortoGaia'
OUT = ROOT / 'output/porto-stationhall-team29/expanded'
baseline = ROOT / 'output/porto-renew-29'
sys.dont_write_bytecode = True
sys.path[:0] = [str(baseline/'py'), str(CITY/'Districts'), str(CITY/'StreetLinks')]
import shapely as geo
import plan
import access
import plan_links

hall = json.loads((HERE/'hall.json').read_bytes())
spec = json.loads((HERE/'interior.json').read_bytes())
lot, sx, sy, sz, dx, dy = plan.SITES[5]
scale = np.array([sx,sy,sz])
assert np.allclose(scale,hall['scale'])
x,y,angle = plan.axes(lot)
base = plan.LOTS[lot]['base']
cx,cy = np.array([x,y]) + plan.offset(angle,dx,dy)
inventory = json.loads((baseline/'inventory.json').read_bytes())
station, = [a for a in inventory if 'Porto05' in a['tags']]
assert np.allclose([x,y,base],station['loc']) and abs(angle-station['yaw'])<.001
assert station['solid'] and station['label']=='Porto05_SaoBento'
assert lot not in plan_links.facades.RUNTIME_SITES and 477 in plan.REPLACE
assert lot in plan_links.SPECIAL
checks = {'actor':[cx,cy,base,angle], 'scale':scale.tolist(), 'boxes':len(hall['collision'])}
R = .42
HALF = .96
deck = .04*sz
routes = [np.array(path)*scale for path in spec['routes']]
approaches = [np.array(path)*scale/100 for path in access.WALKS[5]]
lines = [geo.LineString(path[:,:2]) for path in routes+approaches]
path = geo.union_all(lines)
tables = [np.array(pt[:3])*scale for pt in spec['loot']]
objective = np.array(spec['mission'])*scale
assert min(math.dist(a,b) for a in tables for b in tables if a is not b)>10
assert path.distance(geo.Point(*objective[:2]))<.001


def rect(x,y,w,d):
    return geo.box(x-w/2,y-d/2,x+w/2,y+d/2)


def xy(point):
    return geo.Point(*point[:2])


def world(a,b):
    return np.array([cx,cy])+plan.offset(angle,a,b)


def obstacles():
    for key,x,y,z,w,d,h in hall['collision']:
        yield key,rect(x*sx,y*sy,w*sx,d*sy),(z-h/2)*sz,(z+h/2)*sz


boxes = list(obstacles())
floor = geo.union_all([shape for role,shape,lo,hi in boxes if role=='Floor'])
solid = [(role,shape,lo,hi) for role,shape,lo,hi in boxes if role!='Floor']
turns = [pt[3] if len(pt)>3 else 0 for pt in spec['loot']]
assert set(turns)<={0,90}
bays = [rect(x,y,*((1.48,.92) if angle else (.92,1.48))) for (x,y,z),angle in zip(tables,turns)]
for i,(pt,bay) in enumerate(zip(tables,bays)):
    assert floor.covers(bay) and abs(pt[2]-deck)<1e-4
    assert path.distance(xy(pt)) < 1.36
    for role,shape,b,t in solid:
        if b<deck+1.20 and t>deck+.02:
            assert bay.disjoint(shape), ('Table',i,role)
    axis = np.array([0,1.08,0] if turns[i] else [1.08,0,0])
    assert any(floor.contains(xy(pt+s*axis)) and all(
        xy(pt+s*axis).distance(shape)>R for role,shape,b,t in solid
        if b<deck+2.01 and t>deck+.04) for s in (-1,1))
    solid.append(('Table',bay,deck,deck+1.2))
assert floor.contains(xy(objective))
assert min(xy(objective).distance(q) for q in bays)>1.35
# Sphere centres sweep the full polyline continuously. Taking the union
# of axis heights from street to deck overestimates the threshold step.
zlo,zhi = R,deck+2*HALF-R+.16
clearance = []
for role,shape,b,t in solid:
    gap = math.hypot(path.distance(shape),max(0.,b-zhi,zlo-t))-R
    assert gap > 0, (role,shape,gap)
    clearance.append((gap,role))
checks.update(clearance=min(clearance),routes=len(routes),approaches=len(approaches),
              metres=round(sum(line.length for line in lines),3),
              table_clearance=[round(path.distance(b)-R,3) for b in bays])
# Confirm protection at torso height from the three front approaches.
for x in (-7.6,0,7.6):
    aim = geo.LineString([(x*sx,7.3*sy),objective[:2]])
    assert any(b<1.6<t and aim.intersects(shape) for k,shape,b,t in solid if k!='Table')
# Visual geometry is checked separately from simple collision. Project the
# full envelope of each triangle that intersects a standing player.
for lod in range(3):
    data = np.load(OUT/f'triangles{lod}.npy')*scale
    lo,hi = data.min(axis=1),data.max(axis=1)
    pick = (hi[:,2]>deck+.003) & (lo[:,2] < deck+2.08)
    proxy = geo.convex_hull(geo.multipoints(data[pick,:,:2]))
    distances = geo.distance(proxy,path)
    assert min(distances)>R,(lod,proxy[distances.argmin()],min(distances))
    checks[f'visual_margin_lod{lod}'] = round(float(min(distances)-R),3)
    for bay in bays:
        assert not geo.intersects(proxy,bay).any()
    # Actual floor triangles support the full table and the in-hall paths.
    flat = (abs(lo[:,2]-deck)<.0001)&(abs(hi[:,2]-deck)<.0001)
    meshfloor = geo.union_all(geo.polygons(data[flat,:,:2]))
    assert floor.difference(meshfloor.buffer(.001)).area<.001
    assert all(meshfloor.buffer(.001).covers(bay) for bay in bays)
    overhead = lo[:,2]>deck+2.08
    above = geo.convex_hull(geo.multipoints(data[overhead,:,:2]))
    height = min(lo[overhead][geo.distance(above,path)<R,2])-deck
    checks[f'headroom_lod{lod}'] = round(float(height),3)
    assert height>3.30
# Source streets, lots and props. A StreetLinks candidate can be rejected
# during placement. Keep even rejected candidates in this conservative check.
sample = [world(*line.interpolate(i/10).coords[0]) for line in lines
          for i in range(math.ceil(line.length*10)+1)]
terrain = plan_links.Ground().sample(sample)
assert terrain is not None and np.max(np.abs(terrain-base))<.005
checks.update(terrain=len(sample),ground=float(terrain.min()),threshold=deck)
worldline = geo.union_all([geo.LineString([world(*p) for p in line.coords]) for line in lines])
outlines = plan.outlines()
for idx,row in enumerate(plan.LOTS):
    pts = outlines.get(idx,row['p'])
    if idx!=lot and pts:
        shape = geo.Polygon(pts)
        assert worldline.distance(shape)>R, (idx,shape)
for name in ('groups','fronts'):
    entries = json.loads(gzip.decompress((CITY/f'StreetLinks/{name}.json.gz').read_bytes()))
    for entry in entries:
        for kind,px,py,pz,rot,w,d,h in entry['parts']:
            rad = .5*math.hypot(w,d)
            assert worldline.distance(geo.Point(px,py))>rad+R,kind
sys.path.insert(0,str(CITY/'LandmarkFinishes'))
import trim
import finishes
assert finishes.original_mesh('SM_SaoBentoHall')=='SM_SaoBento'
levels = trim._data()['SaoBentoHall']
checks['trim_obstruction_x'] = []
for lod,level in enumerate(levels):
    pts = np.concatenate([np.array(row).reshape(-1,8)[:,:3] for row in level.values()])/100
    for x in (-7.6,0.,7.6):
        if np.any((abs(pts[:,0]-x)<1.07)&(pts[:,2]<2.7)&(pts[:,1]>6.2)):
            checks['trim_obstruction_x'].append(x)
    checks[f'trim_lod{lod}'] = len(pts)//3
assert not checks['trim_obstruction_x']
print(json.dumps(checks,indent=2))
(OUT/'walk.json').write_text(json.dumps(checks,indent=2)+'\n',encoding='utf8')

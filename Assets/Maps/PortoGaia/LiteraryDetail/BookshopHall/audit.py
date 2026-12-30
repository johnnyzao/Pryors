"""Fitted-pose offline access, contacts and sight checks. Use desktop Python with NumPy."""
import json,sys,math,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from layout import *
sys.path.insert(0,str(ROOT/'output/porto-renew-29/py'))
import numpy as np
import shapely as geo
import detail_bookshop as installer
OUT=ROOT/'output/porto-renew-29/team-05/large'
OUT.mkdir(exist_ok=True,parents=True)
hall=installer.DATA
specs=installer.INTERIOR
assert hall['scale']==list(SCALE) and specs==spec()
sys.path.insert(0,str(PG/'Districts'))
import plan
assert plan.SITES[11]==(475,*SCALE,0.,-11.8) and 485 in plan.REPLACE
for path in hall['materials'].values():assert (ROOT/'Content'/(path[6:]+'.uasset')).is_file(),path
assert hall['source']==hashlib.sha256((BASE/'build.py').read_bytes()).hexdigest()
labels=[row[0] for row in hall['collision']]
boxes=np.array([row[1:] for row in hall['collision']])*np.tile(SCALE,2)
boxes[:,0]-=CX
boxes[:,3:]/=2
lo=boxes[:,:3]-boxes[:,3:]
hi=boxes[:,:3]+boxes[:,3:]
FLOOR={'Carpet','Floor','Landing','Tread'}
clear=.42
issues=[]
minima={}
counts=0
total=0.
floors=[geo.union_all([geo.box(*low[:2],*high[:2]) for low,high,kind in zip(lo,hi,labels) if kind=='Floor' and abs(high[2]-z)<.001]) for z in (0.,DECK)]
openings=[]
for i,row in enumerate(specs['loot']):
    x,y,z,yaw=physical(row)
    u,v=(.74,.46) if yaw==90 else (.46,.74)
    bay=geo.box(x-u,y-v,x+u,y+v)
    assert floors[0].covers(bay)
    hits=[(j,k) for j,(a,b,k) in enumerate(zip(lo,hi,labels)) if b[2]>.02 and a[2]<1.2 and not geo.box(*a[:2],*b[:2]).disjoint(bay)]
    if hits:issues.append(('stock overlap',i,hits))
    sign=1 if y>0 else -1
    dx,dy=(0,-sign*1.08) if yaw==90 else (-1.08,0)
    p=geo.Point(x+dx,y+dy)
    assert bay.distance(geo.Point(*MISSION[:2]))>1.35
    assert floors[0].covers(p)
    openings.append(bay)
    if min([geo.box(*a[:2],*b[:2]).distance(p) for a,b in zip(lo,hi) if a[2]<1.95 and b[2]>.04])<.42:issues.append(('approach',i))
    labels.append('Table'+str(i))
    lo=np.vstack([lo,(x-u,y-v,0)])
    hi=np.vstack([hi,(x+u,y+v,1.20)])
    assert row not in specs['loot'][:i]
def distances(p):
    return np.linalg.norm(np.maximum(np.maximum(lo[:,:2]-p[:2],p[:2]-hi[:,:2]),0),axis=1)
def field(p):
    match=(np.min(p[:2]-lo[:,:2],axis=1)>=-.00002)&(np.min(hi[:,:2]-p[:2],axis=1)>=-.00002)&(np.abs(hi[:,2]-p[2])<.32)
    return max(hi[match,2],default=None)
def sight(a,b):
    a,b=np.array(a),np.array(b)
    delta=b-a
    delta[np.abs(delta)<1e-8]=1e-9
    one=(lo-a)/delta
    two=(hi-a)/delta
    retain=np.maximum(np.minimum(one,two).max(axis=1),0)<=np.minimum(np.maximum(one,two).min(axis=1),1)
    return [(int(j),labels[j]) for j in np.nonzero(retain)[0]]
def path_samples(route,spacing=.05):
    for u,v in zip(route,route[1:]):
        n=max(1,math.ceil(math.dist(u,v)/spacing))|1
        for t in np.linspace(0,1,n+1):yield np.array(u)*(1-t)+np.array(v)*t
for name,route in routes().items():
    first=None
    err=[]
    samples=path_samples(route)
    previous=None
    gap=1e3
    for p in samples:
        counts+=1
        actual=field(p)
        if actual is None and (p[1]>FRONT+.35 or p[1]<BACK-.16):
            actual=-.1085
        if actual is None or abs(actual-p[2])>.205:err.append(('floor',p.tolist(),actual))
        if actual is None:continue
        if previous is not None and abs(actual-previous)>.2:err.append(('riser',p.tolist(),previous,actual))
        previous=actual
        # Simulate the stair toe allowance in the native transition check.
        low=actual+.42+.21
        high=actual+1.50+.21
        dz=np.maximum(np.maximum(lo[:,2]-high,low-hi[:,2]),0.)
        d=np.hypot(distances(p),dz)-.42
        obstruction=int(np.argmin(d))
        gap=min(gap,float(d[obstruction]))
        if d[obstruction]<-.001:err.append(('capsule',labels[obstruction],obstruction,p.tolist(),round(float(d[obstruction]),3)))
    if err:issues.append((name,*err[:1]))
    minima[name]=round(gap,4)
    total+=sum(math.dist(u,v) for u,v in zip(route,route[1:]))
for a,b in specs['cover']:
    hits=sight(physical(a),physical(b))
    if not hits:issues.append(('cover',a,b))
for index,p in enumerate(specs['loot']):
    x,y,z,angle=physical(p)
    approach=routes()[f'loot_{index}'][-1]
    for j in range(3):
        dx=-.11 if j==1 else .1
        dy=(j-1)*.43
        if angle:dx,dy=-dy,dx
        hit=sight((*approach[:2],1.55),(x+dx,y+dy,.79))
        if [q for q in hit if q[1]!=f'Table{index}']:issues.append(('loot sight',index,j,hit))
for xx in (0.,-6.,6.):
    y=FRONT if xx==0 else BACK
    if sight((xx,y+1.01,1.55),(xx,y-1.01,1.55)):issues.append(('door sight',xx))
for row in hall['bounds']:
    assert -16.5<=row[0]*SX<=16.5 and -35<=row[1]*SY-11.8<=12
for i in range(3):
    assert (HERE/f'{NAME}_L{i}.fbx').stat().st_size>10000
result=dict(route_count=len(minima),length_m=round(total,3),samples=counts,minima=minima,
          seats=len(openings),contacts=1+len(openings),stock_rays=12,cover=len(specs['cover']),
          floors_m2=[round(f.area,3) for f in floors],boxes=len(hall['collision']),issues=issues)
for i,z in enumerate([0.,DECK]):
    cuts=[geo.box(*a[:2],*b[:2]) for a,b in zip(lo,hi) if a[2]<z+1.92 and b[2]>z+.025]
    free=floors[i].difference(geo.union_all(cuts))
    result.setdefault('standing_floor_m2',[]).append(round(free.area,2))
    result.setdefault('capsule_center_m2',[]).append(round(free.buffer(-.42).area,2))
old=json.loads((BASE/'collision.json').read_bytes())
prior=[]
for floor_z in [0.,4.08*1.18]:
    source=[]
    cuts=[]
    for x,y,z,w,d,h in old:
        a=(z-h*.5)*.0118
        b=(z+h*.5)*.0118
        rect=geo.box((x-w*.5)*.0108,(y-d*.5)*.0125,(x+w*.5)*.0108,(y+d*.5)*.0125)
        if abs(b-floor_z)<.00001 and w>300 and d>300:source.append(rect)
        if a<floor_z+1.92 and b>floor_z+.025:cuts.append(rect)
    free=geo.union_all(source).difference(geo.union_all(cuts))
    prior.append(round(free.buffer(-.42).area,2))
result['previous_capsule_center_m2']=prior
result['ratio']=round(sum(result['capsule_center_m2'])/sum(prior),2)
(OUT/'audit.json').write_text(json.dumps(result,indent=2))
print(result)
assert not issues

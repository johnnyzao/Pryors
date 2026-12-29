"""Regression checks against the actual collision triangle stream and the coastal bank."""
import gzip
import json
import math
import sys
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'Tools'))
from porto_ground_cuts import apply
from porto_coast import shape
folder=root/'Assets/Environments/PortoC2'
river=root/'Assets/Maps/PortoGaia/River'
read=lambda f:json.loads(f.read_text('utf8'))
with gzip.open(folder/'geometry.json.gz','rt') as f:
    data=json.load(f)
parts=data['groups']
assert set(parts)=={'Structure','Fittings'}
assert set(data['palette'])==set(parts['Structure'])|set(parts['Fittings'])
tri=np.concatenate([np.array(row).reshape(-1,3,5)[:,:,:3] for row in parts['Structure'].values()])
assert np.isfinite(tri).all()
low=tri.min(axis=1)
high=tri.max(axis=1)
def crossings(start,end):
    a,b=np.array(start),np.array(end)
    d=b-a
    selected=tri[((high>=np.minimum(a,b)-1e-8)&(low<=np.maximum(a,b)+1e-8)).all(axis=1)]
    u=selected[:,1]-selected[:,0]
    v=selected[:,2]-selected[:,0]
    w=a-selected[:,0]
    p=np.cross(d,v)
    q=np.cross(w,u)
    dot=lambda x,y:(x*y).sum(axis=1)
    det=dot(u,p)
    valid=np.abs(det)>1e-10
    det[~valid]=1
    x,y,t=dot(w,p)/det,dot(d,q)/det,dot(v,q)/det
    return t[valid&(x>=-1e-7)&(y>=-1e-7)&(x+y<=1.0000001)&(t>=0)&(t<=1)]
for x in (-1.35,-.55,0,.55,1.35):
    for i in range(-53,12):
        y=i*.25
        hits=crossings((x,y,1.92),(x,y,-.55))
        assert len(hits) and abs(1.92-2.47*min(hits))<(.13 if y<-9.65 else .015),(x,y,hits)
paths=[((x,-13.25),(x,2.7)) for x in (-1.35,-.55,0,.55,1.35)]
for s in (-1,1):
    paths.extend([((0,-2.9),(13.45*s,-2.9)),((5.95*s,1.3),(5.95*s,6.1)),((5.95*s,4.2),(8.94*s,4.2)),
                  ((8.94*s,-2.9),(8.94*s,6.1)),((16.6*s,-9.6),(16.6*s,10.45))])
paths.append(((-16.6,10.45),(16.6,10.45)))
for a,b in paths:
    for height in (.4,1.,1.78):
        for start,end in [(a,b),(b,a)]:
            assert not len(crossings((*start,height),(*end,height))),(start,end,height)
assert len(crossings((0,2.7,.5),(0,4.2,.5)))
print('PASS collision mesh',len(tri),'triangles, 325 floor probes, 96 lane rays, solid counter')
source=read(river/'terrain.json')
p=source['positions']
v=list(zip(p[::3],p[2::3],p[1::3]))
ids=source['indices']
layers=(river/'surfaces.bin').read_bytes()
slots,_,_=shape(v,ids,layers,(river/'cover.bin').read_bytes(),read(river/'layout.json')['coast'][0])
patch=read(folder/'ground.json')
assert len(patch['replace'])==178 and not patch['insert']
nv,ni,nl,ns=apply(v,ids,layers,slots,('F1','C2'))
def signature(i,l,s):
    return [(i[k*3:k*3+3],z,s[k]) for k,z in enumerate(l) if z]
assert signature(ids,layers,slots)==signature(ni,nl,ns)
print('PASS composed F1 + C2 after shaping, roads and sidewalks identical')

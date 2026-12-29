"""Audit the A1 archive, including the shaped Porto terrain before batching."""
import gzip
import json
import math
from pathlib import Path
import sys
import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'Tools'))
from porto_coast import shape

src=root/'Assets/Environments/PortoA1'
river=root/'Assets/Maps/PortoGaia/River'
read=lambda f:json.loads(f.read_text('utf8'))
fit=read(src/'fit.json')
ramp=read(src/'ramp.json')
layout=read(river/'layout.json')
lot=layout['buildings'][340]
a,b,c,d=np.array(lot['p'][:4])
assert np.allclose((a+c)/2,fit['origin'])
assert np.allclose([(c-b)/20,(a-b)/23],fit['axes'])
terrain=read(river/'terrain.json')
p=terrain['positions']
v=list(zip(p[::3],p[2::3],p[1::3]))
ids=terrain['indices']
shape(v,ids,(river/'surfaces.bin').read_bytes(),(river/'cover.bin').read_bytes(),layout['coast'][0])
tri=np.asarray(v)[np.array(ids).reshape(-1,3)]
tri=tri[(tri[:,:,0].max(1)>280)&(tri[:,:,0].min(1)<350)&(tri[:,:,1].max(1)>-450)&(tri[:,:,1].min(1)<-380)]
A,B,C=tri.transpose(1,0,2)
M=np.stack([(B-A)[:,:2],(C-A)[:,:2]],axis=-1)
ok=abs(np.linalg.det(M))>1e-10
inv=np.linalg.inv(M[ok])
def terrain_height(x,y):
    xy=fit['origin']+np.array([x,y])@fit['axes']
    uv=(inv@(xy-A[ok,:2])[...,None]).squeeze(-1)
    use=(uv.min(axis=1)>=-1e-7)&(uv.sum(axis=1)<=1.0000001)
    return float((A[ok,2]+(uv*np.stack([(B-A)[ok,2],(C-A)[ok,2]],axis=1)).sum(axis=1))[use].max())
edge=ramp['vertices'][::2]
errors=[fit['datum']+z-terrain_height(x,y) for x,y,z in edge]
assert max(abs(e-.002) for e in errors)<.0001,errors
flat=min(fit['datum']-terrain_height(x,y) for x in np.linspace(-10,10,81) for y in np.linspace(-11.5,11.5,93))
assert flat>.03,flat
clear=min(fit['datum']+z*(1-i/60)-terrain_height(x,y+5.85*i/60) for x,y,z in edge for i in range(1,61))
assert clear>.01,clear
with gzip.open(src/'geometry.json.gz','rt') as stream:
    data=json.load(stream)
assert set(data)=={'Ramp','Hall'}
mats=data['Hall']
tiles={(int(row[3]*4),int(row[4]*4)) for row in mats['Oil']}
assert len(tiles)==16,tiles
assert len([k for k,*_ in read(src/'collision.json') if k=='Display'])==3
for key,groups in data.items():
    vertices=np.array([r for rows in groups.values() for r in rows])
    assert np.isfinite(vertices).all()
    assert abs(vertices[:,0]).max()<=1150.1 and abs(vertices[:,1]).max()<=1000.1
    print(key,len(vertices)//3,'triangles',len(groups),'slots')
print('A1 PASS threshold',min(errors),max(errors),'flat',flat,'ramp',clear,'paintings',len(tiles))

"""Reproduce the installed coast in desktop Python. Never import an editor here."""
from pathlib import Path
import math, json, sys, os
import numpy as np
from scipy.spatial import cKDTree, Delaunay
from scipy.interpolate import CubicSpline, RBFInterpolator
MODULE=Path(__file__).resolve().parent
ROOT=next(p for p in MODULE.parents if (p/'Pryors.uproject').is_file())
SRC=ROOT/'Assets/Maps/PortoGaia/River'
sys.path[:0]=[str(ROOT/'Tools'),str(SRC.parent/'Stadium/Apron')]
HERE = Path(os.environ['PORTO_SHORE_RUN']).resolve()
if not HERE.is_relative_to((ROOT/'output').resolve()):
    raise ValueError('Run the generator in the project output folder')
import porto_coast as pc
import shapely as sh
import apron
WATER=-.05

def read(name):
    return json.loads((SRC/name).read_bytes())
D=read('layout.json')
ter=read('terrain.json')
orig=np.array(ter['positions']).reshape(-1,3)[:,[0,2,1]]
faces=np.array(ter['indices']).reshape(-1,3)
layers=(SRC/'surfaces.bin').read_bytes()
v=orig.tolist()
slots,rocks,shrubs=pc.shape(v,ter['indices'],layers,(SRC/'cover.bin').read_bytes(),D['coast'][0])
v=np.array(v)
bank=sh.union_all([sh.Polygon(k) for k in D['banks']])
sh.prepare(bank)
ct=v[faces].mean(1)
outside=~sh.contains_xy(bank,*ct[:,:2].T) & (abs(ct[:,1])>229)
assert not np.any(np.frombuffer(layers,'u1')[outside])

def edges(f):
    e=np.vstack((f[:,0:2],f[:,1:],f[:,::2]))
    return e.min(1).astype('i8')*1000000+e.max(1)

def unpack(e):
    return np.transpose([e//1000000,e%1000000])
seam=unpack(np.intersect1d(edges(faces[outside]),edges(faces[~outside])))

def chain(sign):
    links={}
    for i,j in seam:
        if v[i,1]*sign<0: continue
        links.setdefault(i,set()).add(j)
        links.setdefault(j,set()).add(i)
    ix=[i for i in links if len(links[i])==1 and v[i,0]>0]
    assert len(ix)==1
    while links[ix[-1]]:
        i=ix[-1]
        j=links[i].pop()
        links[j].remove(i)
        ix.append(j)
    assert len(ix)==len(links)
    return v[ix]*[1,sign,1]

def normals(t):
    return np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
def angles(t):
    n=normals(t)
    return np.degrees(np.arctan2(np.linalg.norm(n[:,:2],axis=1),abs(n[:,2])))
def stats(t,w,display=False):
    a=angles(t)
    n=abs(normals(t)[:,2])/2
    p=t.mean(1)
    result=[]
    for east,north in [(1,-1),(-1,-1),(-1,1),(1,1)]:
        m=(p[:,0]*east>0)&(p[:,1]*north>0)&(p[:,2]>0)&w
        if not m.any(): continue
        ids=np.flatnonzero(m)[np.argsort(a[m])]
        area=n[ids].sum()
        q=np.interp([.5,.9,.95,.99,1.],np.cumsum(n[ids])/area,a[ids])
        result.append(dict(sector=('N' if north<0 else 'S')+('E' if east>0 else 'W'),area=round(float(area)),median=round(q[0],2),p90=round(q[1],2),p95=round(q[2],2),p99=round(q[3],2),peak=round(q[4],2),over20=round(float(n[m&(a>20)].sum()),2)))
        if display:print(result[-1],np.round(p[ids[-1]],2))
    return result

if __name__=='__main__':
    stats(v[faces[outside]],True,True)
    for sign in (-1,1):
        p=chain(sign)
        print(sign,p.shape,p[0],p[-1])
    ap=sh.Polygon([apron.world(*apron.local(i,4.5)) for i in range(128)])
    print('Dragao margin',bank.boundary.distance(ap),'m')
    print('Street layer vertices',len(np.unique(faces[np.frombuffer(layers,'u1')!=0])))

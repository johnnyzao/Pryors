"""Sample the HD surface and project native texels. Coordinates use game centimetres."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
 os.environ[key]='1'
from pathlib import Path
import sys,hashlib
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import trimesh
import cv2
cv2.setNumThreads(1)
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'Pryors.uproject').is_file())
DATA=ROOT/'Assets/Vehicles/PoliceFleet'
WORK=ROOT/'output/fleet-hd'
SOURCES={
 'stahl':('Captain',500,148.7,-149.,40.5,103.1),
 'karsen':('Patrol',468.9,141.1,-126.3,34.,91.9),
 'adler':('Lieutenant',471,153.9,-135.6,35.,93.5)}
def samples(t):
 # Rasterize projected triangles in bounded batches. Retain the barycentrics for
 # original texture sampling rather than averaging three colours across a seam.
 lo=np.ceil(t[:,:,:2].min(1)).astype('i4')
 n=(np.floor(t[:,:,:2].max(1)).astype('i4')-lo+1).clip(0)
 count=n[:,0]*n[:,1]
 for a in range(0,len(t),12000):
  area=count[a:a+12000]
  j=np.repeat(np.arange(len(area)),area)+a
  seq=np.arange(len(j))-(np.cumsum(area)-area)[j-a]
  x=lo[j,0]+seq%n[j,0]
  y=lo[j,1]+seq//n[j,0]
  base=t[j,0]
  ux,uy=(t[j,1,:2]-base[:,:2]).T
  vx,vy=(t[j,2,:2]-base[:,:2]).T
  dx,dy=x-base[:,0],y-base[:,1]
  den=ux*vy-uy*vx
  inv=np.divide(1.,den,out=np.zeros_like(den),where=den!=0)
  u,v=(dx*vy-dy*vx)*inv,(dy*ux-dx*uy)*inv
  ok=(u>=0)&(v>=0)&(u+v<=1)&(inv!=0)
  j,u,v=j[ok],u[ok],v[ok]
  d=t[j,0,2]*(1-u-v)+t[j,1,2]*u+t[j,2,2]*v
  yield x[ok],y[ok],d,j,u,v
def transfer(p,f,tex,uv,dst):
 # Bake four orthographic charts in source centimetres. Use the RH side on both halves.
 for name,axes,scale,origin,size in [
 ('side',[0,2,1],[-4,-4,1],[1024,672,0],(672,2048)),
 ('top',[0,1,2],[4,-4,1],[1032,448,0],(896,2064)),
 ('front',[1,2,0],[4,-4,1],[448,672,0],(672,896)),
 ('rear',[1,2,0],[4,-4,-1],[448,672,0],(672,896))]:
  q=(p[:,axes]*scale+origin).astype('f4')
  faces=f[(q[f,2].max(1)> (0 if name in ('top','side') else 110))]
  dep=np.full(size,-1000.,'f4')
  xy=np.zeros((*size,2),'f4')
  for x,y,z,j,u,v in samples(q[faces]):
   z=z.astype('f4')
   np.maximum.at(dep,(y,x),z)
   k=dep[y,x]==z
   a,b,c=faces[j[k]].T
   xy[y[k],x[k]]=uv[a]+(uv[b]-uv[a])*u[k,None]+(uv[c]-uv[a])*v[k,None]
  valid=dep>-999
  rgb=cv2.remap(tex,xy,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
  rgb[~valid]=0
  Image.fromarray(rgb).save(dst/(name+'.png'))
  np.save(dst/(name+'.npy'),dep)
  print(name,valid.sum(),flush=True)
def measure(car):
 rank,L,*_=SOURCES[car]
 file=DATA/rank/'Original.glb'
 sha=hashlib.sha256(file.read_bytes()).hexdigest()
 assert sha in (DATA/'README.md').read_text()
 dst=WORK/car
 dst.mkdir(parents=True,exist_ok=True)
 m=trimesh.load(file,process=False).dump()[0]
 p=m.vertices[:,[2,0,1]]*[L,-L,L]
 p[:,:2]-=(p[:,:2].max(0)+p[:,:2].min(0))/2
 p[:,2]-=p[:,2].min()
 f=m.faces.astype('i4')
 uv=(m.visual.uv*[2048,-2048]+[-.5,2047.5]).astype('f4')
 tex=np.array(m.visual.material.baseColorTexture.convert('RGB'))
 print(car,sha,len(f),np.ptp(p,axis=0),flush=True)
 transfer(p,f,tex,uv,dst)
 (dst/'source.txt').write_text(sha)
if __name__=='__main__':
 for car in sys.argv[1:]:measure(car)


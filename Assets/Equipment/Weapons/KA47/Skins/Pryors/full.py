"""Recreate the full KA-47 finish from the approved paint layers and thin level exports."""
import sys
from pathlib import Path
import cv2 as cv
import numpy as np
cv.setNumThreads(2)
F=Path(__file__).resolve().parent
A=F.parents[1]
O=Path(sys.argv[1]).resolve()
O.mkdir(exist_ok=True,parents=True)
def name(k):return 'T_KA47_'+k+'.png'
def raster(p,w,h):
 lo=np.maximum(np.ceil(p[:,:,:2].min(1)).astype(int),0)
 size=np.minimum(np.floor(p[:,:,:2].max(1)).astype(int)+1,[w,h])-lo
 area=size.prod(1); ids=np.where((size>0).all(1))[0]
 end=area[ids].cumsum()
 bounds=np.unique(np.r_[0,np.searchsorted(end,np.arange(0,end[-1],300000)),len(ids)])
 for i,j in zip(bounds,bounds[1:]):
  t=ids[i:j]; n=area[t];f=np.repeat(t,n);k=np.arange(n.sum())-np.repeat(n.cumsum()-n,n)
  x=lo[f,0]+k%size[f,0];y=lo[f,1]+k//size[f,0]
  a,b,c=p[f,:,:2].transpose(1,2,0);b=b-a;c=c-a;d=np.array([x,y])-a
  cross=lambda u,v:u[0]*v[1]-u[1]*v[0]
  det=cross(b,c);det[abs(det)<1e-10]=np.nan
  u=cross(d,c)/det;v=cross(b,d)/det;m=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001)
  yield y[m]*w+x[m],f[m],np.stack([1-u-v,u,v],1)[m]

import json

names=json.loads((A/'Base/uv.json').read_text())['names']
def keep(c):
 return c.startswith(('trigger/','rivet','pin/','axis','leveraxis','muzzlepin','bore','carrier','cover/port'))
import struct,zlib,numpy as np
from pathlib import Path

def parse(f):
 version=struct.unpack('<I',f.read(27)[-4:])[0]
 fmt='<QQQB' if version>=7500 else '<IIIB'
 def node():
  end,n,sz,l=struct.unpack(fmt,f.read(struct.calcsize(fmt)))
  if not end:return
  name=f.read(l).decode();props=[];children={}
  for _ in range(n):
   t=f.read(1).decode()
   if t in 'SR':v=f.read(struct.unpack('<I',f.read(4))[0])
   elif t in 'fdlibc':
    length,enc,size=struct.unpack('<III',f.read(12));raw=f.read(size)
    v=np.frombuffer(zlib.decompress(raw) if enc else raw,dict(f='f',d='d',l='i8',i='i4',b='u1',c='u1')[t])
   else:
    k='<'+dict(Y='h',C='?',I='i',F='f',D='d',L='q')[t];v=struct.unpack(k,f.read(struct.calcsize(k)))[0]
   props.append(v)
  while f.tell()<end:
   q=node()
   if not q:break
   children.setdefault(q[0],[]).append(q[1:])
  return name,props,children
 while q:=node():
  if q[0]=='Objects':return q[2]
levels={}
for l in (1,2):
 with open(A/f'Levels/export/SM_KA47_L{l}_LOD0.fbx','rb') as f:d=parse(f)
 g=d['Geometry'][0][1]
 get=lambda a,k:a[k][0][0][0]
 v=get(g,'Vertices').reshape(-1,3)
 i=get(g,'PolygonVertexIndex');assert np.all(i.reshape(-1,3)[:,2]<0)
 xyz=v[np.where(i<0,~i,i)].reshape(-1,3,3)
 uv={get(a,'Name'):get(a,'UV').reshape(-1,2)[get(a,'UVIndex')].reshape(-1,3,2) for _,a in g['LayerElementUV']}
 part=get(g['LayerElementMaterial'][0][1],'Materials')
 levels[l]=dict(xyz=xyz,skin=uv[b'Skin'],part=part)

sys.path.insert(0,str(A/'Slim'))
import shape,base_parts as bp
d=np.load(A/'Base/levels.npz')
src=cv.imread(str(F/'Layers/body.png'))
def coat(k):
 n=1024 if k else 2048
 a=cv.imread(str(F/'Layers'/('parts.png' if k else 'body.png')),-1)
 orm=cv.imread(str(A/'Levels/textures'/name('Parts_ORM'))) if k else cv.imread(str(F/'Layers/occlusion.png'))
 if k:
  mask=np.zeros((n,n),'u1');mask[:,:960]=255
  cv.imwrite(str(O/name('Parts_SkinMask')),mask)
  orm[:,:960,0]=0;orm[:,:960,1]=159
  a[:,:,3]=255
  sets=[]
  for l in [1,2]:
   e=levels[l];m=e['part']>0
   sets.append((e['xyz'][m]*100,e['skin'][m],np.full(m.sum(),l)))
 else:
  p=d['p0'].copy()
  for j in np.unique(d['part0']):
   m=d['part0']==j;p[m]=shape.warp(p[m].reshape(-1,3),bp.names[j],bp.cen[j]).reshape(-1,3,3)
  sets=[(p,d['uv0'],d['part0'])]
 return_edge=np.zeros((n,n,3),np.uint8)
 used=np.zeros(n*n,'u1')
 for p,uv,ids in sets:
  for i,f,b in raster(uv*[n,-n]+[-.5,n-.5],n,n):
   if not len(i):continue
   used[i]=1;v,u=np.divmod(i,n)
   x,y,z=np.einsum('ij,ijk->ik',b,p[f]).T
   old=a[v,u,:3].astype(float);r=old[:,2]
   left=y<.07
   grain=src[1310+((z*31+y*11+x*4).astype(int)%255),913+((x*31+y*16-z*4).astype(int)%190)].astype(float)
   grain=np.where((grain[:,2]<184)[:,None],np.array([180,196,208]),grain);bone=grain*.58+np.array([180,196,208])*.42+np.sin(x*2+z+y)[:,None]*3
   ink=np.array([16.,18.,21.])
   if not k:
    j=ids[f]
    protect=np.array([keep(c) for c in d['chart0']])[f]
    stock=j==0
    logo=stock&(((v>=220)&(v<=540)&(((u>112)&(u<318))|((u>486)&(u<696))))|(r>166))
    logo&=~(((v<218)|(v>544))&(r<198))
    grip=j==67
    mag=(j>=68)&(j<=85)
    wood=(j==86)|(j==87)
    original=wood&(x>30.1)
    original|=grip|logo|(mag&(z<-6))|((j==10)&(x<11)&(r>110)&(z<6))
    original|=protect
    shade=np.clip(orm[v,u,2]/255.,.52,1)
    bone*=shade[:,None]**.45
    bone*=np.where(np.isin(j,[1,9,27,28,49,53,62,63,64,88,89,90,104,110,111,113,116,121]),.89,1.)[:,None]
   else:
    mag=(z<0)&(x>11)
    original=(mag&(z< -6))|((x>32)&(x<40))
   col=bone.copy()
   col[original]=old[original]
   if k:
    fade=np.clip((-z-1.6)/4.4,0,1)*mag*(r>125)
    col+=fade[:,None]*(old-col)
    left=np.where((x>11)&(x<19)&(z>.65)&(z<3.6)&(v>426)&(v<503),(u<538),left)
   if not k:
    # Preserve the crumbly grip rim, deepen the exposed cavity.
    m=grip&(z< -7)&(r<123)
    col[m]=old[m]*np.clip((r[m,None]-64)/60,.12,1)
    # Roll the cavity over the heel using one continuous fracture.
    heel=grip&(z< -5.2)&((x< -1.35)|(z< -7.4))
    cut=-7.19-z-.47*(x+4.25)-.72*(y+.17)+.18*np.sin(4*x-2*y)+.087*np.sin(11*y+3*x)+.046*np.sin(19*x-9*y)
    cut=np.minimum(cut,-2.62-x+.16*np.sin(4*y+z))
    patch=src[(744+39*np.sin(x*.65+y*.8)+13*np.cos(z*2)).astype(int),np.clip(1388+cut*61,1331,1440).astype(int)]
    # Keep the grip crosshatch outside the broken rim.
    fade=np.clip((-z-1.3)/4.7,0,1)*mag*(r>115)
    col+=fade[:,None]*(old-col)
    col[heel&(r<146)]=bone[heel&(r<146)]
    # Continue the handguard wall around the underside, across the centre.
    under=wood&(x>31)&(z<4.2)&(abs(y)<1.17)
    depth=np.minimum(x-33.44+.25*np.sin(y*5+z),.19+.23*np.sin(2*x+z)+.11*np.sin(6*x)-y)
    col[under]=bone[under]
    broken=under&(depth>-.72)&(depth<.42)
    col[broken]=src[(746+41*np.sin(x[broken]+y[broken])).astype(int),(1383+depth[broken]*66).astype(int)]
    col[under&(depth>=.42)]=[8,9,10]
    band=heel&(cut>-.87)&(cut<.32)
    col[band]=patch[band]
    col[heel&(cut>=.32)]=[9,10,12]
   # One pour, using the same signed distances on every surface.
   h=z-6.94+.35*np.sin(x*1.04)+.24*np.cos(x*1.67)+.08*np.sin(x*3.1)
   lo=np.where(left,12.3,21.2)+.32*np.sin(z*2.7+y)+.14*np.sin(z*7+y*4)
   hi=28.05+.47*np.sin(z*2+y)+.15*np.sin(z*5.2-y)
   # Carry the left pool around the ridge.
   lo-=np.where(left,0,8.9*np.clip(1-y/(.73+.16*np.sin(x*1.3)),0,1))
   dist=np.minimum(x-lo,hi-x)
   area=(x>10)&(x<30)&(z<10.15+.18*np.sin(x*2+y))&~original
   if not k:area&=~np.isin(j,[22,23,24,96,99])
   edge=np.minimum(h,dist)
   for side,runs in [(left,[(12.8,.22,2.4),(14.99,.105,3.8),(16.12,.115,-2.6),(17.65,.24,-4.95),(18.65,.075,2.8),(22.58,.08,4.2),(23.43,.31,2.8),(25.51,.155,3.5),(26.53,.08,2.95)]),(~left,[(22.77,.27,2.82),(24.15,.095,4.28),(26.68,.17,3.3),(27.1,.07,4.4)])]:
    for c,w,t in runs:
     dx=x-c-(.042 if c==17.65 else .018 if c==16.12 else 0)*np.maximum(1.12-z,0)**2
     edge=np.where(side,np.maximum(edge,np.minimum(z-t,w*np.clip((z-t)*1.8,0,1)-abs(dx))),edge)
   if k:
    sil=x>57
    fall=np.arctan2(abs(y-.04),z-5.44)*1.85
    pool=.84+.18*np.sin(x*1.7)+.09*np.sin(x*3.7)-fall
    for c,w,t in [(63.38,.1,5.25),(64.49,.18,4.76),(69.87,.085,5.8),(70.39,.14,5.05),(71.65,.11,5.55)]:
     pool=np.maximum(pool,np.minimum(z-t,w*np.clip((z-t)*2.1,0,1)-abs(x-c-.39*(~left))))
    edge=np.where(sil,np.minimum(pool,np.minimum(x-61.9+.26*np.sin(y*4),73.2-x+.45*np.sin(y*2))),edge)
    area|=sil
    # Keep optic free of bars and the brake free of suppressor ink.
    area&=~((ids[f]==1)&sil)
   m=area&(edge>-.042)
   alpha=np.clip(.5+edge[m,None]*13,0,1)
   col[m]=ink*alpha+col[m]*(1-alpha)
   rim=area&(dist<0)&(dist>-.64)&(h>0)&(edge<-.04)
   col[rim]=src[(746+np.sin(x[rim])*20+dist[rim]*76).astype(int),(1383+26*np.sin(z[rim]*1.7+y[rim])+dist[rim]*48).astype(int)]
   if k:
    screws=((np.hypot(z-8.26,abs(x-23.6)-.85)<.31)|(np.hypot(z-2.38,abs(x-15.3)-2.4)<.28))&(abs(y)>1.65)
    a[v[screws],u[screws],3]=0
   else:
    m=~protect
    orm[v[m],u[m],0]=0;orm[v[m],u[m],1]=np.clip(157+(r[m]-125)*.035,148,169)
   if k:
    guide=(u>360)&(u<538)&(v>426)&(v<503)&(x>11.8)
    for center,w in [(16.12,.115),(17.65,.24)]:
     weight=np.clip((w-abs(x-center))*15+.5,0,1)*guide
     col+=weight[:,None]*(ink-col)
   if not k:
    # Follow the broken edge around the underside, preserving the original gutters.
    fix=broken&(z<3.65)
    arc=x[fix]-y[fix]
    row=678+abs((arc-32.3)*41%138-69)
    return_edge[v[fix],u[fix]]=src[row.astype(int),(1389+depth[fix]*51).astype(int)]
   a[v,u,:3]=np.clip(col,0,255).astype('u1')
 # Extend each island into its own filtering gutter.
 _,lab=cv.distanceTransformWithLabels(1-used.reshape(n,n),cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)
 ix=np.r_[0,np.flatnonzero(used)][lab]
 a=a.reshape(n*n,-1)[ix]
 if not k:
  repair=return_edge.any(2)
  a[repair]=return_edge[repair]
 if not k:orm=orm.reshape(n*n,3)[ix]
 cv.imwrite(str(O/name('Parts_Skin' if k else 'BaseColor')),a)
 cv.imwrite(str(O/name('Parts_ORM' if k else 'ORM')),orm)
for k in (0,1):coat(k)

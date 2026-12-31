"""Source-specific flat charts, paint masks and measured wheel relief."""
import police_fleet as g
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import cv2
cv2.setNumThreads(1)
# name: atlas x/y, scale from the four sample sheet pixels
CHARTS={'side':(0,0,1.),'top':(0,682,.69),'front':(0,1312,1.04),'rear':(960,1312,1.04)}
def uv(view,p):
 x,y,z=p.T
 u,v,k=CHARTS[view]
 if view=='side':a,b=256-x,168-z
 elif view=='top':a,b=258+x,112-y
 else:a,b=y+112,168-z
 return np.column_stack((u+k*(4*a+.5),v+k*(4*b+.5)))/2048
def texel(i):
 return np.array([1460+26*i,750])/2048
def maps():
 base=np.zeros((2048,2048,4),'u1')
 mask=np.full_like(base,[230,122,0,0])
 normal=np.full((2048,2048,3),[128,128,255],'u1')
 for name,(u,v,k) in CHARTS.items():
  pic=np.array(Image.open(g.dst/(name+'.png')))
  depth=np.load(g.dst/(name+'.npy'))
  valid=depth>-800
  # Extend colour under chart borders so that the painted silhouette never samples black.
  idx=nd.distance_transform_edt(~valid,return_distances=False,return_indices=True)
  colour=pic[tuple(idx)]
  dep=depth[tuple(idx)]
  # Remove the wheels from the front and rear charts. The rolling pieces use their own side texels.
  if name in ('front','rear'):
   empty=(dep<g.L/2-48)&(np.arange(len(dep))[:,None]>388)
   ii=nd.distance_transform_edt(empty,return_distances=False,return_indices=True)
   colour[empty]=colour[tuple(ii)][empty]
  low=colour.min(2).astype('f4')
  high=colour.max(2).astype('f4')
  coat=np.clip((low-164)/35,0,1)
  bright=np.clip((low-22)/80,0,1)
  if name=='side':
   yy,xx=np.indices(low.shape,dtype='f4')
   wheel=(np.hypot(np.minimum(abs(256-xx/4-g.fx),abs(256-xx/4-g.ax)),168-yy/4-g.r)<g.r+1)
   coat[wheel]=0
  # The source contains white paint, lens housings, LEDs and real grille cells.
  # Preserve the measured relative luminance of the trim, including subpixel chrome.
  colour=np.clip(colour.astype('f4')*1.065+2,0,250).astype('u1')
  shade=(np.clip((low-150)/72,0,1)*200+55).astype('u1')
  rough=np.where(coat>.2,75,108-34*bright)
  metal=(1-coat)*bright*95
  lacquer=coat*238
  for dest,src in [(base,np.dstack((colour,(coat*255).astype('u1')))),(mask,np.stack((shade,rough,metal,lacquer),2).astype('u1'))]:
   if k!=1:src=cv2.resize(src,None,fx=k,fy=k,interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC)
   h,w=src.shape[:2]
   dest[v:v+h,u:u+w]=src
 for i,(rgb,r,m) in enumerate([((19,22,25),160,0),((43,48,53),125,5),((78,80,83),118,30),((142,148,153),79,177),((27,30,34),189,0),((93,99,104),104,80),((60,65,68),135,0),((15,18,21),84,0),((201,206,211),83,185)]):
  a,b=(texel(i)*2048).astype(int)
  base[b-12:b+12,a-12:a+12]=[*rgb,0]
  mask[b-12:b+12,a-12:a+12]=[230,r,m,0]
 path=g.dst/'Atlas'
 path.mkdir(exist_ok=True)
 for name,im in [('Base',base),('Normal',normal),('Mask',mask)]:
  Image.fromarray(im).save(path/f'T_{g.car.capitalize()}_{name}.png')
def charts(pts,n):
 # Assign orthographic charts by local visibility and agreement with the source depth.
 q=pts.mean(1)
 x,y,z=q.T
 d=g.dst
 scores=[]
 for view,(u,v,k) in CHARTS.items():
  dep=np.load(d/(view+'.npy'))
  coord=((uv(view,q)*2048-[u,v])/k-.5)
  seen=nd.map_coordinates(dep,coord[:,::-1].T,order=1,mode='nearest')
  j={'side':1,'top':2,'front':0,'rear':0}[view]
  sign=-1 if view=='rear' else 1
  deficit=np.abs(seen-q[:,j]*sign)
  score=n.mean(1)[:,j]*sign-1.6*np.clip(deficit/3,0,1)
  if view=='side':
   score+=.45*(y>g.outer-17)
   score-=3*((abs(x)>g.L/2-20)&(y<g.outer-12))
  if view in ('front','rear'):
   score+=1.35*((sign*x>g.L/2-21)&(y<g.outer-9))
   score+=.7*((sign*x>g.L/2-30)&(z<102))
   score-=4*(sign*x<g.L/2-48)
  if view=='top':
   score+=.4*((z>100)&(y<60))
   score-=3*(z<65)
  scores.append(score)
 return np.argmax(scores,axis=0),np.max(scores,axis=0)
if __name__=='__main__':
 import sys
 for c in sys.argv[1:]:
  g.init(c)
  maps()
  print(c,flush=True)


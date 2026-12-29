"""Shared VTD atlas for all three clotheslines. No unique wear bake."""
import json, os, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
P=Path(__file__).resolve().parent
D=next(x for x in P.parents if (x/"Pryors.uproject").exists())
lib=D/"Assets/Shared/Materials/Dock07"
work=D/"output/porto29-detail/materials"
work.mkdir(parents=True,exist_ok=True)
os.chdir(work)
def save(p,a): Image.fromarray(np.clip(a,0,255).astype("uint8")).save(p)
def read(m,k):return np.array(Image.open(lib/m/(m+"_"+k+".png")).convert("RGB"),np.float32)
N=2048
A=np.zeros((N,N,3),np.float32);B=A.copy();C=A.copy()
colors=[[226,222,210],[62,69,75],[137,151,154],[166,151,132],[85,91,78],[112,75,68],[58,57,54],[174,136,92],[186,177,154],[157,151,141],[149,150,149],[79,66,59]]
rng=np.random.default_rng(271)
def gauss(t,s):return np.exp(-.5*(t/s)**2)
def ramp(t):return np.clip(t,0,1)
for k,color in enumerate(colors):
 if k<6:x0,y0,dx,dy=k%3*672,k//3*672,672,672
 elif k==9:x0,y0,dx,dy=0,1728,2048,320
 else:
  j=[6,7,8,10,11].index(k)
  x0,y0,dx,dy=j*408,1344,408,384
 Y,X=np.mgrid[:dy,:dx].astype(np.float32)
 u,v=((X-12)/(dx-24),(Y-12)/(dy-24))
 def noise(sig):
  f=gaussian_filter(rng.standard_normal(u.shape).astype(np.float32),sig,mode="wrap")
  return f/f.std()
 m={6:"lamp",9:"stone",10:"steel",11:"lamp"}.get(k,"ochre")
 h,w=((v*(.18 if k==9 else .72)*1024).astype(int)%1024,(u*(3.92 if k==9 else .71)*1024).astype(int)%1024)
 T=read(m,"basecolor"); c=T[h,w].mean(axis=2)/T.mean()
 n=read(m,"normal")[h,w];o=read(m,"orm")[h,w]
 t=np.minimum.reduce([u,1-u,v,1-v])
 grain=noise(.65);cloud=noise(12);mottle=noise(3)
 height=np.zeros_like(u)
 tint=np.ones((*u.shape,3),np.float32)
 if k<6:
  c=1+(c-1)*.14
  n[:,:,:2]=127.5+(n[:,:,:2]-127.5)*.11
  f=17*u+2*np.sin(3*u+2*v)+k
  wrinkle=np.sin(f)+.38*np.sin(2.7*f+v)+.28*np.cos(37*v+12*u)
  seam=gauss(t-.021,.002)
  stitches=gauss(t-.026,.0016)*ramp(1.8*np.sin(480*(u+v)))
  hem=gauss(t-.012,.009)
  band=gauss(v-.94,.003)+gauss(v-.926,.002)
  wash=gauss((v-.87)+.015*cloud,.075)*.026
  fine=np.cos(2.56*X+.18*cloud)*np.cos(2.54*Y+.07*mottle)
  c*=1+.021*wrinkle-.18*seam-.045*hem+.15*stitches+.012*cloud+.014*grain+.015*fine+wash
  if k in [2,3,5]:c*=1-.31*((abs(v-.896)<.013)|(abs(v-.93)<.005))
  if k==0:c*=1-.102*band
  height=.085*fine+.09*grain+.055*mottle+1.6*hem-.86*seam+.5*stitches+.48*band
  n[:,:,0]+=9*np.cos(f)+5*np.cos(2.7*f+v)
  n[:,:,1]+=5*np.sin(37*v+12*u)
  o[:,:,0]=246-30*seam+5*wrinkle-9*hem
  o[:,:,1]=np.clip(o[:,:,1]*.45+118-6*wrinkle+grain*5,175,243)
 elif k==9:
  # Weathering follows the drip edge and the 19 upright sockets.
  edge=gauss(v-.046,.029)+gauss(v-.934,.021)
  sockets=gauss(((u-.5+.02625)%.0525)-.02625,.005+.002*ramp(v))
  drip=sockets*ramp(.96-v*1.35+.14*cloud)*(.72+.23*mottle)
  salt=gauss(v-.87-.014*cloud,.039)*ramp(.38+mottle*.31)
  pit=ramp((grain+.55*mottle-1.6)*1.3)
  c=1+(c-1)*1.28+.05*cloud+.033*grain-.16*pit-.135*drip-.11*edge+.09*salt
  tint[:,:,2]-=.12*drip
  height=.16*grain+.22*mottle-1.12*pit+.27*cloud-.44*edge
  o[:,:,0]=244-56*pit-20*edge-30*drip
  o[:,:,1]=192+13*mottle+7*grain-20*drip
  o[:,:,2]=0
 elif k in (6,11):
  edge=gauss(t-.045,.035)
  chips=ramp((mottle*.5+grain*.36+cloud*.3+1.58*edge-1.45)*2)
  oxide=ramp((cloud*.45+mottle*.4+edge-1.08)*1.6)
  c=1+(c-1)*.5+.033*grain+.061*mottle+.065*cloud+.35*edge+.95*chips
  tint[:,:,0]+=.56*oxide;tint[:,:,2]-=.37*oxide
  height=.12*grain+.08*mottle-.56*chips
  o[:,:,0]=238-20*oxide-22*chips
  o[:,:,1]=135+26*oxide-42*chips+9*mottle
  o[:,:,2]=10+178*chips
 elif k==7:
  growth=2*np.pi*(17*u+.31*np.sin(v*6)+.06*cloud)
  c=1+.09*np.cos(growth)+.048*np.cos(2.8*growth)+.04*grain+.042*cloud-.12*gauss(v-.54,.09)
  height=.13*np.sin(growth)+.1*grain
  o[:,:,1]=164+11*cloud+8*grain
 elif k==8:
  braid=np.cos(88*(u+v))
  c=1+.07*braid+.047*grain; height=.39*braid+.09*grain
 else:
  o[:,:,2]=210;o[:,:,1]=100+13*grain+12*mottle
 vy,vx=np.gradient(height)
 n[:,:,0]-=vx*62;n[:,:,1]+=vy*62
 region=np.s_[y0:y0+dy,x0:x0+dx]
 A[region]=c[:,:,None]*color*tint;B[region]=n;C[region]=o
p=work/"sources";p.mkdir(exist_ok=True)
for name,a in zip(["basecolor","normal","ao","roughness","metallic"],[A,B,*C.transpose(2,0,1)]):save(p/(name+".png"),a)
recipe=dict(maps="sources",size=N,layers=[dict(name="SharedDock07",textures="sources")],height_normal_strength=0)
for dest in (P,work):(dest/"recipe.json").write_text(json.dumps(recipe,indent=2))
exec((P/"flat.py").read_text());exec((P/"pack.py").read_text())

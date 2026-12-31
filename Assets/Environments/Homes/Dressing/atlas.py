"""Transfer study colours, roughness, cloth grain, chipped paint and local steel to one UV atlas."""
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter
D=Path(__file__).parent
palette=__import__('json').loads((D/'Sets/swatches.json').read_text())
dest=D/'Sets';dest.mkdir(exist_ok=True)
(dest/'swatches.json').write_text(__import__('json').dumps(palette,indent=2))
N=400
Y,X=np.mgrid[0:N,0:N]
r=np.random.default_rng(42)
def noise(sigma):
 v=gaussian_filter(r.normal(size=(N,N)),sigma,mode='wrap')
 return v/v.std()
maps=[Image.new('RGB',(2000,2000)) for i in range(3)]
for j,(key,rgb) in enumerate(palette.items()):
 fabric=key in ('linen','canvas','denim','towel');wood=key.startswith('wood')
 h=.1*noise(1)+.09*noise(9)+.065*noise(29)
 if wood:h+=.15*noise((1,29))+.06*np.sin(Y*.48+np.sin(X/30)+noise(14)*.45)
 if fabric:h+=.18*(np.cos(Y*2.35)*np.sin(X*2.35)+.4*np.sin((X+Y)*1.8))
 c=np.clip((1+h[:,:,None])*np.array(rgb),0,1)
 rough=.76 if fabric else .45 if key in ['white','steel','soap'] else .26 if key in ['mirror','glass'] else .67
 metal=.8 if key in ['steel','mirror'] else 0
 if key in ['paper','steel','soap','leather']:
  path=Path.cwd()/'Assets/Shared/Materials/Dock07/steel/steel_basecolor.png' if key=='steel' else Path.cwd()/'Assets/Environments/Homes/Secrets/maps'/('Paper_BaseColor.png' if key=='paper' else 'Cap_BaseColor.png')
  data=np.asarray(Image.open(path).convert('RGB').resize((N,N)))/255
  c*=.81+data*.32
 if key in ['soap','white','steel']:
  c[(noise(2)+noise(12)*.5)>2.94]=(.16,.055,.013)
 dy,dx=np.gradient(h)
 normal=np.stack([-dx,-dy,np.ones_like(h)],-1);normal/=np.linalg.norm(normal,axis=-1)[:,:,None]
 orm=np.stack([np.ones_like(h)*.97,rough+.16*h,np.ones_like(h)*metal],-1)
 for image,a in zip(maps,[np.power(np.clip(c,0,1),1/2.2),normal*.5+.5,orm]):image.paste(Image.fromarray(np.uint8(255*np.clip(a,0,1))),((j%5)*N,(j//5)*N))
for image,key in zip(maps,['BaseColor','Normal','ORM']):image.resize((2048,2048),Image.Resampling.LANCZOS).save(dest/('T_HomeSet_'+key+'.png'))

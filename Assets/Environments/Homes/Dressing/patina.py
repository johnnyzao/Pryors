from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
D=Path(__file__).parent/'Patina'
Y,X=np.mgrid[-100:100:1024j,-45:45:512j]
r=np.random.default_rng(38)
def band(s):
 t=gaussian_filter(r.normal(size=Y.shape),s)
 return t/t.std()
fine,medium,broad=band(.7),band(4),band(21)
edge=((X/21.5)**4+(Y/59)**4)**.25+.009*medium+.024*broad
drain=np.hypot(X,Y+49)
mask=np.clip(.17+.06*medium+.068*broad+.06*fine,0,.4)
mask*=np.exp(-((edge-1)/.171)**2)+.55*np.exp(-((edge-1.11)/.028)**2)
mask+=np.exp(-(drain/8.5)**2)*np.clip(.22+.08*medium+.065*fine,0,.35)
mask+=.05*np.exp(-(edge/.95)**3)*np.maximum(0,.4+medium*.33+broad*.35)
base=np.clip(np.array([126,108,77])+(fine*10+broad*13)[:,:,None],0,255)
base[drain<3.2]=(90,85,78);base[drain<2.6]=(45,43,41)
for i in range(-2,3):base[(drain<2.4)&(abs(X-i)<.18)]=(112,112,106)
mask[drain<3.2]=.87
Image.fromarray(np.uint8(np.dstack((base,255*np.clip(mask,0,1))))).save(D/'T_HomePatina_BaseColor.png')
Image.new('RGB',(512,1024),(128,128,255)).save(D/'T_HomePatina_Normal.png')
Image.new('RGB',(512,1024),(255,169,0)).save(D/'T_HomePatina_ORM.png')

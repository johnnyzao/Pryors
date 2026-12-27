"""Make original repeating ceramic relief, then composite in VTD. 8 x 8 tiles over 1.12 metres."""
import sys, subprocess, json, shutil
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[2] / "output/legendary-house-01/ceramic"
VTD = Path(sys.argv[1]).resolve()
N = 1024
Y, X = (np.indices((N,N), dtype=np.float32)+.5)/128
rng = np.random.default_rng(216)

def grain(width):
    a=gaussian_filter(rng.normal(size=X.shape),width,mode='wrap')
    return a/a.std()

def store(path, a):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.uint8(np.clip(a,0,255))).save(path)

fuzz, speck, cloudy = grain(1.7), grain(.24), grain(18.)
tile = rng.uniform(-1,1,(8,8))[Y.astype(int),X.astype(int)]
joint = np.minimum(.5-abs(X%1-.5),.5-abs(Y%1-.5)) + fuzz*.002
face = np.clip((joint-.007)/.026,0,1)
a,b=abs(X%2-1)+fuzz*.002,abs(Y%2-1)+fuzz*.002
r = np.hypot(a,b)
s = np.hypot(1-a,1-b)
u,v = (a+b)/1.414214,abs(a-b)/1.414214
# Eight-petal cobalt rosettes connected by linework. A small secondary flower shares the corners.
dist = np.arctan2(b,a)
paint = (r < .39+.076*np.cos(8*dist)) | ((r>.511)&(r<.551)) | (s<.208) | ((s>.26)&(s<.302))
paint |= (((u-.762)/.206)**2+(v/.079)**2 < 1) | ((abs(a-b)<.021)&(a>.3))
paint |= (abs(s-.54)<.025) | (np.hypot(a-.84,b-.29)<.063) | (np.hypot(b-.84,a-.29)<.063)
paint ^= (r < .19+.036*np.cos(8*dist)) | (s<.085)
paint |= r<.07
paint = gaussian_filter(paint.astype(float),.8,mode="wrap")
chip=(joint<.057)&(fuzz+.49*cloudy>2.32)
shade=(tile*7+cloudy*3+speck*3+fuzz*2)
rgb = np.array([222.,210.,180.]) + np.array([-141.,-96.,-43.])*paint[...,None]+shade[...,None]
rgb[chip]=[162,123,87]
rgb = (np.array([134,126,113])+shade[...,None]*2)*(1-face[...,None])+rgb*face[...,None]
height=face*(.53+.03*paint+.009*tile+.006*fuzz-.15*chip)+.003*speck
smooth=gaussian_filter(height,1.3,mode='wrap')
maps=TEMP/'clay'
store(maps/'basecolor.png',rgb)
store(maps/'roughness.png',210-114*face+12*tile+8*cloudy+4*fuzz+80*chip)
store(maps/'height.png',255*smooth)
store(maps/'ao.png',175+80*face-50*chip)
store(maps/'metallic.png',0*X)
(TEMP/'flat').mkdir(exist_ok=True)
store(TEMP/'flat/position.png',np.stack([X/8,Y/8,X*0+.5,X*0+1],axis=2)*255)
recipe=dict(size=N,maps="flat",ambient_occlusion="clay/ao.png",height_normal_strength=3.0,layers=[dict(name="Glazed tile",textures="clay")])
(TEMP/'recipe.json').write_text(json.dumps(recipe,indent=2))
cmd=[sys.executable,'-B',str(VTD/'tools/layer_composite.py'),'recipe.json','--out','result']
subprocess.run(cmd+['--preview','512'],cwd=TEMP,check=True)
sys.path.insert(0,str(VTD/'tools'))
import layer_composite as lc
work = TEMP/'result/work'
ctx, story=lc.build_context(recipe,TEMP,work,N,px_scale=1.)
data,_=lc.composite_layers(recipe["layers"],ctx,TEMP,work,N,None,story)
normal=lc.rnm(data['normal'],lc.normal_from_height(data['height'],recipe['height_normal_strength']))
store(TEMP/'result/normal.png',lc.encode_normal(normal)*255)
store(TEMP/'result/basecolor.png',data['basecolor']*255)
store(TEMP/'result/orm.png',np.stack([175+80*face-50*chip,data['roughness']*255,data['metallic']*255],axis=2))
(HERE/'tex').mkdir(exist_ok=True)
for channel in ('basecolor','normal','orm'):
    shutil.copyfile(TEMP/'result'/f'{channel}.png',HERE/'tex'/f'{channel}.png')
print("WATCHMAKER CERAMIC PASS")

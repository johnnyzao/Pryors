"""Original leadwork, gilt bindings and lacquer. Run with Python -B and VTD 0.1.0."""
from pathlib import Path
import math, json, os, sys, random
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
D = Path(__file__).resolve().parent
R = D.parents[2]
T = R/'output/porto11-art'
T.mkdir(parents=True,exist_ok=True)
V = Path(os.getenv('VTD_ROOT', R/'output/pharmacy-gaia-01/surfaces/vtd'))
sys.path.insert(0,str(V/'tools'))
import layer_composite as vtd

rng=random.Random(475)
N=1024
sheet=Image.new('RGB',(N,N),'#251c18')
p=ImageDraw.Draw(sheet)
lead='#302e29'
gold='#d3a85e'
cream='#f2dfb6'
blue='#47778a'
green='#588778'
red='#9d4338'
for i in range(32):
    for j in range(16):
        edge=min(i,31-i,j,15-j)
        c=[blue,green,red,gold][(i+j)%4] if edge==0 else gold if edge==1 else rng.choice([cream,'#dfd4af','#cdd6c3'])
        p.rectangle((32*i,32*j,32*i+31,32*j+31),fill=c,outline=lead,width=1)
        if edge==0:
            x,y=i*32+16,j*32+16
            p.polygon([(x-11,y),(x,y-11),(x+11,y),(x,y+11)],fill=cream,outline=lead,width=2)
def disc(x,y,r,c,w=3):
    p.ellipse((x-r,y-r,x+r,y+r),fill=c,outline=lead,width=w)
def polar(x,y,r,a):
    return x+r*math.cos(a),y+r*math.sin(a)
for x,r,k in [(200,114,8),(824,114,8),(512,185,12)]:
    y=256
    for radius,c in [(r,blue),(r-10,gold),(r-19,green)]:
        disc(x,y,radius,c)
    for i in range(k):
        a=i*math.tau/k
        p.polygon([polar(x,y,r*t,a+b*math.tau/k) for t,b in [(.15,0),(.62,-.43),(.88,0),(.62,.43)]],fill=cream,outline=lead,width=3)
        disc(*polar(x,y,.62*r,a),.078*r,red)
        disc(*polar(x,y,.79*r,a+math.pi/k),.042*r,gold,2)
    disc(x,y,r*.32,gold)
    disc(x,y,r*.25,red)
    for i in range(8):
        disc(*polar(x,y,.14*r,i*math.pi/4),r*.055,cream,2)
    disc(x,y,r*.087,blue,2)
for i in range(3):
    x=0
    base=512+(i+1)*128-5
    while x<1018:
        w=rng.randint(10,29)
        h=rng.randint(84,118)
        col=rng.choice(['#684033','#80402b','#344c48','#9c6438','#702e30','#83704f','#424f59','#b6a276','#594237','#a6684e'])
        p.rounded_rectangle((x+1,base-h,x+w-1,base),radius=2,fill=col,outline='#140e0b')
        p.line((x+3,base-h+3,x+3,base-3),fill='#b39870')
        for s in [5,9,h-7,h-10]:
            p.line((x+3,base-s,x+w-3,base-s),fill=gold)
        if w>13:
            p.rectangle((x+3,base-h+17,x+w-3,base-h+40),fill=rng.choice([lead,'#4e251c','#3d3027']))
            for s in [21,25,29,34]:
                p.line((x+5,base-h+s,x+w-rng.randint(5,8),base-h+s),fill='#bdab7a')
            p.ellipse((x+w/2-2,base-30,x+w/2+2,base-24),outline=gold)
        x+=w
for i,c in enumerate(['#a32920','#543023','#bc9559','#234351']):
    p.rectangle((0,896+32*i,1023,927+32*i),fill=c)
noise=np.random.default_rng(475).normal(0,1,(N,N)).astype('f')
c=np.array(sheet,dtype='f')/255
l=c.mean(axis=2)
grain=gaussian_filter(noise,(.65,7))*0.19
c*=1+(noise*.029+grain)[:,:,None]
relief=gaussian_filter((l<.22).astype('f'),.85)
relief[512:896]*=-1
relief[896:]=grain[896:]
n=vtd.encode_normal(vtd.normal_from_height(relief,.48))
r=np.clip(.52+noise*.025,0,1)
r[:512]=.28+.19*relief[:512]
r[896:]=.37+grain[896:]
m=np.zeros_like(l)
m[960:992]=.48
ao=np.ones_like(l)
ao[:512]=np.clip(.19+.78*relief[:512],0,1)
def save(file,arr):
    Image.fromarray(np.rint(np.clip(arr,0,1)*255).astype('uint8')).save(file)
for k,a in [('basecolor',c),('normal',n),('roughness',r),('metallic',m),('ao',ao)]:
    save(T/(k+'.png'),a)
flat=T/'flat'
flat.mkdir(exist_ok=True)
for k,a in [('ambient_occlusion',np.ones_like(l)),('curvature',np.full_like(l,.5)),('position',np.full_like(c,.5)),('world_space_normals',np.broadcast_to([.5,.5,1.],c.shape))]:
    save(flat/(k+'.png'),a)
recipe=dict(size=N,bbox_size=[1,1,.001],maps='flat',ambient_occlusion='ao.png',height_normal_strength=0,microsurface=False,wear='medium',layers=[dict(name='Inlay',textures='.',normal_strength=1)])
(D/'recipe.json').write_text(json.dumps(recipe,indent=2))
work=T/'work'
work.mkdir(exist_ok=True)
ctx,story=vtd.build_context(recipe,T,work,N)
maps,report=vtd.composite_layers(recipe['layers'],ctx,T,work,N,None,story)
normal=vtd.encode_normal(maps['normal'])
normal[:,:,1]=1-normal[:,:,1]
for k,a in [('BaseColor',maps['basecolor']),('Normal',normal),('ORM',np.stack([ao,maps['roughness'],maps['metallic']],axis=2))]:
    save(D/('T_P11_Atlas_'+k+'.png'),a)

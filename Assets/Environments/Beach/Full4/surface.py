"""Tide atlas. Isotropic grain on moulded surfaces, woven yarn on cloth."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
d=Path(__file__).parent
rng=np.random.default_rng(415)
y,x=np.mgrid[:128,:2048].astype(float)
def field(h,w):
    r=gaussian_filter(rng.normal(size=x.shape),(h,w),mode='wrap')
    return r/r.std()
def clamp(v):return np.clip(v,0,1)
keys=['BaseColor','Normal','ORM']
maps=[np.array(Image.open(d.parent/f'T_Shore_{k}.png').convert('RGB')) for k in keys]
for i,pigment in enumerate([(39,40,41),(150,73,55),None,None,(200,193,172),(105,123,122),None,(184,162,129),(68,72,73),(146,148,142),(136,81,48),(141,69,60),(97,119,63),(164,136,104),(80,129,130),(126,106,82)]):
    if pigment is None:continue
    micro=field(.45,.45)
    mottled=field(3,3)
    broad=field(16,21)
    dust=field(1.3,1.3)
    edge=abs(y-64)
    metal=np.zeros_like(x)
    ao=239+3*micro+4*mottled
    rough=157+8*dust+9*broad
    height=.043*micro+.07*dust
    value=micro*3+mottled*3+2*broad
    rgb=np.broadcast_to(np.array(pigment,float),(*x.shape,3)).copy()
    if i in (0,8):
        value=micro*4+2*mottled+2*broad
        height=.09*micro+.035*mottled
        rough=196+11*mottled+7*micro
        scuff=clamp((field(.7,3)+dust*.75+broad*.48-2.2)*.94)
        value+=scuff*29
        height-=scuff*.14
        rough-=scuff*26
    if i in (1,4,14):
        wear=clamp((micro+1.3*broad+dust-2.6)*.6)
        value+=wear*22
        rough+=24*wear
        height-=.09*wear
    if i in (5,9,10):
        pitting=field(.8,2)
        rim=clamp((edge-40)/16)
        oxide=clamp(1.1*(mottled*.56+dust*.31+broad*.45+rim*1.95-1.42))
        if i==10:oxide=clamp(oxide+.65+.22*dust)
        steel=clamp((micro+dust+pitting-2.6)*.8)
        rgb+=steel[:,:,None]*53
        rgb+=oxide[:,:,None]*(np.array([125,68,35])-rgb)
        value+=oxide*(mottled*12+micro*10)+3*pitting
        height+=.21*mottled+.34*oxide+.85*broad-.23*steel
        metal=(.08+.91*steel if i!=9 else .85)*(1-oxide)*255
        rough=139+11*mottled+8*micro+83*oxide-42*steel
        ao-=oxide*31
    if i in (7,11,13):
        warp=np.sin(1.71*x+.14*mottled)
        weft=np.sin(2.07*y+.18*dust)
        twill=warp*weft+.43*warp+.18*weft
        fold=np.sin(x*.078+y*.025+.28*broad)+.48*np.cos(.17*x-.061*y+.42*broad)
        hem=clamp((edge-46)*.8)
        thread=(abs(edge-48)<1.1)&(x%6<4)
        height=.16*twill+.045*micro+.61*hem+1.25*fold+.21*thread
        value+=9*fold+8*twill-13*hem+42*thread
        ao-=hem*21+np.maximum(0,-fold)*9
        rough=218+8*twill+6*broad
        if i==13:
            stripe=abs(x%632-315)
            rgb[(stripe>242)&(stripe<268)]=[103,118,117]
            value+=34*((stripe>271)&(stripe<280))+23*((stripe>229)&(stripe<234))
            height+=micro*.093
    if i==12:
        vein=np.exp(-((y-64)/5)**2)
        value+=vein*19+9*broad-15*(edge/58)**2
        rough=156+7*dust
        height+=.43*vein
    if i==15:
        value+=4*micro+4*broad
        rough=225+5*dust
    gy,gx=np.gradient(height)
    n=np.stack((-gx,gy,np.ones_like(gx)),2)
    n=128+127*n/np.linalg.norm(n,axis=2,keepdims=True)
    for m,strip in zip(maps,[rgb+value[:,:,None],n,np.dstack([ao,rough,metal])]):
        strip[:7]=strip[7]
        strip[121:]=strip[120]
        m[i*128:i*128+128]=np.clip(strip,0,255).astype('uint8')
for k,m in zip(keys,maps):Image.fromarray(m).save(d/f'T_Tide_{k}.png')

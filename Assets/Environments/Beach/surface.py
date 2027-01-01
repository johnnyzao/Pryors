"""Shared trim sheet. Rows across the grain have 7 pixels of padding."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter
d=Path(__file__).parent
rng=np.random.default_rng(907)
def source(key):
    return np.array(Image.open(d.parents[1]/f'Maps/PortoGaia/Rabelo/T_Rabelo_{key}.png').convert('RGB'),float)
base=source('BC')
orm=source('ORM')
norm=source('N')
y,x=np.mgrid[:128,:2048]
def noise(a,b):
    v=gaussian_filter(rng.normal(size=x.shape),(a,b),mode='wrap')
    return v/v.std()
out=[]
# Tar planks, red paint, old oak, grey oak, whitewash, iron, hemp, canvas,
# rubber, corrugated zinc, rust, pennant, foliage, towel, pail, netting.
for i,(c,k) in enumerate(zip([(54,49,45),(135,60,46),(112,91,70),(155,144,128),(194,188,171),(88,82,74),(166,148,117),(186,167,137),(55,57,62),(152,147,138),(120,72,49),(147,66,56),(90,110,70),(166,131,89),(72,104,101),(78,78,62)],[0,1,3,3,3,5,6,7,5,5,5,7,7,7,5,6])):
    sl=slice(k*256,k*256+128)
    old=base[sl]
    metal=orm[sl,:,2].copy()
    dust=noise(.45,.5)
    streak=noise(.7,12)
    stain=noise(6,23)
    edge=np.maximum(0,(abs(y-64)-46)/12)
    wear=stain*.42+dust*.31+noise(1,3)*.52+edge*1.35
    v=old.mean(2)-old.mean()
    grain=1.2*v+dust*5+stain*6+streak*6
    rgb=grain[:,:,None]+c
    h=grain*.013
    if i in (0,1,2,3,4,8,9,10,14):
        chips=np.clip((wear-1.11)*2,0,1)
        if i==8:chips*=.36
        exposed=[147,126,101] if i<5 else [125,83,56] if i!=8 else [183,177,154]
        rgb+=(chips[:,:,None])*(exposed+grain[:,:,None]-rgb)
        h-=chips*.45
        metal*=1-chips
    if i in (2,3,4):
        rivet=((x%480-28)**2+(abs(y-64)-32)**2)
        rgb-=np.exp(-rivet/64)[:,:,None]*72
        h-=.85*np.exp(-rivet/20)
        rgb+=((y<11)|(y>116))[:,:,None]*14
    if i in (7,11,13):
        folds=np.sin(.02*x+np.sin(.05*y)+.35*stain)
        h+=folds*.85+np.sin(x*2)*np.cos(y*2)*.24
        rgb+=(12*folds+np.sin(y*2)*5)[:,:,None]
        rgb[(abs(y-64)==49)&(x%8<5)]-=54
        if i==13:rgb[abs(x%270-120)<17]+=45
    if i==9:
        wave=np.cos(x*2*np.pi/48)
        h+=wave*3.1
        rgb+=wave[:,:,None]*19
    if i==15:
        t=np.minimum(abs((x+y)%48-24),abs((x-y)%48-24))
        h+=np.maximum(0,4-t)*.35
    gy,gx=np.gradient(h)
    n=np.stack((-gx,gy,np.ones_like(h)*1.3),2)
    n=n/np.linalg.norm(n,axis=2,keepdims=True)*127+128
    n[:,:,0]+=(norm[sl,:,0]-128)*.45
    n[:,:,1]-=(norm[sl,:,1]-128)*.45
    rough=np.clip(orm[sl,:,1]*.45+110+grain*.42,100,245)
    out.append((rgb,n,np.dstack((orm[sl,:,0],rough,metal))))
for i,key in enumerate(['BaseColor','Normal','ORM']):
    img=Image.fromarray(np.uint8(np.clip(np.vstack([r[i] for r in out]),0,255)))
    if not i:
        alpha=Image.new('L',img.size,255)
        alpha.paste(Image.fromarray(np.uint8((t<=3)*255)),(0,1920))
        img.putalpha(alpha)
    img.save(d/f'T_Shore_{key}.png')
(d/'regions.json').write_text('{"trim":[0,0,2048,2048]}')


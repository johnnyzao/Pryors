"""Shared OpenGL atlas. R occlusion, G roughness, B metal."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur
D=Path(__file__).resolve().parent
lib=D.parents[2]/'Shared/Materials/Dock07'
rng=np.random.default_rng(35)
maps=np.zeros((3,1024,1024,3),np.uint8)
regions={}
def patch(name,rect,color,rough=185,metal=0):
    i,j,w,h=rect
    regions[name]=[i+5,j+5,w-10,h-10]
    v,u=np.mgrid[:h,:w]
    x,y=(u-5)/(w-11),(v-5)/(h-11)
    edge=np.minimum.reduce([x,1-x,y,1-y])
    stone=name in ('stone','foot','wet','flower')
    src='stone' if stone else 'lamp'
    a=np.asarray(Image.open(lib/src/(src+'_basecolor.png')).convert('L').resize((w,h)),float)
    noise=rng.normal(size=x.shape)
    grain=(a-a.mean())/(a.std()+1)
    cloud=blur(noise,6)*22
    wear=blur(noise,1)*3
    r=np.hypot(x-.5,y-.5)
    angle=np.arctan2(y-.5,x-.5)
    c=np.zeros((*x.shape,3))+color
    z=.22*grain+.3*noise if stone else .045*grain+.04*noise
    c+=((13*grain+13*noise if stone else grain*4+noise*2)+cloud*4)[:,:,None]
    if name in ('foot','wet'):
        mask=np.clip((y-.75+.05*cloud+.05*wear)*4,0,1)
        c-=mask[:,:,None]*[66,58,68]
        if name=='wet':c-=np.exp(-((x-.5)*12+cloud*.25)**2)[:,:,None]*[34,54,68]
    if name=='flower':
        z+=np.clip(1-((r-.264)/.175)**2-((np.sin(angle*5))/.86)**2,0,1)*-9+5*np.exp(-((r-.443)*55)**2)
    if name=='panel':
        z+=np.clip((edge-.058)*120,0,1)*3-np.clip((edge-.102)*116,0,1)*6
        c+=((edge<.08)*11)[:,:,None]
    if name=='vent':
        c[:]=[65,53,43]
        sl=(y*8)%1
        z+=sl*7
        c+=(sl*85)[:,:,None]
    if name=='tile':
        t=y*8
        q=x*9+.5*np.floor(t)
        z+=4*(t%1)+1.2*np.cos(q*6.283)-3*((q%1)<.05)
        c+=((t%1)*24+np.sin(q*6.283)*11-24*((t%1)<.08))[:,:,None]
    if name=='flute':z+=2*np.cos(x*16*np.pi*2)
    if name=='glass':
        c+=((1-y)*31+np.sin(x*5+y*3)*6)[:,:,None]
    if name in ('paint','cream','panel','iron'):
        c[(edge<.027)&(wear+cloud>1.3)]=[150,127,99]
    dy,dx=np.gradient(blur(z,.67))
    n=np.stack([-dx,dy,np.ones_like(x)],2)
    ao=np.clip(blur(z,3)-z,0,5)
    out=[c-ao[:,:,None]*14,127.5+127.5*n/np.linalg.norm(n,axis=2,keepdims=True),np.stack([250-ao*32,rough+cloud*7+grain*5,metal+x*0],2)]
    maps[:,j:j+h,i:i+w]=np.clip(out,0,255)
grey=[161,154,141]
patch('stone',(0,0,1024,216),grey)
patch('foot',(0,216,320,240),grey)
patch('wet',(320,216,320,240),grey)
patch('flower',(640,216,240,240),grey)
patch('vent',(880,216,144,144),[90]*3)
patch('brass',(880,360,144,96),[158,112,59],115,175)
patch('panel',(0,456,224,320),[105,40,34])
patch('paint',(224,456,160,320),[114,44,37])
patch('cream',(384,456,120,320),[210,195,164])
patch('glass',(504,456,224,320),[33,35,34],57,75)
patch('iron',(728,456,160,320),[42,41,40],122,95)
patch('light',(888,456,136,320),[211,204,182],115)
patch('tile',(0,776,704,248),[134,66,42])
patch('flute',(704,776,320,248),[46,45,43],136,78)
for key,data in zip(['BaseColor','Normal','ORM'],maps):Image.fromarray(data).save(D/f'T_Porto35_{key}.png')
(D/'regions.json').write_text(json.dumps(regions,indent=2))

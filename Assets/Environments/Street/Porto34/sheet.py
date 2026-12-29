"""Rework project VTD metals, rubber and timber into the salvage sheet."""
import json
from pathlib import Path
import cv2 as cv
import numpy as np
D=Path(__file__).parent
dock=D.parents[2]/'Shared/Materials/Dock07'
rng=np.random.default_rng(79)
def read(p):
    return cv.imread(str(p))[:,:,::-1].astype(float)
wood=read(D.parents[1]/'Shared/SteelProps/T_SteelProps_BaseColor.png')[302:452,4:304]
regions={}
maps={s:np.zeros((1024,1024,3),np.uint8) for s in ('BaseColor','Normal','ORM')}
y,x=np.indices((256,512))
edge=np.minimum.reduce([x,511-x,y,255-y])
for i,(name,col,metal,rough) in enumerate([
    ('white',[211,205,186],0,149),('blue',[63,100,129],0,164),
    ('steel',[137,133,126],189,127),('wood',[156,127,95],0,186),
    ('iron',[83,69,55],173,143),('rubber',[30,29,30],0,192),
    ('brass',[183,130,62],217,107),('rib',[149,147,141],184,128)]):
    a,b=i%2*512,i//2*256
    regions[name]=[a+6,b+6,500,244]
    src='rubber' if name=='rubber' else 'steel'
    def tile(tag):
        return read(dock/src/f'{src}_{tag}.png')[b:b+256,a:a+512]
    def noise(s,t):
        return cv.resize(rng.standard_normal((t,s)),(512,256),interpolation=cv.INTER_CUBIC)
    coarse=noise(19,12)
    fine=noise(256,140)
    grain=noise(25,190)
    wear=coarse*.66+fine*.52+noise(72,36)*.63+np.maximum(0,1.9-edge*.13)
    chip=wear>dict(blue=.96,iron=.89,white=1.86,steel=1.59,rib=1.65).get(name,4)
    rust=chip & (fine+coarse>.91)
    base=tile('basecolor').mean(2)
    variation=(base-base.mean())*.55+coarse*7+fine*5+grain*3
    h=(tile('normal')[:,:,0]-128)*.003+fine*.07+coarse*.23+grain*.04
    if name=='wood':
        timber=cv.resize(wood,(512,256)).mean(2)
        variation=(timber-timber.mean())*.9+grain*17+fine*7+coarse*11
        h=variation*.014
        for z in (54,143,212):
            crack=abs(y-z-3*np.sin(x*.017)-grain)<1.3
            variation[crack]-=52
            h[crack]-=.74
    if name=='rib':
        wave=np.cos(y*.18)
        h+=wave*3.2
    h-=chip*.41
    color=np.zeros_like(tile('basecolor'))+col
    color[chip]=[126,118,104]
    color[rust]=[119,66,34]
    color+=variation[:,:,None]
    dy,dx=np.gradient(cv.GaussianBlur(h,(3,3),.65))
    n=np.stack((-dx,dy,np.ones_like(h)),2)
    n/=np.linalg.norm(n,axis=2,keepdims=True)
    orm=tile('orm')
    orm[:,:,0]=244+np.minimum(0,h-cv.GaussianBlur(h,(0,0),5))*56-chip*22
    orm[:,:,1]=rough+coarse*16+fine*10+rust*38
    orm[:,:,2]=np.where(rust,7,np.where(chip,194,metal))
    for k,data in zip(maps,(color,127.5*(1+n),orm)):
        maps[k][b:b+256,a:a+512]=np.clip(data,0,255)
for k,data in maps.items():
    assert cv.imwrite(str(D/f'T_QuayHeron_{k}.png'),data[:,:,::-1])
(D/'regions.json').write_text(json.dumps(regions,indent=2))

"""Bake unique contact masks over the existing housing material families."""
from pathlib import Path
import cv2 as cv
import numpy as np
cv.setNumThreads(1)
D=Path(__file__).resolve().parent
H=D.parents[2]/'Environments/Homes'
rng=np.random.default_rng(92173)
def field(n):
    return cv.resize(rng.standard_normal((n,n),dtype=np.float32),(W,Ht),interpolation=cv.INTER_CUBIC)
def write(name,data):
    assert cv.imwrite(str(D/(name+'.png')),np.clip(data,0,255).astype('uint8'))
def read(name):
    return cv.resize(cv.imread(str(H/name)),(W,Ht),interpolation=cv.INTER_CUBIC).astype('f')
def patch(cx,cy,w,h):
    return np.exp(-((x-cx)/w)**2-((y-cy)/h)**2)
W,Ht=2560,1440
y,x=np.ogrid[:Ht,:W]
x=(x.astype('f')-1280)*.22
y=152+(720-y.astype('f'))*.22
base=read('Third/textures/T_OldPlaster_BaseColor.png').mean(2)
coarse=field(16)
grain=field(750)+field(160)*.6
plaster=174+(base-base.mean())*.89+coarse*6+grain*5+field(1900)*3
plaster-=np.exp(-np.maximum(y,0)/28)*(47+grain*12)
plaster-=np.maximum(0,abs(x)-197)*.76
plaster-=patch(0,137,68,22)*(18+field(120)*4+grain*4)
plaster+=patch(0,143,45,10)*np.maximum(0,grain)*12
for i in (-1,1):
    for h in (83,221):
        plaster-=patch(126*i,h,1.4,1.3)*68+patch(126*i,h-5,.52,6)*29
    plaster-=patch(191*i,45,33,56)*np.maximum(0,coarse+grain*.32)*20
wall=plaster[:,:,None]*np.array([.88,.96,1],dtype='f')
wall[y[:,0]<39]*=np.array([.58,.53,.44],dtype='f')
chips=(grain+coarse*.45+field(70)*.45>2.6)&((y<32)|(abs(x)>136))
wall[chips]=np.array([94,111,125])
write('T_LineupPlaster',wall)
del wall,plaster,grain,coarse,base
W=Ht=1024
y,x=np.ogrid[:Ht,:W]
x=(x.astype('f')-512)*.5
y=(y.astype('f')-512)*.5
floor=read('Second/textures/T_TownConcrete_BaseColor.png')
wear=patch(0,0,37,46)
mottle=field(12)*7+field(112)*3+field(900)*4
grout=(np.minimum(abs((x+38)%50-25),abs((y+38)%50-25))<.32)
floor=floor*.69+(mottle+wear*19-grout*32)[:,:,None]
for i in range(150):
    a,b=rng.normal((512,512),(45,32)).astype(int)
    cv.line(floor,(a,b),(a+int(rng.integers(-19,20)),b+int(rng.integers(-4,5))),(66,65,66),1)
write('T_CustodyFloor_BaseColor',floor)
orm=read('Second/textures/T_TownConcrete_ORM.png')
wet=patch(-132,0,85,155)*np.clip(.77+field(38)*.33,.1,1)
orm[:,:,1]=np.clip(orm[:,:,1]*.72-wear*47+mottle-wet*118+grout*55,28,240)
write('T_CustodyFloor_ORM',orm)
write('T_CustodyFloor_Normal',read('Second/textures/T_TownConcrete_Normal.png'))

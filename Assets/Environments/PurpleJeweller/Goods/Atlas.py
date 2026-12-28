"""1024 PBR sheet. Run after the Blender detail pass. All source normals are OpenGL."""
from pathlib import Path
import json
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur

D=Path(__file__).resolve().parent
R=D.parents[3]
TEMP=R/'output/PurpleJeweller/Goods'
SHARED=R/'Assets/Environments/Shared/SteelProps'
STEEL=R/'Assets/Shared/Materials/Dock07/steel'
SIZES=json.loads((SHARED/'regions.json').read_text())
rng=np.random.default_rng(108)
TAU=np.pi*2
names=('BaseColor','Normal','ORM')
sheet=np.zeros((3,1024,1024,3))
sheet[:]=np.array([[45,41,40],[127,127,255],[255,153,0]])[:,None,None,:]
regions={}

def tile(key, x0, y0, w, h):
    global u,v,shape
    regions[key]=(x0,y0,w,h)
    shape=(h,w)
    v,u=np.mgrid[:h,:w]/np.array([h,w])[:,None,None]
    u+=.5/w
    v+=.5/h

def swatch(name,tag='BaseColor'):
    x,y,w,h=SIZES[name]
    return np.array(Image.open(SHARED/f'T_SteelProps_{tag}.png').convert('RGB').crop((x,y,x+w,y+h)).resize(shape[::-1]),float)

def noise(radius=.0):
    a=blur(rng.normal(size=shape),radius,mode='wrap')
    return a/(a.std()+1.e-8)

def put(colour,height=0,rough=.60,metal=0,ao=1,normal=None):
    key=list(regions)[-1]
    x,y,w,h=regions[key]
    H=np.asarray(height)+np.zeros(shape)
    gy,gx=np.gradient(H)
    nx=np.stack((-gx,gy,1+H*0),axis=-1)
    if normal is not None:
        nx[:,:,:2]+=np.asarray(normal)[:,:,:2]/127.5-1
    nx/=np.linalg.norm(nx,axis=2,keepdims=True)
    orm=np.empty_like(nx)
    orm[:,:,0]=ao
    orm[:,:,1]=rough
    orm[:,:,2]=metal
    arr=np.stack([colour+np.zeros_like(nx),127.5*(1+nx),orm*255])
    sheet[:,y-7:y+h+7,x-7:x+w+7]=np.pad(arr,((0,0),(7,7),(7,7),(0,0)),mode='edge')

def fabric(tone, seats=False):
    velvet=swatch('velvet').mean(2)
    fiber=noise()*.7+noise(.9)*.3
    grain=noise(16)
    shade=(velvet-velvet.mean())*.55+fiber*9+grain*2
    H=fiber*.095
    ao=1-.125*np.clip(.52-.65*fiber,0,1)-.10*np.clip((velvet.mean()-velvet)*.1,0,1)
    if seats:
        # Match the centres and relative sizes of the five stones in Build.py.
        for x,y,r in ((.22,.29,.097),(.5,.29,.129),(.78,.29,.097),(.33,.69,.097),(.67,.69,.097)):
            t=np.hypot(u-x,v-y)/r
            well=np.exp(-1.9*t*t)
            rim=np.exp(-40*(t-.97)**2)
            H=H-31*well+2.6*rim
            ao-=.72*well
            shade+=6*rim-32*well
    put(np.array(tone)+shade[:,:,None],H,.84+fiber*.043,0,ao)

tile('velvet',8,8,400,400)
fabric((46,45,48))
tile('seats',424,8,400,400)
fabric((42,40,44),True)
tile('cream',8,704,288,288)
fabric((217,201,174))
tile('walnut',8,424,320,224)
grain=noise((.52,10))*.75+noise((1.1,43))*.7+noise()*.36
rub=np.clip((.025-np.minimum(v,1-v))/.025,0,1)*np.clip(.6+noise(4)*.3,0,1)
put(swatch('walnut')*1.07+(grain*8+rub*28)[:,:,None],.125*grain,.39+grain*.035-.09*rub,
    ao=1-.205*np.clip(.36-.38*grain,0,1),normal=swatch('walnut','Normal'))

tile('dial',344,424,256,256)
def height(key):
    depth=json.loads((TEMP/(key+'.json')).read_text())['depth_m']
    raw=np.array(Image.open(TEMP/(key+'.png')),float)/65535
    return ((raw*depth-.02)/(depth-.02)).clip(0,1)
H=height('Dial')
t=np.arctan2(v-.5,u-.5)
flute=4*np.sin(t*209)+noise()*2
GOLD=np.array((235.,180.,78.))
indices=np.clip(H*6,0,1)
put((np.array((18.,35.,65.))+flute[:,:,None])*(1-indices[:,:,None])+GOLD*indices[:,:,None],blur(H,.55)*3.8,.24+noise()*.027,.15+.46*indices,1-.28*(blur(H,2)-H).clip(0,1))

tile('strap',840,8,128,480)
H=height('Strap')
S=np.clip((H-.58)*7,0,1)*(abs(u-.5)>.29)
roll=np.sin(1.7*u+v*18)
wrinkles=np.exp(-np.power(np.sin(TAU*(v*6+.16*roll)+noise(3)*.10)*9,2))
grain=noise()*3+noise(8)*4+noise(1)*4
col=np.array((92.,48.,29.))+(grain+H*18-15*wrinkles)[:,:,None]
put(col+(115,82,44)*S[:,:,None],blur(H*5-.86*wrinkles,.75)+grain*.022,.43+.025*grain/5-.08*H,0,.8+.2*H)

tile('gold',312,704,320,120)
def steel(tag):
    return np.array(Image.open(STEEL/f'steel_{tag}.png').convert('RGB').resize(shape[::-1]),float)
finish=steel('basecolor').mean(2)
scratch=noise((.66,16))
put(GOLD+((finish-finish.mean())*.5+scratch*4)[:,:,None],scratch*.045,.23+.03*scratch,.48,normal=steel('normal'))
tile('braid',312,840,320,152)
wave=(1+np.cos(TAU*(u*6+v*4)))*.5
H=wave**.6
put(GOLD*(.5+.55*H[:,:,None]),H*5,.22+.2*(1-H),.47,.45+.55*H)
tile('bead',616,424,208,256)
# Dotting runs in a continuous strip around the bevel of the pendant.
T=np.hypot(((u*8)%1-.5)*2,(v-.5)*3)
H=np.sqrt(np.clip(1-T*T,0,1))
put(GOLD*(.83+.28*H[:,:,None]),blur(H,.85)*7,.26-.08*H,.48,.8+.2*H)

tile('diamond',840,508,160,128)
x,y=u-.5,v-.5
rad=np.hypot(x,y)
phase=np.arctan2(y,x)/TAU
# A brilliant's eight star facets and the sixteen halves around the table.
# Assign separate absorption to each sector to avoid a regular pinwheel.
sectors=phase*8
idx=np.floor(sectors).astype(int)%8
angle=((sectors%1)-.5)*np.pi/4
along=rad*np.cos(angle)
across=rad*np.sin(angle)
binner=np.array([.93,.36,.91,.65,.25,.71,.37,.98])
bouter=np.array([.25,.78,.85,.39,.87,.27,.87,.93])
rail=np.abs(across)
facet=np.where(along<.285-1.6*rail,binner[idx],
         np.where(along<.285+1.9*rail,bouter[(idx+(across>0))%8],
         np.where(along<.4+.68*rail,binner[(idx+3)%8],bouter[(idx+5)%8])))
facet=blur(facet,.4)
put(np.array((64.,78.,97.))+(183*facet+18*(across+along))[:,:,None],
    blur(facet,.65)*.64,.10+.08*facet,.24)
tile('emerald',648,704,248,288)
x,y=u-.5,v-.5
dist=np.maximum(abs(x),abs(y))
seam=np.cos(dist*105+noise(12)*.13)*2
g=np.where(abs(x)>abs(y),1.,.51)
facet=np.where(abs(x)>abs(y),np.where(x>0,.93,.56),np.where(y>0,1.1,.35))
tone=(.28+facet*.72)*(.54+.68*np.clip(dist*2,0,1))
put(np.array((4.,105.,67.))*tone[:,:,None]+(seam+noise(4)*2)[:,:,None],noise(3)*.02,.115,.31)
for i,(k,c) in enumerate([('silver',(189,190,181)),('garnet',(128,26,34)),('sapphire',(25,61,125)),('pearl',(225,217,201))]):
    tile(k,912,680+80*i,96,64)
    put(c+noise(2)[:,:,None]*5,noise(1)*.025,.18,.4 if i==0 else .15)

for name,arr in zip(names,sheet):
    Image.fromarray(arr.round().clip(0,255).astype('uint8')).save(D/f'T_JewellerGoods_{name}.png')
(D/'regions.json').write_text(json.dumps(regions,indent=2))

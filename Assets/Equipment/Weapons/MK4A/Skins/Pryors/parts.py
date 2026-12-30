"""PRYORS finish on the MK4-A level parts. python parts.py [out folder]
 one sheet on the Skin map, and the mask of what takes paint on the map of the look. The sheets of the gun are not touched."""
import sys,json,numpy as np,cv2
from pathlib import Path
from PIL import Image,ImageFilter
H0=Path(__file__).resolve(); R=next(p for p in H0.parents if (p/'AGENTS.md').exists()); L=R/'Assets/Equipment/Weapons/MK4A/Levels'; O=Path(sys.argv[1]) if len(sys.argv)>1 else H0.parent
sys.path[:0]=[str(R/'.agents/skills/pryors-weapons/scripts')]
import skin_uv
src=(R/'output/weapon-skins/pryors-bundle/extend.py').read_text(encoding='utf-8')
ns={'np':np,'Image':Image,'ROOT':R,'cv':cv2}
exec(src[src.index('def sample('):src.index('def extend(')],ns)   # the approved recipe, read as it is
recipe=json.loads((R/'output/weapon-skins/pryors-bundle/MK4A/recipe.json').read_text())
p=json.load(open(L/'skin.json')); pos,side,group=skin_uv.places(p); on=side>=0; q=pos[on]*100; s=side[on]; g=group[on]; names=list(skin_uv.SIDES)
box=np.array(list(p['box'].values()))*100; lo,hi=box[g,0],box[g,1]; half=(hi[:,1]-lo[:,1])/2; mid=(hi[:,1]+lo[:,1])/2; edge=half-np.abs(q[:,1]-mid)
I=lambda n:s==names.index(n); P=lambda n:g==list(p['box']).index(n); x,y,z=q.T; t=q.copy(); CY=-.05
flat=~(I('left')|I('right')); LEFT=I('left')|(flat&(y<CY)); LR=~flat
# the drawing turns over the edges: what looks up, down, ahead or back takes the paint of the side next to it
t[I('top'),2]+=edge[I('top')]; t[I('bottom'),2]-=edge[I('bottom')]
for n,k in (('front',1),('back',-1)): m=I(n)&~P('pair'); t[m,0]+=k*edge[m]
t[:,1]=np.where(LEFT,-1,1)
# floors of the two magazines: the second one is the first moved and opened in a V, so its paint is read back in the place of the first
M=P('pair'); a=np.radians(-6.5); DX,DY,DZ,ZC=-.25,-4.15,-2.2,-5.4; far=M&(I('left')|(flat&(y<-2.2)))
yl=np.where(LR,-4.0,y-CY-DY/2); zl=np.where(LR,(z-ZC-np.sin(a)*yl)/np.cos(a),-np.sin(a)*yl+np.cos(a)*(z-ZC)); yo=np.where(LR,-4.0,np.cos(a)*yl+np.sin(a)*(z-ZC))+DY/2-DY
t[far,0]=x[far]-DX; t[far,2]=(zl+ZC-DZ)[far]
t[M,1]=np.where(far,np.where(LR,-1,np.where(yo<0,-1,1)),np.where(LR,np.where(I('left'),-1,1),np.where(y-CY<0,-1,1)))[M]
base=lambda X:-10.95+(X-15.9)*.245                                    # line of the floor, from the back edge to the front
m=M&(I('bottom')|I('top')); t[m,2]=base(t[m,0])
coat,ink=ns['paint'](t.astype('f4'),recipe); coat*=.93; cover=np.ones(len(q))
ART={k:np.asarray(Image.open(R/f'output/car-skins-study/mulligan-skins/fontes/side-{k}.png').convert('RGB')) for k in ('left','right')}
def art(k,u,v): return ns['sample'](ART[k],np.clip(u/1500,0,1),np.clip(v/500,0,1))*.93      # places counted on a picture 1500 x 500
INK=np.array([22,19,17.])
def runs(u,down,seed,origins,spread,depth,long,count=6):
    """ink over the edge down=0 and its runs, in centimetres"""
    r=np.random.default_rng(seed); line=depth+.22*np.sin(u*2.3+seed)+.12*np.sin(u*5.1); k=np.clip((line-down)*16+.5,0,1)
    for o in origins:
        for j in range(count):
            c=o+r.uniform(-spread,spread); w=r.uniform(.05,.2); e=depth+r.uniform(.5,1)*long; dx=u-c+.03*np.sin(2.1*down+j)
            k=np.maximum(k,np.clip((w-np.hypot(dx,np.maximum(down-e,0)))*24+.5,0,1)); k=np.maximum(k,np.clip((w*1.12-np.hypot(dx,down-e))*22+.5,0,1))
    return k
def put(m,c,i=None): coat[m]=c if i is None else c+(INK-c)*i[:,None]
def round_(r0,axis):
    v,h=np.clip((z-axis)/r0,-1,1),np.clip((y-CY)/r0,-1,1); return r0*np.where(I('top'),np.arcsin(np.abs(h)),np.where(I('bottom'),np.pi-np.arcsin(np.abs(h)),np.arccos(v)))
# suppressor: unrolled round the bore. The collar at the barrel and the end cap stay in steel
S=P('silencer'); fall=round_(2.12,13.42)
c=art('left',150+(x-51.)*50,30+fall*49); i=np.where(LEFT,runs(x,fall,77,(55.2,60.9),.95,.5,4.2,5),runs(x,fall,92,(54.8,60.6),.95,.5,4.2,5)); put(S,c[S],i[S])
cover[S&((x<51.05)|(x>65.08)|I('front')|I('back'))]=0
# sight: the wall with a few runs from the top of the tube. Turrets, screws, clamp and the inside of the tube look at the bare brake (bare() in Levels/build.py)
T=P('optic'); SEE=21.08; tube=T&(z>19.35)|T&I('top'); fall=round_(2.,SEE)
c=art('left',560+(x-11.7)*42,60+fall*42); i=runs(x,fall,19,(12.9,17.2),.6,.35,2.4,3); put(tube,c[tube],i[tube])
base=T&~tube; c=art('left',560+(t[:,0]-11.7)*42,200+(19.4-t[:,2])*42); put(base,c[base])          # its mount: plain wall, not the straight black edge of the receiver
cover[P('brake')]=0                                                    # muzzle brake: bare, like the flash hider of the gun
sheet=np.full((1024,1024,4),40.); sheet[...,3]=0; sheet[on,:3]=coat; sheet[on,3]=cover*255
_,near=cv2.distanceTransformWithLabels((~on).astype('u1'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)   # the far mips must not pull in the empty sheet
where=np.zeros(near.max()+1,'i8'); where[near[on]]=np.flatnonzero(on); sheet=sheet.reshape(-1,4)[where[near]]
Image.fromarray(np.clip(sheet,0,255).astype('u1')[::-1]).save(O/'T_MK4A_Parts_Skin.png')
# steel, aluminium and polymer take paint; glass, openings, rounds and the dot stay bare. The edges are painted too, worn through only here and there
rng=np.random.default_rng(4)
def cloud(n,b):
    f=np.asarray(Image.fromarray((rng.random((n,n))*255).astype('u1')).resize((1024,1024),3).filter(ImageFilter.GaussianBlur(b)),'f4'); return f.argsort(axis=None).argsort().reshape(f.shape)/f.size
f,e=cloud(340,.8),cloud(40,4); m=np.zeros((1024,1024)); m[:,:512]=1; m[512:,512:]=1; m[:512,512:768]=1   # row 0 at the top of the picture, as in Levels/paint.py
m*=1-.55*np.clip((f-.9975)*900,0,1); worn=1-.8*np.clip((e*.7+f*.3-.74)*9,0,1); m[:512,768:960]=worn[:512,768:960]
Image.fromarray((m*255).astype('u1')).save(O/'T_MK4A_Parts_SkinMask.png'); print('PAINTED',on.mean().round(2))

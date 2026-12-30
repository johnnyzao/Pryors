"""PRYORS finish on the level parts, with the method approved on the VX-9. python parts.py [output folder]
 one sheet on the Skin map, and the mask of what takes paint on the map of the look."""
import sys,json,numpy as np
from pathlib import Path
from PIL import Image,ImageFilter
R=Path(__file__).resolve().parents[6]; H=Path(__file__).resolve().parent; W=R/'Assets/Equipment/Weapons/PX9S'; L=W/'Levels'; O=Path(sys.argv[1]) if len(sys.argv)>1 else H
sys.path[:0]=[str(R/'.agents/skills/pryors-weapons/scripts')]
import skin_uv
src=(R/'output/weapon-skins/pryors-bundle/extend.py').read_text(encoding='utf-8')
ns={'np':np,'Image':Image,'ROOT':R}; import cv2; ns['cv']=cv2
exec(src[src.index('def sample('):src.index('def extend(')],ns)   # the approved recipe, read as it is
recipe=json.loads((R/'output/weapon-skins/pryors-bundle/PX9S/recipe.json').read_text())
p=json.load(open(L/'skin.json')); pos,side,group=skin_uv.places(p); on=side>=0; q=pos[on]*100; s=side[on]; g=group[on]; names=list(skin_uv.SIDES)
box=np.array(list(p['box'].values()))*100; lo,hi=box[g,0],box[g,1]; half=(hi[:,1]-lo[:,1])/2; mid=(hi[:,1]+lo[:,1])/2; edge=half-np.abs(q[:,1]-mid)
I=lambda n:s==names.index(n); t=q.copy()
t[I('top'),2]+=edge[I('top')]; t[I('bottom'),2]-=edge[I('bottom')]
for n,k in (('front',1),('back',-1)): m=I(n); t[m,0]+=k*(q[m,1]-lo[m,1]); t[m,1]=-1
t[I('left'),1]=-1; t[I('right'),1]=1
coat,ink=ns['paint'](t.astype('f4'),recipe); coat*=.93; cover=np.ones(len(q))
ART={k:np.asarray(Image.open(R/f'output/car-skins-study/mulligan-skins/fontes/side-{k}.png').convert('RGB')) for k in ('left','right')}
def art(k,x,y): return ns['sample'](ART[k],np.clip(x/1500,0,1),np.clip(y/500,0,1))      # places counted on a picture 1500 x 500
INK=np.array([22,19,17.])
def runs(x,down,seed,origins,spread,depth,long,count=6):
    """ink over the edge down=0 and its runs: the same drawing as on the body, in centimetres"""
    r=np.random.default_rng(seed); line=depth+.22*np.sin(x*2.3+seed)+.12*np.sin(x*5.1); k=np.clip((line-down)*16+.5,0,1)
    for o in origins:
        for j in range(count):
            c=o+r.uniform(-spread,spread); w=r.uniform(.05,.2); e=depth+r.uniform(.5,1)*long; dx=x-c+.03*np.sin(2.1*down+j)
            k=np.maximum(k,np.clip((w-np.hypot(dx,np.maximum(down-e,0)))*24+.5,0,1)); k=np.maximum(k,np.clip((w*1.12-np.hypot(dx,down-e))*22+.5,0,1))
    return k
# the drum: its round side unrolled, so the broken wall and the ink bend with it
K,KA=.84,.93; AX,AZ,G=.5+.21*(-7.15-4.75*K+6.8),-7.15-4.75*K,np.radians(-10); RAD=4.66; D=g==list(p['box']).index('drum')
al=(q[:,0]-AX)*np.cos(G)+(q[:,2]-AZ)*np.sin(G); up=-(q[:,0]-AX)*np.sin(G)+(q[:,2]-AZ)*np.cos(G); yy=q[:,1]/K; al,up=al/KA,up/K   # in the sizes of the VX-9, so the approved drawing falls on the same places
LS=I('left')|I('right'); TB=I('top')|I('bottom'); FB=I('front')|I('back')
arc=np.where(up<3.2,RAD*np.arcsin(np.clip(up/RAD,-1,1)),RAD*np.arcsin(3.2/RAD)+(up-3.2)*1.1)
# the neck is short: every face reads the wall at its height, so no step of the shoulder is a patch
# One wall over the whole magazine: at the joint it is the same paint as the neck above, the break opens on the shoulder
# and turns over the rim into the caps. Both sides take the same picture, so they also meet under the drum.
body=coat.copy()
def wall(m,x,a):
    d=4.2-a; c=art('left',290+x*62,40+d*40)*.95; w=np.clip((d+1.)/1.7,0,1); w=(w*w*(3-2*w))[:,None]; coat[m]=body[m]*(1-w)+c*w; ink[m]=0
def cap(flip,y,z): return art('left',(270+y*45) if flip>0 else (430-y*45),235-z*45)*.95
m=D&~FB; wall(m,al[m],arc[m])
w=m&LS&(np.abs(al)>2.88)&(np.abs(up)<3.2); y=np.sqrt(3.25**2-up[w]**2)*np.where(I('left')[w],-1,1); back=al[w]<0
coat[w]=np.where(back[:,None],cap(1,y,up[w]),cap(-1,y,up[w]))
for n,flip in (('back',1),('front',-1)):
    m=D&I(n); rad=np.maximum(np.hypot(yy,up),1e-3); dish=m&(rad<3.3); rim=m&~dish
    coat[dish]=cap(flip,yy[dish],up[dish]); ink[dish]=0
    wall(rim,-flip*(np.where(rad[rim]>4.44,2.5,3.05+(RAD-rad[rim]))),np.where(up[rim]>3.2,RAD*np.arcsin(3.2/RAD)+(up[rim]-3.2)*1.1,RAD*np.arcsin(np.clip(up[rim]/rad[rim],-1,1))))
# the steps of the bands look both ways on one place of the sheet: one worn tone, right beside white and beside black
m=D&FB&(np.hypot(yy,up)>4.47)&(np.hypot(yy,up)<4.8)&(up<3.3); coat[m]=np.array([112,101,89.])*(.8+.4*np.random.default_rng(8).random(m.sum()))[:,None]
# the sight is one whole wall with a crack: the breach of the slide would cut it in half, black on one side only
m=g==list(p['box']).index('optic'); coat[m]=art('left',385+(q[m,0]-2.3)*42+np.abs(q[m,1])*8,30+(10.9-q[m,2])*42+np.where(I('top')[m],(q[m,1]+1.5)*42,0))*.95; ink[m]=0
cover[(g==list(p['box']).index('weight'))&((q[:,2]<2.93)|I('top')|I('bottom'))]=0   # the weight is bare steel, its pockets too
cover[D&~FB&(np.abs(al)<.2)&(up<3.3)]=0                    # the middle band stays in metal
sheet=np.full((1024,1024,4),40.); sheet[...,3]=0; sheet[on,:3]=coat; sheet[on,3]=cover*255
_,near=cv2.distanceTransformWithLabels((~on).astype('u1'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)   # the far mips must not pull in the empty sheet
where=np.zeros(near.max()+1,'i8'); where[near[on]]=np.flatnonzero(on); sheet=sheet.reshape(-1,4)[where[near]]
Image.fromarray(np.clip(sheet,0,255).astype('u1')[::-1]).save(O/'T_PX9S_Parts_Skin.png')

# the suppressor, on the sheet of the gun: a copy of the approved finish, painted only on its own charts
import sheet as atlas; from textures import bleed
B=R/'Assets/Equipment/Weapons/PX9S/Base'; S=R/'output/weapon-skins/pryors-bundle/PX9S/textures'   # the approved finish, never the file this script writes
rd=lambda f:np.array(Image.open(f).convert('RGB'))[::-1].copy()
A=atlas.read(str(B),2048); ids=A['id']; names2=A['names']; valid=ids>=0; pos2=A['pos']
colour,orm=rd(S/'T_PX9S_BaseColor.png'),rd(S/'T_PX9S_ORM.png'); base0,mat0,mask0=(rd(B/f'textures/T_PX9S_{k}.png') for k in ('BaseColor','ORM','Mask'))
x2,y2,z2=pos2[...,0],pos2[...,1],pos2[...,2]-6.37; far=valid&(x2>19.84); print('CAN',sorted({names2[i] for i in np.unique(ids[far])}),'x',x2[far].min(),x2[far].max(),'r',np.hypot(y2,z2)[far].max())
rr=np.hypot(y2,z2); T=far&(rr>1.3)&(x2<33.95)
x,y,z,r0=x2[T],y2[T],z2[T],rr[T]; down=2.5*np.arccos(np.clip(z/r0,-1,1))      # from the top, both ways round
c=np.where((y<0)[:,None],art('left',150+(x-19.84)*50,30+down*58),art('right',150+(x-19.84)*62,20+down*59))*.93
i=np.where(y<0,runs(x,down,71,(24.9,28.3,31.8),1.,.5,3.9),runs(x,down,83,(24.4,27.6,31.2),1.,.5,4.)); c=c+(INK-c)*i[:,None]
wear,dirt=mask0[T,:2].astype('f4').T/255; alpha=np.clip(1-1.17*wear,0,1); old=base0[T].astype('f4'); grain=old-cv2.GaussianBlur(base0,(0,0),2)[T]
new=colour.copy(); new[T]=np.clip(old+(c*(1-.28*dirt[:,None])+grain*.53-old)*alpha[:,None]+.5,0,255)
o2=orm.copy(); rough=mat0[T,1].astype('f4'); o2[T,1]=rough+(156-38*i+24*dirt-rough)*alpha; o2[T,2]=mat0[T,2]*(1-alpha)
pad=(~valid)&(bleed(T.astype('u1'),valid)!=0)
for k in (new,o2): k[pad]=bleed(k,valid)[pad]
ch=(new!=colour).any(2)&valid; assert not (ch&~T).any(); print('SUPPRESSOR',int(ch.sum()),'texels, the rest of the gun unchanged')
Image.fromarray(new[::-1]).save(O/'T_PX9S_BaseColor.png'); Image.fromarray(o2[::-1]).save(O/'T_PX9S_ORM.png')

# polymer and aluminium take paint; steel, openings and the dot stay bare. The edges are painted too, worn through only here and there
rng=np.random.default_rng(4)
def cloud(n,b):
    f=np.asarray(Image.fromarray((rng.random((n,n))*255).astype('u1')).resize((1024,1024),3).filter(ImageFilter.GaussianBlur(b)),'f4'); f=f.argsort(axis=None).argsort().reshape(f.shape)/f.size; return f
f,e=cloud(340,.8),cloud(40,4)
m=np.zeros((1024,1024)); m[:,:512]=1; m[512:,512:]=1   # row 0 at the top of the picture: aluminium is the lower right
m*=1-.55*np.clip((f-.9975)*900,0,1)
m[:512,768:896]=1-.8*np.clip((e[:512,768:896]*.7+f[:512,768:896]*.3-.74)*9,0,1)
Image.fromarray((m*255).astype('u1')).save(O/'T_PX9S_Parts_SkinMask.png'); print('PAINTED',on.mean().round(2))

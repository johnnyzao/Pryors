"""PRYORS finish on the KA-47 level parts. python parts.py [out folder]
 one sheet on the Skin map, and the mask of what takes paint on the map of the look. The sheets of the gun are not touched."""
import sys,json,numpy as np,cv2
from pathlib import Path
from PIL import Image,ImageFilter
R=Path(__file__).resolve().parents[6]; L=Path(__file__).resolve().parents[2]/'Levels'; O=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
sys.path[:0]=[str(R/'.agents/skills/pryors-weapons/scripts')]
import skin_uv
src=(R/'output/weapon-skins/pryors-bundle/extend.py').read_text(encoding='utf-8')
ns={'np':np,'Image':Image,'ROOT':R,'cv':cv2}
exec(src[src.index('def sample('):src.index('def extend(')],ns)   # the approved recipe, read as it is
recipe=json.loads((R/'output/weapon-skins/pryors-bundle/KA47/recipe.json').read_text())
p=json.load(open(L/'skin.json')); pos,side,group=skin_uv.places(p); on=side>=0; q=pos[on]*100; s=side[on]; g=group[on]; names=list(skin_uv.SIDES)
box=np.array(list(p['box'].values()))*100; lo,hi=box[g,0],box[g,1]; half=(hi[:,1]-lo[:,1])/2; mid=(hi[:,1]+lo[:,1])/2; edge=half-np.abs(q[:,1]-mid)
I=lambda n:s==names.index(n); P=lambda n:g==list(p['box']).index(n); x,y,z=q.T; t=q.copy()
# the drawing turns over the edges: what looks up, down, ahead or back takes the paint of the side next to it
t[I('top'),2]+=edge[I('top')]; t[I('bottom'),2]-=edge[I('bottom')]
for n,k in (('front',1),('back',-1)): m=I(n)&~P('magazine')&~P('guides'); t[m,0]+=k*edge[m]
flat=~(I('left')|I('right')); t[:,1]=np.where(flat,np.where(y<0,-1,1),np.where(I('left'),-1,1))
coat,ink=ns['paint'](t.astype('f4'),recipe); coat*=.93; cover=np.ones(len(q))
ART={k:np.asarray(Image.open(R/f'output/car-skins-study/mulligan-skins/fontes/side-{k}.png').convert('RGB')) for k in ('left','right')}
def art(k,a,b): return ns['sample'](ART[k],np.clip(a/1500,0,1),np.clip(b/500,0,1))*.93      # places counted on a picture 1500 x 500
INK=np.array([22,19,17.])
def runs(a,down,seed,origins,spread,depth,long,count=6):
    """ink over the edge down=0 and its runs, in centimetres"""
    r=np.random.default_rng(seed); line=depth+.22*np.sin(a*2.3+seed)+.12*np.sin(a*5.1); k=np.clip((line-down)*16+.5,0,1)
    for o in origins:
        for j in range(count):
            c=o+r.uniform(-spread,spread); w=r.uniform(.05,.2); e=depth+r.uniform(.5,1)*long; dx=a-c+.03*np.sin(2.1*down+j)
            k=np.maximum(k,np.clip((w-np.hypot(dx,np.maximum(down-e,0)))*24+.5,0,1)); k=np.maximum(k,np.clip((w*1.12-np.hypot(dx,down-e))*22+.5,0,1))
    return k
def put(m,c,i=None): coat[m]=c if i is None else c+(INK-c)*i[:,None]
# magazine: unrolled along its own arc. The same paint as the gun at the well, the break opens low on the back edge and turns over it.
# Both sides take the same picture, so they meet in the middle of the front and of the back.
ARC,LEAN=25.,np.radians(60); RAD=ARC/LEAN; M=P('magazine'); dx,dz=x-14.83-RAD,z-2.33
down=np.arctan2(-dz,-dx)*RAD; u=np.clip(RAD-np.hypot(dx,dz),-3.6,3.6); E=3.36
# seen from ahead, behind, above or below only two places are known: the third is the edge of the magazine that looks that way
for n,k in (('front',1),('back',-1)): down=np.where(I(n)&M,RAD*np.arcsin(np.clip(-dz/(RAD-k*E),0,.87)),down)
for n,k in (('top',1),('bottom',-1)): down=np.where(I(n)&M,RAD*np.arccos(np.clip(-dx/(RAD-k*E),.48,1)),down)
u=np.where(I('front')|I('top'),E,np.where(I('back')|I('bottom'),-E,u))
over=np.sign(u)*np.clip(1.84-np.abs(y),0,1.84)*flat
a=u+over; c=art('left',34+(24.6-down)*25,215+(a+3.4)*37)
# the two runs that leave the well on the left go on between the ribs
def run(at,width,end): return np.maximum(np.clip((width-np.hypot(a-at,np.maximum(down-end,0)))*24+.5,0,1),np.clip((width*1.25-np.hypot(a-at,down-end))*22+.5,0,1))
drift=np.clip((down-2.4)/1.8,0,1); i=np.maximum(run(1.2-.32*drift*drift*(3-2*drift),.13,6.1),run(2.74+.03*np.sin(down*2),.26,8.7))*I('left'); put(M,c[M],i[M])
# sides of the cross ribs, between white and black: they darken towards the floor
m=M&flat&(np.abs(y)>1.86); k=np.clip((-z[m]-13.6)/2.2,0,1)[:,None]; coat[m]=coat[m]*(1-k)+np.array([74,67,59.])*(.8+.4*np.random.default_rng(8).random((m.sum(),1)))*k
# silencer: unrolled round the bore. Only its end cap stays in metal
S=P('silencer'); r0,bore=2.21,6.1; v=np.clip((z-bore)/r0,-1,1); h=np.clip(y/r0,-1,1)
ang=np.where(I('top'),np.arcsin(np.abs(h)),np.where(I('bottom'),np.pi-np.arcsin(np.abs(h)),np.arccos(v))); fall=r0*ang; near=np.where(I('left')|(flat&(y<0)),True,False)
c=art('left',150+(x-60.4)*50,30+fall*49); i=np.where(near,runs(x,fall,77,(64.,70.6),.95,.5,4.2,5),runs(x,fall,92,(64.,70.6),.95,.5,4.2,5)); put(S,c[S],i[S])
cover[S&((x>75.15)|I('front'))]=0
# sight: the wall with a few runs from the top of the tube
T=P('sight'); fall=np.where(I('top'),np.abs(y)*.9,17.-z+1.); c=art('left',560+(t[:,0]-19)*42,60+(17.2-t[:,2])*42); i=runs(x,fall,19,(20.6,25.6),.7,.35,2.4,3)*(z>13.7)*(np.abs(y)<1.83); put(T,c[T],i[T])
# hand stop: under the hole of the handguard on the left, so the concrete breaks on it; a sound wall on the right
H=P('stop'); m=H&np.where(flat,y<0,I('left')); c=art('left',1225+(t[:,0]-34.9)*50,232+(4-t[:,2])*50); put(m,c[m])
sheet=np.full((1024,1024,4),40.); sheet[...,3]=0; sheet[on,:3]=coat; sheet[on,3]=cover*255
_,near=cv2.distanceTransformWithLabels((~on).astype('u1'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)   # the far mips must not pull in the empty sheet
where=np.zeros(near.max()+1,'i8'); where[near[on]]=np.flatnonzero(on); sheet=sheet.reshape(-1,4)[where[near]]
Image.fromarray(np.clip(sheet,0,255).astype('u1')[::-1]).save(O/'T_KA47_Parts_Skin.png')
# enamel and wood take paint; steel, glass, openings and the dot stay bare. The edges are painted too, worn through only here and there
rng=np.random.default_rng(4)
def cloud(n,b):
    f=np.asarray(Image.fromarray((rng.random((n,n))*255).astype('u1')).resize((1024,1024),3).filter(ImageFilter.GaussianBlur(b)),'f4'); return f.argsort(axis=None).argsort().reshape(f.shape)/f.size
f,e=cloud(340,.8),cloud(40,4); m=np.zeros((1024,1024)); m[:,:512]=1; m[512:,512:768]=1   # row 0 at the top of the picture, as in Levels/paint.py
m*=1-.55*np.clip((f-.9975)*900,0,1); worn=1-.8*np.clip((e*.7+f*.3-.74)*9,0,1)
for x0 in (768,896): m[:512,x0:x0+64]=worn[:512,x0:x0+64]
Image.fromarray((m*255).astype('u1')).save(O/'T_KA47_Parts_SkinMask.png'); print('PAINTED',on.mean().round(2))

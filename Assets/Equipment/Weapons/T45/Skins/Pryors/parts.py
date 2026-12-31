"""PRYORS finish on the T-45 level parts, approved 30 December 2026. python parts.py [out folder]
 one sheet on the Skin map, and the mask of what takes paint on the map of the look. The sheets of the gun are only read."""
import sys,json,numpy as np,cv2
from pathlib import Path
from PIL import Image,ImageFilter
from scipy.spatial import cKDTree
R=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists()); W=R/'Assets/Equipment/Weapons/T45'; L=W/'Levels'; O=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
sys.dont_write_bytecode=True; sys.path[:0]=[str(R/'.agents/skills/pryors-weapons/scripts'),str(L)]
import skin_uv,sheet as atlas; from shape import K,CENTRE
src=(R/'output/weapon-skins/pryors-bundle/extend.py').read_text(encoding='utf-8')
ns={'np':np,'Image':Image,'ROOT':R,'cv':cv2}
exec(src[src.index('def sample('):src.index('def extend(')],ns)   # the approved recipe, read as it is
recipe=json.loads((R/'output/weapon-skins/pryors-bundle/T45/recipe.json').read_text())
p=json.load(open(L/'skin.json')); pos,side,group=skin_uv.places(p); on=side>=0; q=pos[on]*100; s=side[on]; g=group[on]; names=list(skin_uv.SIDES)
box=np.array(list(p['box'].values()))*100; lo,hi=box[g,0],box[g,1]; half=(hi[:,1]-lo[:,1])/2; mid=(hi[:,1]+lo[:,1])/2; edge=half-np.abs(q[:,1]-mid)
I=lambda n:s==names.index(n); P=lambda n:g==list(p['box']).index(n); x,y,z=q.T; t=q.copy(); flat=~(I('left')|I('right'))
# the drawing turns over the edges: what looks up, down, ahead or back takes the paint of the side next to it
t[I('top'),2]+=edge[I('top')]; t[I('bottom'),2]-=edge[I('bottom')]
for n,k in (('front',1),('back',-1)): t[I(n),0]+=k*edge[I(n)]
t[:,1]=np.where(flat,np.where(y<0,-1,1),np.where(I('left'),-1,1))
coat,ink=ns['paint'](t.astype('f4'),recipe); coat*=.93; cover=np.ones(len(q))
ART={k:np.asarray(Image.open(R/f'output/car-skins-study/mulligan-skins/fontes/side-{k}.png').convert('RGB')) for k in ('left','right')}
def art(k,a,b): return ns['sample'](ART[k],np.clip(a/1500,0,1),np.clip(b/500,0,1))      # places counted on a picture 1500 x 500
INK=np.array([22,19,17.])
def runs(a,down,seed,origins,spread,depth,long,count=6):
    """ink over the edge down=0 and its runs, in centimetres"""
    r=np.random.default_rng(seed); line=depth+.22*np.sin(a*2.3+seed)+.12*np.sin(a*5.1); k=np.clip((line-down)*16+.5,0,1)
    for o in origins:
        for j in range(count):
            c=o+r.uniform(-spread,spread); w=r.uniform(.05,.2); e=depth+r.uniform(.5,1)*long; dx=a-c+.03*np.sin(2.1*down+j)
            k=np.maximum(k,np.clip((w-np.hypot(dx,np.maximum(down-e,0)))*24+.5,0,1)); k=np.maximum(k,np.clip((w*1.12-np.hypot(dx,down-e))*22+.5,0,1))
    return k
# the leather wears what the approved finish has on the wood right under it, the whole name included, so the paint goes on past its edge
A=atlas.read(str(W/'Base'),2048); ids=A['id']; label=np.array([n.partition('/')[0] for n in A['names']]); stock=(ids>=0)&(label[ids]=='stock')
done=np.array(Image.open(W/'Skins/Pryors/T_T45_BaseColor.png').convert('RGB'))[::-1]; at=A['pos'][stock]; have=done[stock].astype('f4'); B=P('boot')
for m,near in ((B&(I('left')),at[:,1]<-.5),(B&(I('right')),at[:,1]>.5)):
    d,i=cKDTree(at[near][:,[0,2]]).query(q[m][:,[0,2]],k=4); w=1/(d+.01); coat[m]=(have[near][i]*w[...,None]).sum(1)/w.sum(1)[:,None]
m=B&flat; d,i=cKDTree(at).query(q[m],k=4); w=1/(d+.01); coat[m]=(have[i]*w[...,None]).sum(1)/w.sum(1)[:,None]
# steel guides: the same runs that leave the receiver above. Their screws stay in metal
cover[P('guides')&~flat&(np.minimum(np.hypot(x-15.85,z-4.9),np.hypot(x-22.75,z-4.9))<.42)]=0
# the drum, the same drawing as on the VX-9: one wall over the whole of it, the same paint as the neck at the joint,
# and the break opens on the shoulder and turns over the rim into the caps. Counted in the size of the VX-9
RAD=4.66; D=P('drum'); al=(x-CENTRE[0])/K; up=(z-CENTRE[1])/K; yy=y/K; FB=I('front')|I('back')
arc=np.where(up<3.2,RAD*np.arcsin(np.clip(up/RAD,-1,1)),RAD*np.arcsin(3.2/RAD)+(up-3.2)*1.1)
arc=np.where(I('top')|I('bottom'),np.where(I('bottom'),-1,1)*(RAD*np.pi/2-RAD*np.arcsin(np.clip(np.abs(yy)/RAD,0,1))),arc); body=coat.copy()
def wall(m,a,b):
    d=4.2-b; c=art('left',290+a*62,40+d*40)*.95; w=np.clip((d+1.)/1.7,0,1); w=(w*w*(3-2*w))[:,None]; coat[m]=body[m]*(1-w)+c*w
def cap(flip,a,b): return art('left',(270+a*45) if flip>0 else (430-a*45),235-b*45)*.95
m=D&~FB; wall(m,al[m],arc[m])
m=D&~flat&(np.abs(al)>2.88)&(np.abs(up)<3.2); v=np.sqrt(3.25**2-up[m]**2)*np.where(I('left')[m],-1,1); coat[m]=np.where((al[m]<0)[:,None],cap(1,v,up[m]),cap(-1,v,up[m]))
for n,flip in (('back',1),('front',-1)):
    m=D&I(n); rad=np.maximum(np.hypot(yy,up),1e-3); dish=m&(rad<3.3); rim=m&~dish; coat[dish]=cap(flip,yy[dish],up[dish])
    wall(rim,-flip*np.where(rad[rim]>4.44,2.5,3.05+(RAD-rad[rim])),np.where(up[rim]>3.2,RAD*np.arcsin(3.2/RAD)+(up[rim]-3.2)*1.1,RAD*np.arcsin(np.clip(up[rim]/rad[rim],-1,1))))
m=D&I('front')&(up>0)&(np.hypot(yy,up)<5.6); w=np.clip((5.6-np.hypot(yy,up)[m])/1.3,0,1)*np.clip(3.5-np.abs(yy[m]),0,1)*np.clip(up[m]-1.5,0,1); w=(w*w*(3-2*w))[:,None]; coat[m]=coat[m]*(1-w)+cap(-1,yy[m],up[m])*w   # the cap and the foot of the neck share this place: no straight cut
m=D&FB&(np.hypot(yy,up)>4.47)&(np.hypot(yy,up)<4.8)&(up<3.3); coat[m]=np.array([112,101,89.])*(.8+.4*np.random.default_rng(8).random(m.sum()))[:,None]   # both faces of a band share this place: one worn tone
cover[D&~FB&(np.abs(al)<.2)&(up<3.3)]=0; cover[D&I('front')&(np.hypot(yy,up)<1.52)]=0; cover[D&~FB&(al>3.24)]=0      # middle band, button and winding key stay in metal
# silencer: unrolled round the bore. Its collar and its end cap stay in metal, as the two thinner muzzles do
S=P('silencer'); r0,bore=2.14,7.7; h=np.clip(np.abs(y)/r0,0,1)
ang=np.where(I('top'),np.arcsin(h),np.where(I('bottom'),np.pi-np.arcsin(h),np.arccos(np.clip((z-bore)/r0,-1,1)))); fall=r0*ang; near=I('left')|(flat&(y<0))
c=np.where(near[:,None],art('left',150+(x-39.5)*50,30+fall*49),art('right',150+(x-39.5)*62,20+fall*50))*.93
i=np.where(near,runs(x,fall,71,(43.2,46.4,48.6),.9,.5,4.0,5),runs(x,fall,83,(42.6,45.4,48.2),.9,.5,4.0,5)); coat[S]=(c+(INK-c)*i[:,None])[S]
cover[S&((x>50.1)|(x<39.5)|FB)]=0; cover[P('standard')|P('enhanced')]=0
sheet=np.full((1024,1024,4),40.); sheet[...,3]=0; sheet[on,:3]=coat; sheet[on,3]=cover*255
_,close=cv2.distanceTransformWithLabels((~on).astype('u1'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)   # the far mips must not pull in the empty sheet
where=np.zeros(close.max()+1,'i8'); where[close[on]]=np.flatnonzero(on); sheet=sheet.reshape(-1,4)[where[close]]
Image.fromarray(np.clip(sheet,0,255).astype('u1')[::-1]).save(O/'T_T45_Parts_Skin.png')
# steel, leather and its cord take paint, so the name stays whole; openings stay bare. The edges are painted too, worn through only here and there
rng=np.random.default_rng(4)
def cloud(n,b):
    f=np.asarray(Image.fromarray((rng.random((n,n))*255).astype('u1')).resize((1024,1024),3).filter(ImageFilter.GaussianBlur(b)),'f4'); return f.argsort(axis=None).argsort().reshape(f.shape)/f.size
f,e=cloud(340,.8),cloud(40,4); m=np.ones((1024,1024)); m*=1-.55*np.clip((f-.9975)*900,0,1); worn=1-.8*np.clip((e*.7+f*.3-.74)*9,0,1)   # row 0 at the top, as in Levels/paint.py
m[:512,768:896]=worn[:512,768:896]; m[:512,960:]=0; m[256:512,960:]=worn[256:512,960:]
Image.fromarray((m*255).astype('u1')).save(O/'T_T45_Parts_SkinMask.png'); print('PAINTED',on.mean().round(2))

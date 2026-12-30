"""PRYORS finish on the AWX level parts, approved 30 December 2026. python parts.py [out folder]
 one sheet on the Skin map, and the mask of what takes paint on the map of the look. The sheets of the gun are not touched."""
import sys,json,numpy as np,cv2
from pathlib import Path
from PIL import Image,ImageFilter
R=Path(__file__).resolve().parents[6]; L=R/'Assets/Equipment/Weapons/AWX/Levels'; O=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
sys.path[:0]=[str(R/'.agents/skills/pryors-weapons/scripts')]
import skin_uv
src=(R/'output/weapon-skins/pryors-bundle/extend.py').read_text(encoding='utf-8')
ns={'np':np,'Image':Image,'ROOT':R,'cv':cv2}
exec(src[src.index('def sample('):src.index('def extend(')],ns)   # the approved recipe, read as it is
recipe=json.loads((R/'output/weapon-skins/pryors-bundle/AWX/recipe.json').read_text())
p=json.load(open(L/'skin.json')); pos,side,group=skin_uv.places(p); on=side>=0; q=pos[on]*100; s=side[on]; g=group[on]; names=list(skin_uv.SIDES)
box=np.array(list(p['box'].values()))*100; lo,hi=box[g,0],box[g,1]; half=(hi[:,1]-lo[:,1])/2; mid=(hi[:,1]+lo[:,1])/2; edge=half-np.abs(q[:,1]-mid)
I=lambda n:s==names.index(n); P=lambda n:g==list(p['box']).index(n); x,y,z=q.T; t=q.copy()
# the drawing turns over the edges: what looks up, down, ahead or back takes the paint of the side next to it
t[I('top'),2]+=edge[I('top')]; t[I('bottom'),2]-=edge[I('bottom')]
for n,k in (('front',1),('back',-1)): m=I(n); t[m,0]+=k*edge[m]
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
# magazine: the wall comes down from the gun without a break and opens low, over the foot. The drawing turns over the four edges.
# Both sides take the same picture, so they meet in the middle of the front, of the back and under the foot.
M=P('mag'); foot=lambda a:-8.95+.13*(a-11); a=np.where(I('front'),21.2+1.75-np.abs(y),np.where(I('back'),10.9-1.75+np.abs(y),x)); h=np.where(I('bottom'),np.abs(y)-1.85,z-foot(np.clip(a,10.9,21.2)))
c=art('left',122+h*46,62+(a-10.9)*34); w=np.clip((8.6-h)/2.2,0,1); w=(w*w*(3-2*w))[:,None]; new=coat*(1-w)+c*w; put(M,new[M])
# the walls of the two grooves share the sheet with the corners of the ends: broken stone there near the foot, right beside white and beside black
m=M&(I('front')|I('back'))&(np.abs(y)>1.4); k=np.clip((3.3-h[m])/.9,0,1)[:,None]; coat[m]=coat[m]*(1-k)+np.array([88,79,69.])*(.75+.5*np.random.default_rng(8).random((m.sum(),1)))*k
# silencer: unrolled round the bore, keys included
S=P('can'); r0,bore=2.48,9.25; v=np.clip((z-bore)/r0,-1,1); f=np.clip(y/r0,-1,1)
ang=np.where(I('top'),np.arcsin(np.abs(f)),np.where(I('bottom'),np.pi-np.arcsin(np.abs(f)),np.arccos(v))); fall=r0*ang; near=I('left')|(flat&(y<0))
c=art('left',150+(x-65.4)*44,30+fall*44); i=np.where(near,runs(x,fall,77,(70.6,77.4,82.),.95,.5,4.4,5),runs(x,fall,92,(70.2,76.2,81.6),.95,.5,4.4,5)); put(S,c[S],i[S])
cover[S&((x>87.52)|(x<65.05)|I('front'))]=0; cover[P('muzzle')]=0   # the end cap, the knurled ring and the ring of Standard are bare
cover[P('well')&~flat&(np.hypot(x-15.35,z-.75)<.47)]=0                 # and the screws
sheet=np.full((1024,1024,4),40.); sheet[...,3]=0; sheet[on,:3]=coat; sheet[on,3]=cover*255
_,near=cv2.distanceTransformWithLabels((~on).astype('u1'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)   # the far mips must not pull in the empty sheet
where=np.zeros(near.max()+1,'i8'); where[near[on]]=np.flatnonzero(on); sheet=sheet.reshape(-1,4)[where[near]]
Image.fromarray(np.clip(sheet,0,255).astype('u1')[::-1]).save(O/'T_AWX_Parts_Skin.png')
# every metal can take paint, openings cannot: what stays bare is decided in the drawing. The edges are painted too, worn through only here and there
rng=np.random.default_rng(4)
def cloud(n,b):
    f=np.asarray(Image.fromarray((rng.random((n,n))*255).astype('u1')).resize((1024,1024),3).filter(ImageFilter.GaussianBlur(b)),'f4'); return f.argsort(axis=None).argsort().reshape(f.shape)/f.size
f,e=cloud(340,.8),cloud(40,4); m=np.zeros((1024,1024)); m[:,:512]=1; m[512:,512:]=1; m[:512,512:768]=1   # row 0 at the top of the picture, as in Levels/paint.py
m*=1-.55*np.clip((f-.9975)*900,0,1); worn=1-.8*np.clip((e*.7+f*.3-.74)*9,0,1)
for x0 in (768,832,896): m[:512,x0:x0+64]=worn[:512,x0:x0+64]
Image.fromarray((m*255).astype('u1')).save(O/'T_AWX_Parts_SkinMask.png'); print('PAINTED',on.mean().round(2))

"""PRYORS finish on the LB-6 level parts. python parts.py [out folder] [Levels folder]
 one sheet on the Skin map, and the mask of what takes paint on the map of the look. The sheets of the gun are not touched:
 the spare magazine and the moved brake wear them already."""
import sys,json,numpy as np,cv2
from pathlib import Path
from PIL import Image,ImageFilter
H0=Path(__file__).resolve(); R=next(p for p in H0.parents if (p/'AGENTS.md').exists()); L=Path(sys.argv[2]) if len(sys.argv)>2 else R/'Assets/Equipment/Weapons/LB6/Levels'; O=Path(sys.argv[1]) if len(sys.argv)>1 else H0.parent
sys.path[:0]=[str(R/'.agents/skills/pryors-weapons/scripts')]
import skin_uv
src=(R/'output/weapon-skins/pryors-bundle/extend.py').read_text(encoding='utf-8')
ns={'np':np,'Image':Image,'ROOT':R,'cv':cv2}
exec(src[src.index('def sample('):src.index('def extend(')],ns)   # the approved recipe, read as it is
recipe=json.loads((R/'output/weapon-skins/pryors-bundle/LB6/recipe.json').read_text())
p=json.load(open(L/'skin.json')); pos,side,group=skin_uv.places(p); on=side>=0; q=pos[on]*100; s=side[on]; g=group[on]; names=list(skin_uv.SIDES)
box=np.array(list(p['box'].values()))*100; lo,hi=box[g,0],box[g,1]; half=(hi[:,1]-lo[:,1])/2; mid=(hi[:,1]+lo[:,1])/2; edge=half-np.abs(q[:,1]-mid)
I=lambda n:s==names.index(n); P=lambda n:g==list(p['box']).index(n); x,y,z=q.T; t=q.copy()
flat=~(I('left')|I('right')); LEFT=I('left')|(flat&(y<0))
# cover and mouth: the wall of the gun carries on over them and turns over their edges
t[I('top'),2]+=edge[I('top')]; t[I('bottom'),2]-=edge[I('bottom')]
for n,k in (('front',1),('back',-1)): m=I(n); t[m,0]+=k*edge[m]
t[:,1]=np.where(LEFT,-1,1)
coat,ink=ns['paint'](t.astype('f4'),recipe)
C=P('cover'); u=.5+np.where(LEFT,1,-1)*(t[:,0]-recipe['wall'][0])/recipe['wall'][2]; v=.5+(recipe['wall'][1]-t[:,2])/recipe['wall'][3]
for k,m in (('left',C&LEFT),('right',C&~LEFT)): coat[m]=ns['sample'](np.asarray(Image.open(R/f'output/car-skins-study/mulligan-skins/fontes/side-{k}.png').convert('RGB')),u[m],v[m])   # same wall, without the tail of the ink runs, which reads as a barcode here
coat*=.93; cover=np.ones(len(q))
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
# heavy barrel: unrolled round the bore, broken wall at the gun and ink runs ahead. The two collars stay in steel, like the brake
B=P('barrel'); r0=1.68; v,h=np.clip((z-10.8085)/r0,-1,1),np.clip(np.abs(y)/r0,0,1)
fall=r0*np.where(I('top'),np.arcsin(h),np.where(I('bottom'),np.pi-np.arcsin(h),np.arccos(v)))
c=art('left',150+(x-42.)*50,30+fall*49); i=np.where(LEFT,runs(x,fall,77,(46.2,50.3),.85,.4,3.2,5),runs(x,fall,92,(45.8,50.),.85,.4,3.2,5)); coat[B]=(c+(INK-c)*i[:,None])[B]
cover[B&((x<42.2)|(x>52.9)|I('front')|I('back'))]=0
for n in ('bare','sights','pair'): cover[P(n)]=0          # muzzle, iron sights, steel block, lips and rounds: bare, as on the gun
sheet=np.full((1024,1024,4),40.); sheet[...,3]=0; sheet[on,:3]=coat; sheet[on,3]=cover*255
_,near=cv2.distanceTransformWithLabels((~on).astype('u1'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)   # the far mips must not pull in the empty sheet
where=np.zeros(near.max()+1,'i8'); where[near[on]]=np.flatnonzero(on); sheet=sheet.reshape(-1,4)[where[near]]
Image.fromarray(np.clip(sheet,0,255).astype('u1')[::-1]).save(O/'T_LB6_Parts_Skin.png')
# steel, enamel and olive polymer take paint; collars, bolts, rounds and openings stay bare. The edges are painted too, worn through only here and there
rng=np.random.default_rng(4)
def cloud(n,b):
    f=np.asarray(Image.fromarray((rng.random((n,n))*255).astype('u1')).resize((1024,1024),3).filter(ImageFilter.GaussianBlur(b)),'f4'); return f.argsort(axis=None).argsort().reshape(f.shape)/f.size
f,e=cloud(340,.8),cloud(40,4); m=np.zeros((1024,1024)); m[512:,:768]=1; m[:,768:896]=1          # row 0 at the top of the picture, as in Levels/paint.py
m*=1-.55*np.clip((f-.9975)*900,0,1); worn=1-.8*np.clip((e*.7+f*.3-.74)*9,0,1)
m[:512,384:480]=worn[:512,384:480]; m[:512,528:576]=m[600:1112,40:88].max()   # the wide round edges of the cover are painted whole: worn spots stretch into bars there
Image.fromarray((m*255).astype('u1')).save(O/'T_LB6_Parts_SkinMask.png'); print('PAINTED',on.mean().round(2))

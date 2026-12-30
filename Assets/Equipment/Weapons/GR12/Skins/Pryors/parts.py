"""PRYORS finish on the GR-12 level parts. python parts.py
 one sheet on the Skin map, and the mask of what takes paint on the map of the look. The drum is the approved one,
 on the sheet of the gun, and is not touched. The choke and the paddles are steel and stay bare."""
import sys,json,numpy as np,cv2
from pathlib import Path
from PIL import Image,ImageFilter
R=next(p for p in Path(__file__).resolve().parents if (p/'Pryors.uproject').is_file()); O=Path(__file__).resolve().parent; L=R/'Assets/Equipment/Weapons/GR12/Levels'
sys.path[:0]=[str(R/'.agents/skills/pryors-weapons/scripts')]
import skin_uv
src=(R/'output/weapon-skins/pryors-bundle/extend.py').read_text(encoding='utf-8'); ns={'np':np,'Image':Image,'ROOT':R,'cv':cv2}
exec(src[src.index('def sample('):src.index('def extend(')],ns)   # the approved recipe, read as it is
recipe=json.loads((R/'output/weapon-skins/pryors-bundle/GR12/recipe.json').read_text())
p=json.load(open(L/'skin.json')); pos,side,group=skin_uv.places(p); on=side>=0; q=pos[on]*100; s=side[on]; g=group[on]; names=list(skin_uv.SIDES)
box=np.array(list(p['box'].values()))*100; lo,hi=box[g,0],box[g,1]; half=(hi[:,1]-lo[:,1])/2; mid=(hi[:,1]+lo[:,1])/2; edge=half-np.abs(q[:,1]-mid)
I=lambda n:s==names.index(n); t=q.copy()
t[I('top'),2]+=edge[I('top')]; t[I('bottom'),2]-=edge[I('bottom')]
for n,k in (('front',1),('back',-1)): m=I(n); t[m,0]+=k*(q[m,1]-lo[m,1]); t[m,1]=-1
t[I('left'),1]=-1; t[I('right'),1]=1
coat,ink=ns['paint'](t.astype('f4'),recipe); coat*=.93
ART=np.asarray(Image.open(R/'output/car-skins-study/mulligan-skins/fontes/side-left.png').convert('RGB'))
def art(x,y): return ns['sample'](ART,np.clip(x/1500,0,1),np.clip(y/500,0,1))      # places counted on a picture 1500 x 500
# The straight magazine: its four walls unrolled into one, from the middle of the front to the middle of the back, the same both
# ways round. At the well it is the paint of the gun; lower down the wall breaks and turns over the front corners.
B=g==list(p['box']).index('box'); C,S=np.cos(np.radians(8.6)),np.sin(np.radians(8.6)); W=2.72
d,u,y=q[:,0]*C+q[:,2]*S,-q[:,0]*S+q[:,2]*C,np.abs(q[:,1])
FB=I('front')|I('back'); TB=I('top')|I('bottom')
# the front and back charts are flat, so their height is taken on the wall itself
face=np.where(I('front'),21.75,13.95); 
for _ in range(4): uu=(q[:,2]-(face+.0052*np.maximum(0,2.2-u)**2)*S)/C; u=np.where(B&FB,uu,u)
bend=.0052*np.maximum(0,2.2-u)**2
round_=np.where(I('front'),y,np.where(I('back'),W+7.8+W-y,W+np.clip(21.75+bend-d,0,7.8)))
m=B&~TB; body=coat.copy(); down=-3.6-u
w=np.clip((down+1.)/1.7,0,1); w=(w*w*(3-2*w))[:,None]; c=art(104+round_*27+3*np.sin(down*1.7)*np.sign(q[:,1])*np.clip(2-y,0,1),22+down*37)*.95
coat[m]=(body*(1-w)+c*w)[m]; ink[m]=0
# every rib and the floor share the top and bottom charts: a worn tone on the steps, the wall on the floor
m=B&TB; step=(y>2.62)|(d>21.9+bend)|(d<13.8+bend)
coat[m]=(art(420+(d-14)*42,150+q[:,1]*39)*.95)[m]; m&=step
coat[m]=np.array([128,117,104.])*(.85+.3*np.random.default_rng(8).random(m.sum()))[:,None]
sheet=np.full((1024,1024,4),40.); sheet[...,3]=0; sheet[on,:3]=coat; sheet[on,3]=255
_,near=cv2.distanceTransformWithLabels((~on).astype('u1'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)   # the far mips must not pull in the empty sheet
where=np.zeros(near.max()+1,'i8'); where[near[on]]=np.flatnonzero(on); sheet=sheet.reshape(-1,4)[where[near]]
Image.fromarray(np.clip(sheet,0,255).astype('u1')[::-1]).save(O/'T_GR12_Parts_Skin.png')
# polymer and aluminium take paint; steel, openings and glass stay bare. The edges are painted too, worn through only here and there
rng=np.random.default_rng(4)
def cloud(n,b):
    f=np.asarray(Image.fromarray((rng.random((n,n))*255).astype('u1')).resize((1024,1024),3).filter(ImageFilter.GaussianBlur(b)),'f4'); return f.argsort(axis=None).argsort().reshape(f.shape)/f.size
e=cloud(40,4)
m=np.zeros((1024,1024)); m[:,:512]=1; m[512:,512:]=1   # row 0 at the top of the picture: aluminium is the lower right
m[:512,768:896]=1-.8*np.clip((e[:512,768:896]-.88)*9,0,1)
Image.fromarray((m*255).astype('u1')).save(O/'T_GR12_Parts_SkinMask.png'); print('PAINTED',on.mean().round(2))

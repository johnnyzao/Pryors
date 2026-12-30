"""PRYORS finish on the level parts of the R-880. python parts.py
 one sheet on the Skin map, and the mask of what takes paint on the map of the look. The approved sheets of the gun are not touched."""
import sys,json,numpy as np,cv2
from pathlib import Path
from PIL import Image,ImageFilter
O=Path(__file__).resolve().parent; R=next(p for p in O.parents if (p/'Pryors.uproject').is_file()); L=R/'Assets/Equipment/Weapons/R880/Levels'
sys.path[:0]=[str(R/'.agents/skills/pryors-weapons/scripts')]
import skin_uv
p=json.load(open(L/'skin.json')); pos,side,group=skin_uv.places(p); on=side>=0; q=pos[on]*100; s=side[on]; g=group[on]; names=list(skin_uv.SIDES); parts=list(p['box'])
x,y,z=q.T; I=lambda n:s==names.index(n); IS=lambda n:g==parts.index(n)
ART=np.asarray(Image.open(R/'output/car-skins-study/mulligan-skins/fontes/side-left.png').convert('RGB'))   # the wall of the approved finish
def art(X,Y): # places counted on a picture 1500 x 500
    c=np.column_stack((np.clip(X/1500,0,1)*(ART.shape[1]-1),np.clip(Y/500,0,1)*(ART.shape[0]-1))).astype('f4'); c=np.pad(c,((0,-len(X)%1024),(0,0))).reshape(-1,1024,2)
    return cv2.remap(ART,c,None,cv2.INTER_LINEAR).reshape(-1,3)[:len(X)].astype('f4')*.94
def runs(x,down,seed,origins,spread,depth,long,count=6):
    """ink over the edge down=0 and its runs: the same drawing as on the gun, in centimetres"""
    r=np.random.default_rng(seed); k=np.clip((depth+.22*np.sin(x*2.3+seed)+.12*np.sin(x*5.1)-down)*16+.5,0,1)*(np.min([abs(x-o) for o in origins],0)<spread+.25)
    for o in origins:
        for j in range(count):
            c=o+r.uniform(-spread,spread); w=r.uniform(.06,.2); e=depth+r.uniform(.4,1)*long; dx=x-c+.03*np.sin(2.1*down+j)
            k=np.maximum(k,np.clip((w-np.hypot(dx,np.maximum(down-e,0)))*24+.5,0,1)); k=np.maximum(k,np.clip((w*1.12-np.hypot(dx,down-e))*22+.5,0,1))
    return k
coat=np.zeros((len(q),3)); ink=np.zeros(len(q)); cover=np.zeros(len(q))
# the cluster, unrolled round its axle. The hole of the fore-end goes on behind it, on the left, and closes into plaster to the front.
RAD,CZ,X0,X1=3.28,-2.17,53.,66.4; C=IS('cluster'); h=z-CZ; ends=I('front')|I('back')
a=np.where(I('left'),np.pi-np.arcsin(np.clip(h/RAD,-1,1)),np.where(I('right'),np.arcsin(np.clip(h/RAD,-1,1)),np.where(I('top'),np.arccos(np.clip(y/RAD,-1,1)),-np.arccos(np.clip(y/RAD,-1,1)))))
a=np.where(ends,np.arctan2(h,y),a); rad=np.hypot(h,y); u=np.abs(np.arctan2(np.sin(a-np.pi),np.cos(a-np.pi)))/np.pi   # 0 on the left side, 1 on the right
up=RAD*np.arcsin(np.clip(np.sin(a),-1,1)); shift=170*u*u*(3-2*u)
X=108+(x-X0)*28+shift; X=np.where(I('back'),108+shift-(RAD-rad)*24,X)
coat[C]=art(X,215-up*31)[C]; m=C&I('front'); coat[m]=art(600+y*31,215-h*31)[m]
# the ink runs down the upper tube only, measured on its own round side, so it does not break up between the tubes
b=np.where(I('top'),np.arccos(np.clip(np.abs(y)/1.22,0,1)),np.arcsin(np.clip((h-1.8)/1.22,-1,1))); m=C&((I('top')&(np.abs(y)<1.24))|((I('left')|I('right'))&(h>.86)))&(x>X0+1.6)&(x<X1-1.75)
ink[m]=runs(x[m],1.22*(np.pi/2-b[m]),71,(58.9,62.6),.95,.75,1.95,5)
# both plates look forward on one place of the sheet: a worn rim, right beside white and beside black
t=np.arctan2(h,y); m=C&ends&(rad>3.28*(1-.085*(1-np.cos(4*t)))-.17); coat[m]=np.array([112,101,89.])*(.8+.4*np.random.default_rng(8).random(m.sum()))[:,None]
cover[C]=1; cover[C&~I('top')&(z>1.14)]=0; cover[C&I('top')&(x>X1-1.62)&(x<X1-.28)&(np.abs(y)<1.95)]=0   # the band on the barrel stays in metal
# the sight: the same plaster, ink over the top of the frame
S=IS('optic'); coat[S]=art(330+(x-10.2)*34,np.where(I('top')|I('bottom'),150-y*34,330-(z-5.75)*48))[S]; m=S&(I('front')|I('back')); coat[m]=art(430+y*34,330-(z-5.75)*48)[m]
along=np.where(I('front')|I('back'),y+14.6,x); m=S&~I('top')&~I('bottom')&(z>7.75); ink[m]=runs(along[m],10.6-z[m],29,(14.6,),1.1,.34,1.9,5); m=S&I('top')&(x>13.6); ink[m]=1; cover[S]=1
m=C&ends&(np.hypot(np.abs(y)-1.8,h)<.97); coat[m]=[20,18,17]   # the ends of the windows; on the front plate the steel caps hide it
# the lips of the loading port: the plain wall of the receiver they stand on
M=IS('mouth'); coat[M]=art(620+(x-14)*30,np.where(I('top')|I('bottom'),260+y*20,300-(z+1.5)*30))[M]; cover[M]=1
coat+=(np.array([22,19,17.])-coat)*ink[:,None]
sheet=np.full((1024,1024,4),40.); sheet[...,3]=0; sheet[on,:3]=coat; sheet[on,3]=cover*255; ok=on.copy(); ok[on]=cover>0
_,near=cv2.distanceTransformWithLabels((~ok).astype('u1'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)   # the far mips must not pull in the empty sheet
where=np.zeros(near.max()+1,'i8'); where[near[ok]]=np.flatnonzero(ok); alpha=sheet[...,3].copy(); fill=sheet.reshape(-1,4)[where[near]]; fill[on,3]=alpha[on]
Image.fromarray(np.clip(fill,0,255).astype('u1')[::-1]).save(O/'T_R880_Parts_Skin.png')
# gunmetal, aluminium and the loading port take paint; steel, brass, shell, openings and the dot stay bare. The edges are painted too, worn through only here and there
rng=np.random.default_rng(4)
def cloud(n,b):
    f=np.asarray(Image.fromarray((rng.random((n,n))*255).astype('u1')).resize((1024,1024),3).filter(ImageFilter.GaussianBlur(b)),'f4'); return f.argsort(axis=None).argsort().reshape(f.shape)/f.size
f,e=cloud(340,.8),cloud(40,4); m=np.zeros((1024,1024)); m[:,:512]=1; m[512:,512:]=1   # row 0 at the top: the upper left is only the loading port
m*=1-.55*np.clip((f-.9975)*900,0,1); m[:512,768:896]=1-.8*np.clip((e[:512,768:896]*.7+f[:512,768:896]*.3-.74)*9,0,1)
Image.fromarray((m*255).astype('u1')).save(O/'T_R880_Parts_SkinMask.png'); print('PAINTED',parts,cover.mean().round(2))

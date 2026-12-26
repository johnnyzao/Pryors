"""One simple skin over the finished base, to prove the zones, the seams and that nothing is mirrored.
python skin.py <weapon folder> <logo with transparent ground> : writes textures/T_<W>_TestSkin.png and _TestSkinORM.png. Only colour and ORM change; relief stays."""
import numpy as np,cv2,sys,os
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import sheet
from textures import ZONES,noise,ss,bleed
W,word=sys.argv[1:3];sys.path.insert(0,os.path.abspath(W));from paint import SKIN;T=f'{W}/textures/T_{os.path.basename(os.path.abspath(W))}_';S=2048
rd=lambda n:cv2.imread(T+n+'.png')[::-1,:,::-1].astype('f4')/255
base,orm,mask=rd('BaseColor'),rd('ORM'),rd('Mask');z=cv2.imread(T+'Zones.png')[::-1,:,::-1];s=sheet.read(W,S);m=s['id']>=0;P,N=s['pos'],s['nor'];x,y,h=[P[...,i] for i in range(3)]
zone=lambda n:(z==ZONES[n]).all(-1)&m
hexa=lambda q:np.array([int(q[i:i+2],16) for i in(0,2,4)],'f4')/255
sand,rust,dark,cream=map(hexa,('A58E68','B4481F','24282B','E4D9BF'));col=base.copy();paint=np.zeros((S,S),bool)
for n,c in dict(body=sand,handguard=sand,stock=sand,mag=rust,grip=dark,**{k:hexa(v) for k,v in SKIN.get('colours',{}).items()}).items():q=zone(n);col[q]=c;paint|=q
names=np.array(s['names']+['']);ch=list(s['j']['charts'].values());rubber=np.array([c['mat']=='rubber' for c in ch]+[True])[s['id']];paint&=~rubber
from paint import GREY
coat=np.isin(s['id'],[i for i,n in enumerate(s['names']) if n.split('/')[0] in GREY])
paint &= coat | (orm[...,2]<=.8) | (mask[...,0]>=.2)   # 'metal': the zone itself is bare steel, such as a steel pistol
part=SKIN['part'] if isinstance(SKIN['part'],tuple) else (SKIN['part'],);col[~paint]=base[~paint]
t=x+.55*h;band=np.zeros((S,S),'f4')          # slanted bands cross three zones without a break
for a,w,c in SKIN['bands']:
    c=dict(rust=rust,cream=cream)[c]
    q=(np.abs(t-a)<w/2)&paint&~zone('mag')&~zone('grip');col[q]=c
im=np.asarray(Image.open(word).convert('RGBA').crop(Image.open(word).getchannel('A').getbbox()).resize((256,106),Image.LANCZOS)).astype('f4')/255;L=im[...,3];rgb=im[...,:3]*L[...,None];asp=L.shape[0]/L.shape[1]
side=np.isin(s['id'],[i for i,n in enumerate(s['names']) if n.split('/')[0] in part])&(np.abs(N[...,1])>.42);(lx,lz,lw),(rx,rz,rw)=SKIN['left'],SKIN['right'];Wd=np.where(y<0,lw,rw)
u=np.where(y<0,x-lx,rx-x)/Wd;v=np.where(y<0,lz-h,rz-h)/(Wd*asp);rm=lambda i:cv2.remap(i,(u*L.shape[1]).astype('f4'),(v*L.shape[0]).astype('f4'),cv2.INTER_AREA);k=(side*paint).astype('f4');wd=rm(L)*k;col=col*(1-wd[...,None])+rm(rgb)*k[...,None]
g=1+.05*np.clip(noise(P,5,9),-2,2)+.03*noise(P,.5,8);col=np.where(paint[...,None],col*g[...,None],col)
wear,dirt=mask[...,0]*paint,mask[...,1]*paint;w=ss(.12,.45,wear)[...,None];col=col*(1-w)+np.array((.47,.47,.48))*w;col=col*(1-.35*dirt[...,None])
o=orm.copy();o[...,1]=np.where(paint,(.52+.05*noise(P,1.2,5))*(1-w[...,0])+.38*w[...,0]+.12*dirt,o[...,1]);o[...,2]=np.where(paint,w[...,0],o[...,2])
full=m|(orm[...,1]>.93)   # holes keep their dark paint
for n,a in(('TestSkin',np.where(m[...,None],col,base)),('TestSkinORM',o)):cv2.imwrite(T+n+'.png',(np.clip(bleed(a,full),0,1)[::-1,:,::-1]*255+.5).astype('u1'))
print('skin done')

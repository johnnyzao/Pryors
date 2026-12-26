"""Cuts the painted pieces out of the magenta and packs them in one sheet. python atlas.py  ->  out/atlas.png, out/atlas.json, out/look.jpg"""
import json,sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd
H=Path(__file__).parent;O=H/'out';O.mkdir(exist_ok=True);W,T,PAD=2048,2048,8
def cut(p):
    a=np.asarray(Image.open(p).convert('RGB'),np.float32);r,g,b=a[...,0],a[...,1],a[...,2]
    m=np.minimum(r,b)-g;al=1-np.clip((m-26)/110,0,1);al=np.where(al<.06,0,al)
    spill=np.clip(m,0,None);r=r-spill*1.05;b=b-spill*1.25                    # no pink on the cut edge or between leaves
    return np.dstack([r,g,b,al*255]).clip(0,255)
def box(a,t=.5):
    m=a[...,3]>255*t;y=np.where(m.any(1))[0];x=np.where(m.any(0))[0];return a[y[0]:y[-1]+1,x[0]:x[-1]+1]
def parts(a,n):
    """The separate groups of a card picture, in reading order."""
    m=nd.binary_dilation(a[...,3]>60,iterations=9);l,k=nd.label(m);q=[]
    for i,s in enumerate(nd.find_objects(l)):
        c=(l[s]==i+1);z=a[s].copy();z[...,3]*=c
        if (z[...,3]>128).sum()>2500:q.append((s[0].start,s[1].start,box(z)))
    q.sort(key=lambda v:-v[2].shape[0]*v[2].shape[1]);q=q[:n];mid=a.shape[0]/2
    q.sort(key=lambda v:(v[0]+v[2].shape[0]/2>mid,v[1]));return [v[2] for v in q]
def sink(a,e=.33,k=.60):
    """A hill whose two ends go down into the ground."""
    h,w=a.shape[:2];x=np.arange(w)/(w-1);t=np.minimum(x,1-x)/e;t=np.clip(t,0,1);drop=((1-t*t*(3-2*t))*h*k).astype(int);o=np.zeros_like(a)
    for i in range(w):
        if drop[i]<h:o[drop[i]:,i]=a[:h-drop[i],i]
    return o
def size(a,w=None,h=None):
    k=w/a.shape[1] if w else h/a.shape[0];s=(max(1,round(a.shape[1]*k)),max(1,round(a.shape[0]*k)));p=a.copy();p[...,:3]*=p[...,3:]/255
    c=np.dstack([np.asarray(Image.fromarray(p[...,i]).resize(s,Image.LANCZOS)) for i in range(4)]);al=c[...,3:].clip(0,255);c[...,:3]=np.where(al>2,c[...,:3]/np.maximum(al/255,.01),0);c[...,3:]=al;return c.clip(0,255)
def bleed(a):
    """Colour under the clear parts, so small copies keep their edges."""
    i=nd.distance_transform_edt(a[...,3]<200,return_distances=False,return_indices=True);o=a.copy();o[...,:3]=a[...,:3][i[0],i[1]];return o
if __name__=='__main__':
    P={}
    for n in('hill_porto','hill_gaia','hill_farm','hill_wood'):P[n]=size(sink(box(cut(H/f'img/{n}.png')),*((.10,.50) if n in('hill_porto','hill_gaia') else (.33,.60))),w=940)
    P['bridge']=size(box(cut(H/'img/bridge.png')),w=800);r=box(cut(H/'img/ridge.png'));P['ridge']=size(r[:,8:-8],w=1100)
    for f,names,h in(('trees',('pines','pine','gums','oaks','broom','cypress'),285),('roofs',('farm','homes','barn','chapel','tank','pole'),225)):
        q=parts(cut(H/f'img/{f}.png'),6);assert len(q)==6,(f,len(q))
        k=h/max(a.shape[0] for a in q)
        for n,a in zip(names,q):P[n]=size(a,h=max(8,round(a.shape[0]*k)))
    for n in('gums','oaks','broom','cypress','pines','pine'):        # leaves painted against pink come out a little pink
        a=P[n];g=a[...,1];a[...,0]=np.where(a[...,0]>g*1.02,g*1.02+(a[...,0]-g*1.02)*.35,a[...,0]);a[...,2]=np.where(a[...,2]>g*.82,g*.82+(a[...,2]-g*.82)*.3,a[...,2])
    for n in('farm','homes','barn','chapel','tank','pole'):          # and the bushes beside the houses
        a=P[n];r,g,b=(a[...,i].copy() for i in range(3));pink=(b>g*.86)&(r>g*1.08);a[...,0]=np.where(pink,g*1.0+(r-g)*.25,r);a[...,2]=np.where(pink,g*.72,b)
    a=P['pole'];h,w=a.shape[:2];top=np.where(a[:h//4,:,3].max(0)>128)[0];mid=(top[0]+top[-1])/2;x=np.abs(np.arange(w)-mid);a[int(h*.62):,x>h*.035,3]=0   # only the pole, without the bush
    P['pole']=a[:,max(0,top[0]-2):top[-1]+3]
    P['gums'][...,:3]*=np.array([.90,1.03,.78])
    S=np.zeros((T,W,4),np.float32);A={};x=y=row=0
    for n in sorted(P,key=lambda n:-P[n].shape[0]):
        a=bleed(P[n]);h,w=a.shape[:2]
        if x+w+2*PAD>W:x=0;y+=row;row=0
        assert y+h+2*PAD<=T,(n,y,h);e=np.pad(a,((PAD,PAD),(PAD,PAD),(0,0)),mode='edge')
        if n not in('ridge','bridge') and not n.startswith('hill'):e[:PAD,:,3]=e[:,:PAD,3]=e[:,-PAD:,3]=0
        e[:PAD,:,3]=0;S[y:y+h+2*PAD,x:x+w+2*PAD]=e;A[n]=dict(u0=(x+PAD)/W,u1=(x+PAD+w)/W,v0=(y+PAD)/T,v1=(y+PAD+h)/T,ratio=w/h,px=[w,h]);x+=w+2*PAD;row=max(row,h+2*PAD)
    print('rows used',y+row,'of',T);Image.fromarray(S.astype(np.uint8)).save(O/'atlas.png');json.dump(A,open(O/'atlas.json','w'),indent=1)
    b=Image.new('RGBA',(W,T),(178,200,212,255));b.alpha_composite(Image.fromarray(S.astype(np.uint8)));b.convert('RGB').resize((1024,1024)).save(O/'look.jpg',quality=88)

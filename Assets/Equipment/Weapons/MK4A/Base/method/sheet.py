"""Reads the clean mesh into pictures of the sheet: which chart, zone, material, position and normal is at each pixel."""
import numpy as np,json
def tri_pixels(t,S):
    lo=np.maximum(np.floor(t.min(0)-.5).astype(int),0);hi=np.minimum(np.ceil(t.max(0)+.5).astype(int),S-1)
    if (hi<lo).any():return None
    x,y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));a,b,c=t;d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    if abs(d)<1e-6:return None
    px,py=x+.5,y+.5;u=((px-a[0])*(c[1]-a[1])-(py-a[1])*(c[0]-a[0]))/d;v=((b[0]-a[0])*(py-a[1])-(b[1]-a[1])*(px-a[0]))/d
    m=(u>=-1e-4)&(v>=-1e-4)&(u+v<=1.0001);return x[m],y[m],np.stack([1-u-v,u,v],-1)[m]
def read(W,S,attrs=True):
    d=np.load(W+'/levels.npz');j=json.load(open(W+'/uv.json'));names=list(j['charts']);num={n:i for i,n in enumerate(names)}
    ch=np.array([num[c] for c in j['chart0']]);I=-np.ones((S,S),'i4');PO=np.zeros((S,S,3),'f4');NO=np.zeros((S,S,3),'f4')
    for t,c,p,n in zip(d['uv0']*S,ch,d['p0'],d['n0']):
        r=tri_pixels(t,S)
        if r is None:continue
        x,y,w=r;I[y,x]=c
        if attrs:PO[y,x]=w@p;NO[y,x]=w@n
    return dict(d=d,j=j,names=names,num=num,id=I,pos=PO,nor=NO)
def edges(s,S,px,deg=30,width=.045):
    """picture of the outer (convex) edges of the clean mesh, drawn on both sides of each edge: where paint goes first"""
    import cv2
    d=s['d'];p,uv,part=d['p0'],d['uv0'],d['part0'];g=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);g/=np.maximum(np.linalg.norm(g,axis=1),1e-9)[:,None];E={}
    k=np.round(p*500).astype(int)
    for t in range(len(p)):
        for i in range(3):
            a,b=tuple(k[t,i]),tuple(k[t,(i+1)%3]);E.setdefault((part[t],*sorted((a,b))),[]).append((t,i))
    M=np.zeros((S,S),'f4');c=np.cos(np.radians(deg));cs=p.mean(1)
    for v in E.values():
        if len(v)!=2:continue
        (t,i),(u,j)=v;q=g[t]@g[u]
        if q>c or (cs[u]-cs[t])@g[t]>-1e-6:continue
        for t,i in v:cv2.line(M,*[tuple(int(x) for x in np.round((uv[t,h%3]*S-.5)*16)) for h in(i,i+1)],float(min(1,.55+(c-q)*.6)),max(1,round(width*px)),cv2.LINE_8,4)
    return M

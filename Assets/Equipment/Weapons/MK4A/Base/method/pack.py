"""Places the charts on the sheet by their real shape, each near the corner given to its zone."""
import numpy as np
def raster(tri,shape):
    m=np.zeros(shape,bool)
    for a,b,c in tri:
        lo=np.floor(np.minimum(np.minimum(a,b),c)).astype(int);hi=np.ceil(np.maximum(np.maximum(a,b),c)).astype(int)
        lo=np.maximum(lo,0);hi=np.minimum(hi,[shape[1]-1,shape[0]-1])
        x,y=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5)
        d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        for p,q in((a,b),(b,c),(c,a)):   # strips thinner than a pixel still take their place
            t=np.linspace(0,1,int(np.abs(q-p).max()*2)+2)[:,None];e=np.floor(p+(q-p)*t).astype(int);e=np.clip(e,0,[shape[1]-1,shape[0]-1]);m[e[:,1],e[:,0]]=True
        if abs(d)<1e-9:continue
        u=((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/d;v=((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/d;e=.6/max(np.sqrt(abs(d)),1)
        m[lo[1]:hi[1]+1,lo[0]:hi[0]+1]|=(u>=-e)&(v>=-e)&(u+v<=1+e)
    return m
def fill(m):
    """closes the holes of a chart: the lighter levels cover them, so nothing else may be placed there"""
    o=np.zeros((m.shape[0]+2,m.shape[1]+2),bool);o[0]=True;f=np.pad(~m,1,constant_values=True)
    while True:
        q=grow(o,1)&f
        if (q==o).all():return ~q[1:-1,1:-1]
        o=q
def grow(m,k):
    for _ in range(k):
        q=m.copy();q[1:]|=m[:-1];q[:-1]|=m[1:];q[:,1:]|=m[:,:-1];q[:,:-1]|=m[:,1:];m=q
    return m
def attempt(charts,order,scale,G,anchors,pad):
    used=np.zeros((G,G),bool);used[:pad]=used[-pad:]=True;used[:,:pad]=used[:,-pad:]=True;place={}
    yy,xx=np.mgrid[0:G,0:G]/G
    for k in order:
        c=charts[k];best=None;sc=scale*c['w']
        fu=np.fft.rfft2(used.astype('f4'),(2*G,2*G))
        for rot in(0,1):
            t=c['tri']-c['lo'];s=c['hi']-c['lo']
            if rot:t=np.stack([s[1]-t[...,1],t[...,0]],-1);s=s[::-1]
            wh=np.ceil(s*sc).astype(int)+2*pad+1
            if wh.max()>=G:continue
            m=grow(fill(raster(t*sc+pad,(wh[1],wh[0]))),pad)
            r=np.fft.irfft2(fu*np.conj(np.fft.rfft2(m.astype('f4'),(2*G,2*G))),(2*G,2*G))[:G-wh[1]+1,:G-wh[0]+1]
            ok=r<.5
            if not ok.any():continue
            a=anchors[c['zone']];d=np.hypot(xx[:ok.shape[0],:ok.shape[1]]+wh[0]/2/G-a[0],yy[:ok.shape[0],:ok.shape[1]]+wh[1]/2/G-a[1]);d[~ok]=9
            i=np.unravel_index(d.argmin(),d.shape)
            if best is None or d[i]<best[0]:best=(d[i],i,rot,m,sc)
        if best is None:return None,k
        _,(y,x),rot,m,sc=best;used[y:y+m.shape[0],x:x+m.shape[1]]|=m;place[k]=(x+pad,y+pad,rot,sc)
    return place,used.mean()
def pack(charts,anchors,G=512,pad=2,lo=3.,hi=14.,steps=7):
    order=sorted(charts,key=lambda k:-np.prod((charts[k]['hi']-charts[k]['lo'])+.4)*charts[k]['w']**2);best=None
    for _ in range(steps):
        s=(lo+hi)/2;p,u=attempt(charts,order,s,G,anchors,pad)
        if p:best=(p,s,u);lo=s
        else:hi=s
        print('pack',round(s,2),'px/cm on',G,'ok' if p else 'no room for '+u,flush=True)
    return best
def apply(uv,c,pl,G):
    x,y,rot,sc=pl;t=np.clip(uv,c['lo'],c['hi'])-c['lo'];s=c['hi']-c['lo']
    if rot:t=np.stack([s[1]-t[...,1],t[...,0]],-1)
    return (t*sc+(x,y))/G

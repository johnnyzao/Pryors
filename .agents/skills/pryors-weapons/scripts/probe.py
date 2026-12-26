"""Reads rings of points from the HD, so a clean section lies exactly on the approved shape."""
import numpy as np
class Probe:
    def __init__(s,*files):
        V=[];T=[];n=0
        for f in files:
            z=np.load(f);V.append(z['v']);T.append(z['t']+n);n+=len(z['v'])
        s.v=np.concatenate(V).astype(float);s.t=np.concatenate(T)
    def cut(s,o,nrm):
        """segments (k,2,3) of the plane through o"""
        d=(s.v-o)@np.asarray(nrm,float);S=d[s.t]>0;q=S.any(1)&~S.all(1);t=s.t[q];r=[]
        for i in range(3):
            a,b=t[:,i],t[:,(i+1)%3];m=(d[a]>0)!=(d[b]>0);w=(d[a]/(d[a]-d[b]+1e-15))[:,None]
            r.append(np.where(m[:,None],s.v[a]+(s.v[b]-s.v[a])*w,np.nan))
        r=np.stack(r,1);i=np.argsort(np.isnan(r[:,:,0]),1,kind='stable')[:,:2];return r[np.arange(len(t))[:,None],i]
    def ring(s,o,eu,ev,ang,clip=None,sym=True,far=False):
        """First hit of rays from o at the angles (degrees) in the plane eu,ev. eu is across the weapon: sym averages both sides."""
        o,eu,ev=[np.asarray(x,float) for x in(o,eu,ev)];g=s.cut(o,np.cross(eu,ev))-o;a=np.stack([g@eu,g@ev],-1)
        def hit(t):
            c,q=np.cos(t),np.sin(t);y=a[...,1]*c-a[...,0]*q;x=a[...,0]*c+a[...,1]*q
            m=(y[:,0]>0)!=(y[:,1]>0);w=y[m,0]/(y[m,0]-y[m,1]);r=x[m,0]+(x[m,1]-x[m,0])*w;r=r[r>.02]
            return (r.max() if far else r.min()) if len(r) else np.nan
        R=[]
        for t in np.radians(ang):
            r=hit(t)
            if sym:r=np.nanmean([r,hit(np.pi-t)])
            p=np.array([r*np.cos(t),r*np.sin(t)]);p=clip(*p) if clip else p;R.append(o+p[0]*eu+p[1]*ev)
        return R

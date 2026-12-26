"""Depth pictures of the HD on six sides, to measure. python depth.py <src folder> <px per cm> body.npz mag.npz
D[view][row,col] = outermost coordinate on that axis (nan = nothing). Grid origin in 'o'."""
import numpy as np,sys
def splat(P,ax,sign,o,shape,k):
    u,w={0:(1,2),1:(0,2),2:(0,1)}[ax]
    i=((P[:,w]-o[w])*k).astype(int);j=((P[:,u]-o[u])*k).astype(int)
    d=np.full(shape,-np.inf,'f4');np.maximum.at(d,(i,j),P[:,ax]*sign);d[np.isinf(d)]=np.nan
    return d*sign
if __name__=='__main__':
    F,k=sys.argv[1],float(sys.argv[2]);P=[]
    for f in sys.argv[3:]:
        z=np.load(F+'/'+f);v,t=z['v'],z['t'];a,b,c=v[t[:,0]],v[t[:,1]],v[t[:,2]]
        P+=[v,(a+b)/2,(b+c)/2,(a+c)/2,(a+b+c)/3]
    P=np.concatenate(P);o=P.min(0)-.2;hi=P.max(0)+.2;n=((hi-o)*k).astype(int)+1
    r={'o':o,'k':k}
    for ax,(u,w) in {0:(1,2),1:(0,2),2:(0,1)}.items():
        for s in(-1,1): r['xyz'[ax]+('-' if s<0 else '+')]=splat(P,ax,s,o,(n[w],n[u]),k)
    np.savez(F+'/depth.npz',**r);print({a:getattr(b,'shape',b) for a,b in r.items()})

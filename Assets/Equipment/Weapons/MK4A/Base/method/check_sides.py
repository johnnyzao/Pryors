"""python check_sides.py <weapon folder>: is every part facing the same way as the HD? Finds pieces turned inside out, which agree with their own normals and pass every other check."""
import numpy as np,json,sys,glob
from scipy.spatial import cKDTree
W=sys.argv[1];V=[];N=[]
for f in glob.glob(W+'/src/SM_*_*.npz'):z=np.load(f);V.append(z['v']);N.append(z['n'])
V,N=np.concatenate(V),np.concatenate(N);T=cKDTree(V);d=np.load(W+'/levels.npz');j=json.load(open(W+'/uv.json'));bad=0
for L in range(4):
    p=d[f'p{L}'];g=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);a=np.linalg.norm(g,axis=1);g/=a[:,None];c=p.mean(1);D,i=T.query(c,k=6,distance_upper_bound=.25);ok=np.isfinite(D);s=np.where(ok,(N[np.where(ok,i,0)]*g[:,None]).sum(-1),0).mean(1);r=[]
    for k,n in enumerate(j['names']):
        q=(d[f'part{L}']==k)&ok.any(1)&(a>1e-3)
        if q.sum()<2:continue
        w=(s[q]*a[q]).sum()/a[q].sum()
        if w<-.05:r.append((n,round(float(w),2),int(q.sum())))
    print(f'L{L} parts facing inwards:',r or 'none')

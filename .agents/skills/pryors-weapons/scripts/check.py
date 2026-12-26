"""python check.py <weapon folder>: UV overlap, faces against their normals, and what is where"""
import numpy as np,json,cv2,sys
W=sys.argv[1];d=np.load(W+'/levels.npz');j=json.load(open(W+'/uv.json'));S=2048
uv=d['uv0'];ch=np.array(j['chart0']);n,ix=np.unique(ch,return_inverse=True);ow=-np.ones((S,S),int);ov={}
for i,nm in enumerate(n):
    m=np.zeros((S,S),'u1')
    for t in uv[ix==i]*S:cv2.fillConvexPoly(m,np.round(t*16-8).astype('i4'),1,shift=4)
    e=cv2.erode(m,np.ones((3,3)));m=e if e.any() else m;h=(m>0)&(ow>=0)
    if h.sum():ov[nm]=(int(h.sum()),n[ow[h][0]])
    ow[m>0]=i
print('UV charts over each other:',ov or 'none','| range',uv.min().round(4),uv.max().round(4))
# the same chart drawn twice by different parts is allowed only for small repeated pieces
use={}
for c,p in zip(ch,d['part0']):use.setdefault(c,set()).add(j['names'][p])
print('shared charts:',sorted({'+'.join(sorted(v)) for v in use.values() if len(v)>1}))
for L in range(4):
    p=d[f'p{L}'];q=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);l=np.linalg.norm(q,axis=1);f=q/l[:,None];N=d[f'n{L}'];dt=(f[:,None]*N).sum(-1);w=(dt<0).any(1)
    print(f'L{L}: {len(p)} tris, normals against the face: {int(w.sum())}, area {l[w].sum()/2:.4f} cm2',sorted({j["names"][k] for k in d[f"part{L}"][w]})[:20])
# lighter levels lose holes: under them the sheet must be free, so it can be painted dark
import sheet
s=sheet.read(W,1024,False);bad={}
# charts of a lighter level: same names, found by position on the sheet
for L in(1,2,3):
    own=0;wrong=0
    for t,c in zip(d[f'uv{L}']*1024,d[f'chart{L}']):
        r=sheet.tri_pixels(t,1024)
        if r is None:continue
        q=s['id'][r[1],r[0]];w=(q>=0)&(q!=s['num'][str(c)]);own+=len(q);wrong+=w.sum()
        if w.sum()>12:bad[str(c)]=bad.get(str(c),0)+int(w.sum())
    print(f'L{L} pixels over another chart: {wrong} of {own}')
print(bad)

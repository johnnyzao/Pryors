"""Short study. Input is the accepted thin mesh in cm, in the original grip frame."""
import numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent
# Start, end, amount removed. Cosine ramps keep the first two derivatives continuous.
zones=[(-29.46,-26.65,1.04),(-22.52,-21.58,.33),(-18.24,-14.66,1.78),(-13.34,-10.78,1.02),
       (37.7,42.22,1.06),(50.06,53.27,.30),(53.76,58.6,2.65),(59.46,61.57,1.45)]
def bands(level):
    rear=zones[:4]
    # The thread cover has no brake. Keep the 108 cm minimum even at LOD3.
    if level==0:return rear+[(65.6,76.45,.24)]
    # The long can already starts at 62.2. The brake variant has exposed barrel instead.
    if level==2:return zones
    return zones[:5]+[(65.6,76.45,4.40)]
def length(x,derivative=False,level=1):
    x=np.asarray(x,float)
    y=np.ones_like(x) if derivative else x.copy()
    for a,b,loss in bands(level):
        w=b-a;r=.13*w;rate=loss/(w-r)
        assert rate<1
        t=np.clip(x-a,0,w)
        u=np.minimum(t,w-t).clip(0,r)
        if derivative:y-=rate*(1-np.cos(np.pi*u/r))*.5
        else:
            ramp=.5*(u-r/np.pi*np.sin(np.pi*u/r))
            f=np.where(t<r,ramp,np.where(t>w-r,w-r-ramp,t-.5*r))
            y-=rate*f-loss*(b<0)
    return y
def warp(p,level=1):
    q=p.copy();q[...,0]=length(p[...,0],level=level);return q
def face(t):return np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
def flips(a,b):return np.where((face(a)*face(b)).sum(1)<=0)[0]
if __name__=='__main__' and 'bpy' not in __import__('sys').modules:
    d=np.load(H/'thin.npz')
    for l in range(4):
        p=d[f'p{l}'];q=warp(p);bad=flips(p,q)
        print(l,len(bad),d[f'chart{l}'][bad][:10],p[bad,: ,0][:10],q.reshape(-1,3).min(0),q.reshape(-1,3).max(0))


    import json
    result=json.loads((H/'result_short.json').read_text())
    protected={}
    for l in range(4):
        p=d[f'p{l}'];pt=d[f'part{l}']
        for lev in range(3):
            q=warp(p,lev)
            assert not len(flips(p,q))
            for i in np.unique(pt):
                if i in (0,2,3,7,15,41,55,60,65,67,69):continue
                xx=p[pt==i,:,0]
                drift=np.ptp(q[pt==i,:,0]-xx)
                name=d[f'chart{l}'][pt==i][0].split('/')[0]+str(i)
                # Plain plate on the folding bipod, attached to its shortened centre rod.
                if i==68:
                    result['bipodPlateLossCm']=max(result.get('bipodPlateLossCm',0),float(drift))
                    assert drift<.52
                    continue
                protected[name]=max(protected.get(name,0.),float(drift))
                assert drift<.0001 or (i in (56,61) and drift/np.ptp(xx)<.06),(i,l,lev,drift)
    for a,b in [(-10.72,37.65),(-26.2,-23.25),(-21.5,-18.3),(43.48,49.82),(62.2,88.02),(76.6,88.02)]:
        for i in range(3):
            if a==62.2 and i!=2:continue
            xx=np.linspace(a,b,500)
            assert np.ptp(length(xx,level=i)-xx)<1e-6
    result['maxLengthChangeByRigidPartCm']=protected
    result['contactCheck']={'magazineNeckClearancePerSideCm':result['staticGaps']['magazinePerSideAtNeck'],'boltTranslationCm':[9,9],'note':'Both bolt and complete magazine mating surfaces lie in the unchanged X interval, including full 9 cm retraction. No runtime tests.'}
    (H/'result_short.json').write_text(json.dumps(result,indent=2))
    print('Rigid pieces checked',len(protected))

"""The thin KA-47, approved on 31 December 2026: only positions change. Pure function of the point and of the part it belongs to (cm)."""
import numpy as np
CY=.09; K=.84
I=np.interp
def sy(x): return I(x,[-27.2,-23,-15,-9,-5,-4.2,22,26,38,40],[.64,.58,.55,.57,.63,.72,.72,.69,.69,.66])
def kz(x): return I(x,[-27.2,-22,-15,-8,-4.8],[.86,.85,.81,.81,K])
def zz(x,z,low): return np.where(z>2,2+kz(x)*(z-2),2+low*(z-2))
MAG=.87
def low(name,x):
    if name.startswith(('mag','stub')): return MAG
    if name.startswith(('grip','collar')): return .94
    if name.startswith(('guard','trigger','catch','nose')): return 1.
    return kz(x)
AXX={'barrel':(6.13,.66),'retainer':(6.2,.66),'gasring':(6.15,.66),'sightring':(6.1,.66),'muzzle':(6.1,.66),'bore':(6.1,.66),'borecap':(6.1,.66),'gas':(9.17,.68),'rod':(4.42,.7)}
AXY=('rivet','pin','axisR','axisL','knobR','leveraxis','handle','drum')
def isy(n): return n.startswith(AXY) and n!='handlefoot'
def warp(P,name,centre=None):
    """P: n,3; centre: middle of the part, for round pieces across the gun"""
    x,y,z=P.T; X=x.copy()
    if name in AXX:
        c,s=AXX[name]; c2=2+K*(c-2); return np.stack([X,CY+(y-CY)*s,c2+(z-c)*s],1)
    if isy(name):
        cx,_,cz=centre; k=.85; s=sy(cx); c2=zz(np.array(cx),np.array(cz),kz(cx)); return np.stack([cx+(x-cx)*k,CY+(y-CY)*s,c2+(z-cz)*k],1)
    s=sy(x) if not name.startswith(('mag','stub')) else np.full_like(x,.72)
    if name=='grip' or name=='collar': s=np.full_like(x,.84) if name=='grip' else np.full_like(x,.80)
    if name=='swivel': return np.stack([X,CY+(y-CY)*.75,(2+kz(-21.6)*(-3.9-2))+(z+3.9)*.85],1)
    return np.stack([X,CY+(y-CY)*s,zz(x,z,low(name,x))],1)
def normal(P,N,name,centre):
    e=1e-3; J=np.stack([(warp(P+e*d,name,centre)-warp(P-e*d,name,centre))/(2*e) for d in np.eye(3)],2)   # n,3,3 columns=d/dx_j
    q=np.linalg.solve(np.transpose(J,(0,2,1)),N[...,None])[...,0]; return q/np.linalg.norm(q,axis=1,keepdims=True)

"""Centimetres in the approved AWX grip frame."""
import numpy as np
K=.85
def transform(part,centre):
    sx,sy,sz=1.,.72,K
    cx,cy,cz=0.,.02,0.
    if part in ('handle','ball'):
        return np.ones(3),np.array([0.,0.,(K-1)*9.1])
    if part=='bolt': sy=K;cy=0.
    if part.startswith(('mount','mknob','mscrew','tube','glass','eyepiece','saddle','barrel','muzzle','brake','brk','can','collar','chamber','sleeve','bclamp')):
        sy=K
    if part.startswith(('button','stud','mknob','mscrew','bpin','roller','turret','wellpin')):
        sx=K
        cx=centre[0]
    if part=='turretT': sy=K
    if part in ('sleeveL','bclampL','sleeveR','bclampR'):
        cy=centre[1]
    scale=np.array([sx,sy,sz])
    return scale,np.array([cx*(1-sx),.02*(1-sy) if cy==.02 else (cy-.02)*(.72-sy)+.02*(1-sy) if cy else 0.,0.])
def warp(points,part,centre=None):
    s,b=transform(part,centre)
    return points*s+b
def normal(points,n,part,centre=None):
    q=n/transform(part,centre)[0]
    return q/np.linalg.norm(q,axis=-1,keepdims=True)

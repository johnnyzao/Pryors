"""LB-6 in centimetres. Equal transverse factors preserve every axial ring."""
import numpy as np
K=.855
def scale(part):
    if part.startswith(('sidePin','bandPin','hinge','dial','turret','bolt')):
        return np.full(3,K)
    return np.array([1.,.945 if part.startswith('grip') else K,K])
def warp(points,part,centre=None):
    s=scale(part)
    q=points*s
    if s[0]!=1: q[:,0]+=centre[0]*(1-K)
    return q
def normal(points,n,part,centre=None):
    q=n/scale(part)
    return q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1e-20)

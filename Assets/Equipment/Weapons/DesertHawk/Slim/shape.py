"""Desert Hawk, centimetres from the original grip pivot."""
import numpy as np
K = .89
def scale(part):
    return np.array([K if part.startswith(('pin','safeknob','stoppivot','screw')) else 1., K, K])

def warp(points,part,centre=None):
    s = scale(part)
    out = points*s
    if s[0]!=1:
        out[:,0] += centre[0]*(1-K)
    if part=='hidden':
        out[:,2] -= .1*K
    return out

def normal(points,normals,part,centre=None):
    n = normals/scale(part)
    return n/np.linalg.norm(n,axis=1,keepdims=True)

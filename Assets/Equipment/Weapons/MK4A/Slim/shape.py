"""MK4A local coordinates in centimetres. Keep the approved origin."""
import numpy as np
CY=-.05
K=.85
HANDLE=('handle','handlearms','handlelow','handlelowL','handleplate')
def scale(part):
    if part in ('barrel','buffer','peep','nut','delta','optic','silencer','brake','band') or part.startswith('hider'):
        return np.array([1,K,K])
    if part.startswith(('pin','sscrew','clampscrew','swivelpin','knob','bolt')):
        return np.array([K,.72,K])
    return np.array([1,.84 if part=='grip' else .72,K])
def warp(points,part,centre=None):
    s=scale(part)
    origin=np.array([centre[0] if s[0]!=1 else 0,CY,0])
    return origin+(points-origin)*s
def normal(points,n,part,centre=None):
    q=n/scale(part)
    return q/np.linalg.norm(q,axis=-1,keepdims=True)

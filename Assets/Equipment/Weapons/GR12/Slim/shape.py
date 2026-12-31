"""GR12 stage A. Coordinates in centimetres, origin in the palm."""
import numpy as np

K = .85
def affine(part, centre=None):
    s = np.array([1., .72, K])
    offset = np.zeros(3)
    if part in ('buffer','nut','barrel','barrelnut','nutlug','muzzle','bore','gastube','gasplug','gasbore','choke','optic','mag','drum','drumband','starrear','starfront','rib','hubcross','hubcap') or (part=='hub' and centre[0]>0):
        s[1] = K
    if part in ('mag','drum','drumband','starrear','starfront','rib','hubcross','hubcap') or (part=='hub' and centre[0]>0):
        s[0]=K
        offset[0]=18*(1-K)
    if part == 'grip': s[1] = .84
    if part.startswith(('rivet','takedown','pin','leverpin','sightscrew','fsscrew','guardbolt','rswheel','screw')) or (part=='hub' and centre[0]<0):
        s[0] = K
        offset[0] = centre[0]*(1-K)
    return s, offset

def warp(points,part,centre=None):
    s,t = affine(part,centre)
    return points*s+t

def normal(points,n,part,centre=None):
    q = n/affine(part,centre)[0]
    return q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1e-20)



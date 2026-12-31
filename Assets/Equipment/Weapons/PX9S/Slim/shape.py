import numpy as np
S=.90
pins={'pinA','pinB','stoppin','ringpin'}
def warp(points,part='',centre=None):
    q=points.copy()
    q[...,1:]*=S
    if part in pins:
        q[...,0]=centre[0]+S*(points[...,0]-centre[0])
    return q
def normal(points,n,part='',centre=None):
    q=n.astype(float).copy()
    if part not in pins:q[...,0]*=S
    return q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1e-20)

"""Centimetres, palm origin. Keep the two drum axes distinct."""
import numpy as np
K=.81
def scale(part):
    if part=='drum': return np.array([1,.72,1])
    if part.startswith('pin'): return np.array([1,K,1])
    if part in ('grip','fore'): return np.array([1,.84,K])
    return np.array([1,K,K])

def warp(points,part,centre=None):
    q=np.asarray(points)*scale(part)
    if part=='drum': q[...,2]+=(K-1)*5.72
    if part.startswith('pin'): q[...,2]+=(K-1)*centre[2]
    return q

def normal(points,n,part,centre=None):
    q=n/scale(part)
    return q/np.linalg.norm(q,axis=-1,keepdims=True)

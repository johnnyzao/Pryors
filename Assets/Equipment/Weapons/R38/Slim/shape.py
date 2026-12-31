"""Palm-local cm. Keep the cylinder circular and translate the barrel assembly as a unit."""
import numpy as np
SCALE=np.array([1.,.88,.88])

def warp(points,part=None,centre=None):
    v=np.asarray(points)*SCALE
    if part is None:
        part=np.min(np.asarray(points)[...,0])>10.7
    if isinstance(part,tuple):
        part,pins,z=part
        v[pins,2]+=.12*(points[pins,2]-z[pins])
    v[...,2]+=np.asarray(part)*.103*.88
    return v

def normal(normals,points=None,pins=None):
    v=np.asarray(normals)/SCALE
    if pins is not None:v[pins,2]*=.88
    return v/np.linalg.norm(v,axis=-1,keepdims=True)

def assembly(points,faces):
    parent=list(range(len(points)))
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    for a,b,c in faces.reshape(-1,3):
        parent[root(b)]=root(a)
        parent[root(c)]=root(a)
    ids=np.array([root(i) for i in range(len(points))])
    low=np.full(len(points),np.inf)
    np.minimum.at(low,ids,points[:,0])
    high=np.full((len(points),3),-np.inf)
    bottom=-high
    np.maximum.at(high,ids,points)
    np.minimum.at(bottom,ids,points)
    size=high[ids]-bottom[ids]
    center=(high[ids]+bottom[ids])/2
    pins=(size[:,0]>.12)&(size[:,0]<1.1)&(abs(size[:,0]-size[:,2])<.025)&(size[:,1]<.35)&(abs(center[:,1])>.55)
    return low[ids]>10.7,pins,center[:,2]

"""Centimetres in grip space. No longitudinal gradient within a part."""
import numpy as np
HEIGHT=.852
RADIAL=.745
CENTRES={'pin0':5.74,'pin1':3.84,'pin2':9.24,'cscrew':60.82,'swivel':-19.82,
         'optic12':12.,'optic14':14.1,'dial':11.9}
AXES={**dict.fromkeys(('barrel','ring','boreend','choke'),3.43),
      **dict.fromkeys(('fore','tube','cap','capend','collar','upper'),-.37),
      'side':-2.17,'lower':-3.97}
def factors(x):
    return np.full_like(x,.82,dtype=float),np.full_like(x,HEIGHT,dtype=float)

def coefficients(part):
    a=RADIAL if part in AXES or part in ('clamp','cscrew','stud','holder','bars','sight') else .82
    if part=="dot":a=HEIGHT
    b=RADIAL if part in AXES else HEIGHT
    c=HEIGHT if part in CENTRES else 1.
    return np.array([c,a,b]),np.array([CENTRES.get(part,0)*(1-c),0,AXES.get(part,0)*(HEIGHT-b)])
def affine(part):
    if part is None or isinstance(part,str):return coefficients(part)
    labels,ix=np.unique(part,return_inverse=True)
    table=np.array([coefficients(n) for n in labels])
    return table[ix,0],table[ix,1]
def warp(points,part=None,centre=None):
    scale,offset=affine(part)
    return points*scale+offset
def normal(points,normals,part=None,centre=None):
    q=normals/affine(part)[0]
    return q/np.linalg.norm(q,axis=-1,keepdims=True)

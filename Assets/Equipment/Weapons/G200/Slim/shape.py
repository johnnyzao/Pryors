"""G-200 local centimetres, palm origin. Equal transverse factors on the barrel."""
import numpy as np
def factors(part):
    round_pin=part.startswith(('socketUpper','socketLower','boss','lidStud','rearPin','archPin','cuffPin','postPin','hinge','bagRear','bagFront','leverPin'))
    wide=part.startswith(('grip','heel','pipe','tip','endcap','crown','shield','muzzle','plug','carry'))
    return np.array([.85 if round_pin else 1.,.85 if wide else .76,.85])
def warp(points,part,centre=None):
    anchor=np.array([centre[0] if centre is not None else 0.,0.,0.])
    return anchor+(points-anchor)*factors(part)
def normal(points,n,part,centre=None):
    q=n/factors(part)
    return q/np.linalg.norm(q,axis=-1,keepdims=True)

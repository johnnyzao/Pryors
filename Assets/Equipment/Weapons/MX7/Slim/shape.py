import numpy as np
# All dimensions in cm. Use one scale through the seat and drum.
def warp(P,part='',centre=None):
    x,y,z=P.T
    s=np.clip((z-1)/3,0,1)
    w=.84-.10*s*s*(3-2*s)
    h=.85*z
    h=np.where(z<0,.84*z,h)
    if part in ('bolt','selector','hinge','knob','knobbase','railscrew','sightscrew','clampscrew','button','buttonring','rearbar','frontbar'):
        x=centre[0]+.85*(x-centre[0])
        w=.84 if part.startswith('button') else .74
    if part.startswith(('can','crown','bore','pinch')) or part in ('mouth','barrel','gas','muzzle'):
        c=10.14 if part=='gas' else 6.5
        h=.85*c+.74*(z-c)
        w=.74
    return np.column_stack((x,y*w,h))
def normal(P,N,part='',centre=None):
    e=.0001
    J=np.stack([(warp(P+d*e,part,centre)-warp(P-d*e,part,centre))/(2*e) for d in np.eye(3)],1)
    n=np.linalg.solve(J,N[...,None])[...,0]
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)

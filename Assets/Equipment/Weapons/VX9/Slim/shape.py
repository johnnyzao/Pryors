import numpy as np
Y=.72
Z=.85
def affine(part,centre=None):
    s=[1,Y,Z]; t=[0,.07*(1-Y),0]
    if part=='hinge':s[0]=Y;t[0]=-2.7*(1-Y)
    if part=='grip':s[1]=.84;t[1]=.07*.16
    if part in ('barrel','cone','nut','can','face','faceback','bore','muzzle','peep'):
        z=17.7 if part=='peep' else 10.90 if part in ('can','face','faceback','bore') else 10.88
        s[2]=Y;t[2]=z*(Z-Y)
        if part=='muzzle':t[1]=.07
    if part.startswith(('pin','bolt','sknob','takedown','qd','pivot','dial')):
        s[0]=Z;t[0]=centre[0]*(1-Z)
    if part=='drum':
        a=np.radians(3);u=np.array([np.cos(a),0,np.sin(a)])
        M=.78*np.eye(3)+.22*np.outer(u,u)
        c=np.array([12.5,0,-7.7])
        return M,c*[1,Y,Z]+t-M@c
    return np.diag(s),np.array(t)
def warp(points,part,centre=None):
    M,t=affine(part,centre)
    return points@M.T+t
def normal(points,n,part,centre=None):
    q=n@np.linalg.inv(affine(part,centre)[0])
    return q/np.linalg.norm(q,axis=-1,keepdims=True)

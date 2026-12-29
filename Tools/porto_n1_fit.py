"""N1 geometry operations in Porto map metres. No editor dependencies."""
from math import hypot, atan2, degrees

CENTRE = (-262.86, 258.655)
FLOOR = 14.38
INDEX = 40
D = hypot(54.25,25.62)
U,V = -54.25/D,25.62/D
YAW = degrees(atan2(V,U))
CUTS = ((-29.995,29.995,-13.49,13.49),(-2.8,2.8,-16.4,-13.49))

def local(x,y,z):
    x,y = x-CENTRE[0],y-CENTRE[1]
    return U*x+V*y,V*x-U*y,z

def world(x,y,z):
    return CENTRE[0]+U*x+V*y,CENTRE[1]+V*x-U*y,z

def half(poly, axis, bound, sign):
    result = []
    for a,b in zip(poly,poly[1:]+poly[:1]):
        u,v = sign*(a[axis]-bound),sign*(b[axis]-bound)
        if u>=0:
            result.append(a)
        if u*v<0:
            result.append(tuple(i+(j-i)*u/(u-v) for i,j in zip(a,b)))
    return result

def outside(poly,rect):
    x1,x2,y1,y2 = rect
    for axis,bound,sign in ((0,x1,1),(0,x2,-1),(1,y1,1),(1,y2,-1)):
        if len(poly)<3:
            return
        piece = half(poly,axis,bound,-sign)
        if len(piece)>=3:
            yield piece
        poly = half(poly,axis,bound,sign)

def area(a,b,c):
    return ((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))*.5

def clip(triangle):
    """Preserve winding, Z and material batch. Call only for RiverGround0."""
    if all(x<-298 for x,y,z in triangle) or all(x>-227 for x,y,z in triangle) or all(y<229 for x,y,z in triangle) or all(y>289 for x,y,z in triangle):
        return triangle
    a,b,c = [local(*p) for p in triangle]
    pieces = [[a,b,c]]
    for rect in CUTS:
        pieces = [q for p in pieces for q in outside(p,rect)]
    result = []
    remainder = 0.
    for p in pieces:
        for i in range(1,len(p)-1):
            t = p[0],p[i],p[i+1]
            ar = area(*t)
            if abs(ar)>1.e-9:
                remainder += ar
                result.extend(world(*v) for v in t)
    if abs(remainder-area(a,b,c))<1.e-8:
        return triangle
    return result

def filter_bank(vertices):
    return [v for i in range(0,len(vertices),3) for v in clip(vertices[i:i+3])]

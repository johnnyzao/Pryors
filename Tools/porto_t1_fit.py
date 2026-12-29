"""Clip T1 entry only, after coastal shaping. World metres, layer zero."""
from math import cos,sin,radians
YAW=-13.4593340462
U,V=cos(radians(YAW)),sin(radians(YAW))
X,Y=-470.034,-339.841
def local(x,y,z):
    return U*(x-X)+V*(y-Y),V*(x-X)-U*(y-Y),z
def world(x,y,z):
    return X+U*x+V*y,Y+V*x-U*y,z
def area(a,b,c):
    return abs((b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]))/2
def clip(triangle):
    if not any(-465<x<-420 and -370<y<-330 for x,y,z in triangle):
        if max(x for x,y,z in triangle)<-447 or min(x for x,y,z in triangle)>-440:return triangle
    poly=[local(*p) for p in triangle]
    out=[]
    for axis,t,s in [(0,26.7,1),(0,30.3,-1),(1,0,1),(1,15.8,-1)]:
        outside=[]
        inside=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            u,v=s*(a[axis]-t),s*(b[axis]-t)
            (inside if u>=0 else outside).append(a)
            if u*v<0:
                p=tuple(i+(j-i)*u/(u-v) for i,j in zip(a,b))
                inside.append(p)
                outside.append(p)
        if len(inside)<3:return triangle
        for j in range(2,len(outside)):
            tri=outside[0],outside[j-1],outside[j]
            if area(*tri)>1e-10:out.extend(world(*p) for p in tri)
        poly=inside
    return out
if __name__=='__main__':
    import json
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    bank=root/'Assets/Maps/PortoGaia/River'
    data=json.loads((bank/'terrain.json').read_text())
    p=data['positions']
    vertices=list(zip(p[::3],p[2::3],p[1::3]))
    indices=data['indices']
    cuts={}
    total=0
    for i,layer in enumerate((bank/'surfaces.bin').read_bytes()):
        tri=[vertices[j] for j in indices[i*3:i*3+3]]
        result=clip(tri)
        if result is tri:continue
        loss=area(*tri)-sum(area(*result[j:j+3]) for j in range(0,len(result),3))
        if loss<1e-9:continue
        assert layer==0
        total+=loss
        cuts[i]=result
    print(len(cuts),total,list(cuts))
    assert abs(total-56.88)<.00001
    (root/'Assets/Environments/PortoT1/cuts.json').write_text(json.dumps(cuts))

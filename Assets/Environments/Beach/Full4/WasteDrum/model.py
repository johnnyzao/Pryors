"""Rolled steel ribs, locally crushed shell and folded black liner."""
# Height, radius, incoming surface and vertical normal bias at either edge.
# Keep the highlights sharp at the rolled ribs and round along the perimeter.
sections = [
    [(0,.286,5,0,0),(.265,.280,5,0,-.08),(.289,.303,10,-.9,-.35),
     (.546,.282,5,.54,-.06),(.572,.303,10,-.84,-.32),
     (.808,.290,5,.56,0),(.887,.302,0,-.48,.5),(.884,.270,0,1,1)],
    [(0,.286,5,0,0),(.287,.302,5,.03,.18),(.571,.302,5,.21,.17),
     (.808,.288,5,.23,0),(.887,.302,0,-.45,.42),(.884,.270,0,1,1)],
    [(0,.286,5,0,0),(.808,.296,5,.02,0),(.887,.302,0,-.45,.42),
     (.884,.264,0,1,1)]
][lod]
sides = [12,9,7][lod]
def profile(z,r,k):
    ring=[]
    for i in range(sides):
        a=2*pi*i/sides
        h=z
        radius=r
        if not lod:
            if k==0 or z==.808:
                radius+=.004*sin(5*a+2*z)
                h+=(.014 if z==.808 else .003)*cos(3*a+.3)
            elif z:
                # Broad dents where the unsupported steel meets the rib.
                radius-=(.024 if k==5 else .009)*max(0,cos(a-(.72 if z<.4 else 3.85)))**8
                radius+=.003*sin(4*a+11*z)
        ring.append(V((radius*cos(a),radius*sin(a),h)))
    return ring

def edge_normal(ring,i,bias):
    tangent=ring[(i+1)%len(ring)]-ring[i-1]
    return (tangent.cross(Z).normalized()+bias*Z).normalized()

for index,(z,r,k,low,high) in enumerate(sections):
    ring=profile(z,r,k)
    if not index:
        cap(ring[::-1],5)
    else:
        for i in range(sides):
            j=(i+1)%sides
            u,w=2048*i/sides,2048*(i+1)/sides
            v=128*k+8
            span=112 if k==5 else 44
            uv=[(u,v+span),(w,v+span),(w,v),(u,v)]
            if index==len(sections)-1:
                ns=[(edge_normal(previous,t,0)*.35+Z).normalized() for t in (i,j)]
                ns+=[(Z-edge_normal(ring,t,0)*.38).normalized() for t in (j,i)]
            else:
                ns=[edge_normal(previous,t,low) for t in (i,j)]
                ns+=[edge_normal(ring,t,high) for t in (j,i)]
            face([previous[i],previous[j],ring[j],ring[i]],k,uv,normals=ns)
    previous=ring

# A crumpled liner narrows into a low polygon base deep inside. Stitch both
# loops by angular order so the saved triangles go to the visible outer rim.
count=[5,4,3][lod]
inside=[V((.207*cos(i*2*pi/count),.207*sin(i*2*pi/count),.026)) for i in range(count)]
i=j=0
while i<sides or j<count:
    a,b=ring[i%sides],inside[j%count]
    uv=[(2048*i/sides,8),(2048*j/count,120)]
    if (i+1)*count<=(j+1)*sides:
        i+=1
        c=ring[i%sides]
        uv.append((2048*i/sides,8))
    else:
        j+=1
        c=inside[j%count]
        uv.append((2048*j/count,120))
    q=[c,b,a]
    face(q,0,uv[::-1],normals=[V((-p.x,-p.y,.021)).normalized() for p in q])
cap(inside,0)
collision((0,0,.445),(.54,.54,.89))

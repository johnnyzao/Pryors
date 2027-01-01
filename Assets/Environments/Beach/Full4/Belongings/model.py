# Rumpled sun-bleached towel, sand shoes, chipped pail, ball and two capped bottles.
n,m=[(8,4),(6,3),(4,2)][lod]
def fold(i,j):
    u,v=i/n,j/m
    return V((-.8+u*.88+.045*sin(5*v+3*u),-.49+.71*v+.065*sin(6*u),
              .003+.071*sin(9*u+3*v)**2*sin(v*pi)**2+.022*sin(5*u)**2))
def cloth_normal(i,j):
    a=fold(i+.5,j)-fold(i-.5,j)
    b=fold(i,j+.5)-fold(i,j-.5)
    return a.cross(b).normalized()
for i in range(n):
    for j in range(m):
        q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
        face([fold(a,b) for a,b in q],13,[(64+631*a/n,1672+111*b/m) for a,b in q],
             [cloth_normal(a,b) for a,b in q])
collision((-.36,-.14,.026),(.858,.673,.045))
for side in [-1,1]:
    x=.363+.094*side
    y=-.331+.023*side
    outline=[(-.053,-.122),(-.035,-.155),(.031,-.155),(.045,-.111),(.062,.103),(.034,.14),(-.045,.128),(-.06,.067)]
    sole=[(x+a+side*b*.123,y+b,.004) for a,b in (outline if not lod else outline[::2])]
    top=[V(t)+Z*.019 for t in sole]
    join(sole,top,8)
    cap(top,8)
    if lod<2:
        for sign in (-1,1):
            beam((x+sign*.047,y-.034,.017),(x+side*.012,y+.079,.064),.031,.009,8,ends=False)
    if not lod:
        pipe([(x+side*.012,y+.079,.021),(x+side*.012,y+.079,.064)],.007,8,3,False)
    collision((x,y,.028),(.108,.29,.047))
def shell(x,y,profile,colours,n):
    # Seam on the back. Continuous circumference mapping keeps wear off sector borders.
    rings=[[V((x+cos(i*2*pi/n)*r,y+sin(i*2*pi/n)*r,z)) for i in range(n)] for z,r in profile]
    for (z0,r0),(z1,r1),a,b,k in zip(profile,profile[1:],rings,rings[1:],colours):
        normals=[V((cos(i*2*pi/n)*(z1-z0),sin(i*2*pi/n)*(z1-z0),r0-r1)).normalized() for i in range(n)]
        for i in range(n):
            j=(i+1)%n
            u0,u1=[72+2*pi*max(r0,r1)*450*t/n for t in (i,i+1)]
            v0=k*128+8
            v1=v0+min(111,max(4,450*math.hypot(z1-z0,r1-r0)))
            face([a[i],a[j],b[j],b[i]],k,[(u0,v0),(u1,v0),(u1,v1),(u0,v1)],
                 [normals[i],normals[j],normals[j],normals[i]])
    cap(rings[-1],colours[-1])

x,y=.255,.227
profile=[(0,.112),(.251,.145),(.269,.156),(.271,.137),(.016,.102)]
shell(x,y,profile if not lod else profile[:1]+profile[2:],[14]*4,[16,10,6][lod])
if not lod:
    pipe([(x+.146*cos(t*pi/6),y-.134*sin(t*pi/6),.241-.114*sin(t*pi/6)) for t in range(7)],.009,4,3,False)
collision((x,y,.134),(.248,.248,.268))
for j in range(2):
    x,y=-.231+.134*j,.405+.063*j
    h=.317-j*.061
    neck=[(0,.044),(.68*h,.045),(.91*h,.019),(.93*h,.022),(h+.011,.022)]
    shell(x,y,neck if not lod else neck[:3]+neck[-1:],[4,4,4 if not lod else 8,8 if not j else 4],[6,5,4][lod])
    collision((x,y,h/2),(.08,.08,h))
centre=V((.596,.139,.137))
def panel(dirs,k):
    # Radial normals continue across the seams between colours.
    count=len(dirs)
    uv=[(420+53*cos(2*pi*i/count),128*k+64+53*sin(2*pi*i/count)) for i in range(count)]
    face([centre+v*.137 for v in dirs],k,uv,dirs)

if not lod:
    # Clip each vertex of the icosahedron, yielding twelve worn red pentagons.
    phi=(1+sqrt(5))/2
    corners=[V(q) for i in (-1,1) for j in (-phi,phi) for q in [(0,i,j),(j,0,i),(i,j,0)]]
    def edge(a,b):
        return (a*2+b).normalized()
    for a in corners:
        around=[b for b in corners if 1.99<(b-a).length<2.01]
        tangent=a.cross(Z).normalized()
        across=a.normalized().cross(tangent)
        around.sort(key=lambda b:atan2(b.dot(across),b.dot(tangent)))
        panel([edge(a,b) for b in around],1)
        for b,c in zip(around,around[1:]+around[:1]):
            if corners.index(a)<min(corners.index(b),corners.index(c)):
                panel([edge(a,b),edge(b,a),edge(b,c),edge(c,b),edge(c,a),edge(a,c)],4)
else:
    n,m=[(9,4),(6,3)][lod-1]
    for j in range(m):
        a=pi*(j+1)/(m+1)
        ring=[V((cos(2*pi*i/n)*sin(a),sin(2*pi*i/n)*sin(a),-cos(a))) for i in range(n)]
        for i in range(n):
            t=(i+1)%n
            if not j:panel([-Z,ring[t],ring[i]],1)
            else:panel([prev[i],prev[t],ring[t],ring[i]],1 if (i+j*2)%3==0 else 4)
            if j==m-1:panel([ring[i],ring[t],Z],1)
        prev=ring
collision((.596,.139,.137),(.239,.24,.247))


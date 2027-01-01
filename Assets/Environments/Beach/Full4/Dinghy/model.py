# The collision follows the original centreline independently of the weld rings.
path=[(-1.72,-.66,.25),(-1.62,-.66,.27),(-1.4,-.66,.28),(-.7,-.66,.28),(.5,-.66,.28),(1.04,-.65,.34),(1.36,-.56,.43),(1.61,-.36,.52),(1.72,0,.57)]
path+= [(x,-y,z) for x,y,z in path[-2::-1]]
path=list(map(V,path))
r=[.064,.193]+[.265]*13+[.193,.064]
idx=[list(range(17)),[0,2,5,6,7,8,9,10,11,14,16],[0,2,5,7,9,11,14,16]][lod]
sides=[16,10,6][lod]
for i in range(1,len(path)):
    railhit(path[i-1],path[i],1.8*r[i],1.8*r[i])

def strip(a,b,p,q,start,end,k):
    for j in range(sides):
        h=(j+1)%sides
        v=k*128+8+(j%2)*56
        u,w=start*490,end*490
        face([a[j],a[h],b[h],b[j]],k,[(u,v),(u,v+56),(w,v+56),(w,v)],
             [(a[j]-p).normalized(),(a[h]-p).normalized(),(b[h]-q).normalized(),(b[j]-q).normalized()])

def mix(a,b,t):
    return a+(b-a)*t

hoops={}
distance=0
for n,i in enumerate(idx):
    p=path[i]
    axis=(path[idx[min(n+1,len(idx)-1)]]-path[idx[max(n-1,0)]]).normalized()
    right=Z.cross(axis).normalized()
    up=axis.cross(right)
    ring=[p+r[i]*(cos(j*2*pi/sides)*right+sin(j*2*pi/sides)*up) for j in range(sides)]
    hoops[i]=ring
    if n:
        length=(p-origin).length
        # Bonded joints are part of the skin, never coplanar overlays.
        if not lod and i in (3,5,6,11,12,14):
            fraction=1-.026/length
            edge=[mix(a,b,fraction) for a,b in zip(last,ring)]
            centre=mix(origin,p,fraction)
            strip(last,edge,origin,centre,distance,distance+length-.026,8)
            strip(edge,ring,centre,p,distance+length-.026,distance+length,0)
        else:
            strip(last,ring,origin,p,distance,distance+length,8)
        distance+=length
    else:
        cap(ring[::-1],0)
    origin,last=p,ring
cap(ring,0)

# Raked nose liner closes the gap at the inner edge of the inflated bow.
box((-.07,0,.165),(2.66,1.05,.136),0,True)
lip=[V((1.245,y,z)) for y,z in [(-.52,.118),(.52,.118),(.52,.226),(-.52,.226)]]
nose=[V((1.61,y,z)) for y,z in [(-.32,.36),(.32,.36),(.32,.46),(-.32,.46)]]
join(lip,nose,0)
face(nose,0)
box((-1.272,0,.31),(.08,1.03,.454),5,True)
beam((.4,-.591,.465),(.4,.591,.465),.236,.058,3,True)

if not lod:
    # A continuous raised rubbing strip wraps around the bow.
    for i in range(1,16):
        edge=hoops[i][8]
        lower=hoops[i][9]
        out=(edge-path[i]).normalized()
        band=[mix(edge,lower,t)+out*h for t,h in [(0,-.003),(.36,.016),(.77,-.003)]]
        if i>1:
            join(previous,band,0,False)
        previous=band

anchors=(-1.24,-.45,.34,.89)
if lod<2:
    for s in (-1,1):
        for j,x in enumerate(anchors):
            z=.28+.0574*max(0,(x-.495)/.535)
            y=.66-.0076*max(0,(x-.495)/.535)
            if not lod:
                # The patches are folded along the actual pontoon diagonals.
                def pad(x,y,z,half):
                    centre=V((x,y*s,z))
                    out=V((0,s,1)).normalized()
                    chord=V((0,-s,1)).normalized()
                    mid=centre+.269*out
                    tangent=V((1,-.014*s,.107)) if x>.5 else X
                    for side in (-1,1):
                        end=mid+.045*side*chord-.009*out
                        q=[mid-tangent*half,mid+tangent*half,end+tangent*(half-.025),end-tangent*(half-.025)]
                        face(q,0,normals=[out,out,out,out])
                    return mid
                eye=pad(x,y,z,.105)
                pipe([eye-V((0,.017*s,.014)),eye+V((0,.037*s,.026))],.031,5,5)
                if j==1:
                    pad(x+.288,y,z,.077 if s<0 else .109)
            if j<3:
                rope=[]
                for t in range(6):
                    a=t/5
                    rx=mix(x,anchors[j+1],a)
                    k=max(0,(rx-.50)/.54)
                    angle=.785-.58*sin(a*pi)
                    rope.append((rx,s*(.66-.01*k+.296*cos(angle)),.28+.06*k+.296*sin(angle)))
                pipe(rope,.014,6,4 if not lod else 3,False)

# Tilted, lifted outboard with separate shroud, clamp, tiller and drive leg.
shaft=[(-1.5,0,.68),(-1.586,0,.736),(-1.69,0,.968),(-1.676,0,1.072)]
beam((-1.51,0,.662),(-2.01,0,.26),.145,.128,5,True)
beam((-1.295,0,.426),(-1.576,0,.77),.181,.194,0,True)
for i,radius in enumerate([.232,.22,.155]):
    railhit(shaft[i],shaft[i+1],radius*1.8,radius*1.8)
axis=V((-.39,0,.921)).normalized()
along=Y.cross(axis)
n=[12,8,5][lod]
profile=[(-.188,.141),(-.117,.221),(-.076,.224),(-.057,.233),(.107,.217),(.173,.15)]
if lod:profile=[profile[i] for i in (0,1,4,5)]
for i,(h,radius) in enumerate(profile):
    p=V((-1.634,0,.856))+axis*h
    cowling=[p+radius*(1.09*cos(j*2*pi/n)*along+.91*sin(j*2*pi/n)*Y) for j in range(n)]
    if not i:cap(cowling[::-1],0)
    else:smoothjoin(prev,cowling,0 if i in (1,3) and not lod else 5)
    prev=cowling
cap(cowling,5)
if lod<2:
    pipe([(-1.49,-.13,.731),(-1.218,-.223,.724),(-.94,-.22,.77)],.026,0,6)
    pipe([(-1.861,0,.208),(-2.069,0,.348)],.069,5,6)
    for s in (-1,1):beam((-2.01,0,.312),(-2.057,.115*s,.378),.07,.022,9)
    box((-1.87,0,.388),(.232,.28,.027),5)

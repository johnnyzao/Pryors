"""Rolled root with three snapped limbs. Ring widths and heights are radii."""
profile = [
    (-2, -.24, .132, .09, .065),
    (-1.91, -.24, .147, .21, .137),
    (-1.61, -.19, .172, .29, .175),
    (-1.28, -.16, .19, .32, .19),
    (-.94, -.07, .235, .34, .217),
    (-.65, .025, .302, .37, .255),
    (-.395, .15, .316, .323, .201),
    (-.11, .195, .23, .298, .202),
    (.24, .188, .168, .254, .168),
    (.63, .126, .168, .235, .151),
    (1.03, .154, .145, .203, .138),
    (1.35, .252, .147, .188, .131),
    (1.72, .315, .093, .119, .091),
    (2, .382, .113, .045, .045),
]
stations = [range(14), (0,1,3,5,6,8,10,12,13), (0,2,5,6,8,11,13)][lod]
sides = [10,7,5][lod]
for i in stations:
    x,y,z,w,h = profile[i]
    twist = .39*sin(2.8*x) + .13*cos(7*x)
    ring = []
    for j in range(sides):
        a = 2*pi*j/sides + twist
        depth = 1 + .068*sin(3*a + x) + .048*cos(5*a)
        if not lod and j == 5 and 2 <= i <= 8:
            depth *= .83
        ring.append(V((x, y+w*depth*cos(a), z+h*depth*sin(a))))
    if not i:
        cap(ring[::-1],3)
    else:
        for j in range(sides):
            k = (j+1)%sides
            row = 2 if not lod and j == 5 and 4 <= i <= 7 else 3
            v = row*128+45
            offset = 197*j
            face([prev[j],prev[k],ring[k],ring[j]],row,
                 [(offset+p.x*420,v+t) for p,t in
                  ((prev[j],0),(prev[k],38),(ring[k],38),(ring[j],0))])
    prev = ring
cap(ring,3)

def stump(a,b,c,radius,n):
    path = [(a,1)]
    if not lod and b:
        path.append((b,.61))
    path.append((c,.46))
    axis = (V(c)-V(a)).normalized()
    up = axis.cross(Y).normalized()
    right = up.cross(axis).normalized()
    for i,(p,factor) in enumerate(path):
        ring = [V(p)+radius*factor*(cos(j*2*pi/n)*right+sin(j*2*pi/n)*up) for j in range(n)]
        if i:
            for j in range(n):
                k = (j+1)%n
                u = 320*j+100
                face([previous[j],previous[k],ring[k],ring[j]],3,
                     [(u+q.z*425,429+t) for q,t in
                      ((previous[j],0),(previous[k],38),(ring[k],38),(ring[j],0))])
        previous = ring
    cap(ring,2)

stump((-.81,-.1,.38),(-.732,-.16,.518),(-.65,-.205,.616),.139,[6,5,4][lod])
stump((.123,.207,.245),(.18,.235,.367),(.224,.252,.449),.109,[6,4,3][lod])
if lod < 2:
    stump((.57,.097,.25),None,(.666,.05,.368),.066,4)
for a,b,w,h in [(0,3,.4,.24),(3,6,.55,.365),(6,8,.45,.32),(8,11,.33,.238),(11,13,.185,.162)]:
    railhit(profile[a][:3],profile[b][:3],w,h)

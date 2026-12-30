"""Attached bronze planes for the twelve existing castings. No new figures or poses."""
from math import cos, sin, pi
from mathutils import Vector

# Horizontal sections of the relief in design millimetres. Read from the
# centre line towards the ear. The ends turn back into the existing casting.
# The continuous surface lets the eye recess, brow and nose share one highlight.
WIDTH = (0, 12, 24, 40, 56, 73, 89, 98)
SECTIONS = (
    (-43,  71,  68,  61,  55,  40,  24,  11,   2),
    (-32, 127, 124, 114,  81,  58,  40,  19,   6),
    (-17, 146, 144, 136, 121,  98,  69,  26,   6),
    ( -4, 151, 150, 143, 125, 113,  83,  49,  11),
    ( 10, 148, 147, 143, 132, 124,  93,  59,  12),
    ( 19, 151, 151, 147, 136, 127, 104,  65,  14),
    ( 25, 159, 158, 151, 138, 128, 107,  71,  14),
    ( 30, 147, 147, 145, 137, 128, 110,  75,  13),
    ( 35, 158, 160, 153, 138, 129, 110,  77,  12),
    ( 43, 154, 155, 150, 141, 130, 113,  81,  12),
    ( 51, 152, 153, 151, 143, 132, 118,  87,  12),
    ( 58, 165, 155, 159, 144, 134, 120,  92,  12),
    ( 65, 183, 170, 165, 143, 136, 123,  93,  12),
    ( 74, 185, 176, 152, 142, 138, 124,  95,  13),
    ( 87, 177, 165, 142, 139, 137, 125,  94,  14),
    ( 96, 169, 155, 135, 131, 130, 118,  88,  14),
    (103, 166, 152, 135, 139, 134, 115,  81,  12),
    (111, 163, 147, 130, 124, 122, 110,  76,  12),
    (119, 160, 151, 146, 145, 137, 116,  76,  12),
    (130, 155, 154, 155, 151, 142, 121,  80,  11),
    (144, 146, 146, 146, 143, 134, 114,  76,  10),
    (158, 141, 141, 138, 130, 117,  97,  55,  10),
    (178, 126, 124, 119, 109,  95,  76,  43,   9),
    (201,  83,  81,  76,  67,  55,  37,  18,   1),
)


def apply(lod, local, join, tube, metal):
    if lod==2:
        return
    sections = SECTIONS if lod==0 else [SECTIONS[i] for i in (0,2,4,8,10,12,14,16,19,21,23)]
    columns = range(8) if lod==0 else (0,2,4,6,7)
    for i in range(8):
        a = i*pi/4
        for n,t in enumerate((-.29,.29) if i%2==0 else (0.,)):
            # Use the exact anchors of the host, before its island transform.
            k = i*2+n
            r = 1.715+.034*cos(k)+.12*cos(k*1.3)
            offset = t+.08*sin(k*2.3)
            height = 1.98+.105*sin(k*2.7)

            def point(x,y,z):
                return Vector(local(a,r+x,offset+y,height+z))

            for j,(z,*depth) in enumerate(sections):
                row = []
                for sign in (-1,1):
                    half = []
                    for col in columns:
                        y = WIDTH[col]
                        # Recede into jaw, temples and scalp. Lift the brow
                        # towards one temple and break the straight lip line.
                        width = min(1.,.61+.39*(z+43)/80,1.-max(0,z-142)*.004)
                        x = depth[col]*(1.,1.,1.,1.,.988,.921,.68,1.)[col]+2.7*cos(k*3.1)*(1-y/100)
                        if z<18:
                            width *= .93
                        if 58<=z<=96 and y<24:
                            x += 3.2*sin(1.7*k)*(1-y/24)
                        if z<10:
                            x += 4.1*sin(k*.86)*(1-y/100)
                        dz = 0.
                        if 19<=z<=43:
                            dz = -3*min(1,y/36)+sign*1.6*sin(k)
                        if 96<=z<=144:
                            dz = (4.8+2.6*cos(k*1.7))*min(1,y/54)+sign*1.8*sin(k*.76)
                        # Sink the ends into the shoulder of the head, keeping
                        # the shell inside the old ears at its outer seam.
                        if col==7:
                            width *= .85
                        half.append(point(x*.001,sign*y*width*.001,(z+dz)*.001))
                    row.extend(reversed(half) if sign<0 else half[1:])
                if j:
                    join('Facial planes',metal,prev,row,smooth=True)
                prev = row

            for s in (-1,1):
                if lod==0:
                    # Narrow ear rims disappear into the skull at both ends.
                    tube('Helix',metal,[(point(x,s*y,z),w) for x,y,z,w in (
                        (.023,.071,.053,.008), (.012,.096,.064,.011),
                        (-.003,.101,.096,.011), (.018,.101,.107,.009),
                        (.034,.082,.095,.006))],5)
                raised = (s==1 and k%3==0) or (i==2 and s<0)
                elbow = point(.15,s*.265,.095 if raised else -.34)
                fist = point(.24,s*(.37 if raised else .092),.31 if raised else -.27+.134*sin(k+s))
                up = (fist-elbow).normalized()
                side = up.cross(Vector(local(a,1,0,0))).normalized()
                front = side.cross(up)

                def grip(x,y,z):
                    return fist+.001*(front*x + side*y*s + up*z)

                # Four rounded crests remain a single fist. The knuckles
                # narrow towards the little finger. The thumb overlaps them.
                path = [(24,-47), (54,-33), (67,5), (59,37), (33,60), (-10,69), (-31,43)]
                if lod:
                    path = path[::2]
                for j,(x,z) in enumerate(path):
                    row = []
                    for finger in range(-4,5):
                        edge = abs(finger)/4
                        y = finger*13.9
                        arc = (9 if finger%2 else -2)-edge**3*14
                        if abs(finger)==4:
                            y *= .77
                            arc -= 17
                        row.append(grip(x*(1+arc/72),y,z*(1+arc/72)-finger*1.55))
                    if s<0:
                        row.reverse()
                    if j:
                        join('Knuckles',metal,prior,row,smooth=True)
                    prior = row
                tube('Thumbs',metal,[(grip(x,y,z),w) for x,y,z,w in (
                     (15,23,-42,.018), (35,41,-17,.021), (58,34,4,.02),
                     (69,11,15,.017), (60,1,16,.011))],5)
                if lod==0:
                    tube('Cuff edges',metal,[(grip(0,0,z),w) for z,w in (
                         (-109,.048),(-102,.063),(-80,.061),(-74,.049))],8)

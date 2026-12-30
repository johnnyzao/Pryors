"""Fitted granite balcony brackets, street ironwork and a narrower return bay on lot 360."""
from service import box, face, home, boxes, spin, set_origin

def rail(x,z,width,depth,plants):
    # The iron rods land on an actual projecting slab. They return to the masonry.
    b=box
    s='granite'
    i='iron'
    b(s,x,-depth*.5+3,z-10,width+14,depth+6,20)
    b(s,x,-depth*.5-2,z-16,width+20,depth+6,6)
    b('green',x,-depth-3,z-9,width+18,2,4)
    for k in (-1,1):
        for h in (8,84):
            b(i,x+k*width*.5,-depth*.5,z+h,4,depth+2,4)
        for t in range(1,round(depth/15)):
            b(i,x+k*width*.5,-t*15,z+43,2.4,2.4,85)
    for h in (7,74,84):
        b(i,x,-depth+1,z+h,width+5,4 if h<80 else 6,4)
    count=round(width/15)
    for k in range(count+1):
        xx=x+width*(k/count-.5)
        b(i,xx,-depth+1,z+44,2.6 if k%4 else 4,3,88)
        if k%4==0:
            b(i,xx,-depth+1,z+86,7,7,6)
            b(i,xx,-depth+1,z+16,6,6,10)
        if k%2==1 and k<count:
            for a in (-1,1):
                for sign in (-1,1):
                    # Diamonds with forged corners stand proud of the pickets.
                    lo=(xx+a*12,-depth-1,z+44)
                    hi=(xx,-depth-1,z+44+sign*21)
                    band(i,lo,hi,2.7)
    n=2 if width<340 else 4
    for j in range(n):
        xx=x+(j/(n-1)-.5)*(width-46)
        b(s,xx,-depth*.34+1,z-25,24,depth*.7+2,10)
        b(s,xx,-depth*.22+1,z-33,19,depth*.5+2,11)
        b(s,xx,-6,z-42,16,16,15)
        if depth>64:
            b(i,xx,-depth*.46,z-21,6,depth*.94,5)
    for dx,size in plants:
        home('HomePlant',x+dx,-depth+34,z,0,(size,size,size))

def band(key,a,b,w):
    # Rectangular strip in the XZ plane with proper end faces.
    x,y,z=a
    u,v,h=b
    r=w*.5/((u-x)**2+(h-z)**2)**.5
    i,j=(h-z)*r,-(u-x)*r
    p=[(x+i,y-1.6,z+j),(u+i,y-1.6,h+j),(u-i,y-1.6,h-j),(x-i,y-1.6,z-j)]
    if (u-x)*j-(h-z)*i<0:p.reverse()
    q=[(a,b+3.2,c) for a,b,c in p]
    face(key,p)
    face(key,q[::-1])
    for n in range(4):face(key,[p[n-1],q[n-1],q[n],p[n]])

def elevation():
    b=box
    stone='granite'
    # Join the new bay to the existing V3 wall. Its roof sits below the original eave.
    b('render',-1849.5,776,856,1199,1550,928)
    b(stone,-1849,773,1316,1219,1570,20)
    b('roof',-1849,773,1334,1222,1574,16)
    b(stone,-1849,773,1347,1228,1578,12)
    b('roof',0,1471,403,2508,174,11)
    b(stone,0,1551,412,2512,16,24)
    boxes.extend([[-1849.5,776,876,1199,1550,968],[0,1471,403,2508,174,11]])
    for column,shift in enumerate((0,-400,-800)):
      set_origin(shift,0)
      for row,high in enumerate((415,750,1085)):
        variant=(column+row*2)%3
        b(stone,-1449,-4,high+100,176,15,212)
        b('iron',-1449,-12,high+100,146,6,185)
        for dx in (-68,0,68):
            b('green',-1449+dx,-18,high+100,7,9,183)
        for level in (12,146,188):
            b('green',-1449,-18,high+level,136,9,6)
        for dx in (-34,34):
            x=-1449+dx
            for lo,hi in ((15,143),(149,185)):
                # One sheet with separate backing avoids overlapping translucent faces.
                b(('green','iron','fascia')[variant],x,-16,high+(lo+hi)/2,61,2,hi-lo)
                face('glass',[(x-30.5,-21,high+lo),(x+30.5,-21,high+lo),
                              (x+30.5,-21,high+hi),(x-30.5,-21,high+hi)])
            # Short folded cafe curtains on just a few of the upper floors.
            if variant!=0:
                top=(64 if variant==1 else 133)
                extent=(60 if variant==1 else 28)
                a=x-30 if dx<0 else x+30-extent
                for j in range(10):
                    left=a+j*extent/10
                    right=left+extent/10
                    outer=-17.5-j%2*2
                    inner=-19.5+j%2*2
                    face('linen',[(left,outer,high+16),(right,inner,high+16),
                                   (right,inner,high+top),(left,outer,high+top)])
                b('wood',x,-18.5,high+top,61,2,1.8)
        b('steel',-1449,-23,high+84,3,2,13)
        for sign in (-1,1):
            if (variant+sign)%3==0:continue
            b('green',-1449+sign*115,-13,high+100,58,8,186)
            for h in range(28,186,20):
                b('iron',-1449+sign*115,-17,high+h,52,4,3)
            for h in (23,174):
                b('iron',-1449+sign*105,-18,high+h,34,4,4)
                b('steel',-1449+sign*92,-20,high+h,3,4,7)
        b(stone,-1449,-9,high-3,198,33,12)
    set_origin()
    # Continuous sill, granite perimeter, projecting headers, framed tile aprons.
    for x in (-2425,-2048,-1645,-1255,1228):
        for j in range(14):
            z=425+j*66
            b(stone,x,-3,z,42 if j%2 else 50,12,65)
    for x in (-2432,1232):
        for z,h in ((12,23),(287,24),(377,11)):
            b(stone,x,-2,z,32,8,h)
    for y in (385,):
        b(stone,-600,-8,y+5,3714,24,13)
        b('iron',-600,-19,y+1,3698,5,4)
    for z in (691,1026):
        b(stone,-600,-6,z,3712,17,14)
        b('green',-600,-14,z-8,3705,4,5)
        b(stone,-600,-9,z+8,3717,22,6)
        for x in (-2249,-1849,-1449,-1041.7,-625,-208.3,208.3,625,1041.7):
            b('azulejo',x,-2,z-40,210,6,55)
            for k in (-1,1):b('green',x+105*k,-6,z-40,5,5,56)
            b(stone,x,-8,z-69,220,18,8)
    for j,x in enumerate((-1041.7,-625,-208.3,208.3,625,1041.7)):
        for f in range(3):
            z=419+335*f
            # Stock V3 frame and shutters stay in place with their original swept volume.
            b(stone,x,-8,z+205,190,20,11)
            b(stone,x,-14,z+212,199,32,8)
            b(stone,x,-21,z+206,24,14,21)
            for side in (-1,1):
                b(stone,x+side*79,-7,z+192,12,15,15)
            if (j+f)%3:
                b(stone,x,-13,z-8,184,30,7)
    # A two-bay gallery and shorter projecting side balconies.
    rail(0,406,665,92,[(-285,.60),(282,.46)])
    rail(-1042,406,230,75,[(73,.53)])
    rail(1042,406,230,75,[(-66,.63)])
    rail(-625,741,245,80,[(-91,.62),(69,.40)])
    rail(625,741,245,80,[(84,.55)])
    rail(-1449,741,232,69,[])
    rail(-2249,741,232,69,[(65,.59)])
    rail(-1849,406,277,80,[(-91,.61),(89,.53)])
    rail(-1849,1075,207,42,[])
    for x in (-1042,-208,208,1042):rail(x,1075,207,42,[])
    for x in (-1222,1198,-2404):
        for z,h in ((850,925),):
            spin('iron',x,-18,z-h/2,[(0,6),(h,6)],8)
        for z in (428,679,1012,1280):
            b('steel',x,-10,z,17,24,6)
    # Deep moulded eaves and individual corbels cast a distinct cornice shadow.
    for z,w,d in ((1339,2520,24),(1351,2550,40),(1362,2560,53)):
        b(stone,0,-d*.42,z,w,d,12)
    b('green',0,-43,1369,2550,9,7)
    for x in range(-1200,1201,80):
        b(stone,x,-13,1320,21,30,29)
        b(stone,x,-19,1331,26,43,9)
    # Short parapet course below the coping, clear of the upper glass.
    for x in (-2249,-1849,-1449):
        b('azulejo',x,-2,1299,344,6,16)
    # Glazed and shuttered returns seen on the side approach.
    for z in (415,750,1085):
        for j,y in enumerate((239,609,979,1349)):
            b(stone,-2451,y,z+97,18,173,201)
            b('iron',-2460,y,z+97,8,145,183)
            for dy in (-33,33):
                b('green',-2465,y+dy,z+97,5,63,166)
                b('glass',-2469,y+dy,z+97,4,60,159)
            b(stone,-2461,y,z-4,38,195,11)
            if (j+z)%3:b('green',-2468,y-121,z+91,7,56,178)
    # Two traditional chimney stacks with separate clay pots, anchored in the existing roof.
    for x,y in [(-853,362),(748,610)]:
        b('render',x,y,1538,84,66,182)
        b(stone,x,y,1618,99,81,18)
        for dx in (-21,21):
            spin('roof',x+dx,y,1624,[(0,15),(35,13),(37,15),(42,15)],10)


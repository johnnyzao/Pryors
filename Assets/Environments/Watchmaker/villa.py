"""Street elevation, stair wing and landing of the expanded house. TestZone cm."""
from math import sin, cos, pi

def build(g):
    box,beam,face,wall,old,lod=[g[k] for k in ('box','beam','face','wall','old','lod')]
    def strip(t,a,b,y,h,d,w):
        box(t,(a+b)/2,y,h,b-a,d,w)

    def half_round(t,x,y,r,z,h,end):
        # Left side starts against the wall, then follows the curved slab around to the right return.
        front=y-r
        span=end-x-r
        a,b=x+r,end-r
        def arc(cx,start):return [(cx+r*cos(start+i*pi/16),y+r*sin(start+i*pi/16)) for i in range(9)]
        profile=[(x,10)]+arc(a,pi)+arc(b,pi*1.5)+[(end,10)]
        for p,q in zip(profile,profile[1:]):
            px,py=p;qx,qy=q
            if (px-qx)**2+(py-qy)**2<.01:continue
            face(t,[(px,py,z),(qx,qy,z),(qx,qy,z+h),(px,py,z+h)],[(px+py*.25,z),(px+py*.25+((qx-px)**2+(qy-py)**2)**.5,z), (px+py*.25+((qx-px)**2+(qy-py)**2)**.5,z+h),(px+py*.25,z+h)])
        face(t,[(px,py,z+h) for px,py in profile])
        face(t,[(px,py,z) for px,py in profile[::-1]])
        return profile

    def bank(x0,x1,y,s,b,t,n,stair=False):
        span=x1-x0
        # The pane is slightly behind the mullions and both lower sills support the frame.
        depth=82 if b==97 and s<0 and not stair else 40
        strip('stone',x0-12,x1+12,y+s*(depth/2-22),b-6,depth,12)
        strip('wall',x0-12,x1+12,y-5*s,t+6,32,12)
        for i in range(n+1):
            x=x0+i*span/n
            box('p_green',x,y-s*11,(b+t)/2,5 if i%2==0 else 3.2,12,t-b)
        for v in ([b+2,221,388,526,654,t-2] if stair else [b+2,b+(t-b)*.46,t-56,t-2]):
            strip('p_green',x0,x1,y-s*11,v,11,4)
        for x in (x0-5,x1+5): box('wall',x,y-s*11,(t+b)/2,10,22,t-b)
        for i in range(n):
            xa,xb=x0+i*span/n,x0+(i+1)*span/n
            glass=[(xa,y-11*s,b),(xb,y-11*s,b),(xb,y-11*s,t),(xa,y-11*s,t)]
            uv=[(.002,.005),(.175,.005),(.175,.217),(.002,.217)]
            face('Marks',glass if s<0 else glass[::-1],uv,True)
            face('Marks',glass[::-1] if s<0 else glass,uv[::-1],True)
        if stair:
            if lod==0:
                for i in range(1,36):
                    box('p_grey',x0+span*i/36,y-s*11,(b+t)/2,.85,1.8,t-b)
        elif lod<2:
            for x in (x0+14,x1-14):
                for i in range(-2,3):box('K_linen',x+i*5,y-s*(19+1.6*(i%2)),(b+t)/2,5.1,2.2,t-b-8,turn=.12*(-1)**i)
            for x in (x0+span*.25,x0+span*.75): box('brass',x,y-17*s,b+69,2,3,11)
    def elevation(y,s):
        front=s<0
        door=1500 if front else 2170
        tall=(160,550,97,766,7)
        if front:
            lower=[tall,(712,1292,97,332,9),(1402,1598,8,303,0),(1720,2850,97,332,17)]
            upper=[tall,(710,1278,512,766,9),(1335,1665,512,766,5),(1720,2850,512,766,17)]
        else:
            lower=[(125,665,118,332,8),(1000,1920,118,332,14),(2072,2268,8,303,0),(2400,2880,118,332,8)]
            upper=[(125,660,512,766,8),(820,1425,512,766,9),(1580,1960,512,766,6),(2110,2880,512,766,12)]
        for low,high,holes in [(0,416,lower),(416,846,upper)]:
            start=0
            for l,r,b,t,n in holes:
                wall(y,s,start,l,low,high)
                if b>low:wall(y,s,l,r,low,b)
                if t<high:wall(y,s,l,r,t,high)
                if b>=low and n:bank(l,r,y,s,b,t,n,t-b>300)
                start=r
            wall(y,s,start,3000,low,high)
        for hand in [-1,1]:
            box('walnut',door+hand*103,y-s*11,155.5,10,23,295)
            box('Tile' if front else 'stone',door+hand*119,y+3*s,155.5,36,9,295)
        strip('Tile' if front else 'stone',door-137,door+137,y+3*s,322,9,38)
        strip('walnut',door-108,door+108,y-s*11,308,22,10)
        strip('stone',door-132,door+132,y+s*19,4,66,8)
        for a,b in [(0,door-138),(door+138,3000)]:
            count=round((b-a)/102)
            for j in range(2):
                for i in range(count):
                    w=(b-a)/count
                    box('stone',a+(i+.5)*w,y+3*s,19.5+j*39,w-.65,7,38.4)
            strip('stone',a,b,y+4*s,80,10,4)
        for x in (51,648,2940) if front else (51,753,2010,2940):
            beam('steel',(x,y+12*s,6),(x,y+12*s,843),6,10)
            for z in range(38,840,155):box('lamp',x,y+9*s,z,13,16,5)
        strip('stone',-4,3004,y,850,28,8)
        if front:
            for x in (117,593):box('wall',x,-9,435,81,20,714)
            box('wall',355,-12,833,558,27,118)
            box('stone',355,-12,895,566,33,8)
            box('black',1341,-10,129,12,8,19)
            box('brass',1341,-15,127,7,3,9)
            beam('K_ceramic',(1500,-51,373),(1500,-51,385),18,20)
            for x in range(695,2951,133):box('lamp',x,-49,805,4,7,9)
            beam('black',(685,-50,806),(2946,-50,806),1.25,6)
    elevation(0,-1)
    elevation(2200,1)
    # Two curved balconies flank a deeper central lintel. Rails follow the entire contour.
    half_round('wall',665,-2,44,780,65,2990)
    box('wall',1500,-36,407,414,82,43)
    for a,b in ((662,1320),(1680,2990)):
        outline=half_round('wall',a,-74,75,385,43,b)
        half_round('wall',a,-74,75,428,49,b)
        for (x,y),(xx,yy) in zip(outline,outline[1:]):
            beam('stone',(x,y,477),(xx,yy,477),4,4,False)
            for z in (488,510,532):beam('p_green',(x,y,z),(xx,yy,z),2.8,7,False)
        for x in range(a+75,b-70,92):box('p_green',x,-149,501,4,5,62)
    for x in (11,2989):
        box('wall',x,1100,423,22,2156,846,skip='fb')
        box('stone',x,1100,849,24,2156,7)
    box('wall',355,163,866,550,330,53)
    box('stone',355,163,895,555,335,8)
    for side in (-1,1):
        y=1100+side*1090
        pts=[(11,y,844),(2989,y,844),(2260,1100,1110),(740,1100,1110)]
        face('Shingle',pts if side<0 else pts[::-1])
        x=1500+side*1489
        tip=(1500+side*760,1100,1110)
        pts=[(x,10,844),(x,2190,844),tip]
        face('Shingle',pts if side>0 else pts[::-1])
        for yy in (10,2190):beam('ochre',(x,yy,844),tip,10,7)
    beam('ochre',(740,1100,1111),(2260,1100,1111),10,7)
    for x in (755,1500,2245):
        box('wall',x,1195,1110,92,76,151)
        box('stone',x,1195,1187,100,83,8)
        for u in (-24,24):beam('H_pipe',(x+u,1195,1187),(x+u,1195,1212),12,8)
    for x,w,z,h,y in ((821,256,384,34,-.6),(1215,138,384,31,-.6),(1840,212,384,46,-.6),
                        (2362,314,384,24,-.6),(2780,202,384,32,-.6),(344,442,888,49,-26),
                        (968,405,842,26,-46.5),(2205,780,842,35,-46.5),(2860,152,842,39,-46.5)):
        face('Marks',[(x-w/2,y,z-h),(x+w/2,y,z-h),(x+w/2,y,z),(x-w/2,y,z)],[(.06,.554),(.92,.554),(.92,.65),(.06,.65)],True)

def stairs(g):
    box,beam,face,old,lod=[g[k] for k in ('box','beam','face','old','lod')]
    for xa,xb,ya,yb in [(22,180,22,2178),(530,2978,22,2178),(180,530,22,380),(180,530,1148,2178)]:
        box('Plaster',(xa+xb)/2,(ya+yb)/2,417.5,xb-xa,yb-ya,21,skip='t')
        face('Boards',[(xa,ya,428),(xb,ya,428),(xb,yb,428),(xa,yb,428)])
    box('Plaster',1500,1100,833,2956,2156,12)
    for i in range(24):
        z=8+(i+1)*17.5
        box('wood',355,396+i*32,(8+z-4)*.5,327,32,z-12,skip='ut')
        box('walnut',355,395+i*32,z-2,331,34,4)
        box('brass',355,379+i*32,z-1.6,276,1.3,1.4)
    for x in (193,517):
        side=1 if x==517 else -1
        box('walnut',x,764,418,27,768,20)
        box('wood',x,764,428.7,28,768,1.4)
        for i in range(25):
            y=380+i*32;z=8+i*17.5
            box('p_green',x,y,z+50,4,4,100)
        beam('walnut',(x,380,108),(x,1148,528),5,8)
        beam('p_green',(x,380,43),(x,1148,463),2,6)
        for y in range(444,1148,64):box('p_green',x,y,478,4,4,100)
        for z in (468,528):beam('walnut' if z>500 else 'p_green',(x,376,z),(x,1148,z),4,6)
        box('walnut',x,379,60,15,16,104)
        box('brass',x,379,113,18,19,4)
    for z in (468,528):beam('p_green',(193,376,z),(517,376,z),3,6)
    for x in range(193,518,36):box('p_green',x,376,478,4,4,100)
    old('OldDoormat',355,268,8.16,-90,(1.8,1.2,1))
    old('OldLamp',355,790,827,0,(1.15,1.15,1))

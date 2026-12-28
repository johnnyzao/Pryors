"""Source for the four independent meshes of House Y. Units are Unreal cm."""
import math
import sys
from pathlib import Path
import HouseY as plan

sys.dont_write_bytecode = True
sys.path[:0] = [str(plan.HERE.parent / "PurpleHouse" / "Interior"), str(plan.HERE.parent / "PurpleHouse")]
import interior as lib
from residence import residence

kit = lib.kit
put = kit.Put
G, L, T, O = "Granite:gneiss", "Render:limewash", "Roof:terracotta", "Oak:walnut"
W, D, B = lib.WOOD, "Flat:iron", "Gloss:brass"
A, F, C = "Flat:forest", "Flat:sash", "Plaster:cloud"
P, S = "Pavers:pearl", "Stone:granite"
lib.COLOURS.update(gneiss="827866", limewash="E2D3B7", iron="242624", forest="263B33",
                   sash="E5DFCE", smoked="354144", soot="1D2D27", jade="234533",
                   amber="B18749", drab="7D8477", slateblue="48575F")
MATERIALS = dict(lib.MATERIALS, Roof=lib.TOWN+"MI_Town_Roof_terracotta",
                 Pavers=lib.TOWN+"MI_Town_Paving_biscuit",
                 **{k: "/Game/Pryors/Environments/PurpleHouse/M_Exterior"+v
                    for k,v in (("Render","Render"),("Granite","Stone"),("Oak","Oak"))})


def block(m, mat, *box, bevel=0):
    m.box(mat, *box, True, bevel)
    m.solid(*box)


def rail(m, x, y, x1, y1, base, height=101, timber=False):
    a, b = x1-x, y1-y
    parts = max(1, round(math.hypot(a,b) / (16, 29, 66)[m.level]))
    for i in range(parts+1):
        u, v = x+a*i/parts, y+b*i/parts
        post = i%6 == 0 or i == parts
        r = 3.4 if post else 1.15
        m.box(D, u-r, v-r, base, u+r, v+r, base+height)
        if not m.level and not post:
            m.box(B if timber else D, u-2,v-2,base+42,u+2,v+2,base+50)
    for dz, w, mat in ((9,2,D),(height-11,1.3,D),(height,3.8,W if timber else D)):
        m.box(mat,x-w,y-w,base+dz-w,x1+w,y1+w,base+dz+w,True)
    m.solid(x-3,y-3,base,x1+3,y1+3,base+height)


def sash(side,u,z,shutters=True,french=False):
    # The outer sash and inner light share one recess in the rendered masonry.
    b, top = z+(14 if french else 77), z+310
    s, m = side, side.m
    w = 68
    s.block(G,u-w-16,b-14,u+w+16,top+16,0,6,c=2)
    s.block("Glass:smoked",u-w,b,u+w,top,6,7)
    s.block(G,u-w-22,top+16,u+w+22,top+27,0,15,c=3)
    s.block(G,u-w-23,b-15,u+w+23,b-4,0,19,c=2)
    # Side.block omits its back. Face each indoor reveal into the room for one-sided materials.
    def inside(mat, left, bottom, right, head, depth):
        s.block(mat,left,bottom,right,head,depth,-20.3)
        s.quad(mat,right,bottom,left,head,depth)
    s.quad("Glass:sky",u+w,b,u-w,top,-21.6)
    for i in (-1,1):
        inside("Flat:linen",u+i*w-4,b-7,u+i*w+4,top+7,-28)
    inside("Flat:linen",u-w-5,top-5,u+w+5,top+6,-28)
    inside("Flat:linen",u-w-5,b-6,u+w+5,b+5,-28)
    for d, e, frame in ((7,12,F),(-26,-22,"Flat:linen")):
        for i in range(4 if not m.level else 3):
            x = u-w+3+(2*w-6)*i/(3 if not m.level else 2)
            r = 3 if abs(x-u)>60 else 1.3
            s.block(frame,x-r,b,x+r,top,d,e)
            if d<0:
                s.quad(frame,x+r,b,x-r,top,d)
        for i in range(6 if m.level<2 else 3):
            h = b+3+(top-b-6)*i/(5 if m.level<2 else 2)
            r = 3 if i in (0,5) else 1.6
            s.block(frame,u-w,h-r,u+w,h+r,d,e)
            if d<0:
                s.quad(frame,u+w,h-r,u-w,h+r,d-.15)
    if shutters:
        for sign in (-1,1):
            c = u+sign*(w+48)
            s.block(A,c-29,b,c+29,top,0,9,c=1.6)
            if not m.level:
                s.block("Flat:soot",c-22,b+9,c+22,top-9,9,10)
                for i in range(1,21):
                    h = b+6+i*(top-b-16)/21
                    s.quad(A,c-22,h-4,c+22,h+3,11)
                for h in (b+4,b+85,top-9):
                    s.block(A,c-29,h,c+29,h+7,9,13)
    if m.level < 2:
        for i in (-1,1):
            for j in range(6):
                x = u+i*(54+j*5)
                inside(lib.CLOTH if j%2 else lib.MAT,x-2.6,b-21,x+2.6,top+11,-32-j%2*4)
        inside(W,u-w-13,b-16,u+w+13,b-6,-37)
        inside(W,u-w-19,top+11,u+w+19,top+15,-40)


def portico(m):
    # Five independently voussoired arches with a band just above the capitals.
    for x in range(-960,961,384):
        block(m,G,x-37,-878,0,x+37,-804,387,bevel=4)
        for a,b,w in ((0,29,47),(29,38,43),(209,219,43),(219,234,50)):
            m.box(G,x-w,-841-w,a,x+w,-841+w,b,True,2)
        if not m.level:
            for z in range(46,205,32):
                m.box(S,x-37.3,-878.4,z,x+37.3,-803.6,z+1.4)
    for x in range(-768,769,384):
        n = (17,11,7)[m.level]
        for j in range(n):
            def arc(i,y,o=0):
                a = math.pi*i/n
                return (x-(155+o)*math.cos(a),y,231+(127+o)*math.sin(a))
            a,b = arc(j,-877), arc(j+1,-877)
            c,d = arc(j,-805), arc(j+1,-805)
            m.poly(S,a,c,d,b)
            for y,front in ((-877,True),(-805,False)):
                pts = [arc(j,y),arc(j+1,y),(b[0],y,386),(a[0],y,386)]
                m.poly(G,*(pts if front else pts[::-1]))
            offset = -884 if j==n//2 else -881
            edge = 27 if j==n//2 else 22
            m.poly(S if j%3 else G,arc(j,offset),arc(j+1,offset),arc(j+1,offset,edge),arc(j,offset,edge))
        m.solid(x-155,-877,351,x+155,-805,386)
        lantern = put(m,x,-727,376)
        lantern.rod(D,(0,0,0),(0,0,-52),1.6)
        lantern.turn(D,0,0,[(18,-58),(12,-52),(3,-45)],6)
        lantern.cyl("Glow:warm",0,0,-84,-58,10,14,6,bottom=True)
        lantern.cyl(D,0,0,-89,-84,6,13,6,bottom=True)
        for i in (-1,1):
            lantern.rod(D,(i*10,-6,-84),(i*14,-7,-58),1.2)
    block(m,G,-1004,-891,379,1004,-590,404,bevel=3)
    m.box(S,-1008,-900,392,1008,-595,398,True,1)
    rail(m,-976,-871,976,-871,404)
    for side in (-1,1):
        rail(m,side*976,-871,side*976,-597,404)
        for dist in (341, 870):
            p = put(m,dist*side,-670,3)
            kit.plant(p,143 if dist==341 else 78,seed=dist+side,n=19)
            p.solid(-28,-28,0,28,28,72)


def roof(m, x0, y0, x1, y1, h):
    # Hips over the wings run north to south. The centre has a transverse ridge.
    m.sweep(G,(x0,y0,x1,y1),[(0,767),(12,767),(12,778),(20,785),(20,794),(32,806)])
    m.box(C,x0,y0,780,x1,y1,800,True)
    m.solid(x0,y0,780,x1,y1,808)
    l,r,f,b = x0-39,x1+39,y0-39,y1+39
    e = 809
    a = min((r-l)/2,(b-f)/2)
    rim = [(l,f,e),(r,f,e),(r,b,e),(l,b,e)]
    peak = [(l+a,f+a,h),(r-a,f+a,h),(r-a,b-a,h),(l+a,b-a,h)]
    p = put(m,0,0)
    for j in range(4):
        k = (j+1)%4
        m.poly(T,rim[j],rim[k],peak[k],peak[j])
        p.rod("Flat:terracotta",rim[j],peak[j],8)
        if peak[j]!=peak[k]:
            p.rod("Flat:terracotta",peak[j],peak[k],10)
        p.rod(D,rim[j],rim[k],6)
    m.poly(G,*reversed(rim))


def facade(m):
    for s in (-1,1):
        a,b = (-2000,-1000) if s<0 else (1000,2000)
        block(m,L,a,-1100,0,b,-1080,788)
        block(m,L, min(2000*s,1980*s),-1080,0,max(2000*s,1980*s),980,788)
        block(m,L, min(1000*s,980*s),-1100,0,max(1000*s,980*s),-580,788)
        box = (a,-1100,b,1000)
        side = kit.Side(m,box,"F")
        for u in (191,500,809):
            sash(side,u,400)
            if s<0:
                sash(side,u,0)
        outside = kit.Side(m,box,"L" if s<0 else "R")
        for u in (215,605,980,1370,1810):
            for z in (0,400):
                sash(outside,u,z)
        for u in (0,1000):
            for i in range(19):
                width = 49 if i%2 else 33
                x = a+u
                m.box(G,x-(width if u else 8),-1110,i*40,x+(8 if u else width),-1074,i*40+39,True,1.5)
            if (u==1000)==(s>0):
                m.box(G,x-11,-1080,0,x+11,-1047,768)
        for z,h in ((0,48),(377,17),(402,6)):
            m.sweep(G,box,[(0,z),(6,z),(6,z+h),(0,z+h)],"FL" if s<0 else "FR")
        roof(m,*box,1055)
        for y in (-655,651):
            x = 1320*s
            m.box(L,x-58,y-67,852,x+58,y+67,1080,True,3)
            m.box(G,x-66,y-75,1077,x+66,y+75,1091,True,2)
            m.box(D,x-47,y-53,1091,x+47,y+53,1134)
            m.box(G,x-73,y-81,1134,x+73,y+81,1151,True,4)
            for t in (-1,0,1):
                m.box(G,x+t*49-6,y-62,1089,x+t*49+6,y+62,1139)
    for x in (1270,1730):
        for side in (kit.Side(m,(x-186,-1100,x+186,-1080),"F"),kit.Side(m,(x-186,-1100,x+186,-1080),"B")):
            side.block(G,-18,0,390,315,0,7,c=3)
            side.block(A,0,0,372,290,7,10,c=2)
            for i in range(16):
                u=23.25*i
                side.block(A,u+1,8,u+22.5,211,10,12,c=1)
            for i in range(8):
                side.block("Glass:smoked",i*46.5+5,226,i*46.5+41,279,10,11)
            for u in (2,180,359):
                side.block("Flat:soot",u,0,u+10,290,10,16)
            for u in (164,208):
                side.block(B,u-2,100,u+2,124,12,20)
    block(m,L,-2000,980,0,2000,1000,788)
    back = kit.Side(m,(-2000,-1100,2000,1000),"B")
    for x in range(240,4000,352):
        for z in (0,400):
            sash(back,x,z)
    # Front and upstairs balcony doors have real openings, including their head clearances.
    for s in (-1,1):
        block(m,L,min(s*68,s*980),-600,0,max(s*68,s*980),-580,400)
        block(m,L,min(s*117,s*980),-600,400,max(s*117,s*980),-580,788)
        for x in (s*70,s*92):
            m.box(G,x-4,-619,3,x+4,-577,293,True,2)
        m.box(G,s*118-9,-608,400,s*118+9,-578,711,True,2)
    block(m,L,-68,-600,244,68,-580,400)
    block(m,L,-117,-600,696,117,-580,788)
    m.box(G,-107,-621,284,107,-578,301,True,2)
    m.box(G,-143,-617,694,143,-579,712,True,3)
    m.box("Glass:smoked",-75,-605,244,75,-599,284)
    for x in range(-60,61,24):
        m.box(D,x-2,-609,244,x+2,-605,284)
    front = kit.Side(m,(-1000,-600,1000,1000),"F")
    for x in (232,616,1384,1768):
        sash(front,x,400,True,True)
        sash(front,x,0,False)
    roof(m,-1000,-600,1000,1000,1140)
    # Recessed oculus and a projecting pediment over the middle three bays.
    for y,mat in ((-633,G),(-637,L)):
        w = 629 if y==-633 else 566
        m.poly(mat,(-w,y,800),(w,y,800),(0,y,800+w*.39))
    p = put(m,0,0)
    for s in (-1,1):
        p.rod(G,(s*635,-649,801),(0,-649,1050),16)
        p.rod(S,(s*616,-663,790),(0,-663,1030),5)
        m.poly(T,(0,-642,1054),(s*632,-642,808),(s*632,-578,815),(0,-12,1054))
    m.box(G,-642,-665,783,642,-601,806,True,3)
    for i in range(28):
        def q(i,r,y):
            t=math.tau*i/28
            return r*math.cos(t),y,907+r*math.sin(t)
        m.poly(G,q(i,76,-650),q(i+1,76,-650),q(i+1,53,-650),q(i,53,-650))
        m.poly("Glass:smoked",(0,-648,907),q(i,54,-648),q(i+1,54,-648))
        if i%4==0:
            p.rod(D,(0,-652,907),q(i,52,-652),2)
    portico(m)

def stairs(m, x0, x1):
    p = put(m,0,0)
    for i in range(25):
        a,b = -60+32*i, -28+32*i
        z = 20+16*i
        block(m,C,x0,a,4,x1,b,z-3)
        m.box(O,x0,a-2,z-3,x1,b,z,True)
        m.box(W,x0,a-2.5,z-4,x1,a+2,z,True)
        for x in (x0+5,x1-5):
            if m.level == 0 or i%3==0:
                m.box(D,x-1.6,a+2,z,x+1.6,a+5,z+96)
                m.box(B,x-3,a+1,z+44,x+3,a+7,z+50)
            m.solid(x-3,a,z-3,x+3,b,z+96)
    for x in (x0+5,x1-5):
        for a,z in ((-60,4),(740,404)):
            m.box(W,x-8,a-8,z,x+8,a+8,z+117,True,2)
            p.cyl(B,x,a,z+117,z+123,10,8)
            kit.ball(p.to(x,a,z+130),B,8)
        for z,r,mat in ((114,4.7,W),(100,1.6,D),(32,1.8,D)):
            p.rod(mat,(x,-60,z),(x,740,z+400),r)
    if x0 < 0:
        for i in range(25):
            a,z = i*32-60,20+i*16
            m.box("Flat:wine",-86,a-3,z-16,86,a+29,z+.6)
            for x in (-79,79):
                m.box("Flat:amber",x-1.8,a-3.3,z-16,x+1.8,a+29,z+1)


def divider(m, x, y, end, vertical, doors, z):
    def beam(a,b,base,top,w,mat,collision=False):
        coords = (x-w,a,base,x+w,b,top) if vertical else (a,y-w,base,b,y+w,top)
        if collision:
            block(m,mat,*coords)
        else:
            m.box(mat,*coords,True)
    lo = y if vertical else x
    for a,b in doors+[(end,end)]:
        beam(lo,a,z,z+376,10,C,True)
        for h,t,w,mat in ((0,18,14,W),(18,97,11,"Flat:drab"),(97,103,14,W),(352,376,17,C)):
            beam(lo,a,z+h,z+t,w,mat)
        if a!=b:
            beam(a,b,z+300,z+376,10,C,True)
            beam(a-17,b+17,z+297,z+315,17,W)
            for c in (a,b):
                beam(c-7,c+7,z,z+300,15,W)
        lo=b


def gallery(m):
    # The upper ring is continuous around the stair void. Both flights arrive on the rear crosswalk.
    for a,b,c,d,mat in ((-2000,-1100,-1000,1000,O),(1000,-1100,2000,-100,S),
                        (1000,-100,2000,1000,P),(-1000,-600,1000,1000,P)):
        block(m,mat,a,b,-6,c,d,4)
    for a,b,c,d in ((-2000,-1100,-1000,1000),(1000,-1100,1660,1000),
                    (1660,-1100,2000,-60),(1660,740,2000,1000),
                    (-1000,-600,-512,1000),(512,-600,1000,1000),
                    (-512,-600,512,-302),(-512,740,512,1000)):
        block(m,C,a,b,380,c,d,400)
        m.box(O,a,b,400,c,d,404)
        m.solid(a,b,400,c,d,404)
        if c<=-1000 or a>=1000:
            for v in range(b+59,d,123):
                m.box(W,a,v-5,366,c,v+5,380,True)
    for z in (4,404):
        for x in (-1000,1000):
            divider(m,x,-580,980,True,[(-481,-203),(82,343),(650,917)],z)
        divider(m,-1980,0,-1010,False,[(-1770,-1500)],z)
        divider(m,1010,-160,1980,False,[(1200,1480),(1655,1965)],z)
    stairs(m,-170,170)
    stairs(m,1660,1980)
    rail(m,-512,-302,512,-302,404,timber=True)
    for sign in (-1,1):
        rail(m,sign*512,-302,sign*512,740,404,timber=True)
        rail(m,min(sign*512,sign*170),740,max(sign*512,sign*170),740,404,timber=True)
        for y in (-302,221,740):
            x = sign*524
            block(m,G,x-21,y-21,4,x+21,y+21,380,bevel=4)
            for z,h,w in ((4,36,35),(40,12,28),(338,15,28),(353,27,38)):
                m.box(S,x-w,y-w,z,x+w,y+w,z+h,True,2)
        m.box(W,sign*512-13,-315,346,sign*512+13,760,380,True)
    rail(m,1660,-60,1660,740,404,timber=True)
    rail(m,1660,-60,1980,-60,404,timber=True)
    for y in (-302,740):
        m.box(W,-530,y-12,348,530,y+12,380,True)
    for x in (-440,440):
        m.box(G,x-11,-570,4,x+11,952,4.6)
    for y in (-511,928):
        m.box(G,-451,y-11,4,451,y+11,4.7)
    kit.rug(put(m,0,-286,2,90),344,376,"Flat:wine","Flat:amber","Flat:linen",3)
    # A two-tier chandelier hangs in the stairwell, clear of the upper gallery.
    p = put(m,0,60,780)
    kit.chandelier(p,199)
    for i in range(10):
        a = i*math.tau/10
        x,y = math.cos(a)*87,math.sin(a)*87
        p.rod(B,(0,0,-156),(x,y,-134),1.6)
        p.rod(B,(x,y,-134),(0,0,-70),.9)
        p.cyl("Glow:warm",x,y,-138,-114,7,10,8,bottom=True)
    for x,y,z,_,_ in plan.LIGHTS[3:]:
        if (x,y,z)!=(-1480,500,286):  # The billiard table has three dedicated shades.
            kit.pendant(put(m,x,y,z//400*400+380),76,29,"Flat:iron",1)


def court(m):
    block(m,P,-2800,-3400,-85,2800,1700,2)
    for x in (-2770,2770):
        block(m,L,x-21,-3400,2,x+21,1690,182)
        m.box(G,x-28,-3400,182,x+28,1690,199,True,4)
        for y in range(-3360,1650,487):
            m.box(G,x-38,y-37,0,x+38,y+37,224,True,4)
    block(m,L,-2800,1640,2,2800,1700,186)
    m.box(G,-2800,1634,186,2800,1700,203,True)
    for s in (-1,1):
        a,b = sorted((s*405,s*2792))
        block(m,L,a,-3400,0,b,-3358,178)
        m.box(G,a,-3406,178,b,-3353,197,True,3)
        x = s*407
        block(m,G,x-51,-3420,0,x+51,-3318,229,bevel=3)
        m.box(S,x-62,-3430,225,x+62,-3308,242,True,4)
        kit.ball(put(m,x,-3369,271),G,33,12)
        for x in (s*2250,s*2350):
            m.box(G,x-8,-3300,2,x+8,1370,2.7)
        for y in (-3200,-726,1340):
            m.box(G,a,y,2,b,y+20,2.8)
    # Footbridge across the existing test circuit parapet. The lane markings and barrier stay intact.
    for i in range(7):
        h = (i+1)*17
        for a in (-3752+36*i,-3184-36*i):
            block(m,S,-327,a,0,327,a+36,h)
    block(m,G,-327,-3500,118,327,-3400,122)
    for r,w in ((88,26),(143,9),(494,15),(546,24),(593,10),(851,23),(896,9)):
        n=(112,64,32)[m.level]
        for j in range(n):
            def q(i,v):
                return (math.cos(math.tau*i/n)*v,math.sin(math.tau*i/n)*v-1937,2.9)
            m.poly(G,q(j,r),q(j,r+w),q(j+1,r+w),q(j+1,r))
    for j in range(16):
        t = math.tau*j/16
        def xy(rad,a):
            return (rad*math.cos(t+a),-1937+rad*math.sin(t+a),2.95)
        m.poly(S,xy(155,0),xy(280,-.136),xy(478,0),xy(280,.136))


def generate(name, level):
    m = kit.Mesh(level)
    m.faces = lib.Faces()
    {"Quinta":facade,"Gallery":gallery,"Residence":residence,"Court":court}[name](m)
    return m


def build(name):
    return [generate(name,level).faces for level in range(3)]


def solids(name):
    return generate(name,0).boxes


if __name__ == "__main__":
    for name in plan.MESHES:
        for i,faces in enumerate(build(name)):
            for key, values in faces.items():
                assert lib.slot(key) in MATERIALS,key
                assert sum(1 for _ in lib.corners(faces,key))*6==len(values),key
            print(name, i, sum(map(len,faces.values()))//18, "triangles", flush=True)
        print(name,len(solids(name)), "shapes",flush=True)

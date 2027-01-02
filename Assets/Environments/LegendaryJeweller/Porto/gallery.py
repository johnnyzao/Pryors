"""Thirty-six by twenty-five metres. +Y is the street. All dimensions in cm."""
from math import cos, sin, pi
import shop

MATS=shop.MATS
# Open wall cabinets as centre x, centre y and the heading they face. Three goods stand on each of two shelves.
# The same rows are in PryorsLegendaryJeweller.inl, where the loose goods are placed.
CABINETS=((-400,-494,90),(400,-494,90),(-1580,-494,90),(1580,-494,90),(390,-576,270),
          (-559,-880,0),(559,-880,180),(-641,-880,180),(641,-880,0),(-1746,-880,0),(1746,-880,180))

def make(lod=0):
    return shop.make(lod, gallery)


def gallery(lod,face,solid,box,rod,column):
    near,mid=lod==0,lod<2
    # The envelope and all division walls share one set of collision boxes across levels.
    # The town stone reflects about half as much light as the pale trim of the mouldings.
    box('Stone',0,0,-6,3600,2500,10,True)
    if near:
        for i in range(-14,15): box('p_grey',i*120,0,4,.8,2450,.05)
        for i in range(-10,11): box('p_grey',0,i*120,4,3550,.8,.05)
    for sign in (-1,1):
        box('Wall',sign*950,-1238,4,1700,24,500,True)
        box('Stone',sign*950,-1254,0,1700,10,86)
        box('walnut',sign*937.5,-1224,4,1675,4,18)
        box('walnut',sign*106,-1224,4,12,4,288)
        box('Stone',sign*110,-1254,86,20,10,206)
    box('Wall',0,-1238,292,200,24,212,True)
    box('Stone',0,-1254,292,240,10,16)
    box('Floor',0,0,456,3560,2456,14)
    box('Wall',0,0,470,3600,2500,34)
    solid(0,0,456,3600,2500,48)
    box('Wall',0,1238,369,3600,24,135)
    box('Wall',0,1238,292,200,24,77)
    solid(0,1238,292,200,24,212)
    for s in (-1,1):
        box('Wall',s*1788,0,4,24,2452,500,True)
        # Split front wall around the 4 breakable arched shopfront bays per side (Z = 81..284).
        for cx,w in ((130,60),(500,120),(900,120),(1300,120),(1720,160)):
            solid(s*cx,1238,4,w,24,365)
        for wx in (300,700,1100,1500):
            solid(s*wx,1238,4,280,24,77)
            solid(s*wx,1238,284,280,24,85)
        box('Stone',s*950,1248,-2,1700,12,70)
        box('Stone',s*1800,0,0,8,2500,86)
        box('Stone',0,s*1252,455,3616,12,14)
        box('Stone',s*1800,0,455,12,2498,14)
        box('Stone',s*115,1250,4,29,18,289)
        box('Wall',s*130,1238,4,60,24,365)
        box('Wall',s*1720,1238,4,160,24,365)
        for i in range(3):
            box('Wall',s*(500+400*i),1238,4,120,24,365)
        box('walnut',s*1774,0,4,4,2450,18)
        
        box('Floor',s*1770,0,430,10,2450,26)
        box('Floor',0,s*1220,430,3530,10,26)
        for j in range(9 if mid else 1):
            w=(44 if j%2==0 else 64)
            box('Stone',s*(1800-w/2),1255,68+j*43,w,14,42 if mid else 386)
        for x in (560,1240,1770):
            column('p_char',s*x,1269,9,493,5.2,k=8)
            if mid:
                for z in (21,160,309,442): column('steel',s*x,1269,z,5,6.3,k=8)
                rod('p_char',(s*x,1269,10),(s*x,1281,6),5,k=8)
        rod('p_char',(-1812,s*1271,509),(1812,s*1271,509),8,k=10)
        # A restrained inlaid border follows the cross aisles between islands.
        for x in (250,605,980,1360,1670):
            box('p_char',s*x,315,4.03,4,1565,.12)
            if near: box('brass',s*x+5,315,4.03,1.3,1565,.14)
    for y in (-468,1098):
        box('p_char',0,y,4.03,3346,4,.12)
    
    box('Stone',0,1255,292,282,18,23)
    box('Stone',0,1250,1,206,64,3.35)
    box('p_char',0,1258,380,658,16,67)
    for s in (-1,1):
        box('black',0,1267,413+s*32,660,3,4)
        box('black',s*328,1267,382,4,3,62)
        if mid:
            for z in (391,435):
                rod('brass',(s*316,1266,z),(s*316,1269,z),2.6,k=10)
        box('Stone',s*1062,1252,388,1435,8,14)
    # A hipped terra-cotta roof. Tiled hips, roll caps, lead flashing and stone eaves.
    box('Stone',0,0,504,3636,2550,11)
    for s in (-1,1):
        front=[(-1818,s*1275,515),(1818,s*1275,515),(543,0,896),(-543,0,896)]
        end=[(s*1818,-1275,515),(s*1818,1275,515),(s*543,0,896)]
        face('Roof',*(front[::-1] if s>0 else front))
        face('Roof',*(end[::-1] if s<0 else end))
        if mid:
            for t in (-1,1):
                rod('Roof',(t*1818,s*1275,518),(t*543,0,898),9,k=8)
    rod('Roof',(-550,0,899),(550,0,899),10,k=8)
    # Each window is sealed to the street and has a stepped open back for individual pickups.
    for s in (-1,1):
        for x in (s*300,s*700,s*1100,s*1500):
            box('Wall',x,1238,4,280,24,64)
            box('Stone',x,1241,68,305,48,13)
            # Rectangular shopfront glass (Z = 81..284) is spawned at runtime by APryorsShopGlass.
            for z in (81,281):
                box('black',x,1246,z,283,10,6)
            for h in (-1,1):
                box('black',x+h*138,1246,82,6,9,202)
                box('Stone',x+h*149,1254,80,16,12,205)
            steps=(16,10,6)[lod]
            def arch(i,y,z=0):
                u=i*2/steps-1
                return (x+140*u,y,285+56*(1-u*u)+z)
            for i in range(steps):
                for y in (1226,1250):
                    p,q=arch(i,y),arch(i+1,y)
                    side=[p,q,(q[0],y,369),(p[0],y,369)]
                    face('Wall',*(side if y==1226 else side[::-1]))
                face('Wall',arch(i,1226),arch(i,1250),arch(i+1,1250),arch(i+1,1226))
                p,q=arch(i,1246),arch(i+1,1246)
                face('Glass',(p[0],1246,283),p,q,(q[0],1246,283))
                for z,h,m,y in ((-4,6,'black',1251),(2,15,'Stone',1260)):
                    a,b,c,d=arch(i,y,z),arch(i,y,z+h),arch(i+1,y,z+h),arch(i+1,y,z)
                    face(m,a,b,c,d)
                    face(m,b,arch(i,y-9,z+h),arch(i+1,y-9,z+h),c)
                    face(m,a,d,arch(i+1,y-9,z),arch(i,y-9,z))
            if mid:
                for hand in (-1,1):
                    line=[(x,1252,285),(x+hand*7,1252,301)]
                    for i in range(15):
                        a=pi-1.6*pi*i/14
                        r=21-i
                        line.append((x+hand*(28+r*cos(a)),1252,308+r*sin(a)))
                    for a,b in zip(line,line[1:]): rod('black',a,b,1.4,k=4,caps=False)
                    box('black',x+hand*96,1248,84,3,4,198)
            box('walnut',x,1193,4,284,64,77,True)
            box('black',x,1193,4,285,65,8)
            box('brass',x,1193,81,286,65,3)
            box('velvet',x,1193,84,285,65,1)
            for j in (-1,0,1):
                top=119 if not j else 99
                box('walnut',x+j*83,1190,85,69,54,top-86)
                box('brass',x+j*83,1190,top-1,70,55,1)
    # Key on a lipped pedestal to the left of the only door.
    box('p_char',-159,1292,0,48,41,7)
    box('black',-159,1292,7,24,25,86)
    box('brass',-159,1292,93,47,39,3)
    box('velvet',-159,1292,96,46,38,2)
    solid(-159,1292,0,48,41,98)
    # Three rear rooms with broad, trimmed openings and separate secure furniture.
    for x in (-1200,0,1200):
        for s in (-1,1):
            X=x+s*389
            box('Wall',X,-535,4,422,22,452,True)
            for y in (-548,-522):
                box('walnut',X,y,4,419,4,17)
                box('walnut',x+s*187,y,4,18,6,313)
                if s==1: box('walnut',x,y,317,400,7,16)
                if mid:
                    box('brass',x+s*187,y+(1 if y==-522 else -1)*3,10,3,2,297)
        box('Wall',x,-535,317,356,22,139,True)
    for s in (-1,1):
        box('Wall',s*600,-886,4,22,682,452,True)
        box('walnut',s*600,-886,4,27,682,16)
    # Open gallery cabinets. No false handles, closed drawers or loot painted on the shelf.
    for s in (-1,1):
        x=s*1746
        for y in (-285,100,485,870):
            box('walnut',x,y,4,57,304,70,True)
            box('black',x,y,4,59,308,8)
            box('brass',x,y,73,61,307,3)
            box('walnut',s*1770,y,75,8,305,194)
            box('walnut',x,y,254,59,310,12)
            box('brass',x,y,251,59,309,3)
            box('walnut',x,y,266,64,315,9)
            for i in (-1,1):
                box('walnut',x,y+i*150,75,59,6,179)
                if mid:
                    box('brass',s*1716,y+i*150,77,1.6,2,173)
                    box('Glass',x,y+i*145,76,51,1,174)
            for z in (75,151):
                box('walnut',x,y,z,52,299,4)
                box('velvet',x,y,z+4,50,299,1)
            if mid: box('Light',x,y,249,5,285,2)
    # Island centres with open upper decks, backed on either side by working counters.
    for x in (-1170,-420,420,1170):
        for y in (-100,720):
            box('walnut',x,y,4,79,148,97,True)
            box('brass',x,y,101,80,150,3)
            box('velvet',x,y,104,80,150,1)
            for j in (-1,1):
                box('walnut',x,y+j*96,4,75,39,75,True)
                box('brass',x,y+j*96,79,76,40,2)
                box('velvet',x,y+j*96,81,75,39,1)
    # Two trestle benches at the back. Real objects on the work surface use the same pickup as the windows.
    for x in (-1200,1200):
        y=-1162
        for s in (-1,1):
            box('walnut',x+s*109,y,4,13,91,92)
            box('walnut',x+s*109,y,4,19,98,8)
            if mid: box('brass',x+s*109,y,8,15,93,3)
        box('walnut',x,y-32,29,220,12,12)
        box('wood',x,y,96,292,99,8)
        box('brass',x,y+49,96,293,2,3)
        box('walnut',x,y-49,104,293,3,10)
        for dx in (-84,0,84):
            box('velvet',x+dx,y+9,104,69,59,1)
        solid(x,y,4,292,99,99)
    # Cast columns, coffered plaster soffits, opal pendants and bronze gallery rails.
    for s in (-1,1):
        for y in (-360,310,975):
            x=s*795
            solid(x,y,4,62,62,430)
            box('Stone',x,y,4,64,64,16)
            box('Stone',x,y,20,53,53,69)
            column('brass',x,y,89,6,29,25)
            column('p_char',x,y,95,297,22,17,14)
            column('brass',x,y,392,9,20,27)
            column('p_char',x,y,401,28,27,43)
            box('Stone',x,y,429,91,91,24)
            if near:
                for i in range(10):
                    a=i*pi/5
                    rod('black',(x+22*cos(a),y+22*sin(a),96),(x+17*cos(a),y+17*sin(a),392),1.25,k=4)
        box('Floor',s*795,350,429,66,1750,27)
        box('walnut',s*795,350,427,39,1750,4)
    for y in (-360,310,975):
        box('Floor',0,y,432,3550,60,24)
        if mid: box('walnut',0,y,430,3550,22,3)
    for y in (-870,-80,710):
        for x in (-1200,0,1200):
            column('brass',x,y,442,14,16,25)
            column('black',x,y,371,71,3)
            column('brass',x,y,364,8,37,14)
            column('Light',x,y,338,26,21,36,16)
            column('Light',x,y,330,8,9,21,16)
            if mid:
                column('brass',x,y,336,3,22)
                for i in range(4):
                    a=i*pi/2
                    rod('brass',(x,y,410),(x+33*cos(a),y+33*sin(a),369),1.1,k=5)
    fit_walls(lod,box)


def fit_walls(lod,box):
    near,mid=lod==0,lod<2

    def on(m,wall,a,b,z,h,d0,d1):
        # A wall is its axis, the position of its face and the side the room is on. a and b run along it.
        axis,plane,side=wall
        depth,middle=plane+side*(d0+d1)/2,(a+b)/2
        if axis=='x': box(m,depth,middle,z,d1-d0,b-a,h)
        else: box(m,middle,depth,z,b-a,d1-d0,h)

    def dado(wall,a,b):
        on('walnut',wall,a,b,4,100,0,3)
        on('walnut',wall,a,b,104,5,0,7)
        if mid:
            on('black',wall,a,b,4,12,0,6)
            on('brass',wall,a,b,102.4,1.4,0,3.6)
            n=max(1,round((b-a)/95))
            for i in range(n+1):
                t=a+4+(b-a-8)*i/n
                on('walnut',wall,t-4,t+4,16,86,3,5)

    def cloth(wall,a,b,z0,z1):
        # Upholstered panels between walnut battens, in the green of the display trays.
        n=max(1,round((b-a)/105)) if mid else 1
        for i in range(n):
            p,q=a+(b-a)*i/n,a+(b-a)*(i+1)/n
            on('velvet',wall,p,q,z0,z1-z0,0,1.5)
        for z in (z0-3,z1-3): on('walnut',wall,a-3,b+3,z,6,0,4)
        for i in range(n+1):
            t=a+(b-a)*i/n
            on('walnut',wall,t-3,t+3,z0+3,z1-z0-6,0,3.5)

    def frame(wall,a,b,z0,z1,light=True):
        # Tall bays stay in light plaster inside a double walnut moulding, with a lamp in the middle.
        for i,g in enumerate((0,13) if mid else (0,)):
            w,d=(6,4) if not i else (2,2)
            for t in (a+g,b-g): on('walnut',wall,t-w/2,t+w/2,z0+g,z1-z0-2*g,0,d)
            for z in (z0+g,z1-g): on('walnut',wall,a+g-w/2,b-g+w/2,z-w/2,w,0,d+.4)
        if light: sconce(wall,(a+b)/2,(z0+z1)/2)

    def sconce(wall,t,z):
        on('brass',wall,t-5,t+5,z-14,28,0,2)
        on('brass',wall,t-2,t+2,z-10,4,2,12)
        on('Light',wall,t-7,t+7,z-5,24,6,18)
        if mid:
            on('brass',wall,t-8,t+8,z-7,2,5,19)
            on('brass',wall,t-8,t+8,z+19,1.5,5,19)

    for x,y,yaw in CABINETS:
        along=yaw in (90,270)
        side=1 if yaw<180 else -1
        wall=('y',y-side*30,side) if along else ('x',x-side*30,side)
        c=x if along else y
        # One solid body, like the cabinets on the long walls.
        if along: box('walnut',x,y,4,304,57,70,True)
        else: box('walnut',x,y,4,57,304,70,True)
        on('black',wall,c-154,c+154,4,8,.5,59.5)
        on('brass',wall,c-153.5,c+153.5,73,3,0,60.5)
        on('walnut',wall,c-152.5,c+152.5,75,194,0,6)
        on('walnut',wall,c-155,c+155,254,12,.5,59.5)
        on('brass',wall,c-154.5,c+154.5,251,3,.5,59.5)
        on('walnut',wall,c-157.5,c+157.5,266,9,0,62)
        for i in (-1,1):
            on('walnut',wall,c+i*150-3,c+i*150+3,75,179,.5,59.5)
            if mid: on('brass',wall,c+i*150-1,c+i*150+1,77,173,59.5,61)
        for z in (75,151):
            on('walnut',wall,c-149.5,c+149.5,z,4,4,56)
            on('velvet',wall,c-149.5,c+149.5,z+4,1,5,55)
        if mid: on('Light',wall,c-142,c+142,249,2,27,32)

    for s in (-1,1):
        def across(plane,side,a,b): return ('y',plane,side),min(s*a,s*b),max(s*a,s*b)
        long=('x',s*1776,-s)
        for y in (-285,100,485,870): cloth(long,y-150,y+150,296,408)
        dado(long,1026,1224)
        frame(long,1052,1200,130,408)
        # Hall side of the partition. The column stands before the plain bay.
        for a,b in ((200,242),(558,1000),(1400,1422)): dado(*across(-524,1,a,b))
        cloth(*across(-524,1,250,550),296,408)
        frame(*across(-524,1,600,760),130,408)
        frame(*across(-524,1,800,960),130,408)
        cloth(*across(-524,1,1430,1730),296,408)
        # The other side faces the three back rooms.
        for a,b in ((200,586),(614,1000),(1400,1772)):
            if s>0 and a==200: continue
            dado(*across(-546,-1,a,b))
            frame(*across(-546,-1,a+40,b-40),130,408)
        for wall in (('x',s*589,-s),('x',s*611,s),long):
            dado(wall,-1222,-1038)
            dado(wall,-722,-550)
            frame(wall,-1190,-1066,130,408,False)
            frame(wall,-694,-582,130,408)
            cloth(wall,-1030,-730,296,408)
        dado(*across(-1226,1,158,586))
        frame(*across(-1226,1,200,550),170,408)
        dado(*across(-1226,1,614,1772))
        frame(*across(-1226,1,680,1000),170,408)
        # A bracketed shelf over each workbench, with its own three goods.
        back=across(-1226,1,1060,1340)
        cloth(*back,176,300)
        on('walnut',*back,146,5,0,34)
        on('brass',*back,147,2,34,34.8)
        on('velvet',*back,151,1,4,33)
        for t in (1090,1200,1310): on('walnut',('y',-1226,1),s*t-2,s*t+2,128,18,0,22)
        frame(*across(-1226,1,1400,1720),170,408)
        for x in (500,900,1300):
            dado(*across(1226,-1,x-56,x+56))
            sconce(('y',1226,-1),s*x,228)
        dado(*across(1226,-1,1644,1772))
    cloth(('y',-1226,1),-150,150,296,408)

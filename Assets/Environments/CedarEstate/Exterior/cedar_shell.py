"""The Cedar Estate exterior. Local centimetres in UE axes, front -Y."""
from math import cos, sin, sqrt, pi
from pathlib import Path
from random import Random
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "Pryors.uproject").exists())
sys.path.insert(0, str(ROOT / "Assets/Environments/TownBuildings"))
import houses as town

OUTSIDE = (-1800, -1050, 1800, 1050)
INSIDE = (-1780, -1030, 1780, 1030)
STONE, TRIM = town.STONE, town.TRIM
WALL, TILE, PAVING = "Render:ochre", "Roof:terracotta", "Paving:biscuit"
SASH, IRON, GLASS = "Flat:putty", "Gloss:iron", "Glass:street"
WOOD, LOUVRE, GREEN = "Flat:olive", "Flat:louvre", "Flat:evergreen"
TINT = {"putty":"CDC6B2", "lead":"746F60", "iron":"292B29", "brass":"947752", "steel":"4B4C46",
        "street":"37444E", "sky":"566878", "shade":"313B40", "frost":"AFBCC2",
        "cloudy":"B8C2C5", "olive":"51553D", "louvre":"61654B", "evergreen":"374035",
        "cedar":"494736", "soot":"33312E", "panel":"444C3D", "wax":"E2CE9A",
        "metal":"4B4D48", "umber":"614832", "earth":"392922", "clay":"90543B",
        "rim":"A56749", "fern":"3F512C", "juniper":"57633B", "bay":"737B49",
        "sage":"86916F", "pearl":"C8B493", "rose":"B88975", "cedarwood":"684432"}


def turn(m, mat, x, y, profile, n=12, cap=False):
    """Turned stone, clay and cast metal. Profile ordered from foot to head."""
    rings = [[(x+r*cos(2*pi*i/n+pi/4),y+r*sin(2*pi*i/n+pi/4),z) for i in range(n)]
             for r,z in profile]
    for a,b in zip(rings,rings[1:]):
        for i in range(n):
            m.poly(mat,a[i-1],a[i],b[i],b[i-1])
    if cap:
        m.poly(mat,*rings[0][::-1])
        m.poly(mat,*rings[-1])


def stick(m, mat, p, q, radius, end=None, n=5):
    """Closed-section strut between two points, embedded ends."""
    def unit(v):
        return tuple(j / sqrt(sum(i*i for i in v)) for j in v)
    v = unit(town.sub(q,p))
    u = unit(town.cross(v,(0,1,0) if abs(v[2])>.8 else town.Z))
    w = town.cross(v,u)
    ring = [town.add(tuple(j*cos(i*2*pi/n) for j in u),w,sin(i*2*pi/n)) for i in range(n)]
    for i,a in enumerate(ring):
        b = ring[i-1]
        m.poly(mat,town.add(p,b,radius),town.add(p,a,radius),
               town.add(q,a,end or radius),town.add(q,b,end or radius))


def windows(side, floor):
    # The outer pair of the west wing is replaced by the carriage doors at grade.
    if side in "LR":
        return [(x,120) for x in (-745,-455,455,745)]
    result = []
    for sign in (-1,1):
        result.append((285*sign,150))
        if side == "F":
            result.extend([(700*sign,120),(960*sign,120)])
        else:
            result.append((830*sign,158))
        if side != "F" or floor or sign == 1:
            result.extend([(1330*sign,120),(1590*sign,120)])
    if side == "F" and floor:
        result.append((0,150))
    return result


def window(w, x, z, width):
    """White divided lights, mottled opaque inner pane and a pair of solid hinged blinds."""
    level = w.m.level
    centre = w.width/2 + (x if w.name in "FR" else -x)
    tall = w.name == "F" and z and x == 0
    low, high = z+(10 if tall else 100), z+263
    a, b = centre-width/2, centre+width/2
    hole = (a,low,b,high)
    w.ring(STONE,hole,hole,4,-20)
    if level < 2:
        for u in (a-12,b):
            w.block(STONE,u,low,u+12,high,0,4)
        w.block(STONE,a-14,high,b+14,high+16,0,7,c=.9)
    w.block(STONE,a-16,low-10,b+16,low,0,12,c=.8)
    for inside in (False,True):
        sign = -1 if inside else 1
        left,right = (b,a) if inside else (a,b)
        rim = (left+sign*5,low+6,right-sign*5,high-6)
        face, pane = (-16,-12) if inside else (-4,-9)
        w.ring(SASH,(left,low,right,high),rim,face)
        if level < 2:
            w.ring("Flat:lead",rim,rim,face,pane)
            groups = 3 if tall else 2
            for i in range(groups):
                y0 = low+6 + (high-low-12)*i/groups
                y1 = low+6 + (high-low-12)*(i+1)/groups
                glass = ("Glass:frost","Glass:cloudy") if inside else ("Glass:shade", GLASS, "Glass:sky")
                w.quad(glass[round(i*(len(glass)-1)/(groups-1))],rim[0],y0,rim[2],y1,pane)
                if i:
                    w.quad(SASH,rim[0],y0-2,rim[2],y0+2,face+sign*.2)
                if not level:
                    w.quad(SASH,rim[0],(y0+y1)/2-1,rim[2],(y0+y1)/2+1,face)
            w.quad(SASH,centre-sign*2.7,low+6,centre+sign*2.7,high-6,face+sign*.3)
            if not level:
                for u in (centre-width/4,centre+width/4):
                    w.quad(SASH,u-sign,low+6,u+sign,high-6,face+sign*.4)
                if inside:
                    w.block(IRON,centre+2,low+68,centre+4,low+81,-18,-16)
                    w.quad(IRON,centre+5,low+68,centre+1,low+81,-18)
        else:
            w.quad("Glass:frost" if inside else GLASS,*rim,face)
    # The tightly spaced paired bays fold in half. The front entrance side stays clear.
    for sign,u in ((-1,a-12),(1,b+12)):
        length = 44 if width == 120 or (w.name == 'F' and abs(x) <= 285) else 63
        l,r = sorted((u,u+sign*length))
        w.block(WOOD,l,low,r,high,0,6)
        if level == 2:
            continue
        w.quad(GREEN,l+4,low+6,r-4,high-6,6.2)
        mid = (low+high)*.5
        w.block(WOOD,l+3,mid-4,r-3,mid+4,6,7)
        if level:
            continue
        for y0,y1 in ((low+6,mid-5),(mid+5,high-6)):
            count = round((y1-y0)/8)
            for i in range(count):
                y = y0+(y1-y0)*i/count
                w.m.poly(LOUVRE,w.at(l+5,y,8),w.at(r-5,y,8),
                         w.at(r-5,y+5,6.3),w.at(l+5,y+5,6.3))
        for y in (low+15,high-17):
            w.quad(IRON,u-1.6,y,u+1.6,y+5,8.2)
    return hole


def carriage(w):
    """Four recessed green timber leaves, with an iron grille across the top lights."""
    a,b = 110,570
    hole = (a,4,b,267)
    w.ring(STONE,hole,hole,6,-20)
    for u in (a-20,b):
        w.block(STONE,u,4,u+20,267,0,6,c=1.5)
    w.block(STONE,a-20,267,b+20,290,0,7,c=1.4)
    for inside in (False,True):
        face, sign = (-17,-1) if inside else (-5,1)
        def panel(key, l,z,r,h,d):
            left,right = (r,l) if inside else (l,r)
            w.quad(key,left,z,right,h,face+sign*d)
        panel("Flat:soot",a,4,b,267,-1)
        for i in range(4):
            x = a+i*115
            panel(GREEN,x+.7,5,x+114.3,266,0)
            if w.m.level == 2:
                continue
            panel(GLASS,x+8,218,x+107,258,.4)
            for j in range(1,7):
                panel(WOOD,x+8+j*14-1,218,x+8+j*14+1,258,1)
            for low,high in ((14,79),(88,210)):
                panel("Flat:soot",x+8,low,x+107,high,.4)
                for j in range(5):
                    panel("Flat:panel",x+10+j*19.2,low+2,x+28+j*19.2,high-2,.8)
                if not inside and not w.m.level:
                    e = (x+7,low-1,x+108,high+1)
                    w.ring(WOOD,e,(x+10,low+2,x+105,high-2),-2,-4)
            if not inside and i in (0,3) and not w.m.level:
                for y in (34,186):
                    yoke = x if not i else x+87
                    w.block(IRON,yoke,y,yoke+28,y+4,-5,-1)
    w.block(IRON,335,87,339,110,-5,0)
    w.block("Gloss:brass",333,94,337,107,0,4)
    return hole


def entry(w):
    hole = (1732,4,1868,244)
    w.ring(STONE,hole,hole,0,-20)
    w.m.box(STONE,-68,-1068,0,68,-1050,4)
    w.m.solid(-68,-1068,0,68,-1030,4)
    for a in (1714,1868):
        w.block(STONE,a,4,a+18,289,0,7,c=1.2)
        left,right = (1712,1732) if a == 1714 else (1868,1888)
        w.block(STONE,left,4,right,39,7,10,c=1)
        w.block(STONE,left,240,right,250,7,11,c=1)
    w.block(STONE,1711,289,1889,306,0,8,c=1.3)
    w.block(GREEN,1732,244,1868,289,0,4)
    w.quad(GLASS,1738,249,1862,284,4.2)
    if w.m.level < 2:
        for i in range(-4,5):
            stick(w.m,SASH,(0,-1055,249),(61*sin(i*pi/9),-1055,249+34*cos(i*pi/9)),1,n=4)
        for i in range(16):
            p = [(61*cos(t*pi/16),-1055,249+34*sin(t*pi/16)) for t in (i,i+1)]
            stick(w.m,SASH,*p,1.3,n=4)
        w.block(STONE,1788,281,1812,311,5,12,c=1)
    return hole


def shell_walls(m):
    for side in town.SIDES:
        wall = town.Side(m,OUTSIDE,side)
        room = town.Side(m,INSIDE,side)
        room.o = town.add(room.o,room.u,room.width)
        room.u = tuple(-n for n in room.u)
        for z,top in ((4,364),(364,700)):
            holes = [window(wall,x,z,width) for x,width in windows(side,z == 364)]
            if side == "F" and z == 4:
                holes.extend((entry(wall),carriage(wall)))
            wall.wall(WALL,0 if z == 4 else z,top,holes)
            room.wall(TRIM,0 if z == 4 else z,top,
                      [(wall.width-20-r,b,wall.width-20-l,t) for l,b,r,t in holes])
        ranges = ((0,90),(590,1714),(1886,3600)) if side == "F" else ((0,wall.width),)
        for a,b in ranges:
            wall.block(STONE,a,0,b,62,0,5)
            if m.level < 2:
                wall.block(STONE,a,62,b,68,0,8)
            if not m.level:
                for x in range(a+65,b-1,81):
                    wall.quad("Flat:lead",x,2,x+.9,62,5.3)
        # Interleaved dressed corner masonry with a projecting string at the capitals.
        for edge,sign in ((0,1),(wall.width,-1)):
            for z in range(68,700,48 if not m.level else 640):
                l,r = sorted((edge,edge+sign*(50 if ((z-68)//48)%2 else 74)))
                wall.block(STONE,l,z,r,min(z+47 if not m.level else 700,700),0,8,c=1.2)
    for x in (-1800,1780):
        m.solid(x,-1030,0,x+20,1030,700)
    m.solid(-1800,1030,0,1800,1050,700)
    m.solid(-1800,-1050,0,-68,-1030,700)
    m.solid(68,-1050,0,1800,-1030,700)
    m.solid(-68,-1050,244,68,-1030,700)
    m.box(TRIM,-1800,-1050,700,1800,1050,718,True)
    m.solid(-1800,-1050,700,1800,1050,718)


def arcade(m, a, b):
    """Through arch between adjacent abaci. The central span is wider to clear the path."""
    n = (26,14,8)[m.level]
    y0,y1 = -1426,-1374
    mid, radius = (a+b)/2, (b-a)/2
    spring, rise, top = 198,124,340
    def vertex(i, y, d=0):
        t = i*pi/n
        return mid - (radius+d)*cos(t), y, spring + (rise+d)*sin(t)
    for i in range(n):
        p,q = vertex(i,y0),vertex(i+1,y0)
        r,s = vertex(i,y1),vertex(i+1,y1)
        m.poly(STONE,p,r,s,q)
        m.poly(WALL if m.level<2 else STONE,p,q,(q[0],y0,top),(p[0],y0,top))
        m.poly(WALL,r,(r[0],y1,top),(s[0],y1,top),s)
        if m.level == 2:
            continue
        # Mortar joints divide the outer granite into individual voussoirs.
        f = .023 if not m.level else 0
        left,right = i+f,i+1-f
        ring = ((0,0),(0,5),(2,6),(15,6),(17,4),(17,0)) if not m.level else ((0,4),(16,4))
        for (u,z),(v,w) in zip(ring,ring[1:]):
            m.poly(STONE,vertex(left,y0-z,u),vertex(right,y0-z,u),
                   vertex(right,y0-w,v),vertex(left,y0-w,v))
        if not m.level:
            for j in (left,right):
                side = [vertex(j,y0),vertex(j,y0-5),vertex(j,y0-5,16),vertex(j,y0,16)]
                m.poly(STONE,*(side if j == right else side[::-1]))



def balustrade(m):
    """Forged railings with a repeated lozenge motif below the handrail."""
    def run(start, end):
        x,y = start
        dx,dy = end[0]-x,end[1]-y
        length = abs(dx+dy)
        count = round(length/(16,30,66)[m.level])
        def at(d,h):
            return (x+dx*d/length,y+dy*d/length,h)
        def rail(d0,d1,z0,z1,t):
            a,b,_ = at(d0,0)
            c,d,_ = at(d1,0)
            m.box(IRON,min(a,c)-t,min(b,d)-t,z0,max(a,c)+t,max(b,d)+t,z1,True)
        rail(0,length,463,469,3.8)
        rail(0,length,373,377,2)
        if m.level < 2:
            rail(0,length,445,448,1.5)
            rail(0,length,388,391,1.5)
        for i in range(count):
            u,v = length*i/count,length*(i+1)/count
            rail(u,u,365,466,2.1 if not i%4 else 1.1)
            if not m.level and i%2 == 0:
                centre = (u+v)/2
                for direction in (-1,1):
                    edge = centre+direction*(v-u)*.9
                    stick(m,IRON,at(centre,390),at(edge,418),1.2,n=4)
                    stick(m,IRON,at(edge,418),at(centre,446),1.2,n=4)
        rail(length,length,365,466,2.1)
    for a,b in ((-522,-250),(-210,210),(250,522)):
        run((a,-1405),(b,-1405))
    for x in (-543,543):
        run((x,-1379),(x,-1050))


def portico(m):
    # A low step from the court to the sheltered stone threshold.
    m.box(STONE,-575,-1452,0,575,-1050,3.8,True)
    m.solid(-575,-1452,0,575,-1050,3.8)
    for x in (-546,546):
        m.box(STONE,x-28,-1426,3.8,x+28,-1374,340)
        m.solid(x-28,-1426,3.8,x+28,-1374,340)
        m.box(STONE,x-32,-1430,3.8,x+32,-1370,52,True,2)
        if not m.level:
            for h in range(56,330,47):
                m.box(STONE,x-29,-1427,h,x+29,-1373,h+45,True,1)
    for x in (-230,230):
        m.box(STONE,x-32,-1432,3.8,x+32,-1368,33,True,2)
        m.solid(x-32,-1432,3.8,x+32,-1368,33)
        lower = [(30,33),(30,39),(26,42),(26,47),(23,51),(21,173),(24,177),
                 (24,183),(29,185),(29,190)] if not m.level else [(24,33),(22,190)]
        turn(m,STONE,x,-1400,lower,(16,10,6)[m.level])
        m.box(STONE,x-31,-1431,190,x+31,-1369,198,True,1.5)
        m.solid(x-22,-1422,33,x+22,-1378,198)
        m.box(STONE,x-24,-1426,198,x+24,-1374,340)
        m.solid(x-24,-1426,198,x+24,-1374,340)
    for a,b in ((-518,-254),(-206,206),(254,518)):
        arcade(m,a,b)
        # Collision approximates the intrados in five steps, leaving the walk path open.
        m.solid(a,-1426,323,b,-1374,340)
        for edge,sign in ((a,1),(b,-1)):
            for fraction,bottom in ((.1,226),(.27,279),(.5,307),(.75,318)):
                start,stop = sorted((edge,edge+sign*fraction*(b-a)*.5))
                m.solid(start,-1426,bottom,stop,-1374,323)
    m.box(STONE,-578,-1435,340,578,-1050,364,True,1)
    m.solid(-578,-1435,340,578,-1050,364)
    if m.level < 2:
        m.sweep(STONE,(-578,-1435,578,-1050),[(0,345),(4,346),(4,352),(0,353)],"FRL")
    for x in (-546,-230,230,546):
        m.box(STONE,x-24,-1424,364,x+24,-1376,456,True,1.8)
        m.box(STONE,x-28,-1428,364,x+28,-1372,381,True,2)
        m.box(STONE,x-28,-1428,451,x+28,-1372,463,True,1.3)
        upper = [(20,463),(20,471),(17,475),(14,642),(17,646),(17,650),(22,654),(22,659)]
        turn(m,STONE,x,-1400,upper if not m.level else [(17,463),(14,659)],(12,8,6)[m.level])
        m.box(STONE,x-25,-1425,659,x+25,-1375,669,True,1.3)
        m.solid(x-18,-1418,364,x+18,-1382,669)
    balustrade(m)
    m.solid(-546,-1408,364,546,-1402,468)
    for x in (-543,543):
        m.solid(x-3,-1405,364,x+3,-1050,468)
    m.box(STONE,-579,-1432,669,579,-1050,697,True)
    m.solid(-579,-1432,669,579,-1050,697)
    m.sweep(STONE,(-579,-1432,579,-1050),[(0,682),(10,689),(10,695),(0,697)],"FRL")
    if m.level < 2:
        m.box("Flat:cedarwood",-534,-1365,667,534,-1050,669,True)
        for x in range(-515,530,94):
            m.box("Flat:umber",x,-1367,660,x+10,-1050,667,True)
    # Three exposed roof planes, tied into the principal pitch at the back.
    a,b,c,d = (-598,-1450,704),(598,-1450,704),(232,-1050,778),(-232,-1050,778)
    m.poly(TILE,a,b,c,d)
    m.poly(TILE,b,(598,-1050,704),c)
    m.poly(TILE,(-598,-1050,704),a,d)
    m.sweep(TILE,(-598,-1450,598,-1050),[(0,697),(0,704)],"FRL")
    m.sweep("Flat:metal",(-598,-1450,598,-1050),[(0,689),(9,690),(10,702),(0,702)],"FRL")
    for p,q in ((a,d),(b,c)):
        town.tube(m,TILE,p,q,10)


def central_hip(m):
    """Stop the main eaves inside the end pavilions, with unequal pitches at the hips."""
    x,y,r = 1142,1090,641
    a,b = (-r,0,1055),(r,0,1055)
    fl,fr,br,bl = (-x,-y,730),(x,-y,730),(x,y,730),(-x,y,730)
    for poly in ((fl,fr,b,a),(fr,br,b),(br,bl,a,b),(bl,fl,a)):
        m.poly(TILE,*poly)
    m.poly(TRIM,(-x,y,718),(x,y,718),(x,-y,718),(-x,-y,718))
    m.sweep(TILE,(-x,-y,x,y),[(0,718),(0,730)])
    if m.level<2:
        for p,q in ((a,b),(fl,a),(fr,b),(br,b),(bl,a)):
            town.tube(m,TILE,p,q,13)
        m.sweep("Flat:metal",(-x,-y,x,y),[(0,710),(10,710),(11,723),(0,723)],"FB")
    for j in range(3):
        t = (j+.5)/3
        u,v = x+(r-x)*t,y*(1-t)
        m.solid(-u,-v,718+112*j,u,v,830+112*j)


def roofing(m):
    m.sweep(STONE,OUTSIDE,[(0,677),(9,677),(9,691),(14,694),(14,699),(22,707),(22,718),(0,718)])
    central_hip(m)
    for k in (-1,1):
        cx = k*1460
        m.box(WALL,cx-340,-1050,718,cx+340,1050,771)
        wing = (cx-340,-1064,cx+340,1064)
        m.sweep(STONE,wing,[(-14,731),(0,731),(0,746),(7,750),(7,758),(21,763),(21,771),(-14,771)])
        town.hip(m,wing,771,TILE,pitch=28,eave=43)
        m.solid(cx-340,-1050,718,cx+340,1050,771)
        for side in "FB":
            wall = town.Side(m,OUTSIDE,side)
            x = 1800 + 1121*k
            wall.block(STONE,x-20,0,x+20,749,0,13,c=1)
            if not m.level:
                for z in range(68,742,48):
                    left,right = (x-28,x+20) if ((z-68)//48)%2 else (x-20,x+33)
                    wall.block(STONE,left,z,right,z+46,12,16,c=1)
            # Lead rainwater goods at the junctions with the higher end pavilions.
            x = k*1070
            y = -1 if side == "F" else 1
            if m.level < 2:
                p,q = (x,1071*y,651),(x,1097*y,686)
                turn(m,"Flat:metal",x,1071*y,[(7,6),(7,651)],8)
                stick(m,"Flat:metal",p,q,7,n=8)
                turn(m,"Flat:metal",x,1097*y,[(7,686),(8,718)],8)
                for z in (25,146,306,473,619):
                    turn(m,IRON,x,1071*y,[(9,z),(9,z+5)],8)
        # Tall granite chimney stacks with a pair of flued clay pots.
        x = k*830
        m.box(STONE,x-54,-656,805,x+54,-563,1053,True,2)
        m.box(STONE,x-63,-663,1053,x+63,-556,1073,True,1.8)
        m.solid(x-54,-656,805,x+54,-563,1102)
        if not m.level:
            for z in range(852,1050,32):
                m.sweep("Flat:lead",(x-54,-656,x+54,-563),[(.4,z),(.4,z+1.6)])
        for u in (-26,26):
            turn(m,"Flat:clay",x+u,-610,[(15,1073),(12,1100),(16,1102),(16,1110),(9,1110)],8)
            turn(m,"Flat:soot",x+u,-610,[(10,1103),(10,1108)],8,True)


def lanterns(m):
    for x in (-124,124):
        m.box(IRON,x-6,-1055,179,x+6,-1050,208,True,1)
        m.box(IRON,x-2,-1077,181,x+2,-1055,186,True)
        turn(m,IRON,x,-1075,[(1.5,168),(5,175),(4,178),(10,181),(10,184)],4,True)
        turn(m,"Glass:wax",x,-1075,[(9,184),(14,209)],4,True)
        turn(m,IRON,x,-1075,[(17,209),(17,212),(5,220),(2,225)],4,True)
        if not m.level:
            for i in (-1,1):
                for j in (-1,1):
                    stick(m,IRON,(x+i*6,-1075+j*6,183),(x+i*10,-1075+j*10,210),1.35,n=4)
            turn(m,"Gloss:brass",x,-1075,[(3,223),(3,227)],6,True)


def foliage(m, rng, pos, spread, length, count, colour=None):
    """Two-sided curved sprays. Irregular branching breaks up the clipped topiary silhouette."""
    x,y,z = pos
    for i in range(count):
        a,b = rng.random()*2*pi,rng.random()*2*pi
        r = rng.random()**.5*spread
        root = (x+r*cos(a),y+r*sin(a),z+spread*rng.uniform(-.75,.65))
        l = length*rng.uniform(.65,1.3)
        tip = town.add(root,(cos(b),sin(b),rng.uniform(-.52,1.2)),l)
        seam = town.add(town.add(root,town.sub(tip,root),.54),town.Z,l*.26)
        w = (-sin(b)*l*.24,cos(b)*l*.24,0)
        poly = (root,town.add(seam,w,1),tip,town.add(seam,w,-1))
        shade = colour or rng.choice(("fern","bay","juniper","sage","juniper"))
        m.poly("Flat:"+shade,*poly)
        m.poly("Flat:"+shade,*poly[::-1])


def plant(m, x, y, z, h, kind):
    rng = Random(765+x+y)
    n = (18,9,6)[m.level]
    prof = [(.43,0),(.47,.1),(.60,.54),(.62,.67),(.60,.84),(.63,.9)]
    turn(m,"Flat:clay",x,y,[(a*h,z+b*h) for a,b in prof],n)
    turn(m,"Flat:rim",x,y,[(h*.62,z+h*.88),(h*.68,z+h*.9),(h*.68,z+h),(h*.57,z+h)],n)
    turn(m,"Flat:earth",x,y,[(h*.58,z+h*.95),(h*.58,z+h*.99)],n,True)
    base = z+h
    if z<10:
        m.solid(x-h*.46,y-h*.46,z,x+h*.46,y+h*.46,base)
    tree = kind == "olive"
    if tree:
        stick(m,"Flat:umber",(x,y,base-3),(x+6,y,base+h*1.35),5,3)
    count = (9,5,3)[m.level]
    for i in range(count):
        angle = i*2.39
        spread = rng.uniform(.26,.69)*h
        stem = (x+cos(angle)*spread,y+sin(angle)*spread,
                base+h*(rng.uniform(1.42,2.1) if tree else rng.uniform(.31,1.17)))
        if not m.level or tree:
            start = (x+3,y,base+h*(.8 if tree else -.04))
            stick(m,"Flat:umber" if tree else "Flat:fern",start,stem,2 if tree else 1,1,4)
        scale = (1,1.3,1.65)[m.level]
        foliage(m,rng,stem,h*.39,h*.30*scale,((50 if tree else 34),10,5)[m.level])
        if kind == "flower" and i%2 == 0:
            colour = "pearl" if rng.random()>.5 else "rose"
            foliage(m,rng,town.add(stem,town.Z,h*.35),h*.17,h*.21*scale,(15,6,2)[m.level],colour)


def grounds(m):
    # The town's terrain carries collision. Thin, above-grade courtyard stones dress the plot.
    for a,b,c,d in ((-2050,-1530,2050,-1050),(-2050,1050,2050,1240),
                    (-2050,-1050,-1800,1050),(1800,-1050,2050,1050)):
        m.box(PAVING,a,b,0,c,d,1.3)
    for x,y,z,h,kind in [(-449,-1345,3.8,66,"olive"),(451,-1343,3.8,69,"olive"),
                         (-256,-1126,3.8,40,"bay"),(261,-1120,3.8,38,"bay"),
                         (-829,-1162,1.3,69,"flower"),(830,-1155,1.3,57,"bay"),
                         (1456,-1140,1.3,55,"flower"),(-366,-1263,364,63,"flower"),
                         (392,-1264,364,61,"bay"),(171,-1250,364,42,"flower")]:
        plant(m,x,y,z,h,kind)
    if m.level == 2:
        return
    # A mature climber on the garage side of the porch.
    rng = Random(324)
    for index in range(3):
        start = (-594,-1412,2)
        for i in range(1,18):
            high = 39*i
            u = -586+11*sin(i*.88+index*2)
            v = -1412+26*cos(i*.88+index*2)
            end = (u,v,high)
            stick(m,"Flat:umber",start,end,3.1-i*.12,n=4)
            if i>=3:
                foliage(m,rng,end,22,18,14 if not m.level else 3)
                if i%5 == 0:
                    foliage(m,rng,end,17,13,6 if not m.level else 2,"pearl")
            start = end


def shell(level):
    m = town.Mesh(level)
    shell_walls(m)
    portico(m)
    roofing(m)
    lanterns(m)
    grounds(m)
    return m


def build(name):
    assert name == "Exterior"
    return [shell(i).faces for i in range(3)]


def solids(name):
    assert name == "Exterior"
    return shell(0).boxes

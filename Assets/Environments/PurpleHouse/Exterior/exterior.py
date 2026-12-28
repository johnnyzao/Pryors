"""Two-storey house. Local dimensions in cm, front -Y and pavement Z=0."""
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "Assets/Environments/TownBuildings"))
import houses as town

OUTSIDE = (-450, -470, 1380, 470)
INSIDE = (-430, -450, 1360, 450)
STONE, TRIM = town.STONE, town.TRIM
WALL, FLOOR = "Render:weather", "Floor:oak"
FRAME, IRON, GLASS = "Gloss:sash", "Flat:wrought", "Glass:street"
TINT = {"sash": "353732", "putty": "D0C9B9", "wrought": "262725", "street": "474F50",
        "skyward": "576464", "lining": "B1B6AF", "frost": "AFBEC2", "light": "C9D1D0",
        "steel": "696861", "ink": "27292A", "glass": "44585E", "chalk": "DFD7C8",
        "slate": "585E6A", "rust": "8F5847", "rope": "7D7768", "towel": "A1ACB2",
        "curtain": "948E80", "fern": "40503B", "shutter": "724924", "louvre":"916034",
        "drop":"4B3020", "canopy":"A49A89", "moss":"626E44", "umber":"512E21"}


def window(w, x, z, width, tall=False):
    """Sealed aluminium casements with a rendered inside return and stone sill."""
    m, side = w.m, w.name
    depth = 22 if side == "F" and z > 0 else 12
    u = x + 450 if side == "F" else 1380 - x
    a, b = u - width/2, u + width/2
    low, high = (z+5 if tall else z+98), z+244
    hole = (a, low, b, high)
    w.ring(STONE, hole, hole, 2, -20)
    if m.level < 2:
        w.block(STONE, a-7, low-6, b+7, low, 0, depth, c=.7)
        w.block(FRAME, a-5, high, b+5, high+6, 0, 4)
    for inner in (False, True):
        start, end = (b, a) if inner else (a, b)
        step = -1 if inner else 1
        paint = FRAME if not inner else "Flat:putty"
        rim = (start+6*step,low+6,end-6*step,high-6)
        face, pane = (-16,-12) if inner else (-4,-9)
        w.ring(paint,(start,low,end,high),rim,face)
        w.ring(paint,rim,rim,face,pane)
        w.quad("Glass:frost" if inner else GLASS,*rim,pane)
        if m.level < 2:
            for i in range(1, max(2, round(width/73))):
                centre = a + i*width/max(2,round(width/73))
                w.quad(paint,centre-step*2.7,low+6,centre+step*2.7,high-6,face)
                if not inner and not m.level:
                    w.block(FRAME,centre-2.7,low+6,centre+2.7,high-6,pane,face+.7,caps=False)
            if not tall and not m.level:
                w.quad(paint,start+6*step,high-41,end-6*step,high-37,face+.5)
    if side == "F" and m.level < 2:
        # A retracted shutter cassette and an occasional partly lowered slat blind.
        h = {-263:21,263:54,666:0,1110:34}[x] + (0 if not z else 8)
        if not tall:
            w.block("Flat:drop",a,high-h,b,high+2,0,3)
            if not m.level:
                for i in range(0,h,6):
                    w.block("Flat:louvre",a,high-i-4,b,high-i+1,3,5,ends=False)
        if not m.level:
            for p in (a-3,b):
                w.block(IRON,p,low,p+3,high,0,5)
    return hole


def storey(m, z):
    for side in town.SIDES:
        wall = town.Side(m, OUTSIDE, side)
        room = town.Side(m, INSIDE, side)
        holes = []
        if side in "FB":
            for x,width in ((-263,225),(263,188),(666,392),(1110,421)):
                holes.append(window(wall,x,z,width,z and side=="F" and x==666))
        if side == "F" and not z:
            holes.append((382,0,518,244))
            wall.ring(STONE, holes[-1],holes[-1],0,-20)
            m.box(STONE,-68,-495,0,68,-450,4)
            m.solid(-68,-495,0,68,-450,4)
            for x in (367,518):
                wall.block(STONE,x,0,x+15,244,0,6,c=1)
            wall.block(STONE,367,244,533,261,0,6,c=1)
        wall.wall(WALL,z,308 if not z else 632,holes)
        room.o = town.add(room.o,room.u,room.width)
        room.u = tuple(-n for n in room.u)
        room.wall(TRIM,z,308 if not z else 632,
                  [(wall.width-20-r,b,wall.width-20-l,t) for l,b,r,t in holes])
        if not z:
            ranges = ((0,367),(533,wall.width)) if side == "F" else ((0,wall.width),)
            for a,b in ranges:
                wall.block(STONE,a,0,b,43,0,4)
    top = 632 if z else 308
    for x in (-450,1360):
        m.solid(x,-450,z,x+20,450,top)
    m.solid(-450,450,z,1380,470,top)
    if z:
        m.solid(-450,-470,z,1380,-450,top)
    else:
        m.solid(-450,-470,0,-68,-450,308)
        m.solid(68,-470,0,1380,-450,308)
        m.solid(-68,-470,244,68,-450,308)
        for y0,y1,bottom in ((-450,-300,4),(-300,-100,254),(-100,450,4)):
            m.box(TRIM,430,y0,bottom,450,y1,308,True)
            m.solid(430,y0,bottom,450,y1,308)


def slabs(m):
    # Four rectangles close around the only stair opening. Keep collision exact.
    for a,b,c,d in ((-450,-470,1380,235),(-450,235,620,425),(1230,235,1380,425),(-450,425,1380,470)):
        m.poly(FLOOR,(a,b,328),(c,b,328),(c,d,328),(a,d,328))
        m.poly(TRIM,(a,d,308),(c,d,308),(c,b,308),(a,b,308))
        m.solid(a,b,308,c,d,328)
    m.sweep(WALL,OUTSIDE,[(0,308),(0,328)])
    m.sweep(TRIM,(620,235,1230,425),[(0,328),(0,308)])
    m.box(TRIM,-450,-470,632,1380,470,650,True)
    m.solid(-450,-470,632,1380,470,650)

def jardiniere(m, x, y, width, base, height):
    a,b = x - width/2, x + width/2
    m.box("Roof:terracotta", a,y-17,base,b,y+17,base+height,True,2)
    if m.level:
        return
    m.box("Flat:umber", a+2,y-14,base+height,b-2,y+14,base+height+1)
    for i in range(round(width/3)):
        u = a + 8 + ((i*11)%(width-16))
        v = y + 9 * math.cos(i*8)
        ang = i*2.399
        dx,dy = math.cos(ang),math.sin(ang)
        z = base + height
        h = 16 + 34 * abs(math.sin(i*4.4))
        s = 5 + 2 * math.sin(i*3)
        blade = [(u,v,z),(u+8*dx-s*dy,v+8*dy+s*dx,z+h*.66),
                 (u+24*dx,v+24*dy,z+h), (u+8*dx+s*dy,v+8*dy-s*dx,z+h*.68)]
        mat = "Flat:fern" if i%4 else "Flat:moss"
        m.poly(mat,*blade)
        m.poly(mat,*blade[::-1])


def balcony(m):
    # A deep loggia framed in ivory concrete, set to the right of the entrance.
    m.box(WALL,401,-623,290,1378,-469,328,True,1.3)
    m.box(WALL,401,-623,610,1378,-469,648,True,1.3)
    for x in (1345,):
        m.box(TRIM,x,-622,328,x+32,-469,610,True,1.2)
        m.solid(x,-622,328,x+32,-470,610)
    m.solid(401,-623,290,1378,-470,328)
    m.solid(401,-623,610,1378,-470,648)
    for z in (339,424):
        m.box(IRON,433,-612,z,1345,-605,z+5,True)
    pitch = (14,28,58)[m.level]
    for x in range(438,1345,pitch):
        m.box(IRON,x,-611,328,x+3,-607,424)
    for z in (339,424):
        m.box(IRON,433,-612,z,438,-470,z+5,True)
    for y in range(-600,-470,pitch):
        m.box(IRON,434,y,328,437,y+3,424)
    for x in (438,718,1012,1300):
        m.box(IRON,x,-613,328,x+6,-606,424)
    if m.level<2:
        for x,y,size,h in ((500,-550,91,36),(1180,-566,102,21),(1257,-532,57,38)):
            jardiniere(m,x,y,size,328,h)
        # One slatted folding seat, set a little back from the rail.
        m.box("Flat:shutter",828,-563,373,884,-515,378,True,1)
        for x in (830,880):
            m.box(IRON,x,-558,328,x+3,-555,374)
            m.box(IRON,x,-521,328,x+3,-518,418)
        for z in (388,398,408):
            m.box("Flat:louvre",828,-524,z,885,-518,z+8,True)
        # Timber roller blind between the balcony lights.
        m.box("Flat:drop",868,-479,328,900,-471,610)
        if not m.level:
            for z in range(330,610,6):
                m.box("Flat:louvre",868,-481,z,900,-478,z+5)
        # Fixed sliding timber screens parked at opposite sides.
        for x in (436,1320):
            for i in range(5):
                m.box("Flat:shutter",x+i*6,-597,328,x+i*6+4,-588,610)


def architecture(m):
    front = town.Side(m, OUTSIDE, "F")
    # A low stone wall and cantilevered canopy mark the existing entrance.
    front.block(STONE,312,0,367,291,0,10,c=1)
    front.block(WALL,533,0,600,289,0,1.5)
    front.block(STONE,382,244,518,288,0,4)
    m.box(WALL,-444,-569,289,414,-469,313,True,1)
    m.solid(-444,-569,289,401,-470,313)
    m.box(WALL,-450,-482,313,401,-469,347,True)
    def masonry(a,b,z0,z1):
        m.box(STONE,a,-475,z0,b,-470,z1,True)
        if m.level:
            return
        for row,z in enumerate(range(z0,z1,35)):
            x = a
            while x < b:
                end = min(b,x + (37 if x==a and row%2 else 76))
                if end-x>2:
                    m.box(STONE,x+.3,-478-(row%2)*.4,z+.3,end-.3,-475,min(z+35,z1)-.3,True,.55)
                x = end
    masonry(151,1380,0,92)
    masonry(151,1380,250,289)
    for a,b in ((151,169),(357,470),(862,899),(1321,1380)):
        masonry(a,b,92,250)
    masonry(-132,150,347,632)
    masonry(357,401,347,632)
    # The chimney exits through the low-pitched roof.
    m.box(WALL,956,-268,660,1060,-174,795,True,1)
    m.box(IRON,949,-275,795,1067,-167,801,True)
    m.box(IRON,964,-263,801,1053,-181,809)
    m.box(IRON,948,-275,809,1067,-167,814,True)
    m.solid(956,-268,660,1060,-174,814)
    town.antenna(m,801,-25,690,162)
    if not m.level:
        for z in range(23,290,27):
            for x,width in ((-138,55),):
                m.box(STONE,x,-482,z,x+width,-480,z+25,True,.6)
        for x in (-281,0,250,639,1100):
            m.box(IRON,x-11,-523,299 if x>400 else 287,x+11,-511,301 if x>400 else 289,True)
            m.box("Flat:putty",x-9,-522,298 if x>400 else 286,x+9,-512,299 if x>400 else 287,True)
        for x in (-425,1352):
            m.box("Flat:steel",x,-485,0,x+9,-475,650)
            for z in (28,150,279,378,579):
                m.box(IRON,x-2,-487,z,x+11,-470,z+3)
    balcony(m)
    m.box(WALL,-450,-531,626,1380,-470,661,True)
    jardiniere(m,124,-510,54,0,33)
    town.parapet(m,OUTSIDE,650,48,wall=WALL,cap=TRIM,floor=TRIM)
    town.hip(m,(-398,-418,1328,418),656,"Roof:terracotta",pitch=8,eave=21)
    for x in (-450,1360):
        m.solid(x,-470,650,x+20,470,698)
    for y in (-470,450):
        m.solid(-430,y,650,1360,y+20,698)


def shell(level):
    m = town.Mesh(level)
    storey(m,0)
    storey(m,328)
    slabs(m)
    architecture(m)
    return m


def build(name):
    assert name == "Exterior"
    return [shell(i).faces for i in range(3)]


def solids(name):
    return shell(0).boxes


if __name__ == "__main__":
    for level in range(3):
        part = shell(level)
        print(level, sum(len(v) // 18 for v in part.faces.values()), part.faces.keys())
    print(solids("Exterior"))


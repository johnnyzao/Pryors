"""Blender 4.5 source. Rebuild the 36 x 30 m study while retaining the original shop."""
import json
import math
import sys
from pathlib import Path
from random import Random

HALL = Path(__file__).parent.resolve()
SOURCE = HALL.parent / 'Architecture'
sys.dont_write_bytecode = True
sys.path.insert(0,str(SOURCE))
import workshop as w
from workshop import block as B, bar as C, hull, convex, sloped, extrude, section, Vector

# Use the approved author's metric UV mapping, packed GLB and collision exporter.
w.NAME='SM_MarketHall'
w.HERE=HALL
w.OUT=w.ROOT/'output/corner-market-10/hall'
source=json.loads((SOURCE/'manifest.json').read_text(encoding='utf-8'))

def surface(key):
    name='Market'+key
    src=source['materials'][name]
    maps=[(SOURCE/src[k]).resolve() for k in ('base','normal','orm')] if 'base' in src else None
    return w.material(name,maps,source['projection_cm'][name],src['color'],
                      src.get('emissive'),src.get('glass',False),src.get('unreal'))

(BLOCK,STONE,FLOOR,RENDER,GREEN,EGGSHELL,BULB,BLACK,STEEL,WINDOW,PALE,SAGE,TILE,ROOF,POT,LEAF)=(
    surface(k) for k in ('Plinth','Granite','Floor','Render','Bottle','Enamel','Diffuser',
                        'Iron','Fittings','Glass','Canvas','GreenCanvas','Ceramic','Roof','Clay','Leaf'))
assert w.specs.keys()==source['materials'].keys()

section('Pavement')
B(BLOCK,-1800,1800,1500,1660,-7,3.55)
for row in range(3):
    cuts=[-1800]+list(range(-1720 if row%2 else -1760,1800,80))+[1800]
    for a,b in zip(cuts,cuts[1:]):
        B(STONE,a+.19,b-.19,1500+row*46,1545.62+row*46,3.52,4)
for x in range(-1800,1800,100):
    B(STONE,x+.22,x+99.78,1638,1660,-7.3,4,.62)
hull('Pavement',-1800,1800,1500,1660,-7,4)

section('Shop shell')
B(FLOOR,-1780,1780,-1480,1480,-4,4)
B(STONE,-1780,1780,1480,1500,-4,4)
for s in (-1,1):
    B(RENDER,s*1780,s*1800,-1500,1480,-5,420)
    B(BLOCK,s*1800,s*1802,-1500,1480,-6,57)
    B(STONE,s*1800,s*1803,-1500,1480,57,61)
    B(BLOCK,s*1780,s*1778.5,-1480,1480,4,16)
    B(GREEN,s*1780,s*1778.7,-1480,1480,16,18.3)
    B(EGGSHELL,s*1780,s*1777.7,-1480,1480,412,419.9)
    B(GREEN,s*1780,s*1778.8,-1480,1480,289,294)
    hull('Side wall',s*1780,s*1800,-1500,1480,4,420)
B(RENDER,-1780,1780,-1500,-1480,-5,420)
B(BLOCK,-1780,1780,-1480,-1478,4,16)
B(GREEN,-1780,1780,-1480,-1478.4,16,18.3)
B(GREEN,-1780,1780,-1480,-1478.4,289,294)
B(EGGSHELL,-1780,1780,-1480,-1476,412,419.9)
B(RENDER,-1800,1800,-1500,1500,420,483)
hull('Shop floor',-1800,1800,-1500,1500,-4,4)
hull('Back wall',-1780,1780,-1500,-1480,4,420)
hull('Upper dwelling',-1800,1800,-1500,1500,420,783)

section('Ceiling services')
lights=[]
for x in range(-1400,1401,700):
    B(EGGSHELL,x-1.6,x+1.6,-1477,1230,416,420)
    for y in range(-1150,1151,575):
        lights.append([x,y,406])
        B(EGGSHELL,x-17,x+17,y-80,y+80,409.5,416,.95)
        B(BLOCK,x-15,x+15,y-77,y+77,409,409.5)
        for dx in (-8.4,8.4):
            C(BULB,(x+dx,y-74,407.6),(x+dx,y+74,407.6),1.6,6)
            for s in (-1,1):
                B(EGGSHELL,x+dx-2.8,x+dx+2.8,y+s*73.9,y+s*77,405.6,409.5)
        for dx in (-16,16):
            B(EGGSHELL,x+dx-.87,x+dx+.87,y-78,y+78,405.8,409.5)
B(EGGSHELL,-1778,1778,-1478,-1474,412,418)
# Shallow ceiling ribs between, never across, the long lighting runs.
for x in (-1050,-350,350,1050):
    B(RENDER,x-11,x+11,-1480,1480,386,420)
    B(EGGSHELL,x-13,x+13,-1480,1480,384,387)
    for s in (-1,1):
        B(EGGSHELL,x-16,x+16,s*1480,s*1464,374,385)
    for y in (-873,291,1270):
        B(EGGSHELL,x+32,x+91,y-29,y+29,417,420)
        B(BLACK,x+35,x+88,y-26,y+26,416.3,417)
        for i in range(12):
            B(EGGSHELL,x+36,x+87,y-25+i*4,y-22.1+i*4,415,416.3)
for x in (-1570,-820,0,820,1570):
    B(EGGSHELL,x-40,x+40,-1480,-1476,320,369)
    B(BLACK,x-37,x+37,-1476,-1475.3,323,366)
    for z in range(324,365,4):
        B(BLOCK,x-36,x+36,-1475.3,-1473.5,z,z+2)

section('Distribution')
# Keep the equipment above the stock line on the right wall.
B(EGGSHELL,1771,1780,1192,1245,303,361,1)
B(BLOCK,1770.4,1771,1194,1243,305,359)
B(EGGSHELL,1769,1770.4,1195,1242,306,358,.55)
B(BLACK,1768.5,1769,1206,1231,334,345)
B(STEEL,1768.3,1768.5,1208,1229,336,344)
for y in (1198,1236):
    C(EGGSHELL,(1776,y,361),(1776,y,420),1.12)
    C(STEEL,(1776,y,380),(1776,y,383),1.65)
C(BLACK,(1767,1199,319),(1769,1199,319),1.15)

section('Shop windows')
bays=(492,1000,1508)
for s in (-1,1):
    def front(m,a,b,*rest):
        B(m,s*a,s*b,*rest)
    for a,b in ((226,268),(716,776),(1224,1284),(1732,1800)):
        front(STONE,a,b,1480,1500,4,380)
        for z,top in ((4,60),(60,179),(179,303),(303,380)):
            front(STONE,a,b,1500,1502,z+.26,top-.24,.42)
    for x in bays:
        a,b=x-224,x+224
        front(BLOCK,a,b,1480,1500,4,60)
        for i in range(4):
            left=a+.2+i*112
            front(STONE,left,left+111.6,1500,1502,4.2,59.9,.45)
        front(BLOCK,a-1,b+1,1478,1505,60,63,.9)
        front(STONE,a,b,1480,1500,329,380)
        for left,right in ((a,a+7),(x-3,x+3),(b-7,b)):
            front(GREEN,left,right,1487,1496,63,329,.6)
            front(BLACK,left-.5,right+.5,1488.5,1494,63,329)
        for left,right in ((a+7,x-3),(x+3,b-7)):
            for z,h in ((63,6),(273,5),(322,7)):
                front(GREEN,left,right,1487,1496,z,z+h)
            for z,t in ((69,273),(278,322)):
                # Lower shopfront glass (69..273) is spawned at runtime by APryorsShopGlass so it can shatter and open.
                if z>=278:
                    front(WINDOW,left,right,1491.1,1491.7,z,t)
                for h in (z,t-1.4):
                    front(BLACK,left,right,1489.3,1494,h,h+1.4)
    # Twin telescoping leaves on each side slide behind the reveal.
    front(GREEN,220,226,1479.8,1499.5,4,316,.8)
    front(GREEN,222,227,1498,1502,4,316,.5)
    for shift,y in ((0,1465),(6,1473)):
        for a in (222,328):
            front(GREEN,a+shift,a+shift+6,y,y+6,5,316,.7)
        for z,h in ((5,24),(96,9),(310,6)):
            front(GREEN,228+shift,328+shift,y,y+6,z,z+h)
        front(WINDOW,228+shift,328+shift,y+3,y+3.6,29,310)
    for h in (77,123):
        C(STEEL,(225*s,1465,h),(225*s,1458.6,h),1.25)
    C(STEEL,(225*s,1458.6,76),(225*s,1458.6,124),1.43)
    # Pier, plinth, mullion and header collisions leave the 12 main shopfront bays open.
    for a,b in ((220,275),(716,776),(1224,1284),(1725,1800)):
        hull('Shopfront pier',a*s,b*s,1480,1500,4,380)
    for x in bays:
        a,b=x-224,x+224
        hull('Shopfront plinth',a*s,b*s,1480,1500,4,69)
        hull('Shopfront header',a*s,b*s,1480,1500,273,380)
        hull('Shopfront mullion',(x-3.5)*s,(x+3.5)*s,1485,1497,69,273)
B(STONE,-226,226,1480,1500,316,380)
B(GREEN,-220,220,1481,1501,316,322)
B(GREEN,-340,340,1463,1480,316.3,328)
B(BLACK,-340,340,1463,1480,316,316.3)
B(STEEL,-219.9,219.9,1479.6,1483,4,4.2)
hull('Entrance lintel',-220,220,1480,1500,316,380)
B(RENDER,-1800,1800,1480,1500,380,420)
hull('Lintel course',-1800,1800,1480,1500,380,420)
for x in (-108,108):
    B(EGGSHELL,x-73,x+73,1446,1462,411,420)
    B(BULB,x-69,x+69,1447,1461,409,411)

section('Fascia and awnings')
# The centre receives translated lettering. The two shorter wing panels keep the bays level.
for a,b in ((-1743,-628),(-571,571),(628,1743)):
    B(GREEN,a,b,1500,1516,383,476,.9)
    for z in (381,476):
        B(BLACK,a-2,b+2,1498,1518,z,z+2)
        B(GREEN,a-2,b+2,1514,1519,z+.7,z+1.6)
    for x in (a+3,b-3):
        B(BLACK,x-1,x+1,1516,1517.2,383,476)
for x,z,r in ((-515,388,1.8),(-508,391,.9),(-290,470,2),(-287,466,1.3),(216,388,3.8),(222,386,1.1),
              (-1718,390,2.7),(-754,390,1.5),(910,471,1.4),(1372,393,2.3),(1375,388,1.5)):
    C(STONE,(x,1515.8,z),(x,1516.12,z),r,5)
for s in (-1,1):
    for j,cx in enumerate(bays):
        m=PALE if (s==-1)!=(j==1) else SAGE
        a,b=s*cx-239,s*cx+239
        C(BLACK,(a,1508,369),(b,1508,369),4.6)
        sloped(m,a,b,1506,1632,373,322,1.5)
        C(STEEL,(a-1,1631,320.4),(b+1,1631,320.4),2.1)
        for x in (a+2,b-2):
            B(STEEL,x-2.8,x+2.8,1499,1504,278,314,.6)
            C(STEEL,(x,1504,287),(x,1631,318.5),1.6)
            C(BLOCK,(x,1504,287),(x,1550,298.4),2.1)
            C(BLACK,(x-3,1504,287),(x+3,1504,287),2.35)
        for i in range(16):
            left=a+(b-a)*i/16
            span=(b-a)/16
            curve=[(left+span*t/4,302-3*math.sin(math.pi*t/4)) for t in range(5)]
            def profile(y):
                return [(left,y,322)]+[(x,y,z) for x,z in curve]+[(left+span,y,322)]
            extrude(profile(1632),profile(1633.3),m)
        for t in (.25,.5,.75):
            x=a+(b-a)*t
            sloped(m,x-.6,x+.6,1506,1632,373.28,322.28,.36)

section('Upper facade')
B(RENDER,-1800,1800,-1500,1479,483,764)
B(TILE,-1800,1800,1479,1500,483,764)
for s in (-1,1):
    B(STONE,s*1774,s*1800,1500,1504,483,764)
    B(STONE,s*1800,s*1804,-1500,-1468,484,764)
    B(STONE,s*1800,s*1804,1464,1500,484,764)
    B(BLOCK,s*1800,s*1805,-1500,1500,464,480)
    B(STONE,s*1800,s*1807,-1500,1500,480,485)
    for y in range(-1440,1441,480):
        B(STONE,s*1800,s*1803,y-17,y+17,61,464)
        B(BLOCK,s*1800,s*1806,y-19,y+19,61,79)
    for x in (600,):
        B(STONE,s*x-26,s*x+26,1500,1504,381,764)
        B(BLOCK,s*x-28,s*x+28,1500,1507,379,391)
B(STONE,-1800,1800,-1506,-1500,464,483)
B(BLOCK,-1800,1800,-1503,-1500,2,60)
for x in range(-1690,1691,338):
    B(STONE,x-15,x+15,-1503,-1500,60,464)
    B(BLOCK,x-19,x+19,-1507,-1500,432,464)
for dx in (-1200,0,1200):
    for j,u in enumerate((-363,-111,121,360)):
        x=dx+u
        B(BLACK,x-46,x+46,1500,1503,496,733)
        for t in (-53,53):
            B(STONE,x+t-7,x+t+7,1500,1511,496,733,.65)
        B(STONE,x-60,x+60,1500,1512,733,750,.65)
        B(BLOCK,x-60,x+60,1500,1513,750,752,.5)
        drop=([0,5,0,12] if dx<0 else [0,0,0,0] if not dx else [0,8,2,0])[j]
        z0=504+6.4*drop
        B(EGGSHELL,x-42,x+42,1503,1504,z0,727)
        if drop:
            B(EGGSHELL,x-2.8,x+2.8,1503,1504,500,z0)
            B(STONE,x-42,x+42,1503,1505,500,504)
        # Thin front slats retain real pitch regardless of the bay width.
        for i in range(drop,35):
            z=504+i*6.4
            B(STONE,x-42,x+42,1504,1505.3,z,z+5.25)
        for t in (-43.5,43.5):
            B(BLACK,x+t-1.6,x+t+1.6,1503,1506,500,730)
        B(BLOCK,x-43,x+43,1503,1507,z0-4,z0+1)
# The gable and rear service windows are confined to the non-playable apartments.
for s in (-1,1):
    for y in (-1160,-740,-260,230,740,1160):
        B(BLACK,1800*s,1801*s,y-50,y+50,574,721)
        B(STONE,1801*s,1809*s,y-61,y+61,561,574,.8)
        B(STONE,1800*s,1806*s,y-59,y+59,721,734,.7)
        for t in (-54,54):
            B(STONE,1800*s,1805*s,y+t-5,y+t+5,574,721,.55)
        B(EGGSHELL,1801*s,1802*s,y-46,y+46,576,717)
        for i in range(19):
            B(STONE,1802*s,1803*s,y-46,y+46,577+i*7.3,583+i*7.3)
for x in range(-1600,1601,400):
    B(BLACK,x-49,x+49,-1501,-1500,578,721)
    B(STONE,x-62,x+62,-1508,-1500,566,578)
    B(STONE,x-60,x+60,-1505,-1500,721,734)
    for t in (-54,0,54):
        B(STONE,x+t-5,x+t+5,-1504,-1500,578,721)
    for i in range(12):
        B(BLOCK,x-48,x+48,-1503,-1501,612+i*9,620+i*9)
B(BLOCK,-1802,1802,-1501,1501,759,772)
B(STONE,-1808,1808,-1510,1510,772,779)
B(BLOCK,-1812,1812,-1514,1514,779,783)

section('Balconies')
for dx in (-1200,0,1200):
    B(STONE,dx-552,dx+552,1500,1588,483,495,2)
    B(BLOCK,dx-553,dx+553,1502,1590,490,493,1)
    B(STONE,dx-556,dx+556,1500,1592,495,499,1.6)
    hull('Balcony slab',dx-555,dx+555,1500,1592,483,499)
    for x in range(dx-540,dx+541,180):
        B(BLACK,x-2.25,x+2.25,1579,1584,499,592)
        B(BLACK,x-4.25,x+4.25,1577,1586,499,503)
        B(BLACK,x-3.4,x+3.4,1578,1585,581,586)
    for z in (506,520,571,586,591):
        B(BLACK,dx-544,dx+544,1580,1583,z,z+(3.4 if z==591 else 1.7))
        for x in (dx-540,dx+540):
            B(BLACK,x-1.5,x+1.5,1503,1582,z,z+(3.4 if z==591 else 1.7))
    for x in (dx-540,dx+540):
        for y in range(1510,1580,14):
            B(BLACK,x-.88,x+.88,y-.94,y+.94,506,591)
    # Bent straps use two narrow bands without invisible radial end caps.
    for i in range(72):
        x=dx-532.5+i*15
        B(BLACK,x-.81,x+.81,1580.7,1582.3,506,591)
        if i%2==0:
            for z in (513,579):
                def ring(rad):
                    return [(x+7.5+rad*math.sin(k*math.tau/8),z+rad*math.cos(k*math.tau/8)) for k in range(8)]
                outer,inner=ring(7.5),ring(6.15)
                for k in range(8):
                    coords=[outer[k-1],outer[k],inner[k],inner[k-1]]
                    p=[(u,1580,v) for u,v in coords]+[(u,1582.7,v) for u,v in coords]
                    convex(p,[(0,1,2,3),(4,5,6,7),(0,1,5,4),(2,3,7,6)],BLACK)
    hull('Balcony rail',dx-544,dx+544,1579,1584,499,594)
    for s in (-1,1):
        hull('Balcony end',dx+537*s,dx+543*s,1500,1579,499,594)

section('Clay roof and drainage')
for s in (-1,1):
    sloped(ROOF,-1818,1818,0,s*1524,1174,793,10)
    C(BLOCK,(-1815,s*1524,791),(1815,s*1524,791),6.2,10)
    C(STEEL,(-1816,s*1524,795),(1816,s*1524,795),5,10)
    for x in range(-1800,1801,120):
        C(BLACK,(x-1.7,s*1524,791),(x+1.7,s*1524,791),6.75)
# One closed gable volume, paired with the sloped convex collider.
ends=[[(x,-1524,783),(x,1524,783),(x,0,1164)] for x in (-1800,1800)]
extrude(*ends,RENDER)
extrude(*ends,None,collision='Roof core')
C(ROOF,(-1820,0,1172),(1820,0,1172),9.2,12)
for x in range(-1800,1801,60):
    C(ROOF,(x-1.5,0,1172),(x+1.5,0,1172),9.8,8)
for s in (-1,1):
    for x in ((-1772,1772) if s==1 else (-1772,-600,600,1772)):
        C(STEEL,(x,s*1511,20),(x,s*1511,737),5.4,8)
        C(STEEL,(x,s*1511,736),(x,s*1524,767),5.4,8)
        C(STEEL,(x,s*1524,766),(x,s*1524,791),5.4,8)
        C(STEEL,(x,s*1511,23),(x,s*1525,12),5.4,8)
        C(BLACK,(x,s*1524.6,12.4),(x,s*1525.4,11.8),4.7,8)
        for z in (32,167,313,449,613,729):
            C(BLACK,(x,s*1511,z),(x,s*1511,z+4.5),6.1,8)
            B(STEEL,x-2,x+2,s*1500,s*1511,z,z+4)
for x,y in ((-1500,-430),(-630,311),(640,-330),(1510,280)):
    B(RENDER,x-21,x+21,y-34,y+34,1040,1176)
    B(BLOCK,x-25,x+25,y-39,y+39,1173,1180)
    for u in (-17,17):
        for v in (-27,27):
            B(STONE,x+u-3,x+u+3,y+v-3,y+v+3,1180,1193)
    B(ROOF,x-28,x+28,y-42,y+42,1193,1199)

section('Balcony planters')
rng=Random(87)
pots=((-480,1544,114),(45,1549,69),(472,1543,91),(-1618,1538,98),(-775,1547,76),(920,1541,117),(1624,1546,93))
for k,(x,y,height) in enumerate(pots):
    base=499
    rim=base+height*.31
    radius=min(20,height*.2)
    def ring_at(z,r):
        return [(x+math.cos(i*math.tau/10)*r,y+math.sin(i*math.tau/10)*r,z) for i in range(10)]
    extrude(ring_at(base,radius*.7),ring_at(rim-4,radius),POT)
    extrude(ring_at(rim-4,radius*1.08),ring_at(rim,radius*1.08),POT)
    C(BLACK,(x,y,rim),(x,y,rim+.65),radius*.94,10)
    if k==1:
        # The smaller central rosemary has dried out on the exposed part of the balcony.
        foliage=BLOCK
    else:
        foliage=LEAF
    for branch in range(7):
        a=branch*2.4+k*.86
        run=(height*.215 if branch else 0)*rng.uniform(.8,1.15)
        root=Vector((x,y,rim))
        tip=Vector((x+run*math.cos(a),y+run*math.sin(a),base+height-rng.uniform(3,14)))
        C(BLACK,root,tip,.86,4)
        for t in range(6):
            theta=t*2.41+a
            start=root.lerp(tip,.42+.112*t)
            spread=height*rng.uniform(.12,.21)
            axis=Vector((math.cos(theta),math.sin(theta),rng.uniform(-.35,.8)))
            flank=Vector((-math.sin(theta),math.cos(theta),0))*spread*.32
            mid=start+axis*spread*.46
            end=start+axis*spread
            # Two-sided, faceted lanceolate leaves, four triangles per blade.
            points=[start,mid+flank,end,mid-flank+Vector((0,0,2.1))]
            convex(points,[(0,1,2),(0,2,3)],foliage)
            convex(points,[(0,1,3),(1,2,3)],foliage)
        if k in (2,3) and branch%2:
            C(POT,tip,tip+Vector((0,0,4)),3.45,5)

assert len(lights)==25
w.export({'axes': 'X right from street, +Y towards street, Z up. UE centimetres.',
          'mesh':w.NAME,'footprint_cm':[3600,3000], 'inner_floor_cm':[-1780,1780,-1480,1480,4],
          'entry_cm':[-220,220,1480,1500,4,316], 'sign_face_cm':[0,1516,430],
          'display_bays_cm':[[s*x-224,s*x+224] for s in (-1,1) for x in bays],
          'lights_cm':lights, 'clear_ceiling_cm':420,
          'pavement_cm':[-1800,1800,1500,1660,4]})

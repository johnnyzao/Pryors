"""Blender 4.5 source. Rebuild the 25.8 x 17.6 m K1 while retaining the original shop."""
import json
import math
import sys
from pathlib import Path
from random import Random

HALL = Path(__file__).parent.resolve()
SOURCE=HALL.parent/'Architecture'
sys.dont_write_bytecode = True
sys.path.insert(0,str(SOURCE))
import workshop as w
from workshop import block as B, bar as C, hull, convex, sloped, extrude, section, Vector

# Use the approved author's metric UV mapping, packed GLB and collision exporter.
w.NAME='SM_K1Hall'
w.HERE=HALL
w.OUT=w.ROOT/'output/porto-K1-build'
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
B(BLOCK,-1290,1290,880,1040,-7,3.55)
for row in range(3):
    cuts=[-1290]+list(range(-1250 if row%2 else -1210,1290,80))+[1290]
    for a,b in zip(cuts,cuts[1:]):
        B(STONE,a+.19,b-.19,880+row*46,925.62+row*46,3.52,4)
for x in range(-1290,1290,86):
    B(STONE,x+.22,x+85.78,1018,1040,-7.3,4,.62)
hull('Pavement',-1290,1290,880,1040,-7,4)

section('Shop shell')
B(FLOOR,-1270,1270,-860,860,-4,4)
B(STONE,-1270,1270,860,880,-4,4)
for s in (-1,1):
    B(RENDER,s*1270,s*1290,-880,860,-5,420)
    B(BLOCK,s*1290,s*1292,-880,860,-6,57)
    B(STONE,s*1290,s*1293,-880,860,57,61)
    B(BLOCK,s*1270,s*1268.5,-860,860,4,16)
    B(GREEN,s*1270,s*1268.7,-860,860,16,18.3)
    B(EGGSHELL,s*1270,s*1267.7,-860,860,412,419.9)
    B(GREEN,s*1270,s*1268.8,-860,860,289,294)
    hull('Side wall',s*1270,s*1290,-880,860,4,420)
B(RENDER,-1270,1270,-880,-860,-5,420)
B(BLOCK,-1270,1270,-860,-858,4,16)
B(GREEN,-1270,1270,-860,-858.4,16,18.3)
B(GREEN,-1270,1270,-860,-858.4,289,294)
B(EGGSHELL,-1270,1270,-860,-856,412,419.9)
B(RENDER,-1290,1290,-880,880,420,483)
hull('Shop floor',-1290,1290,-880,880,-4,4)
hull('Back wall',-1270,1270,-880,-860,4,420)
hull('Upper dwelling',-1290,1290,-880,880,420,783)

section('Ceiling services')
lights=[]
for x in range(-960,961,480):
    B(EGGSHELL,x-1.6,x+1.6,-857,610,416,420)
    for y in range(-540,541,540):
        lights.append([x,y,406])
        B(EGGSHELL,x-17,x+17,y-80,y+80,409.5,416,.95)
        B(BLOCK,x-15,x+15,y-77,y+77,409,409.5)
        for dx in (-8.4,8.4):
            C(BULB,(x+dx,y-74,407.6),(x+dx,y+74,407.6),1.6,6)
            for s in (-1,1):
                B(EGGSHELL,x+dx-2.8,x+dx+2.8,y+s*73.9,y+s*77,405.6,409.5)
        for dx in (-16,16):
            B(EGGSHELL,x+dx-.87,x+dx+.87,y-78,y+78,405.8,409.5)
B(EGGSHELL,-1268,1268,-858,-854,412,418)
# Shallow ceiling ribs between, never across, the long lighting runs.
for x in (-720,-240,240,720):
    B(RENDER,x-11,x+11,-860,860,386,420)
    B(EGGSHELL,x-13,x+13,-860,860,384,387)
    for s in (-1,1):
        B(EGGSHELL,x-16,x+16,s*860,s*844,374,385)
    for y in (-600,290,710):
        B(EGGSHELL,x+32,x+91,y-29,y+29,417,420)
        B(BLACK,x+35,x+88,y-26,y+26,416.3,417)
        for i in range(12):
            B(EGGSHELL,x+36,x+87,y-25+i*4,y-22.1+i*4,415,416.3)
for x in (-1110,-550,0,550,1110):
    B(EGGSHELL,x-40,x+40,-860,-856,320,369)
    B(BLACK,x-37,x+37,-856,-855.3,323,366)
    for z in range(324,365,4):
        B(BLOCK,x-36,x+36,-855.3,-853.5,z,z+2)

section('Distribution')
# Keep the equipment above the stock line on the right wall.
B(EGGSHELL,1261,1270,572,625,303,361,1)
B(BLOCK,1260.4,1261,574,623,305,359)
B(EGGSHELL,1259,1260.4,575,622,306,358,.55)
B(BLACK,1258.5,1259,586,611,334,345)
B(STEEL,1258.3,1258.5,588,609,336,344)
for y in (578,616):
    C(EGGSHELL,(1266,y,361),(1266,y,420),1.12)
    C(STEEL,(1266,y,380),(1266,y,383),1.65)
C(BLACK,(1257,579,319),(1259,579,319),1.15)

section('Shop windows')
bays=(492,1000)
for s in (-1,1):
    def front(m,a,b,*rest):
        B(m,s*a,s*b,*rest)
    for a,b in ((226,268),(716,776),(1224,1290)):
        front(STONE,a,b,860,880,4,380)
        for z,top in ((4,60),(60,179),(179,303),(303,380)):
            front(STONE,a,b,880,882,z+.26,top-.24,.42)
    for x in bays:
        a,b=x-224,x+224
        front(BLOCK,a,b,860,880,4,60)
        for i in range(4):
            left=a+.2+i*112
            front(STONE,left,left+111.6,880,882,4.2,59.9,.45)
        front(BLOCK,a-1,b+1,858,885,60,63,.9)
        front(STONE,a,b,860,880,329,380)
        for left,right in ((a,a+7),(x-3,x+3),(b-7,b)):
            front(GREEN,left,right,867,876,63,329,.6)
            front(BLACK,left-.5,right+.5,868.5,874,63,329)
        for left,right in ((a+7,x-3),(x+3,b-7)):
            for z,h in ((63,6),(273,5),(322,7)):
                front(GREEN,left,right,867,876,z,z+h)
            for z,t in ((69,273),(278,322)):
                # Lower shopfront glass (69..273) is spawned at runtime by APryorsShopGlass so it can shatter and open.
                if z>=278:
                    front(WINDOW,left,right,871.1,871.7,z,t)
                for h in (z,t-1.4):
                    front(BLACK,left,right,869.3,874,h,h+1.4)
    # Twin telescoping leaves on each side slide behind the reveal.
    front(GREEN,220,226,859.8,879.5,4,316,.8)
    front(GREEN,222,227,878,882,4,316,.5)
    for shift,y in ((0,845),(6,853)):
        for a in (222,328):
            front(GREEN,a+shift,a+shift+6,y,y+6,5,316,.7)
        for z,h in ((5,24),(96,9),(310,6)):
            front(GREEN,228+shift,328+shift,y,y+6,z,z+h)
        front(WINDOW,228+shift,328+shift,y+3,y+3.6,29,310)
    for h in (77,123):
        C(STEEL,(225*s,845,h),(225*s,838.6,h),1.25)
    C(STEEL,(225*s,838.6,76),(225*s,838.6,124),1.43)
    # Pier, plinth, mullion and header collisions leave the 8 main shopfront bays open.
    for a,b in ((220,275),(716,776),(1224,1290)):
        hull('Shopfront pier',a*s,b*s,860,880,4,380)
    for x in bays:
        a,b=x-224,x+224
        hull('Shopfront plinth',a*s,b*s,860,880,4,69)
        hull('Shopfront header',a*s,b*s,860,880,273,380)
        hull('Shopfront mullion',(x-3.5)*s,(x+3.5)*s,865,877,69,273)
B(STONE,-226,226,860,880,316,380)
B(GREEN,-220,220,861,881,316,322)
B(GREEN,-340,340,843,860,316.3,328)
B(BLACK,-340,340,843,860,316,316.3)
B(STEEL,-219.9,219.9,859.6,863,4,4.2)
hull('Entrance lintel',-220,220,860,880,316,380)
B(RENDER,-1290,1290,860,880,380,420)
hull('Lintel course',-1290,1290,860,880,380,420)
for x in (-108,108):
    B(EGGSHELL,x-73,x+73,826,842,411,420)
    B(BULB,x-69,x+69,827,841,409,411)

section('Fascia and awnings')
# The centre receives translated lettering. The two shorter wing panels keep the bays level.
for a,b in ((-1235,-35),(35,1235)):
    B(GREEN,a,b,880,896,383,476,.9)
    for z in (381,476):
        B(BLACK,a-2,b+2,878,898,z,z+2)
        B(GREEN,a-2,b+2,894,899,z+.7,z+1.6)
    for x in (a+3,b-3):
        B(BLACK,x-1,x+1,896,897.2,383,476)
for x,z,r in ((-515,388,1.8),(-508,391,.9),(-290,470,2),(-287,466,1.3),(216,388,3.8),(222,386,1.1),
              (-1208,390,2.7),(-754,390,1.5),(910,471,1.4),(1092,393,2.3),(1095,388,1.5)):
    C(STONE,(x,895.8,z),(x,896.12,z),r,5)
for s in (-1,1):
    for j,cx in enumerate(bays):
        m=PALE if (s==-1)!=(j==1) else SAGE
        a,b=s*cx-239,s*cx+239
        C(BLACK,(a,888,369),(b,888,369),4.6)
        sloped(m,a,b,886,1012,373,322,1.5)
        C(STEEL,(a-1,1011,320.4),(b+1,1011,320.4),2.1)
        for x in (a+2,b-2):
            B(STEEL,x-2.8,x+2.8,879,884,278,314,.6)
            C(STEEL,(x,884,287),(x,1011,318.5),1.6)
            C(BLOCK,(x,884,287),(x,930,298.4),2.1)
            C(BLACK,(x-3,884,287),(x+3,884,287),2.35)
        for i in range(16):
            left=a+(b-a)*i/16
            span=(b-a)/16
            curve=[(left+span*t/4,302-3*math.sin(math.pi*t/4)) for t in range(5)]
            def profile(y):
                return [(left,y,322)]+[(x,y,z) for x,z in curve]+[(left+span,y,322)]
            extrude(profile(1012),profile(1013.3),m)
        for t in (.25,.5,.75):
            x=a+(b-a)*t
            sloped(m,x-.6,x+.6,886,1012,373.28,322.28,.36)

section('Upper facade')
B(RENDER,-1290,1290,-880,859,483,764)
B(TILE,-1290,1290,859,880,483,764)
for s in (-1,1):
    B(STONE,s*1264,s*1290,880,884,483,764)
    B(STONE,s*1290,s*1294,-880,-848,484,764)
    B(STONE,s*1290,s*1294,844,880,484,764)
    B(BLOCK,s*1290,s*1295,-880,880,464,480)
    B(STONE,s*1290,s*1297,-880,880,480,485)
    for y in range(-810,811,405):
        B(STONE,s*1290,s*1293,y-17,y+17,61,464)
        B(BLOCK,s*1290,s*1296,y-19,y+19,61,79)
    for x in (() if s<0 else (0,)):
        B(STONE,s*x-26,s*x+26,880,884,381,764)
        B(BLOCK,s*x-28,s*x+28,880,887,379,391)
B(STONE,-1290,1290,-886,-880,464,483)
B(BLOCK,-1290,1290,-883,-880,2,60)
for x in range(-1110,1111,370):
    B(STONE,x-15,x+15,-883,-880,60,464)
    B(BLOCK,x-19,x+19,-887,-880,432,464)
for dx in (-640,640):
    for j,u in enumerate((-363,-111,121,360)):
        x=dx+u
        B(BLACK,x-46,x+46,880,883,496,733)
        for t in (-53,53):
            B(STONE,x+t-7,x+t+7,880,891,496,733,.65)
        B(STONE,x-60,x+60,880,892,733,750,.65)
        B(BLOCK,x-60,x+60,880,893,750,752,.5)
        drop=([0,5,0,12] if dx<0 else [0,0,0,0] if not dx else [0,8,2,0])[j]
        z0=504+6.4*drop
        B(EGGSHELL,x-42,x+42,883,884,z0,727)
        if drop:
            B(EGGSHELL,x-2.8,x+2.8,883,884,500,z0)
            B(STONE,x-42,x+42,883,885,500,504)
        # Thin front slats retain real pitch regardless of the bay width.
        for i in range(drop,35):
            z=504+i*6.4
            B(STONE,x-42,x+42,884,885.3,z,z+5.25)
        for t in (-43.5,43.5):
            B(BLACK,x+t-1.6,x+t+1.6,883,886,500,730)
        B(BLOCK,x-43,x+43,883,887,z0-4,z0+1)
# The gable and rear service windows are confined to the non-playable apartments.
for s in (-1,1):
    for y in (-660,-215,215,660):
        B(BLACK,1290*s,1291*s,y-50,y+50,574,721)
        B(STONE,1291*s,1299*s,y-61,y+61,561,574,.8)
        B(STONE,1290*s,1296*s,y-59,y+59,721,734,.7)
        for t in (-54,54):
            B(STONE,1290*s,1295*s,y+t-5,y+t+5,574,721,.55)
        B(EGGSHELL,1291*s,1292*s,y-46,y+46,576,717)
        for i in range(19):
            B(STONE,1292*s,1293*s,y-46,y+46,577+i*7.3,583+i*7.3)
for x in range(-1100,1101,440):
    B(BLACK,x-49,x+49,-881,-880,578,721)
    B(STONE,x-62,x+62,-888,-880,566,578)
    B(STONE,x-60,x+60,-885,-880,721,734)
    for t in (-54,0,54):
        B(STONE,x+t-5,x+t+5,-884,-880,578,721)
    for i in range(12):
        B(BLOCK,x-48,x+48,-883,-881,612+i*9,620+i*9)
B(BLOCK,-1292,1292,-881,881,759,772)
B(STONE,-1298,1298,-890,890,772,779)
B(BLOCK,-1302,1302,-894,894,779,783)

section('Balconies')
for dx in (-640,640):
    B(STONE,dx-552,dx+552,880,968,483,495,2)
    B(BLOCK,dx-553,dx+553,882,970,490,493,1)
    B(STONE,dx-556,dx+556,880,972,495,499,1.6)
    hull('Balcony slab',dx-555,dx+555,880,972,483,499)
    for x in range(dx-540,dx+541,180):
        B(BLACK,x-2.25,x+2.25,959,964,499,592)
        B(BLACK,x-4.25,x+4.25,957,966,499,503)
        B(BLACK,x-3.4,x+3.4,958,965,581,586)
    for z in (506,520,571,586,591):
        B(BLACK,dx-544,dx+544,960,963,z,z+(3.4 if z==591 else 1.7))
        for x in (dx-540,dx+540):
            B(BLACK,x-1.5,x+1.5,883,962,z,z+(3.4 if z==591 else 1.7))
    for x in (dx-540,dx+540):
        for y in range(890,960,14):
            B(BLACK,x-.88,x+.88,y-.94,y+.94,506,591)
    # Bent straps use two narrow bands without invisible radial end caps.
    for i in range(72):
        x=dx-532.5+i*15
        B(BLACK,x-.81,x+.81,960.7,962.3,506,591)
        if i%2==0:
            for z in (513,579):
                def ring(rad):
                    return [(x+7.5+rad*math.sin(k*math.tau/8),z+rad*math.cos(k*math.tau/8)) for k in range(8)]
                outer,inner=ring(7.5),ring(6.15)
                for k in range(8):
                    coords=[outer[k-1],outer[k],inner[k],inner[k-1]]
                    p=[(u,960,v) for u,v in coords]+[(u,962.7,v) for u,v in coords]
                    convex(p,[(0,1,2,3),(4,5,6,7),(0,1,5,4),(2,3,7,6)],BLACK)
    hull('Balcony rail',dx-544,dx+544,959,964,499,594)
    for s in (-1,1):
        hull('Balcony end',dx+537*s,dx+543*s,880,959,499,594)

section('Clay roof and drainage')
for s in (-1,1):
    sloped(ROOF,-1308,1308,0,s*904,1174,793,10)
    C(BLOCK,(-1305,s*904,791),(1305,s*904,791),6.2,10)
    C(STEEL,(-1306,s*904,795),(1306,s*904,795),5,10)
    for x in range(-1290,1291,120):
        C(BLACK,(x-1.7,s*904,791),(x+1.7,s*904,791),6.75)
# One closed gable volume, paired with the sloped convex collider.
ends=[[(x,-904,783),(x,904,783),(x,0,1164)] for x in (-1290,1290)]
extrude(*ends,RENDER)
extrude(*ends,None,collision='Roof core')
C(ROOF,(-1310,0,1172),(1310,0,1172),9.2,12)
for x in range(-1290,1291,60):
    C(ROOF,(x-1.5,0,1172),(x+1.5,0,1172),9.8,8)
for s in (-1,1):
    for x in ((-1262,1262) if s==1 else (-1262,-600,600,1262)):
        C(STEEL,(x,s*891,20),(x,s*891,737),5.4,8)
        C(STEEL,(x,s*891,736),(x,s*904,767),5.4,8)
        C(STEEL,(x,s*904,766),(x,s*904,791),5.4,8)
        C(STEEL,(x,s*891,23),(x,s*905,12),5.4,8)
        C(BLACK,(x,s*904.6,12.4),(x,s*905.4,11.8),4.7,8)
        for z in (32,167,313,449,613,729):
            C(BLACK,(x,s*891,z),(x,s*891,z+4.5),6.1,8)
            B(STEEL,x-2,x+2,s*880,s*891,z,z+4)
for x,y in ((-630,311),(640,-330)):
    B(RENDER,x-21,x+21,y-34,y+34,1040,1176)
    B(BLOCK,x-25,x+25,y-39,y+39,1173,1180)
    for u in (-17,17):
        for v in (-27,27):
            B(STONE,x+u-3,x+u+3,y+v-3,y+v+3,1180,1193)
    B(ROOF,x-28,x+28,y-42,y+42,1193,1199)

section('Balcony planters')
rng=Random(87)
pots=((-1080,924,114),(-510,929,69),(270,923,91),(1090,918,98))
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

assert len(lights)==15
w.export({'axes': 'X right from street, +Y towards street, Z up. UE centimetres.',
          'mesh':w.NAME,'footprint_cm':[2580,1760], 'inner_floor_cm':[-1270,1270,-860,860,4],
          'entry_cm':[-220,220,860,880,4,316], 'sign_face_cm':[-635,896,430],
          'display_bays_cm':[[s*x-224,s*x+224] for s in (-1,1) for x in bays],
          'lights_cm':lights, 'clear_ceiling_cm':420,
          'pavement_cm':[-1290,1290,880,1040,4]})
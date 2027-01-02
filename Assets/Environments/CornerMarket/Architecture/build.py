"""Blender 4.5 source for the walk-in market and its non-playable upstairs dwelling."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.resolve()))
sys.dont_write_bytecode=True
from workshop import *

STONE=material('MarketGranite','stone',80,(.88,.84,.83))
BLOCK=material('MarketPlinth','stone',80,(.60,.60,.59))
RENDER=material('MarketRender','wall',300,(1.,.98,.93))
EGGSHELL=material('MarketEnamel','white',100,(.89,.85,.77))
BLACK=material('MarketIron','lamp',100,(.54,.46,.43))
GREEN=material('MarketBottle','gate',200,(.46,.53,.36))
STEEL=material('MarketFittings','steel',100,(.8,.78,.74))
WINDOW=material('MarketGlass',tint=(.195,.296,.29),glass=True)
BULB=material('MarketDiffuser',tint=(.8,.77,.71),emission=(3.1,2.93,2.52))
fabric=[HERE/'maps/T_Canvas_BaseColor.png',SHARED/'ochre/ochre_normal.png',SHARED/'ochre/ochre_orm.png']
PALE=material('MarketCanvas',fabric,55)
SAGE=material('MarketGreenCanvas',fabric,55,(.34,.49,.39))
FLOOR=material('MarketFloor',[HERE/'maps'/f'T_Floor_{k}.png' for k in ('BaseColor','Normal','ORM')],240,(.89,.90,.94))
ROOF=material('MarketRoof',[TOWN/'T_Town_RoofTile_BaseColor.png',HERE/'maps/T_Roof_Normal.png',TOWN/'T_Town_RoofTile_ORM.png'],
              200,(.74,.22,.115),unreal='/Game/Pryors/Art/Town/MI_Town_Roof_terracotta')
TILE=material('MarketCeramic',[HERE/'maps'/f'T_Ceramic_{k}.png' for k in ('BaseColor','Normal','ORM')],120)
B=block
C=bar

section('Stone sidewalk')
B(BLOCK,-600,600,450,595,-7,3.55)
for row in range(3):
    ends=[-600]+list(range(-520 if row%2 else -560,600,80))+[600]
    for a,b in zip(ends,ends[1:]):
        B(STONE,a+.19,b-.19,450+row*41.4,491+row*41.4,3.52,4,.32)
for x in range(-600,600,100):
    B(STONE,x+.22,x+99.78,574.3,595,-7.3,4,.66)
hull('Pavement',-600,600,450,595,-7,4)

section('Shop shell')
B(FLOOR,-580,580,-430,430,-4,4)
B(STONE,-580,580,430,450,-4,4)
for s in (-1,1):
    B(RENDER,s*580,s*600,-450,430,-5,320)
    B(BLOCK,s*600,s*602,-450,430,-6,57)
    B(STONE,s*600,s*603,-450,430,57,61)
    B(BLOCK,s*580,s*578.5,-430,430,4,16)
    B(GREEN,s*580,s*578.7,-430,430,16,18.3)
    B(EGGSHELL,s*580,s*577.7,-430,430,312,319.9)
    B(GREEN,s*580,s*578.8,-430,430,241,245)
    hull('Side wall',s*580,s*600,-450,430,4,320)
B(RENDER,-580,580,-450,-430,-5,320)
B(BLOCK,-580,580,-430,-428,4,16)
B(GREEN,-580,580,-430,-428.4,16,18.3)
B(GREEN,-580,580,-430,-428.4,241,245)
B(EGGSHELL,-580,580,-430,-426,312,319.9)
B(RENDER,-600,600,-450,450,320,367)
hull('Shop floor',-600,600,-450,450,-4,4)
hull('Back wall',-580,580,-450,-430,4,320)
hull('Upper dwelling',-600,600,-450,450,320,648)

section('Ceiling services')
lights=[]
for x in (-365,0,365):
    B(EGGSHELL,x-1.6,x+1.6,-427,284,316,320)
    for y in (-210,210):
        lights.append([x,y,306])
        B(EGGSHELL,x-14.5,x+14.5,y-72,y+72,309.5,316,1.1)
        B(BLOCK,x-12.8,x+12.8,y-69,y+69,309,309.5)
        for dx in (-7.2,7.2):
            C(BULB,(x+dx,y-66,307.6),(x+dx,y+66,307.6),1.6)
            for s in (-1,1):
                B(EGGSHELL,x+dx-2.8,x+dx+2.8,y+s*65,y+s*69,305.6,309.5,.4)
        for dx in (-13.6,13.6):
            B(EGGSHELL,x+dx-.87,x+dx+.87,y-71,y+71,305.8,309.5)
B(EGGSHELL,-580,580,-429,-424.5,312,318)
for x in (-244,244):
    B(EGGSHELL,x-29,x+29,-314,-260,317,320)
    B(BLACK,x-26,x+26,-312,-262,316.3,317)
    for i in range(12):
        B(EGGSHELL,x-25,x+25,-311+i*4,-308.2+i*4,315,316.3)
for s in (-1,1):
    x=512*s
    B(EGGSHELL,x-27,x+27,-430,-426,259,297)
    B(BLACK,x-24,x+24,-426,-425.3,262,294)
    for z in range(263,294,4):
        B(BLOCK,x-23,x+23,-425.3,-423.5,z,z+2)

section('Electrical panel')
B(EGGSHELL,571,580,261,300,171,221,1)
B(BLOCK,570.4,571,263,298,173,219)
B(EGGSHELL,569,570.4,263.5,297.5,173.6,218.5,.55)
B(BLACK,568.5,569,273,289,202,210)
B(STEEL,568.3,568.5,275,287,203.5,209)
for y in (269,292):
    C(EGGSHELL,(576,y,221),(576,y,320),1.12)
    C(STEEL,(576,y,246),(576,y,249),1.65)
C(BLACK,(567,266,190),(569,266,190),1.15)
B(EGGSHELL,573,580,286,296,145,158,.5)
B(BLOCK,572,573,288,294,147,156)
B(EGGSHELL,571,572,289,293,149,155)
C(EGGSHELL,(576,291,158),(576,291,171),.9)

section('Shop windows')
for s in (-1,1):
    def front(m,a,b,*rest):
        B(m,s*a,s*b,*rest)
    # Deep stone piers and cut stones below both panes.
    for a,b in ((106,142),(513,600)):
        front(STONE,a,b,430,450,4,303)
        for z,top in ((4,60),(60,179),(179,303)):
            front(STONE,a,b,450,452,z+.26,top-.24,.42)
    front(BLOCK,142,513,430,450,4,60)
    for i in range(4):
        a=142.2+i*92.75
        front(STONE,a,a+92.35,450,452,4.2,59.9,.45)
    front(BLOCK,141,514,428,455,60,63,.9)
    front(STONE,142,513,430,450,263,303)
    for a,b in ((142,149),(325,331),(506,513)):
        front(GREEN,a,b,437,446,63,263,.6)
        front(BLACK,a-.5,b+.5,438.5,444,63,263)
    for z,h in ((63,6),(226,5),(256,7)):
        front(GREEN,149,325,437,446,z,z+h)
        front(GREEN,331,506,437,446,z,z+h)
    for a,b in ((149,325),(331,506)):
        for z,t in ((69,226),(231,256)):
            # Lower shopfront glass (69..226) is spawned at runtime by APryorsShopGlass.
            if z>=231:
                front(WINDOW,a,b,441.1,441.7,z,t)
            for h in (z,t-1.4):
                front(BLACK,a,b,439.3,444,h,h+1.4)
    # Open leaves slide against the inner side of the display wall.
    front(GREEN,100,106,429.8,449.5,4,254,.8)
    front(GREEN,102,107,448,452,4,254,.5)
    for a in (108,202):
        front(GREEN,a,a+6,420,426,5,251,.7)
    for z,h in ((5,24),(96,9),(245,6)):
        front(GREEN,114,202,420,426,z,z+h)
    front(WINDOW,114,202,423,423.6,29,245)
    for h in (77,123):
        C(STEEL,(111*s,420,h),(111*s,413,h),1.25)
    C(STEEL,(111*s,413,76),(111*s,413,124),1.43)
    # Pier, plinth, mullion and header collisions leave the 4 main shopfront bays open.
    for a,b in ((100,149),(506,600)):
        hull('Shopfront pier',a*s,b*s,430,450,4,303)
    hull('Shopfront plinth',149*s,506*s,430,450,4,69)
    hull('Shopfront header',149*s,506*s,430,450,226,303)
    hull('Shopfront mullion',325*s,331*s,435,447,69,226)
B(STONE,-106,106,430,450,254,303)
B(GREEN,-100,100,431,451,254,260)
B(GREEN,-208,208,418,430,254.2,260)
B(BLACK,-208,208,418,430,254,254.2)
B(EGGSHELL,-57,57,403,417,311,320)
B(BULB,-51,51,404,416,309,311)
B(STEEL,-99.9,99.9,429.6,433,4,4.32)
hull('Entrance lintel',-100,100,430,450,254,303)
B(RENDER,-600,600,430,450,303,320)
hull('Lintel course',-600,600,430,450,303,320)

section('Fascia and awnings')
B(GREEN,-543,543,450,466,307,363,.9)
for z in (305,363):
    B(BLACK,-545,545,448,468,z,z+2)
    B(GREEN,-545,545,464,469,z+.7,z+1.6)
for x in (-540,540):
    B(BLACK,x-1,x+1,466,467.2,307,363)
# Chips are kept off the artwork and concentrated at the exposed lower lip.
for x,z,w in ((-505,311,1.8),(-498,313,.9),(-290,350,2),(-287,346,1.3),(216,314,3.8),(222,312,1.1),(215,310,2.4)):
    C(STONE,(x,465.8,z),(x,466.12,z),w,5)
for s,m in ((-1,PALE),(1,SAGE)):
    a,b=sorted((s*117,s*539))
    C(BLACK,(a,458,299),(b,458,299),4.6)
    sloped(m,a,b,456,563,303,267,1.5)
    C(STEEL,(a-1,562,265.4),(b+1,562,265.4),2.1)
    for x in (a+2,b-2):
        B(STEEL,x-2.8,x+2.8,449,454,224,261,.6)
        C(STEEL,(x,454,236),(x,562,264),1.6)
        C(BLOCK,(x,454,236),(x,498,247.4),2.1)
        C(BLACK,(x-3,454,236),(x+3,454,236),2.35)
    # A scalloped cloth valance built as thin prism segments, shared hem pitch.
    for i in range(14):
        left=a+(b-a)*i/14
        span=(b-a)/14
        curve=[(left+span*t/4,248-3*math.sin(math.pi*t/4)) for t in range(5)]
        def profile(y):
            return [(left,y,267)]+[(x,y,z) for x,z in curve]+[(left+span,y,267)]
        extrude(profile(563),profile(564.3),m)
    for t in (.25,.5,.75):
        x=a+(b-a)*t
        sloped(m,x-.6,x+.6,456,563,303.28,267.28,.36)

section('Upper facade')
B(RENDER,-600,600,-450,429,367,648)
B(TILE,-600,600,429,450,367,648)
for s in (-1,1):
    B(STONE,s*574,s*600,450,454,367,648)
    B(STONE,s*600,s*604,-450,-418,368,648)
    B(STONE,s*600,s*604,414,450,368,648)
    B(BLOCK,s*600,s*605,-450,450,348,364)
    B(STONE,s*600,s*607,-450,450,364,369)
# Four stone-framed French doors with lowered roller shutters.
for j,x in enumerate((-363,-111,121,360)):
    B(BLACK,x-46,x+46,450,453,380,617)
    for u in (-53,53):
        B(STONE,x+u-7,x+u+7,450,461,380,617,.65)
    B(STONE,x-60,x+60,450,462,617,634,.65)
    B(BLOCK,x-60,x+60,450,463,634,636,.5)
    B(EGGSHELL,x-42,x+42,453,454,388,611)
    for i in range(35):
        h=388+i*6.4
        B(STONE,x-42,x+42,454,455.3,h,h+5.25)
    for u in (-43.5,43.5):
        B(BLACK,x+u-1.6,x+u+1.6,453,456,384,614)
    B(BLOCK,x-43,x+43,453,457,384,389)
# Small service windows along exposed gable faces; the retail walls remain uninterrupted.
for s in (-1,1):
    for y in (-186,166):
        B(BLACK,600*s,601*s,y-50,y+50,458,605)
        B(STONE,601*s,609*s,y-61,y+61,445,458,.8)
        B(STONE,600*s,606*s,y-59,y+59,605,618,.7)
        for t in (-54,54):
            B(STONE,600*s,605*s,y+t-5,y+t+5,458,605,.55)
        B(EGGSHELL,601*s,602*s,y-46,y+46,460,601)
        for i in range(19):
            B(STONE,602*s,603*s,y-46,y+46,461+i*7.3,467+i*7.3)
B(BLOCK,-602,602,-451,451,643,656)
B(STONE,-608,608,-460,460,656,663)
B(BLOCK,-612,612,-464,464,663,667)

section('Balcony')
B(STONE,-552,552,450,538,367,379,2)
B(BLOCK,-553,553,452,540,374,377,1)
B(STONE,-556,556,450,542,379,383,1.6)
hull('Balcony slab',-555,555,450,542,367,383)
for x in (-540,-360,-180,0,180,360,540):
    B(BLACK,x-2.25,x+2.25,529,534,383,476,.55)
    B(BLACK,x-4.25,x+4.25,527,536,383,387)
    B(BLACK,x-3.4,x+3.4,528,535,465,470)
for z in (390,404,455,470,475):
    B(BLACK,-544,544,530,533,z,z+(3.4 if z==475 else 1.7))
    for x in (-540,540):
        B(BLACK,x-1.5,x+1.5,453,532,z,z+(3.4 if z==475 else 1.7))
for x in (-540,540):
    for y in range(460,530,14):
        B(BLACK,x-.88,x+.88,y-.94,y+.94,390,475)
for i in range(72):
    x=-532.5+i*15
    B(BLACK,x-.81,x+.81,530.7,532.3,390,475)
    if i%2==0:
        for z in (397,463):
            # Bent strap in a continuous loop, placed between adjacent balusters.
            def ring(rad):
                return [(x+7.5+rad*math.sin(k*math.tau/10),z+rad*math.cos(k*math.tau/10)) for k in range(10)]
            outer,inner=ring(7.5),ring(6.15)
            for k in range(10):
                coords=[outer[k-1],outer[k],inner[k],inner[k-1]]
                # A hollow ornamental strap needs only the exposed faces.
                p=[(u,530,v) for u,v in coords]+[(u,533,v) for u,v in coords]
                convex(p,[(0,1,2,3),(4,5,6,7),(0,1,5,4),(2,3,7,6)],BLACK)
hull('Balcony rail',-544,544,529,534,383,478)
for s in (-1,1):
    hull('Balcony end',537*s,543*s,450,529,383,478)

section('Clay roof and drainage')
pitch=175/474
for s in (-1,1):
    sloped(ROOF,-618,618,0,s*474,852,677,10)
    C(BLOCK,(-615,s*474,675),(615,s*474,675),6.2,10)
    C(STEEL,(-616,s*474,679),(616,s*474,679),5,10)
    for x in range(-600,601,120):
        C(BLACK,(x-1.7,s*474,675),(x+1.7,s*474,675),6.75)
# Continuous gable core, including ceiling cap.
ends=[[(x,-474,667),(x,474,667),(x,0,842)] for x in (-600,600)]
extrude(*ends,RENDER)
extrude(*ends,None,collision='Roof core')
C(ROOF,(-620,0,850),(620,0,850),9.2,12)
for x in range(-600,601,60):
    C(ROOF,(x-1.5,0,850),(x+1.5,0,850),9.8,10)
for x in (-572,572):
    C(STEEL,(x,461,20),(x,461,621),5.4,10)
    C(STEEL,(x,461,620),(x,474,651),5.4,10)
    C(STEEL,(x,474,650),(x,474,675),5.4,10)
    C(STEEL,(x,461,23),(x,475,12),5.4,10)
    C(BLACK,(x,474.6,12.4),(x,475.4,11.8),4.7,10)
    for z in (32,167,313,449,613):
        C(BLACK,(x,461,z),(x,461,z+4.5),6.1,10)
        B(STEEL,x-2,x+2,450,461,z,z+4)
B(RENDER,380,422,-261,-193,728,864)
B(BLOCK,376,426,-266,-188,861,868)
for x in (384,418):
    for y in (-254,-199):
        B(STONE,x-3,x+3,y-3,y+3,868,881)
B(ROOF,373,429,-269,-185,881,887)

section('Balcony planters')
# Use the existing granite aggregate for porous earthenware and the wall grain for matte foliage.
POT=material('MarketClay','stone',80,(.88,.275,.126))
LEAF=material('MarketLeaf','wall',100,(.13,.205,.04))
from random import Random
rng=Random(87)
for k,(x,y,height) in enumerate(((-480,494,114),(45,499,69),(472,493,91))):
    base=383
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
            spread=height*rng.uniform(.09,.17)
            axis=Vector((math.cos(theta),math.sin(theta),rng.uniform(-.35,.8)))
            flank=Vector((-math.sin(theta),math.cos(theta),0))*spread*.32
            mid=start+axis*spread*.46
            end=start+axis*spread
            # Two-sided, faceted lanceolate leaves, four triangles per blade.
            points=[start,mid+flank,end,mid-flank+Vector((0,0,2.1))]
            convex(points,[(0,1,2),(0,2,3)],foliage)
            convex(points,[(0,1,3),(1,2,3)],foliage)
        if k==2 and branch%2:
            C(POT,tip,tip+Vector((0,0,4)),3.45,5)

export({'axes':'X right from street, +Y towards street, Z up. UE centimetres.',
        'entry_cm':[-100,100,430,450,4,254], 'sign_face_cm':[0,466,335],
        'lights_cm':lights, 'clear_ceiling_cm':320})

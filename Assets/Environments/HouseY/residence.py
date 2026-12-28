"""Freestanding dressing for House Y. Keep the centre lines and both stair landings clear."""
import math
import interior as lib

k = lib.kit
prop = lib.place_prop
W, D, B, C = lib.WOOD, "Flat:iron", "Gloss:brass", lib.CLOTH
R, V, M = lib.FABRIC, lib.WEAVE, lib.MAT


def reading(p, fabric):
    prop(p,"Sofa",(1,1.14,1))
    for dy in (-76,67):
        k.cushion(p.to(1,dy,58,dy*.12),C if dy<0 else fabric,40)
    k.lamp(p.to(4,148),158,C,B,28,False)
    k.rug(p.to(117,0,-2),342,237,fabric,C,"Flat:clay",5)
    prop(p.to(134,1,2),"Table",(.96,1.16,.60))
    t = p.to(134,1,47.6)
    k.pile(t.to(2,-42),4,22,32)
    k.papers(t.to(11,26,.1,-11),3)
    k.mug(t.to(-15,36),"Gloss:chalk")
    k.bottle(t.to(-20,-14),"Gloss:pine",31)


def salon(p):
    reading(p.to(0,177,0,-90),R)
    prop(p.to(-243,-11,0),"Sofa")
    k.cushion(p.to(-244,45,57),V)
    prop(p.to(0,-260,0,90),"Table",(.91,1.85,.78))
    k.telly(p.to(0,-264,59.3,90),158)
    k.radio(p.to(94,-258,59.3,90),"Flat:walnut")
    k.pile(p.to(-99,-254,59.3),3,13)
    for x in (-325,324):
        k.plant(p.to(x,-342),156,seed=x,n=14)
    k.chair(p.to(195,-44,-2,162),W,V)
    k.chair(p.to(198,53,-2,194),W,V)
    k.rug(p.to(0,-420,-2,90),350,113,C,V,"Flat:navy",5)


def billiards(p):
    k.rug(p.to(0,0,-2),493,354,C,W,"Flat:clay",6)
    p.solid(-89,-166,0,89,166,86)
    for x in (-68,68):
        for y in (-140,140):
            p.turn(W,x,y,[(14,0),(14,6),(10,9),(8,36),(12,44),(12,60)],8)
            p.cyl(B,x,y,7,10,11,n=8)
        p.box(W,x-19,-159,47,x+19,159,80,True,4)
    p.box(W,-95,-173,60,95,173,85,True,7)
    p.box("Flat:jade",-84,-161,84,84,161,86)
    for s in (-1,1):
        p.box(W,-93,163*s-7,84,93,163*s+7,89,True,3)
        p.box(W,88*s-7,-164,84,88*s+7,164,89,True,3)
        for y in (-155,0,155):
            p.cyl(B,s*81,y,87,90,10,n=10)
            p.cyl(D,s*81,y,90,91,8,n=10)
        for y in range(-120,121,39):
            p.cyl("Flat:linen",88*s,y,89,89.5,1.6,n=5)
    for i,colour in enumerate(("navy","mustard","wine","tomato","leather","black","sage","salmon")):
        k.ball(p.to(39*math.sin(9*i),12*i-25,89.4),"Gloss:"+colour,3.3,8)
    k.ball(p.to(0,-79,89.4),"Gloss:paper",3.3,8)
    p.rod("Flat:oak",(76,-113,92),(41,43,89),1.2)
    for y in (-83,0,83):
        k.pendant(p.to(0,y,376),163,32,"Flat:forest",0)


def supper(p):
    k.rug(p.to(0,0,-2),484,298,"Flat:wine",C,"Flat:clay",5)
    prop(p.to(0,0,2),"Table",(1.52,2.52,1))
    for s in (-1,1):
        k.chair(p.to(0,s*194,-2,-s*90),W,V)
        for i,y in enumerate((-129,-43,43,129)):
            k.chair(p.to(s*(81+i%2*4),y,-2,180 if s>0 else 0),W,V)
            k.plate(p.to(s*39,y,78),13,"Gloss:chalk","Gloss:azul")
            if i%2==0:
                k.mug(p.to(s*27,y+21,78),"Gloss:chalk")
    p.box(C,-17,-174,78,17,174,78.5)
    k.flowers(p.to(0,0,78.5),"Gloss:azul",h=36)
    k.fruit(p.to(0,91,78.5))
    k.bottle(p.to(0,-62,78.5),"Gloss:pine",31)


def kitchen(p):
    # The long working island faces the kitchen cabinets across a 2.2 metre aisle.
    p.box("Flat:forest",-55,-172,0,55,172,90,True,4)
    p.box("Stone:granite",-61,-180,90,61,180,98,True,3)
    p.solid(-60,-180,0,60,180,98)
    for y in range(-144,145,72):
        p.box(W,-56,y-32,9,-55,y+32,83)
        p.box(B,-59,y-10,74,-56,y+10,77)
    p.box("Gloss:steel",-26,-145,98,26,-67,99)
    p.box(D,-22,-141,99,22,-71,100)
    p.rod("Gloss:steel",(34,-100,98),(34,-100,128),2)
    p.rod("Gloss:steel",(34,-100,128),(6,-100,128),2)
    k.fruit(p.to(8,21,98))
    k.kettle(p.to(8,124,98))
    k.pot(p.to(-17,93,98))
    for y in (-111,0,111):
        k.stool(p.to(100,y,-2))
    t = p.to(-25,501,0,-90)
    t.box(W,-32,-178,0,32,178,88)
    t.box("Stone:granite",-35,-183,88,35,183,94,True,2)
    t.solid(-33,-180,0,33,180,94)
    t.box(D,-23,-42,94,25,42,95)
    for y in (-22,22):
        for x in (-11,11):
            t.cyl("Gloss:steel",x,y,95,95.7,9)
    k.pot(t.to(9,-24,96),"Gloss:steel",10)
    k.jar(t.to(1,-112,94),"Gloss:azul",28,9)
    k.bottle(t.to(-6,-94,94))
    k.plate(t.to(6,94,94),16)


def suite(p, fabric):
    # Stands on each side of the bed are native loot, centred 270 cm apart.
    prop(p,"Bed",(1,1.76,1))
    for sign in (-1,1):
        k.cushion(p.to(-66,sign*36,43,sign*8),C,44)
        k.lamp(p.to(-81,135*sign,52),49,C,"Gloss:clay",16)
    p.box(fabric,18,-94,43,78,94,46,True,2)
    k.rug(p.to(164,0,-2),373,307,fabric,C,"Flat:shell",5)
    prop(p.to(164,0,2),"Table",(.61,1.23,.57))
    k.basket(p.to(217,-120,0),27,43,C)
    k.shoes(p.to(207,89,-1,155))
    prop(p.to(540,0,0,180),"Sofa")
    k.cushion(p.to(539,-48,59,170),fabric)
    k.plant(p.to(500,-198),97,seed=8)
    k.lamp(p.to(541,140),167,C,B,21,False)
    k.pile(p.to(162,-21,45.4),3,37)


def study(p):
    k.rug(p.to(0,75,-2),498,366,R,C,"Flat:clay",7)
    k.chair(p.to(6,-94,-2,83),W,V)
    k.chair(p.to(-114,162,-2,-68),W,M)
    k.chair(p.to(112,164,-2,-112),W,M)
    k.papers(p.to(-20,-6,76.1,14),4)
    k.lamp(p.to(50,-17,76),51,C,B,15)
    k.mug(p.to(-47,12,76))
    k.rack(p.to(406,149,0,180),236,226,49,5,D,"carton",12)
    k.plant(p.to(-347,-273),152,seed=24)
    k.plant(p.to(344,-299),129,seed=21)


def workshop(p):
    k.rack(p.to(412,0,0,180),254,233,54,4,D,"carton",3)
    k.rack(p.to(-441,-353),135,185,59,3,D,"box",8)
    for i in range(3):
        k.tyre(p.to(311,223,i*21),36,21)
    p.to(311,223).solid(-36,-36,0,36,36,63)
    k.drum(p.to(-386,329),"Flat:petrol")
    k.drum(p.to(-389,226),"Flat:clay")
    for x in (-184,184):
        for y in (-278,258):
            p.box("Flat:shell",x-66,y,0.2,x+66,y+6,1)
        p.box("Flat:shell",x-67,-278,.2,x-62,259,1)
        p.box("Flat:shell",x+62,-278,.2,x+67,259,1)
    k.pallet(p.to(-178,-279))
    for i in range(2):
        k.carton(p.to(-181,-299+i*43,15),49,36,49)
    k.cone(p.to(249,-390))
    k.cone(p.to(299,-390))


def residence(m):
    def at(x,y,z=4,yaw=0):
        return k.Put(m,x,y,z,yaw)
    finishing(m)
    salon(at(-1482,-540))
    billiards(at(-1504,506))
    workshop(at(1500,-588))
    kitchen(at(1371,420))
    supper(at(717,419))
    reading(at(-731,601,4,-90),V)
    study(at(1490,-705,404))
    suite(at(-1862,-582,404),R)
    suite(at(-1862,480,404),V)
    reading(at(1520,288,404,180),R)
    k.rack(at(1532,634,404,180),121,209,45,4,W,"carton",2)
    for x in (-758,758):
        k.rug(at(x,27,402,90),198,858,V if x<0 else R,C,"Flat:shell",7)
        k.plant(at(x,-508,404),133,seed=x)
        k.plant(at(x,876,404),115,seed=x+3)
        k.plant(at((922 if x>0 else -922),-518),161,seed=x+9)
        k.plant(at(x,893),158,seed=x+8)
    for x in (-314,314):
        for y in (-461,819):
            t = at(x,y)
            t.box("Stone:granite",-26,-26,0,26,26,106,True,3)
            t.box("Stone:granite",-31,-31,106,31,31,114,True,3)
            t.solid(-29,-29,0,29,29,113)
            k.bust(t.to(0,0,114),"Flat:grey")
    for y,z in ((-10,4),(10,4),(-10,404),(10,404)):
        side=k.Side(m,(-1980,-10,-1010,10),"F" if y<0 else "B")
        k.picture(side,684 if y<0 else 296,z+184,203,119,1 if z==4 else 3,W)
    for sign in (-1,1):
        for y in (437,-83):
            side=k.Side(m,(sign*1000-16,-580,sign*1000+16,980),"L" if sign>0 else "R")
            for z in (4,404):
                k.picture(side,980-y if sign>0 else y+580,z+260,121,67,(sign+y)%4,W)
    # The library behind the landing and a long window seat.
    for sign in (-1,1):
        x=sign*390
        q=at(x,939,404,-90)
        q.box(W,-29,-160,0,29,160,40)
        q.box(M,-30,-160,40,30,160,51,True,3)
        q.solid(-29,-160,0,29,160,51)
        k.pile(q.to(6,-76,51),4,23)
        k.cushion(q.to(1,124,59,9),C)
    k.lamp(at(946,-130,4),165,C,B,23,False)
    k.flowers(at(951,-62,94),"Gloss:chalk",h=26)
    k.pile(at(-952,446,94),4,7)
    k.plant(at(-1860,850),156,seed=52,n=19)
    k.plant(at(-1906,-1010,404),143,seed=46,n=17)
    k.plant(at(-1904,112,404),173,seed=55,n=13)

def fireplace(p):
    # Deep stone jambs, tiled chimney breast, soot, stacked logs and the bottle shelf.
    p.box("Plaster:cloud",0,-114,2,34,114,376)
    p.box("Stone:granite",0,-127,0,96,127,11,True,3)
    p.box(D,34,-74,10,38,74,112)
    p.solid(0,-114,0,77,114,148)
    for s in (-1,1):
        a,b = sorted((s*72,s*106))
        p.box("Granite:gneiss",27,a,11,67,b,126,True,3)
        p.box("Granite:gneiss",25,a-3,11,73,b+3,34,True,2)
        p.box("Granite:gneiss",30,a-4,109,74,b+4,128,True,2)
        p.box(D,47,s*61-2,10,70,s*61+2,49)
        p.cyl(B,61,s*61,48,54,4)
        k.bottle(p.to(49,s*87,151),"Gloss:pine",32)
    p.box("Granite:gneiss",32,-106,104,64,106,131,True,3)
    p.box(W,24,-124,129,79,124,145,True,2)
    p.box(W,20,-133,145,83,133,151,True,2)
    p.rod(D,(66,-61,24),(66,61,24),2.3)
    for i in range(-4,5):
        p.rod(D,(44,i*12,18),(68,i*12,32),1.6)
    for i in range(3):
        p.rod("Flat:walnut",(46+i*3,-47,27+i*8),(46+i*4,38,28+i*8),6.2)
    p.box(W,34,-78,180,39,78,293,True)
    p.box(B,39,-73,185,40,73,288)
    p.box("Glass:slateblue",40,-70,188,42,70,285)
    k.pile(p.to(52,37,151),3,9)
    k.jar(p.to(54,-25,151),"Gloss:azul",25,10)


def drinks(p):
    # Welsh dresser in the billiards room with an open, stocked back bar.
    p.box(W,0,-184,0,49,184,85)
    p.box("Granite:gneiss",0,-189,85,58,189,94,True,3)
    p.solid(0,-189,0,58,189,95)
    for i in range(6):
        y=-153+i*61
        p.box(W,49,y-29,9,53,y+29,78,True,2)
        p.box(B,53,y-9,64,56,y+9,68)
    p.box("Flat:walnut",0,-183,93,6,183,243)
    for y in (-181,-60,60,181):
        p.box(W,3,y-3,93,33,y+3,242)
    for z in (131,184,239):
        p.box(W,1,-184,z-4,37,184,z,True)
    for j in range(3):
        for i in range(5):
            if (j*5+i)%7==2:
                continue
            k.bottle(p.to(26,-161+j*121+i*20,131),("Gloss:pine","Gloss:clay","Gloss:ink")[i%3],30+i%3*3,5)
        k.pile(p.to(19,-118+j*117,184),3,j*9)
    k.plate(p.to(33,50,94),14)
    k.bottle(p.to(29,-109,94),"Gloss:pine",34)
    for i in range(3):
        k.mug(p.to(23+i*9,-59+i*16,94),"Gloss:chalk")


def bathing(p):
    # An open bathing alcove in the front suite. The central bedroom aisle stays continuous.
    p.box("Stone:granite",-135,-268,0,124,254,1.4)
    for j in range(-5,6):
        p.box("Flat:linen",-135,j*45-1,1.4,124,j*45+1,1.7)
    for j in range(-2,3):
        p.box("Flat:linen",j*47-1,-268,1.4,j*47+1,254,1.7)
    for x in (-34,34):
        for y in (-74,74):
            p.cyl(B,x,y,1,16,5.6,4)
    for i in range(32):
        def q(i,a,b,h):
            t=math.tau*i/32
            return a*math.cos(t),b*math.sin(t),h+abs(math.sin(t))**8*9
        profile = [(36,83,12),(48,101,54),(52,104,58),(51,103,63),(43,96,63),(34,80,24)]
        for a,b in zip(profile,profile[1:]):
            p.poly("Gloss:chalk",q(i,*a),q(i+1,*a),q(i+1,*b),q(i,*b))
        p.poly("Gloss:linen",(0,0,24),q(i,*profile[-1]),q(i+1,*profile[-1]))
    p.solid(-50,-102,0,50,102,65)
    p.rod(B,(0,-115,0),(0,-115,94),2.7)
    p.rod(B,(0,-115,94),(0,-79,94),2.7)
    for s in (-1,1):
        p.rod(B,(0,-115,77),(s*15,-115,77),1.7)
        k.ball(p.to(15*s,-115,77),"Gloss:paper",4)
    p.box(C,12,22,57,51,59,64,True,1.6)
    p.box(C,48,22,24,52,59,61)
    k.stool(p.to(-20,156,0),46,C,W)
    k.jar(p.to(-20,156,46),"Gloss:azul",17)
    k.basket(p.to(35,-173,1),30,51,V)
    for i in range(3):
        y=-233+i*65
        p.box(W,112,y,2,120,y+64,212,True,1.6)
        p.box(C,111,y+6,25,121,y+58,196)
        for h in (47,95,142):
            p.box(W,109,y+5,h,123,y+59,h+3)
        p.solid(112,y,0,120,y+64,212)


def finishing(m):
    def at(x,y,z=4,yaw=0):
        return k.Put(m,x,y,z,yaw)
    fireplace(at(-1969,-526))
    drinks(at(-1459,964,4,-90))
    # Cue rack and bench on the opposite wall.
    q=at(-1320,21,4,90)
    for z in (26,147):
        q.box(W,0,-69,z,17,69,z+7)
    for i in range(7):
        y=-53+i*17
        q.rod("Flat:oak",(9,y,33),(9,y,174-i%3*8),1.8)
        q.rod("Flat:walnut",(9,y,33),(9,y,76),2.3)
    bench=at(-1903,722)
    bench.box(W,-22,-111,0,22,111,43)
    bench.box(V,-24,-112,43,24,112,52,True,2)
    bench.solid(-25,-110,0,25,110,52)
    k.pile(bench.to(6,31,52),4,36)
    bathing(at(-1650,-925,404,90))
    # The rear bedroom doubles as a writing room.
    t=at(-1520,903,404,-90)
    prop(t,"Table",(.88,1.53,1))
    k.chair(t.to(82,5,-2,173),W,V)
    k.radio(t.to(-8,66,76))
    k.papers(t.to(5,2,76.1),5)
    k.pile(t.to(0,-52,76),4,8)
    k.lamp(t.to(-11,-86,76),62,C,B,17)
    k.mug(t.to(19,38,76),"Gloss:petrol")
    k.carton(at(-1253,78,404),57,46,49)
    k.carton(at(-1253,78,453,7),41,33,36,solid=False)
    k.papers(at(-1379,234,405,16),3)
    k.shoes(at(-1687,-180,404,-48))
    k.basket(at(-1880,-130,404),28,47,R)
    # Banquettes on each side of the entrance keep the long sight line to the staircase.
    for sign in (-1,1):
        p=at(sign*691,-507,4,90)
        p.box(W,-29,-94,0,29,94,41,True,2)
        p.box(C,-31,-95,41,31,95,52,True,3)
        p.solid(-31,-95,0,31,95,52)
        k.pile(p.to(3,sign*38,52),2,8)
    k.papers(at(-742,379,6,13),3)
    k.papers(at(-688,322,6,-14),2)
    k.papers(at(1320,-652,406,11),3)
    k.carton(at(1128,-974,404),53,45,43)
    k.carton(at(1182,-963,404),44,39,41)
    k.carton(at(1185,-961,445,-4),33,30,30,solid=False)
    k.basket(at(1167,897),24,43,M)


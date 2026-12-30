"""Build the three tavern levels in Blender. Dimensions in local Unreal cm."""
from pathlib import Path
import math, json, sys, bpy
D = Path(__file__).resolve().parent
ROOT = D.parents[4]
sys.path[:0]=[str(D),str(D.parent)]
CM = ROOT / 'Assets/Environments/CornerMarket/Architecture'
sys.dont_write_bytecode = True
sys.path.insert(0, str(CM))
import workshop as w
from workshop import block as B, bar, sloped, extrude, section

market = json.loads((CM/'manifest.json').read_text())
dest = '/Game/Pryors/Environments/Interiors/CornerMarket/'
mats = {}
for k in ('Granite','Render','Enamel','Iron','Bottle','Fittings','Glass','Diffuser','Canvas','Floor','Roof','Ceramic'):
    n = 'Market'+k
    s = market['materials'][n]
    maps = [CM/s[t] for t in ('base','normal','orm')] if 'base' in s else None
    w.material(k,maps,market['projection_cm'][n],s['color'],s.get('emissive'),s.get('glass',False))
    mats[k] = s.get('unreal',dest+'M_CM_Architecture_'+n)
for n,source,scale,tint in [('Wine','white',100,(.25,.04,.055)),('Ochre','wall',300,(1,.68,.26)),('Pane','glass',160,(.29,.34,.37))]:
    w.material(n,source,scale,tint)
    mats[n] = dict(source=source,tint=tint)
S,R,E,I,G,M,V,L,A,F,T,C = ('Granite','Render','Enamel','Iron','Bottle','Fittings','Glass','Diffuser','Canvas','Floor','Roof','Ceramic')
W,O,P = 'Wine','Ochre','Pane'
name = 'SM_Porto27_Tavern'
boxes, props = [], []
def solid(x,X,y,Y,z,Z):
    boxes.append([(x+X)/2,(y+Y)/2,(z+Z)/2,X-x,Y-y,Z-z])
def prop(path,x,y,z,yaw=0,scale=(1,1,1),solid=False):
    props.append(['/Game/Pryors/Environments/'+path,x,y,z,yaw,*scale,solid])
def bottle(x,y,z,a=0):
    prop('Interiors/CornerMarket/SM_MarketBottle',x,y,z,a)
import service as dining
from service import face, box, home, spin, meal, menu, drinks
from fittings import Parts
from math import sin, cos, pi
tables=[(x,y) for x in (-718,-125) for y in (242,516,708,944)]+[(370,y) for y in (286,610,939)]+[(863,252),(866,945),(865,1343)]
lights=[[x,y,232,420,3600,460] for x in (-645,-215,306,811) for y in (323,707,1207)]
for j,(x,y) in enumerate(tables):
    prop('Interiors/SM_Table',x,y,5,90,(1,1,1),True)
    for side in (-1,1):
        for dx in (-37,37):
            prop('Homes/SM_KitchenStool',x+dx,y+side*(54+((j%4+dx)%7)),5,side*7,(1,1,.65),True)
    if j%3!=2:bottle(x+21,y+5,81,20+j*41)
for z in (125,168,211):
    for j in range(13):
        if (j+z)%5:
            bottle(-676+j*14+128,1549,z,13*j)
for x in (-634,-620,-301):
    bottle(x+128,1261,115)
for x in (-647,-555,-250):
    prop('Homes/SM_KitchenStool',x+128,1194,5,0,(1,1,1),True)
for x in (74,96,118,154,177,190):
    for z in (146,186):
        if (x*z)%7:bottle(x,1554,z,17*x)

def facade(lod):
    section('Foundations')
    B(S,-1042,1042,2,1982,-56,3)
    B(F,-874,1020,104,1582,3,5)
    B(S,1019,1057,454,705,3,5)
    B(S,-534,-306,2,105,3,5)
    B(O,-1042,-870,94,1982,3,342)
    B(O,1020,1042,94,455,3,342)
    B(O,1020,1042,705,1982,3,342)
    B(O,1020,1042,455,705,267,342)
    B(O,30,1020,94,115,3,342)
    B(R,-870,1020,1580,1982,3,342)
    for y in (443,717):
        B(S,1015,1049,y-12,y+12,5,275)
        B(W,1011,1051,y-7,y+7,5,271)
    B(S,1012,1053,427,733,267,291)
    B(G,1010,1051,455,705,262,269)
    for x,X in [(-870,-716),(-538,-523),(-317,-302),(-124,30)]:
        B(S,x,X,94,115,3,342)
    B(O,-870,30,94,115,275,342)
    for x,X in [(-716,-538),(-302,-124)]:
        B(W,x,X,98,112,3,64)
        B(V,x,X,102,104,64,275)
        for a in (x+3,(x+X)/2,X-3):
            B(W,a-3,a+3,95,115,61,275)
        for z in (64,220,269):
            B(W,x,X,93,115,z,z+6)
        for a in (x+45,X-45):
            B(I,a-38,a+38,94,98,10,57)
            B(W,a-35,a+35,92,95,13,54)
    for x in (-529,-311):
        B(W,x-6,x+6,91,118,5,279)
    B(W,-535,-305,91,118,263,276)
    B(V,-523,-317,102,105,249,263)
    B(W,-523,-317,95,114,243,249)
    if not lod:
        for x in (-521,-319):
            B(W,x-2,x+2,116,216,5,58)
            for y in (119,212):
                B(W,x-3,x+3,y-4,y+4,58,242)
            B(W,x-3,x+3,116,216,233,242)
            B(V,x-1,x+1,123,208,58,233)
            bar(M,(x,201,101),(x,201,123),2)
    section('Porch')
    sloped(A,-740,-100,24,94,277,309,5)
    B(A,-740,-100,22,26,260,278)
    for x in (-733,-107):
        bar(I,(x,25,273),(x,94,315),1.8)
        bar(I,(x,25,273),(x,92,242),1.4)
    # Enamel hanging sign with a stemmed glass and grapes in relief.
    B(I,-852,-846,12,95,264,271)
    for y in (27,71):
        B(I,-851,-847,y-1,y+1,248,264)
    B(W,-853,-845,16,82,185,249,2)
    for x in (-854,-844):
        B(E,x-1,x+1,20,78,189,245)
        extrude(
                [(x-1.6,29,239),(x-1.6,57,239),(x-1.6,52,219),(x-1.6,43,214),(x-1.6,34,219)],
                [(x+1.6,29,239),(x+1.6,57,239),(x+1.6,52,219),(x+1.6,43,214),(x+1.6,34,219)],W)
        B(W,x-1.7,x+1.7,41,45,199,217)
        B(W,x-1.7,x+1.7,33,53,197,200)
        for y,z in [(60,215),(69,215),(64,206)]:
            bar(G,(x-1.8,y,z),(x+1.8,y,z),4,8)
    section('Upper floors')
    B(O,-1042,1042,94,1982,342,1395)
    for y,z in [(94,341),(1982,341)]:
        B(S,-1047,1047,y-8,y+8,z,z+15)
    for x in (-1025,90,1025):
        B(S,x-17,x+17,78,95,3,1395)
        for z in (6,300,1356):
            B(S,x-21,x+21,69,96,z,z+28)
    for k in range(3):
        z=385+335*k
        for j,x in enumerate((-855,-565,-275,15,305,595,885)):
            for y,d in [(94,-1),(1982,1)]:
                if d==1 and lod==2: continue
                def panel(m,a,b,h,H,t):
                    B(m,x+a,x+b,y,y+d*t,z+h,z+H)
                panel(S,-76,76,0,208,7)
                panel(I,-64,64,8,198,10)
                panel(P,-58,58,14,192,11)
                panel(E,-3,3,12,196,13)
                panel(E,-60,60,143,148,13)
                panel(S,-83,83,-8,3,11 if d>0 else 31)
                if d<0 and lod<2:
                    panel(S,-80,80,203,215,16)
                    for side in (-1,1):
                        if (j+k*3+side)%5<2:
                            a=side*(88 if (j+k)%3 else 32)
                            panel(G,a-27,a+27,10,198,19)
                            if not lod:
                                for h in (24,169):
                                    panel(I,a-26,a+26,h,h+5,21)
    # Both gables overlook open lanes. Keep every reveal inside the lot.
    for sign in (-1,1):
        def wall(mat,y,z,width,height,depth):
            B(mat,sign*1042,sign*(1042+depth),y-width/2,y+width/2,z,z+height)
        if sign>0:
            wall(S,273,3,358,72,3)
            wall(S,1345,3,1274,72,3)
        else:wall(S,1038,3,1888,72,3)
        for y in (190,1888):
            wall(I,y,6,9,1364,6)
            if not lod:
                for h in (118,413,748,1083):
                    wall(M,y,h,13,6,7)
        for j,y in enumerate((346,686,1026,1366,1706)):
            if not (sign>0 and y==686):
                wall(S,y,148,182,88,3)
                wall(I,y,154,168,75,4)
                if lod==0:
                    for dy in range(-72,73,18):
                        wall(M,y+dy,154,3,75,5)
            for k in range(3):
                z=385+335*k
                wall(S,y,z,154,206,2)
                wall(P,y,z+10,134,182,3)
                if lod<2:
                    wall(I,y,z+10,5,182,4)
                    wall(I,y,z+143,134,5,4)
                    wall(S,y,z-6,165,11,7)
                    if (k+j+sign)%3==0:
                        wall(G,y+32,z+9,65,186,5)
        wall(S,1034,1472,112,83,3)
        wall(I,1034,1479,98,68,4)
        for y in range(995,1078,16):
            wall(M,y,1479,3,68,5)
    B(S,-1042,1042,1982,1986,4,77)
    for x in range(-895,930,300):
        B(S,x-84,x+84,1982,1987,116,211)
        B(I,x-78,x+78,1987,1989,124,202)
        if not lod:
            for a in range(-70,72,17):
                B(M,x+a-1.6,x+a+1.6,1989,1992,124,202)
    for x,X in [(-959,101),(211,994)]:
        B(S,x,X,6,97,346,363)
        for z in (374,455):
            B(I,x,X,9,14,z,z+5)
            for a in (x,X):
                B(I,a-2,a+2,9,94,z,z+5)
        for a in range(x,X,17 if lod<2 else 42):
            B(I,a-1.5,a+1.5,10,13,363,455)
            if not lod and (a-x)%34==0:
                B(I,a-3,a+3,8,15,395,406)
    for x in (296,562,829):
        B(S,x-85,x+85,75,95,0,285)
        B(W,x-70,x+70,69,77,5,272)
        B(P,x-64,x+64,66,70,211,266)
        for a in (-35,35):
            for z in (15,113):
                B(I,x+a-31,x+a+31,65,70,z,z+90)
                B(W,x+a-27,x+a+27,62,66,z+4,z+86)
        B(M,x-8,x+8,55,66,98,102)
    B(S,-1046,1046,64,1993,1371,1395)
    def gable(x):
        return [(x,74,1395),(x,1034,1690),(x,1994,1395)]
    extrude(gable(-1042),gable(1042),R)
    for y in (74,1994):
        sloped(T,-1047,1047,y,1034,1411,1706,17)
    bar(T,(-1047,1034,1704),(1047,1034,1704),10)
    for x in (-927,775):
        B(R,x-33,x+33,680,747,1570,1770)
        B(S,x-39,x+39,674,753,1760,1775)
        for a in (-17,17):
            bar(T,(x+a,712,1775),(x+a,712,1801),12)



def bar_area(lod):
    # Refit bar and wall separately, preserving each local joint and section size.
    def B(material,x,X,y,Y,z,Z,*args):
        dy=520 if y>=950 else 435
        w.block(material,x+128,X+128,y+dy,Y+dy,z,Z,*args)
    def bar(material,a,b,*args):
        def point(p):return (p[0]+128,p[1]+435,p[2])
        w.bar(material,point(a),point(b),*args)
    B(S,-738,-133,805,868,5,108,3)
    B(I,-743,-128,799,873,108,111,3)
    B(E,-744,-127,797,875,111,115,3)
    B(I,-738,-133,801,806,5,18)
    B(C,-740,-120,1054,1060,5,270)
    for z in (120,163,206):
        B(G,-705,-460,1018,1057,z,z+5)
    for x in (-710,-460):
        B(G,x,x+5,1018,1057,101,261)
    B(G,-708,-455,1018,1057,257,262)
    B(S,-735,-130,988,1056,5,94)
    B(M,-740,-126,985,1058,94,99)
    for x in range(-697,-148,93):
        B(G,x-41,x+41,983,989,17,88)
        B(M,x-15,x+15,978,985,75,79)
    if lod: return
    # Fixed glass pastry case, two shelves with ceramic dishes.
    for x in (-418,-325):
        for y in (805,855):
            B(M,x-2,x+2,y-2,y+2,115,196)
    for z in (117,154,192):
        B(M,-422,-321,801,859,z,z+4)
    B(V,-417,-326,804,806,120,193)
    for z in (121,158):
        for x in (-395,-349):
            bar(E,(x,829,z),(x,829,z+3),17,12)
            for i in (-8,0,8):
                bar(A,(x+i,820,z+7),(x+i,838,z+7),4,8)
    for x in (-549,-522):
        bar(M,(x,831,115),(x,831,158),3)
        bar(M,(x,831,156),(x,811,156),3)
        bar(I,(x,826,158),(x,826,169),2.5)

def room(lod):
    section('Dining room')
    B(R,-870,1020,115,1580,331,342)
    for x in (-870,):
        B(C,x,x+4,115,1580,5,144)
        B(G,x-1,x+5,115,1580,142,149)
        B(S,x-1,x+5,115,1580,5,17)
    for a,b in ((-870,-608),(9,1020)):
        B(C,a,b,1575,1581,5,149)
    B(C,29,1020,114,120,5,148)
    for a,b in ((115,455),(705,1580)):
        B(C,1015,1021,a,b,5,144)
        B(G,1013,1021,a,b,143,150)
        B(S,1011,1021,a,b,5,18)
    # Two wide arches and an open return. The remaining masonry provides high cover.
    for a,b in ((115,212),(562,765),(1172,1378)):
        B(O,499,538,a,b,5,331)
        for x in (496,538):
            B(C,x,x+4,a,b,5,146)
            B(G,x-2,x+7,a,b,142,151)
        for y in (a,b):
            B(S,491,546,y-7,y+7,5,314)
    for a,b in ((212,562),(765,1172),(1378,1580)):
        B(G,491,545,a,b,269,328)
        B(W,488,548,a,b,265,272)
        for y,dy in ((a,59),(b,-59)):
            bar(G,(517,y,228),(517,y+dy,277),9)
    B(G,593,749,778,812,5,118)
    B(E,588,754,773,817,115,125,3)
    B(C,600,740,775,778,17,110)
    for y in (133,323,515,707,891,1039,1207,1418,1567):
        B(I,-870,1020,y-9,y+9,309,331)
        if not lod:
            B(W,-868,1018,y-10,y+10,308,312)
            for x in (-861,1008):
                B(G,x-8,x+8,y-12,y+12,275,327)
                B(S,x-9,x+9,y-15,y+15,269,280)
    for x,y,z,*_ in lights:
        bar(I,(x,y,265),(x,y,311),1.2)
        rings=[[(x+r*cos(i*math.tau/12),y+r*sin(i*math.tau/12),h) for i in range(12)]
               for r,h in [(6,270),(23,241)]]
        extrude(*rings,E)
        bar(L,(x,y,238),(x,y,241),21,12)
    bar_area(lod)
    # Freestanding column pair with integrated timber half walls and open transoms.
    # The long axis of each screen breaks up the view from the door.
    for j,(x,y,dx) in enumerate(((-621,515,110),(114,891,129))):
        B(S,x-20,x+20,y-20,y+20,5,50,3)
        B(G,x-16,x+16,y-16,y+16,49,302,3)
        B(S,x-23,x+23,y-23,y+23,296,310,3)
        B(G,x-27,x+27,y-27,y+27,306,316,2)
        B(G,x+14,x+dx,y-12,y+12,5,130)
        B(I,x+9,x+dx+3,y-17,y+17,126,133,2)
        B(W,x+14,x+dx,y-15,y+15,8,24)
        if not lod:
            for k in (-1,1):
                for h in ((47,120,272) if k==1 else ()):
                    B(W,x-18,x+18,y-18,y+18,h,h+5)
                for side in (-1,1):
                    B(E,x+side*12-1,x+side*12+1,y+16*k-1,y+16*k+1,53,270)
                B(C,x+25,x+dx-8,y+12*k-1,y+12*k+1,28,114)
                B(W,x+22,x+dx-6,y+13*k-1,y+13*k+1,111,118)
                for u in ((-1,1) if k==1 else ()):
                    bar(G,(x,y,235),(x+u*94,y,318),6)
            for xx in range(x+29,x+dx,21):
                B(I,xx-1.6,xx+1.6,y-2,y+2,248,316)
            B(G,x,x+dx+3,y-5,y+5,244,251)
            B(W,x+dx-6,x+dx,y-14,y+14,117,251)
    # Fixed joinery along the new east wall, and tile returns behind the bar.
    for x in (-852,1002):
        for y in (431,809,1130,1494):
            B(G,x-17,x+17,y-11,y+11,5,276)
            for h in (10,136,260):
                B(S,x-20,x+20,y-15,y+15,h,h+12)
    for x in (-796,335):
        bar(M,(x,1568,6),(x,1568,330),3)
    # Shelves, stone counter end and the existing Vilar project's home pantry.
    B(G,44,225,1519,1581,6,103)
    B(E,39,230,1517,1582,103,109,3)
    for z in (142,182,222):
        B(G,50,221,1531,1580,z,z+4)
    for x in (50,218):
        B(G,x-3,x+3,1530,1580,109,236)
    B(G,40,230,1524,1582,233,241)
    for side in (-1,1):
        a,b=(-865,-840) if side<0 else (991,1016)
        for y in ((186,531,891) if side<0 else (186,891,1190)):
            B(G,a,b,y,y+185,153,158)
            B(W,a-1,b+1,y-2,y+187,145,151)
            for yp in (y+15,y+170):
                B(G,a,b,yp-3,yp+3,127,154)
    # Actual structural timbers and inset ceiling panels establish each bay.
    for x in (-841,-621,114,480,982):
        B(G,x-9,x+9,115,1581,318,330)
    B(G,-592,12,1519,1579,263,280)
    B(W,-595,16,1517,1581,261,266)
    for x in (-576,-322,-62,-6):
        B(G,x-5,x+5,1532,1576,98,266)
    B(G,-609,-442,1296,1308,115,121)
    if lod:return
    for x in (-604,-498,-392,-286,-180,-74):
        B(G,x,x+11,1235,1244,14,109)
    for h in (16,100):
        B(G,-606,-4,1233,1244,h,h+7)
    for x in range(-595,-10,106):
        B(C,x+5,x+92,1238,1241,27,93)
        B(W,x+4,x+93,1236,1240,86,92)
    bar(M,(-611,1215,26),(-5,1215,26),2)
    for x in (-590,-440,-301,-164,-21):
        bar(M,(x,1215,26),(x,1241,26),1.8)
    for j,(x,y) in enumerate(tables):
        for a,b in [(-31,-22),(31,22)]:
            if b<0 and j%2==0:continue
            B(A,x+a-21,x+a+21,y+b-14,y+b+14,81,81.4)
            bar(E,(x+a,y+b,81.4),(x+a,y+b,83),11,12)
            B(M,x+a+14,x+a+15.4,y+b-9,y+b+9,81.5,82)
    # Move the original extraction with its back wall.
    q=Parts(0)
    q.tavern()
    for k,points,polys in q.groups['Back bar extraction']:
        w.convex([(x+128,y+520,z) for x,y,z in points],polys,M if k=='Steel' else I)

def stock(lod):
    dining.reset()
    for side in (-1,1):
        x=-863 if side<0 else 1014
        for j,y in enumerate((287,616,973,1305)):
            if side>0 and y==616:continue
            home(('HomePictureBay','HomePictureBoat','HomePictureBottle')[(j+side)%3],x,y,178,180 if side>0 else 0)
    for j,x in enumerate((-712,285,421)):
        home('HomePictureBay' if not j else 'HomePictureBottle',x,1574,173,-90)
    home('HomeClock',-269,1515,269,-90)
    box('wood',-269,1522,285,45,11,45)
    home('HomePictureBay',494,662,172,180)
    home('HomePictureBottle',544,659,182)
    home('HomePictureBoat',491,1285,181,180)
    home('HomePictureBay',769,1574,173,-90)
    home('KitchenShelf',718,1562,99,-90)
    home('HomePlant',962,1510,5,0)
    home('KitchenThings',670,794,125,-90)
    home('KitchenShelf',-732,1558,94,-90)
    home('KitchenThings',125,1545,109,-90,(1,1,.69))
    home('KitchenIslandWood',334,1315,5)
    home('KitchenPots',332,1208,110)
    home('KitchenFood',313,1362,110)
    home('HomePlant',435,1510,5,30)
    home('HomePlant',-792,1368,5,-12)
    if not lod:
        home('KitchenFood',-71,1509,99,-90)
        for j,(x,y) in enumerate(tables):
            if j%2==0: meal(x-27,y-17,81)
            if j%3!=1:menu(x-22,y+9,81)
            if j%3==2:drinks(x+43,y-19,81)
            for a in range(1+j%2):
                xx=x+5+a*9
                spin('ceramic',xx,y-19,81,[(0,3.8),(1,4.2),(8,4.9),(8.2,4.9),(8.2,4.1),(6.7,3.8)],10)
        for j,x in enumerate((-453,-393,-339,-172,-79,-21)):
            if j in (0,1,2):
                for i in range(3+j):
                    spin('ceramic',x,1277,115+i*2.7,[(0,10),(2.6,14),(3,14),(3.1,13),(1.2,10)],14)
            elif j==4:meal(x,1260,115)
            else:menu(x-6,1249,115)
        for side in (-1,1):
            x=-851 if side<0 else 1003
            for y in ((212,561,925) if side<0 else (212,925,1224)):
                for j in (0,1,2):
                    xx=x+sin(y+j)*2
                    if j==2:drinks(xx,y+35*j,158)
                    else:
                        spin('ceramic',xx,y+35*j,158,[(0,6),(12,7),(14,5),(21,4),(22,5)],10)
                        spin('green',xx,y+35*j,164,[(0,6.8),(3,7)],10)
    return dining.finish('Bar contents')

# The imported body owns structural contact and the counter. Each table and stool uses its
# actual project mesh bounds in the installer, matching the original site method.
solid(-1042,1042,2,1982,-56,5)
solid(-1042,-870,94,1982,5,342)
solid(1020,1042,94,455,5,342)
solid(1020,1042,705,1982,5,342)
solid(1020,1042,455,705,262,342)
solid(-870,1020,1580,1982,5,342)
for a,b in ((115,212),(562,765),(1172,1378)):solid(491,546,a-7,b+7,5,331)
solid(588,754,773,817,5,125)
solid(938,986,1486,1534,5,79)
solid(-870,-523,94,115,5,331)
solid(-317,1020,94,115,5,331)
solid(-523,-317,94,115,243,331)
solid(-1042,1042,94,1982,331,1395)
solid(-616,1,1232,1310,5,115)
solid(-612,2,1505,1578,5,99)
solid(-294,-193,1236,1294,115,196)
for x,X in [(-959,101),(211,994)]:
    solid(x,X,6,94,346,363)
    solid(x,X,9,14,363,459)
for x,y,dx in [(-621,515,110),(114,891,129)]:
    solid(x-20,x+20,y-20,y+20,5,331)
    solid(x+15,x+dx,y-15,y+15,5,133)
    solid(x+dx-6,x+dx,y-14,y+14,126,251)
solid(39,230,1517,1582,5,109)
solid(274,394,1154.4,1475.6,5,110)
for x,y in [(435,1510),(-792,1368)]:solid(x-24,x+24,y-24,y+24,5,79)
for x in (-852,1002):
    for y in (431,809,1130,1494):solid(x-20,x+20,y-15,y+15,5,276)
triangles=[]
for lod in range(3):
    w.parts.clear()
    facade(lod)
    if lod<2:room(lod)
    obj=w.mesh(name if not lod else name+'_LOD'+str(lod),[p for group in w.parts.values() for p in group])
    if lod<2:
        contents=stock(lod)
        w.select([obj,contents])
        bpy.context.view_layer.objects.active=obj
        bpy.ops.object.join()
    w.select([obj])
    if not lod:
        def pitch(x):return [(x,74,1395),(x,1034,1706),(x,1994,1395)]
        extrude(pitch(-1042),pitch(1042),None,'roof')
        roof=w.mesh('UCX_'+name+'_00',[w.solids[0][1]],False)
        w.select([obj,roof])
        roof.hide_render=True
    triangles.append(len(obj.data.loop_triangles))
    bpy.ops.export_scene.fbx(filepath=str(D/(obj.name+'.fbx')),use_selection=True,object_types={'MESH'},
                axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP')
    obj.hide_render=bool(lod)
    obj.hide_set(bool(lod))
for key,value in mats.items():
    if not isinstance(value,str):mats[key]='/Game/Pryors/Maps/Porto27/M_CM_Porto27_'+key
mats.update({'CV_'+k:v for k,v in dining.slots.items()})
assert all((ROOT/'Content'/(path[6:]+'.uasset')).exists() for path in mats.values())
bpy.data.orphans_purge(do_recursive=True)
dining.save_site('Tavern',dict(materials=mats,boxes=boxes,props=props,lights=lights,triangles=triangles))


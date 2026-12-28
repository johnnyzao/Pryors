"""LB-6 v2. Exterior game art in the coordinate system of the approved drawing."""
from kit import *
ANCHORS=dict(body=(.4,.28),handguard=(.75,.76),stock=(.16,.85),grip=(.04,.36),mag=(.91,.28),metal=(.48,.95))
ASSETS={'':['body','mag'],'_Fixed':['body'],'_Piece':['mag']}
S=23.5
X=lambda x:(x-985)/S
Z=lambda y:(630-y)/S
def outline(p):return [(X(x),Z(y)) for x,y in p]
def vent(x,y,w,h,lean=0,r=4):
    return [(u-(v-y)*lean/h,v) for u,v in rect(x,y,x+w,y+h,r,2)]
def build(k):
    L=k.level
    def surface(zone,mat,w=1.):
        k.zone,k.mat,k.w=zone,mat,w
    def plate(name,path,width,c=2,last=3,holes=(),inner=None,side=None,rim=.68,capw=1.):
        a,b=(-width,width) if inner==None else (inner,width)
        if side==-1:a,b=-b,-a
        k.plate(name,outline(path),a,b,c=((c/S,0) if side==-1 else (0,c/S)) if inner!=None else c/S,last=last,holes=[outline([(x,y+.48*math.sin(1.6*i)+.055*math.cos(x*.131)) for x,y in h]) for i,h in enumerate(holes)] if L<2 else [],rim=rim,capw=capw)
    def pair(name,p,a,b,c=1.7,last=2,holes=(),rim=.68):
        for side,t in ((-1,'L'),(1,'R')):plate(name+t,p,b,c,last,holes,a,side,rim)
    def rivet(name,x,y,r,d,h=.16,last=1,n=12):
        save=k.mat,k.w
        k.mat='pin';k.w=.84
        for sign,t in ((-1,'L'),(1,'R')):
            a=r/S
            k.turn(name+t,[(d-.14,a*1.07),(d+.025,a*1.07),(d+h*.73,a*.92),(d+h,a*.72)],(X(x),0,Z(y)),(0,sign,0),n=n,caps=(1,1),levels=[3,0,0,3],sharp=47,last=last)
        k.mat,k.w=save
    # Drawn steel shell underneath the two independent pressed side skins.
    surface('body','recess',.65)
    body=[(155,284),(666,275),(699,264),(1175,264),(1220,286),(1354,287),(1354,438),(1287,468),(1130,471),(1111,486),(790,486),(759,504),(735,536),(495,534),(478,500),(392,498),(269,529),(178,573),(151,556)]
    plate('core',body,2.24,6.6,rim=1.35)
    surface('body','alu',1.06)
    top=[(180,301),(652,277),(705,265),(1174,265),(1219,287),(1252,287),(1252,413),(514,417),(440,436),(180,436)]
    pair('receiver',top,2.02,2.59,2.6,3,[vent(808+i*66,313,45,19,4,5) for i in range(6)])
    surface('body','enamel')
    pair('skirt',[(174,420),(448,420),(516,404),(1244,404),(1243,469),(1128,471),(1111,485),(789,485),(757,505),(735,539),(495,537),(477,500),(392,497),(266,530),(174,564)],2.04,2.52,2.7,3)
    surface('body','graphite')
    pair('crease',[(182,414),(444,414),(520,394),(1234,394),(1234,426),(512,426),(439,442),(182,442)],2.48,2.77,2.5,2)
    surface('body','recess',.64)
    surround=[(248,377),(380,375),(415,351),(584,351),(627,369),(715,369),(711,395),(632,395),(612,389),(405,390),(373,398),(245,398)]
    pair('pocketBase',surround,2.39,2.65,1.3,2)
    surface('body','enamel',1.05)
    pair('pocket',surround,2.55,2.96,2.2,2,[vent(427,361,148,19,6,4)])
    for i,(x,y,r,d) in enumerate([(260,386,7,2.96),(605,380,7,2.96),(306,472,10,2.52),(413,464,8,2.52),(462,462,7,2.52)]):
        rivet('sidePin'+str(i),x,y,r,d)
    surface('body','recess',.72)
    well=[(475,461),(766,461),(738,539),(496,537)]
    plate('cradle',well,2.66,3.2)
    surface('body','graphite')
    pair('cradleLip',well,2.5,2.92,2.3,2,[vent(520,487,185,21,-1,5)])
    # Rounded heel, cheek and lower cap.
    surface('stock','oliveDeep')
    plate('endWrap',[(155,277),(190,275),(197,290),(197,477),(247,501),(247,566),(220,581),(150,580)],2.76,4.7)
    surface('stock','rubber')
    pad=[(123,286),(124,281),(130,277),(140,275),(166,273),(179,580),(149,581),(136,579),(129,574),(126,563),(127,450),(126,371)]
    plate('pad',pad,2.97,7.8)
    surface('stock','olive',1.07)
    rest=[(172,285),(175,272),(181,262),(190,255),(204,249),(229,244),(252,241),(609,241),(628,243),(648,249),(664,257),(682,271),(701,288),(670,309),(427,309),(402,312),(385,317),(371,325),(358,337),(207,337),(178,324)]
    plate('comb',rest,3.10,9.7)
    surface('stock','oliveDeep')
    heel=[(183,495),(271,472),(354,501),(271,539),(216,572),(194,571)]
    plate('heel',heel,3.05,2.5,holes=[vent(225,499,47,19,4,4)])
    surface('stock','recess',.55)
    plate('heelInset',[(197,498),(270,485),(293,501),(265,532),(216,554)],2.8,1.5,last=1)
    # Curved grip. Rounded section changes in both directions along the palm.
    surface('grip','oliveWarm',1.17)
    def palm(a,b,y0,y1,w):
        t=np.arange(24)*np.pi/12
        h=np.sign(np.cos(t))*np.abs(np.cos(t))**.61*.5+.5
        d=np.sign(np.sin(t))*np.abs(np.sin(t))**.67
        return [(X(a+(b-a)*u),v*w,Z(y0+(y1-y0)*u)) for u,v in zip(h,d)]
    g=[(931,1109,451,452,1.94),(954,1106,491,498,1.89),(961,1112,518,544,1.81),(961,1099,533,551,1.79),(956,1082,552,574,1.85),(941,1065,585,615,1.91),(920,1044,631,665,1.96),(901,1029,674,701,1.91),(881,1018,717,727,1.8),(874,1025,733,742,1.87),(875,1007,742,777,1.83),(886,995,751,785,1.64)]
    keep=[None,list(range(0,25,2)),[0,2,5,7,10,12,14,17,19,22,24],[0,4,8,12,16,20,24]]
    k.loft('grip',[palm(*q) for q in g],caps=(1,1),keep=keep,levels=[3,1,2,0,3,1,2,0,1,3,1,3],sharp=54)
    surface('grip','rubber')
    k.loft('gripHeel',[palm(*q) for q in [(879,1016,741,759,1.87),(879,1007,756,784,1.91),(884,994,759,795,1.68)]],keep=keep,caps=(1,1),last=2,sharp=45)
    surface('grip','oliveDeep')
    plate('saddle',[(932,443),(1099,442),(1115,454),(1114,506),(1088,532),(1044,523),(953,515),(932,495)],2.96,5.7)
    rivet('saddleBack',965,480,9,2.96)
    rivet('saddleFront',1079,481,8,2.96)
    surface('body','graphite')
    # One curved open strip preserves the guard opening at every level.
    guard=[(1230,456),(1278,454),(1262,476),(1252,500),(1245,525),(1239,544),(1228,559),(1216,568),(1200,575),(1182,579),(1083,578),(1058,568),(1034,551),(1080,524),(1098,555),(1180,555),(1194,552),(1205,547),(1214,536),(1220,522)]
    plate('loop',guard,1.02,3.1)
    surface('metal','steel')
    plate('crescent',[(1163,462),(1151,478),(1144,493),(1144,504),(1148,518),(1156,528),(1168,537),(1156,537),(1145,533),(1132,520),(1127,506),(1125,487),(1128,458)],.43,2.35,last=2)
    # Front moulding has dark recess floors, stepped cheeks and a lower return.
    surface('handguard','recess',.72)
    nose=[(1246,311),(1320,312),(1351,263),(1604,263),(1643,303),(1807,303),(1857,328),(1860,436),(1811,479),(1284,479),(1258,468),(1238,416)]
    plate('noseCore',nose,2.57,6.3,rim=1.2)
    surface('handguard','olive',1.06)
    nosewall=[(1246,311),(1320,312),(1351,279),(1604,279),(1643,303),(1807,303),(1857,328),(1860,436),(1811,479),(1284,479),(1258,468),(1238,416)]
    trough=[(1319,397),(1323,394),(1334,393),(1761,393),(1737,420),(1306,420)]
    # Only the lower vents pierce this layer.
    nosewall[2:4]=[(1351,311),(1604,308)]
    pair('fore',nosewall,2.16,3.02,2.65,3,[vent(1306+i*70,350,48,17,5) for i in range(7)]+[trough])
    surface('handguard','oliveDeep')
    hood=[(1321,312),(1352,264),(1604,264),(1648,313),(1621,331),(1337,331)]
    pair('hood',hood,2.18,3.16,2.55,2,[vent(1352+i*54,284,35,15,3) for i in range(5)])
    pair('lowerReturn',[(1244,386),(1280,437),(1787,437),(1858,385),(1859,436),(1811,479),(1284,479),(1259,468)],2.49,3.14,4.8,2)
    surface('handguard','olive',.95)
    for i in range(12):
        x=1342+i*32
        pair('flute%02d'%i,[(x,383),(x+16,384),(x-3,431),(x-19,430)],2.93,3.34,2.5,2)
    rivet('foreRear',1277,344,8,3.02)
    rivet('foreFront',1812,348,8,3.02)
    surface('body','graphite')
    plate('band',[(1198,286),(1249,286),(1257,450),(1232,471),(1193,471),(1189,419),(1211,403)],3.26,4.6,last=2)
    rivet('bandPin',1220,424,9,3.26)
    # Curved separate magazine, continuous raised seams between four recessed channels.
    k.obj='mag'
    surface('mag','enamel',1.14)
    def bow(t):
        return (511+13*t+84*t*t,710+19*t+50*t*t,491+322*t-5*t*t,491+261*t-3*t*t)
    def section(t):
        a,b,v,w=bow(t)
        f=[(0,1.10),(.022,1.33),(.055,1.41)]
        for j in range(4):
            q=.076+j*.222
            f.extend([(q,1.41),(q+.021,1.29),(q+.14,1.29),(q+.163,1.41)])
        f.extend([(.946,1.41),(.978,1.34),(1,1.10)])
        f=f+[(u,-d) for u,d in f[::-1]]
        return [(X(a+(b-a)*u),d,Z(v+(w-v)*u+4*u*(1-u)*7*t)) for u,d in f]
    keepmag=[None,[0,1,*range(3,19),20,21,22,23,*range(25,41),42,43,44],[0,2,19,21,22,24,41,43,44],[0,20,22,42,44]]
    k.loft('mag',[section(i/10) for i in range(11)],caps=(1,1),keep=keepmag,levels=[3,0,1,0,2,1,3,0,1,0,3],sharp=32)
    surface('mag','graphite')
    plate('magHeel',[(607,807),(644,796),(704,776),(749,754),(777,742),(791,763),(794,774),(760,791),(713,811),(664,826),(623,837),(614,831)],1.65,3.8)
    k.obj='body'
    # Two stowed support arms at different depths and two fluted rubber toes.
    surface('metal','graphite',.89)
    plate('farArm',[(1364,481),(1785,458),(1787,497),(1388,540),(1354,537),(1350,499)],1.94,3.55,3,inner=.28,side=1)
    surface('metal','enamel',.98)
    plate('nearArm',[(1408,488),(1763,482),(1778,485),(1789,497),(1773,524),(1414,546),(1395,542),(1394,503)],1.97,3.75,3,inner=.24,side=-1)
    surface('metal','rubber')
    for s,t,x,y in [(1,'Far',1344,494),(-1,'Near',1392,515)]:
        plate('toe'+t,[(x,y),(x+50,y-3),(x+57,y+3),(x+54,y+45),(x-19,y+50),(x-20,y+24)],2.21,3.4,2,inner=.08,side=s)
    surface('metal','alu')
    plate('yoke',[(1730,434),(1814,434),(1828,474),(1822,504),(1808,523),(1758,526),(1734,514),(1719,479)],2.47,5.1)
    rivet('hinge',1781,489,21,2.47,.31,2,20)
    rivet('hingeHub',1781,489,11,2.78,.11,1,16)
    # Opaque decorative tip. Lined recesses end on a blind surface.
    surface('metal','steel')
    def tube(name,path,v,n=24,last=3,levels=None,**kw):
        k.turn(name,[(X(u),r/S) for u,r in path],(0,0,Z(v)),n=n,last=last,levels=levels,caps=(1,1),**kw)
    tube('tube',[(1833,28),(2150,28)],376,n=24)
    def hoop(name,x,w,y,r,mat='graphite',n=20,last=2):
        k.mat=mat
        tube(name,[(x,r-5),(x+5,r),(x+w-5,r),(x+w,r-5)],y,n=n,last=last,levels=[3,0,0,3],sharp=39)
    hoop('shank',1846,66,379,51.5,'enamel',24,3)
    hoop('shankLip',1906,24,377,40,'steel')
    hoop('frontRing',2078,22,376,33)
    hoop('frontBand',2100,42,376,37,'steel')
    k.mat='steel'
    sockets=[]
    # Each side carries three blind oblique recesses. Keep the centre solid.
    for sign,mid in [(-1,18),(1,6)]:
        for i in range(3):
            pts=[]
            for x,y in vent(2166+i*33,355,23,38,7,5):
                u=1+(x-2154)/114
                v=mid+sign*math.asin((376-y)/44)*24/(2*math.pi)
                pts.append((u,v))
            coords=[]
            for a,b in zip(pts,pts[1:]+pts[:1]):
                coords.append(a)
                for w in sorted([q for q in range(24) if min(a[1],b[1])<q<max(a[1],b[1])],reverse=b[1]<a[1]):
                    coords.append((a[0]+(b[0]-a[0])*(w-a[1])/(b[1]-a[1]),w))
            def sink(p,n):return (p[0],p[1]*.70,p[2])
            sockets.append(dict(pts=coords,to=sink,floor=True,last=1,thin=1))
    # Seam away from side recesses.
    tube('tip',[(2140,36),(2154,44),(2268,44),(2280,36)],376,24,3,[3,2,2,3],holes=sockets,start=-90,sharp=38)
    surface('metal','recess')
    tube('endDisc',[(2278,24),(2281,24)],376,20,2)
    surface('metal','graphite')
    # A shallow front annulus with a closed back.
    def rim(name,x0,x1,y,r,ri,n):
        def loop(r):return [(r*math.cos(t)/S,Z(y)+r*math.sin(t)/S) for t in np.arange(n)*math.tau/n]
        k.plate(name,loop(r),X(min(x0,x1)),X(max(x0,x1)),ax='x',c=0,holes=[loop(ri)],last=1)
    rim('trim',2279,2283,376,32,23,20)
    # Raised seat and 22 short breaks over a shadow line.
    surface('body','enamel')
    plate('seat',[(674,283),(718,245),(1121,245),(1165,278),(1165,296),(674,296)],1.86,3.6)
    surface('metal','graphite',.88)
    plate('railBase',[(695,268),(698,250),(711,239),(1126,239),(1145,251),(1145,268)],1.46,2.8)
    rail0,rail1=X(711),X(1126)
    # Independent bevelled notches along the crown.
    for i in range(22):
        x=710+i*19
        plate('tooth%02d'%i,[(x,232),(x+13,232),(x+13,246),(x,246)],1.52,1.4,last=2,rim=.56)
    surface('metal','enamel')
    bridge=[(756,235),(780,197),(782,176),(845,176),(866,194),(956,194),(985,173),(1075,173),(1079,207),(1103,235)]
    plate('bridge',bridge,1.31,2.1,holes=[[(863,211),(874,224),(962,224),(974,211)]])
    # Lower seat links the bridge even after the tiny teeth fall away.
    plate('bridgeFoot',[(754,231),(1105,231),(1109,245),(749,245)],1.05,1.9)
    rivet('bridgeRear',807,210,11,1.31,.2,2,16)
    rivet('bridgeFront',1045,207,11,1.31,.2,2,16)
    surface('metal','steel',1.)
    tube('optic',[(690,42),(808,42),(858,31),(991,31),(1033,47),(1146,47)],149,32,3,[3,3,2,2,3,3],sharp=38)
    for i,(x,w,r,mat) in enumerate([(679,40,48,'enamel'),(718,51,53,'graphite'),(783,17,47,'steel'),(856,40,41,'enamel'),(968,39,42,'enamel'),(1031,27,52.5,'graphite'),(1130,26,52.5,'enamel')]):
        hoop('opticRing'+str(i),x,w,149,r,mat,20,2)
    # Dark, coated glass backs the two round rims. No optical path.
    for sign,u,t,r in [(-1,679,'Rear',38),(1,1156,'Front',42)]:
        k.mat='glass'
        tube('glass'+t,[(u-sign,r-2),(u+sign*1.5,r-2.8)],149,28,1)
        k.mat='pin'
        rim('lip'+t,u-sign*2,u+sign*3,149,r+4,r-3,20)
    surface('metal','graphite')
    for s,t in ((-1,'L'),(1,'R')):
        k.turn('dial'+t,[(.42,1.18),(1.05,1.68),(1.65,1.68),(1.76,1.56),(1.78,1.43),(1.93,1.34),(1.95,1.14),(2.03,1.06),(2.08,.72)],(X(927),0,Z(149)),(0,s,0),n=20,levels=[3,0,2,0,0,0,0,0,3],caps=(1,1),sharp=35,last=2)
    k.turn('turret',[(Z(y),r/S) for y,r in [(132,32),(124,40),(101,40),(100,37),(79,37),(74,31)]],(X(927),0,0),(0,0,1),n=24,caps=(1,1),levels=[3,1,2,1,1,3],sharp=33)

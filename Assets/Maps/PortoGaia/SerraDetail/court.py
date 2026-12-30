"""Playable circular court built into a private copy of the Serra do Pilar shell.

Local centimetres. The church's 1.30 vertical scale is applied by the actor.
The terrace is still the floor and remains at its original transform.
"""
from math import cos, sin, tau, pi, radians, degrees, sqrt
from stonework import Mason, BLOCK, CUT, IRON, SCALE

X = 902.5
HALF = 825
PORT = 154
HEAD = 296
R = 535
ROOF = 324
BAYS = 12
PITCH = tau/BAYS
CHORD = R*sin(PITCH/2)
APOTHEM = R*cos(PITCH/2)
WALL = 'SP_Plaster'
TILE = 'SP_Clay'
SCREENS = (1, 5, 7, 11)
GATES = ((-1, 1019), (1, 1031))


def contacts():
    """Simple hulls for locomotion. Use complex visibility on the real surface."""
    rows = []
    def block(part, x, y, w, d, z, h, angle=0):
        rows.append([part, *[round(k, 4) for k in (x,y,(z+h)/2,w,d,h-z,angle)]])
    def box(part,x,y,z,u,v,h):
        block(part,(x+u)/2,(y+v)/2,u-x,v-y,z,h)
    # Retain the five original volumes for the westwork, guard and coping.
    box('Westwork',-1330,-1042,-12,-270,-670,1145)
    box('ChurchPortal',-995,-1070,-12,-605,-1000,395)
    box('Lookout',-2071,1297,-6,2071,1339,95)
    for x in (-2050,2050):
        block('Return',x,133.5,42,2327,-6,95)
    for dx in range(-800,801,100):
        dy=sqrt(835**2-dx**2)
        block('Drum',-800+dx,-40,100,2*dy,-12,1195)
    for r,z,h in ((738,1195,1400),(590,1400,1570),(392,1570,1710),(145,1710,1910)):
        block('Dome',-800,-40,2*r,2*r,z,h)
    box('Tower',-95,-795,ROOF,315,-385,1595)
    box('TowerFoot',-95,-795,0,X-HALF,-385,ROOF)
    # Split the former solid across both splayed entrances and above the gallery.
    for sign,edge in GATES:
        a,b=sorted((sign*HALF,sign*edge))
        box('Wing',-70,a,-12,X-PORT,b,ROOF)
        box('Wing',X+PORT,a,-12,1890,b,ROOF)
        box('GateHead',X-PORT,a,HEAD,X+PORT,b,ROOF)
    box('Wing',-70,-HALF,-12,X-HALF,HALF,ROOF)
    box('Wing',X+HALF,-HALF,-12,1890,HALF,ROOF)
    for row in ((-70,-1019,ROOF,1890,-589,672),(-70,601,ROOF,1890,1031,710),
                (-70,-589,ROOF,274.5,601,666),(1444,-589,ROOF,1890,601,675)):
        box('UpperWing',*row)
    for j in range(BAYS):
        a,b=j*PITCH,(j+.5)*PITCH
        yaw=degrees(a)+90
        wide=j%3==1
        size=76 if wide else 44
        block('Pier' if wide else 'Shaft',X+R*cos(b),R*sin(b),size,size,0,ROOF,degrees(b))
        if j in SCREENS:
            block('Screen',X+APOTHEM*cos(a),APOTHEM*sin(a),2*CHORD,45,0,90,yaw)
        block('Arch',X+APOTHEM*cos(a),APOTHEM*sin(a),2*CHORD,40,265,341,yaw)
        block('InnerRoof',X+575*cos(a),575*sin(a),312,153,ROOF,403,yaw)
    # The basin and the raised pier have separate profiles for crouch and standing fire.
    for a in (0,90):
        block('Basin',X,0,219,94,0,83,a)
    block('BasinCore',X,0,196,196,0,83,45)
    block('FountainCore',X,0,94,94,82,163)
    return rows


def surrounds(m):
    # The inner edge of the gallery points towards its centre.
    for j in range(4):
        a=j*pi/2
        m.frame('Gallery',X+HALF*sin(a),-HALF*cos(a),a)
        gap=j%2==0
        for left,right in ([(-HALF,-PORT),(PORT,HALF)] if gap else [(-HALF,HALF)]):
            mid=(left+right)/2
            half=(right-left)/2
            m.slab(WALL,mid,-3,0,half,1,ROOF,'',True)
            m.slab(BLOCK,mid,-2,7,half,0,74,'t',True)
            if m.lod<2:
                m.slab(CUT,mid,-2,10,half,71,79,'bt',True)
                m.slab(CUT,mid,-3,14,half,302,ROOF,'b',True)
        if gap:
            edge=1019 if j==0 else 1031
            d=edge-HALF
            # Only the soffit and the gallery side are needed above the passage.
            # Seat the plaster 1 cm inside the masonry, above the lintels' exposed undersides.
            m.face(WALL,(-PORT,-d+18,HEAD+2),(-PORT,-19,HEAD+2),
                   (PORT,-19,HEAD+2),(PORT,-d+18,HEAD+2))
            m.face(WALL,(PORT,0,HEAD),(-PORT,0,HEAD),(-PORT,0,ROOF),(PORT,0,ROOF))
            for s in (-1,1):
                m.slab(CUT,s*(PORT+7),-d-2,2,7,0,HEAD+2,'',True)
                for side in (-d,0):
                    m.slab(BLOCK,s*(PORT+18),side-17,side+15,19,0,HEAD,'t',True)
                    if m.lod<2:
                        for z,h in ((0,42),(254,266),(282,297)):
                            m.slab(CUT,s*(PORT+17),side-22,side+20,23,z,h,'bt',True)
            for pos in (-d,0):
                m.slab(CUT,0,pos-20,pos+19,200,HEAD,312,'bt',True)
                if m.lod<2:
                    m.slab(BLOCK,0,pos-25,pos+23,208,310,318,'bt',True)
                    m.slab(CUT,0,pos-23,pos+22,19,282,308,'bt',True)
        if m.lod<2:
            for x in (-668,-392,392,668):
                m.slab(BLOCK,x,-3,11,24,76,314,'',True)
                m.slab(CUT,x,6,16,30,277,293,'bt',True)
                if not m.lod:
                    m.slab(IRON,x,11,14,4,125,194,'bt',True)
                    for z in (131,188):
                        m.slab(IRON,x,13,17,7,z-3,z+3,'bt',True)


def canopy(m):
    m.frame('InnerRoof',X,0)
    n=48 if m.lod<2 else 24
    for i in range(n):
        a,b=i*tau/n,(i+1)*tau/n
        def rim(t,height=ROOF):
            r=HALF/max(abs(cos(t)),abs(sin(t)))
            return r*cos(t),r*sin(t),height
        def at(t,r,z):
            return r*cos(t),r*sin(t),z
        m.face(WALL,at(a,495,ROOF),at(b,495,ROOF),rim(b),rim(a))
        m.face(TILE,at(a,492,348),at(b,492,348),at(b,674,533),at(a,674,533))
        # Close the tile apron where the square wings recede at the corners.
        # Give the ceiling a solid bed so the roof return cannot coincide
        # with its underside in the gallery beyond the tile apron.
        upper=ROOF+8
        m.face(CUT,at(a,674,ROOF),at(b,674,ROOF),at(b,674,533),at(a,674,533))
        m.face(CUT,rim(a,upper),rim(b,upper),at(b,674,upper),at(a,674,upper))
    m.lathe(CUT,0,0,[(348,509),(348,487),(339,487),(334,495),(ROOF,495)],n)


def arcade(m):
    for j in range(BAYS):
        a,b=j*PITCH,(j+.5)*PITCH
        m.frame('Colonnade',X+R*cos(b),R*sin(b),b)
        if j%3==1:
            m.slab(BLOCK,0,-38,38,38,0,ROOF,'',True)
            for z,h,r in ((0,34,43),(245,253,41),(253,269,47)):
                m.slab(CUT,0,-r,r,r,z,h,'bt',True)
            if not m.lod:
                for z in (55,110,165,220):
                    m.slab(CUT,0,-39,39,39,z,z+7,'bt',True)
        else:
            m.lathe(CUT,0,0,[(0,28),(22,28),(33,20),(229,18),(243,24),(255,24)],
                    (12,8,6)[m.lod],'t')
            m.slab(BLOCK,0,-27,27,27,253,270,'bt',True)
        m.frame('Arcades',X+APOTHEM*cos(a),APOTHEM*sin(a),a+pi/2)
        if j in SCREENS:
            m.slab(BLOCK,0,-17,17,CHORD,0,82,'',True)
            m.slab(CUT,0,-22.5,22.5,CHORD,81,90,'bt',True)
            if m.lod<2:
                m.slab(CUT,0,-20,20,CHORD,0,17,'t',True)
                m.slab(CUT,0,-19,19,CHORD,72,76,'bt',True)
        n=(14,10,6)[m.lod]
        for k in range(n):
            t,u=pi*k/n,pi*(k+1)/n
            def edge(v,y):
                return CHORD*cos(v),y,263+48*sin(v)
            p,q,r,s=edge(t,-18),edge(u,-18),edge(u,18),edge(t,18)
            m.face(CUT,q,p,(p[0],-18,ROOF),(q[0],-18,ROOF))
            m.face(CUT,s,r,(r[0],18,ROOF),(s[0],18,ROOF))
            m.face(CUT,p,q,r,s)
            if m.lod<2:
                # Project the dressed archivolt on the two faces of every arch.
                for side in (-1,1):
                    end=23+(4 if k in (n//2,n//2-1) else 0)
                    p,q=edge(t,side*end),edge(u,side*end)
                    vs=(q,p,(p[0],p[1],p[2]+10),(q[0],q[1],q[2]+10))
                    m.face(BLOCK,*(vs if side<0 else reversed(vs)))
                    vs=(p,q,edge(u,18*side),edge(t,18*side))
                    m.face(BLOCK,*(vs if side<0 else reversed(vs)))
        # Connect the tangent ends of both springers above each capital.
        m.slab(CUT,CHORD,-20,20,19,267,ROOF,'b',True)


def paving(m):
    m.frame('Pavement',X,0)
    n=48 if m.lod<2 else 24
    for j in range(n):
        a,b=tau*j/n,tau*(j+1)/n
        for inner,outer in ((93,156),(156,178),(178,458),(458,488),(488,571)):
            material=BLOCK if inner in (156,458) or (inner==178 and j%(n//12)==0) else CUT
            m.face(material,*[(r*cos(v),r*sin(v),1) for r,v in
                              ((inner,a),(outer,a),(outer,b),(inner,b))])
        m.face(BLOCK,(571*cos(a),571*sin(a),0),(571*cos(b),571*sin(b),0),
               (571*cos(b),571*sin(b),1),(571*cos(a),571*sin(a),1))
    m.frame('Fountain',X,0,pi/8)
    m.lathe(CUT,0,0,[(0,124),(12,124),(18,113),(70,116),(74,122),(83,122),
                      (83,104),(28,93)],8,'t')
    m.lathe(BLOCK,0,0,[(26,75),(42,75),(55,68),(90,63),(99,60),(122,60),
                        (128,53),(135,55),(145,79),(152,80),(152,68),(143,58)],8,'t')
    m.lathe(CUT,0,0,[(141,48),(156,46),(163,37),(168,39),(177,24),(193,9)],8,'t')
    for i in range(4):
        m.frame('Fountain',X,0,i*pi/2)
        if m.lod<2:
            m.lathe(IRON,0,111,[(50,10),(58,10),(62,6),(84,6),(85,8),(89,8),(89,4),(81,4)],8,'t','Y')
            m.lathe(CUT,0,111,[(53,17),(58,15),(59,12)],8,'t','Y')
        else:
            m.lathe(IRON,0,111,[(51,7),(90,7)],5,'t','Y')


def lamps(m):
    from court_routes import LIGHTS
    for x,y,z in LIGHTS:
        m.frame('GalleryLamps',x,y)
        m.lathe(IRON,0,0,[(z+37,3),(315,3),(318,13),(ROOF+1,13)],6)
        m.lathe(IRON,0,0,[(z+27,23),(z+31,23),(z+40,5)],8,'bt')
        m.lathe(WALL,0,0,[(z+4,12),(z+28,18)],8,'b')
        m.lathe(IRON,0,0,[(z+2,14),(z+6,14)],8,'bt')
        if not m.lod:
            for i in range(4):
                a=i*pi/2
                m.frame('GalleryLamps',x,y,a)
                m.slab(IRON,0,-18,-12,1.3,z+5,z+29,'',True)


def rooms(lod):
    m=Mason(lod)
    for part in (surrounds,canopy,arcade,paving,lamps):
        part(m)
    return m.faces

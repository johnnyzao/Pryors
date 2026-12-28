"""Second T-45 pass. Relief on the unchanged charts, using the reference drawing coordinates.
All dimensions are art-space distances. Nothing here changes the geometry or the family shader.
"""
import numpy as np

def layers(name,P,N,U,V,H,ao,tint,gloss,line,noise,ss):
    if name not in ('case','base','cap','shoulder','bridge','ribs','drum','stem','bell','rail','rearSight','frontSight','guard') and not name.startswith('pin'):
        return
    x,y,z=P.T
    depth=y*25.
    side=ss(.54,.91,abs(N[:,1]))
    a,b=U,V
    n1=noise(P,.335,18)
    n2=noise(P,.085,81)
    n3=noise(P,1.31,76)
    # Erosion follows the most exposed side of a rolled bead, not a light direction.
    rub=ss(-.88,1.48,n1*.83+.37*n2+.68*n3)
    chips=ss(.64,1.88,n1*.55+.85*n2+.42*n3)
    exposed=np.zeros_like(U)
    def pulse(d,w):return np.exp(-np.square(np.clip(d/w,-9,9)))
    def rect(cx,cy,w,h,r=0.,angle=0.):
        dx,dy=a-cx,b-cy
        if angle:
            c,s=np.cos(angle),np.sin(angle)
            dx,dy=dx*c+dy*s,dy*c-dx*s
        dx=np.abs(dx)+r-w*.5
        dy=np.abs(dy)+r-h*.5
        return r-(np.hypot(np.maximum(0,dx),np.maximum(0,dy))+np.minimum(0,np.maximum(dx,dy)))
    def disc(cx,cy,r):return r-np.hypot(a-cx,b-cy)
    def hull(points,r=0):
        # Intersection of inward half-planes, with rounded junctions.
        q=np.full_like(U,2048.)
        for (u,v),(s,t) in zip(points,points[1:]+points[:1]):
            e=((s-u)*(b-v)-(t-v)*(a-u))/np.hypot(s-u,t-v)
            if r>0:
                q=np.minimum(q,e)-.25/r*np.maximum(r-np.abs(e-q),0)**2
            else:q=np.minimum(q,e)
        return q
    def colour(k,value=1.,rough=0.):
        tint[:]*=1+(np.asarray(value)-1)*k[:,None]
        gloss[:]+=rough*k
    def contact(k,amount=.7):
        exposed[:]=np.maximum(exposed,k*amount)
    def land(d,high=.055,width=2.1,dye=1.12,polish=-.042,wear=.64,margin=.72,scale=1.):
        # The outer shoulder and inner ramp have different slopes. The valley shade only
        # enters the occlusion channel. Its finish is the same alloy as the broad face.
        f=ss(-width,width,d)
        ledge=pulse(d-width*.76,width*.69+.4)
        toe=pulse(d+width*.91,.72*width+.32)
        m=side*scale
        H[:]+=m*(high*f+.009*ledge-.012*toe)
        ao[:]*=1-m*np.clip(margin*(.79*toe+.18*pulse(d+width,2*width)),0,.9)
        colour(m*f,dye,polish)
        colour(ledge*m,1.12,-.046)
        contact(ledge*m,wear)
    def impression(d,deep=.038,width=2.0,dye=.83,wear=.64,scale=1.):
        m=side*scale
        f=ss(-width,width,d)
        lip=pulse(d+width*.96,width*.62+.4)
        inner=pulse(d-width*.97,width+.53)
        H[:]+=m*(-deep*f+.013*lip-.007*inner)
        ao[:]*=1-m*np.minimum(.67,.14*f+.49*inner)
        colour(m*f,dye,.047)
        colour(lip*m,1.13,-.055)
        contact(lip*m,wear)
    def press(d,amt=.027,width=1.48,scale=1.):
        k=side*scale
        valley=pulse(d,width)
        crown=pulse(d-width*1.72,width*.88)
        H[:]+=k*(-amt*valley+amt*.27*crown)
        ao[:]*=1-.62*k*valley
        gloss[:]+=k*(.046*valley-.053*crown)
        contact(k*crown,.64)
    def boss(u,v,r,angle=.31,ring=True,scale=1.):
        d=disc(u,v,r)
        if ring:press(d+2.6,.035,1.55,scale)
        land(d,.042,1.82,(1.39,1.38,1.33),-.098,.91,.74,scale)
        if angle is not None:
            impression(rect(u,v,1.4*r,2.77,1.24,angle),.037,1.33,.68,.26,scale)
    if name=='case':
        # The original long trapezoid and the single angled plate follow the drawing.
        # Remove the flat inset before building a profiled pressing with its own rolled edge.
        H[:]=0
        ao[:]=1
        gloss[:]=0
        tint[:]=np.array([.93,.97,1.04])
        field=hull([(831,305),(850,254),(1300,254),(1357,305)],9)
        impression(field,.092,3.8,(.76,.78,.79),.74)
        press(field-4.1,.022,1.5)
        land(field-6.1,.019,1.65,(1.055,1.045,1.025),-.008,.32,.18)
        # A long return below the rolled top follows its change of plane.
        side=ss(.20,.75,abs(N[:,1]))
        ledge=np.minimum(np.minimum(a-798,1597-a),4.4-abs(b-239.8))
        land(ledge,.034,1.85,1.22,-.048,.93,.58)
        side=ss(.54,.91,abs(N[:,1]))
        press(np.minimum(np.minimum(a-797,1598-a),b-327),.028,1.38)
        land(rect(1197,318.5,788,7,3.5),.041,2.,1.16,-.058,.84,.59)
        land(hull([(1421,251),(1568,251),(1587,266),(1587,315),(1471,315)],5),.087,2.9,(1.18,1.16,1.10),-.039,.95,.94)
        # Distinct pressed lid and pivot pad, kept free of the diagnostic registration zone.
        q=hull([(1110,286),(1127,267),(1269,267),(1297,278),(1283,292),(1121,292)],6)
        impression(q,.075,2.5,(.63,.65,.68),.85)
        left=ss(-.1,-.8,y)
        land(rect(1168.5,279.5,82,17,7.8),.079,2.4,(1.57,1.53,1.44),-.108,.9,.72,left)
        land(rect(1244,279.5,80,17,7.8),.082,2.3,(1.61,1.57,1.48),-.102,.86,.72,1-left)
        for i in range(6):
            press(rect(1140+6*i,279.5,1.05,9,0.5,.20),.018,1.01,left)
            press(rect(1244+6*i,279.5,1.05,9,0.5,-.20),.018,1.01,1-left)
        # Return at the rear of the field and the smaller adjoining stamped ribs.
        land(hull([(855,294),(866,266),(953,266),(939,294)],6),.061,2.2,(1.24,1.22,1.19),-.052,.8,.69)
        for i in range(5):impression(rect(876+12*i,280,5.6,17,2.7,.32),.041,1.6,.81,.62)
        # Keep the flat centre available to the family's diagnostic word.
        land(rect(1398,279,42,59,15),.056,2.45,(.83,.85,.85),-.025,.67,.91)
        for u,v,r in [(816,264,12),(816,301,12),(1399,279,12),(1555,283,16)]:
            press(disc(u,v,r),.039,1.76)
            contact(side*pulse(disc(u,v,r+2.4),1.2),.89)
        land(hull([(1459,267),(1505,267),(1536,274),(1536,292),(1486,292)],6),.057,2.2,.88,-.003,.94,.85)
        # Broken polishing tracks on the exposed upper edge, with broad untouched fields.
        contact(side*pulse(b-248,1.7)*ss(815,942,a)*ss(1597,1586,a),.69)
        colour(side*ss(247,228,b),1.12,-.061)
    elif name=='base':
        H[:]=0
        ao[:]=1
        gloss[:]=0
        tint[:]=[1.16,1.17,1.14]
        plate=hull([(694,344),(750,326),(855,340),(898,387),(884,400),(774,400),(704,375)],8)
        land(plate,.062,2.22,(.89,.88,.84),.011,.91,.89)
        for u in (793,848,1261):press(disc(u,365,14),.036,1.61)
        field=hull([(876,354),(1125,354),(1146,378),(895,378)],6)
        impression(field,.061,2.7,.81,.78)
        land(rect(993,366,169,11,5),.064,2.,1.32,-.085,.85,.63)
        # Stepped relief on the lower plate with a small, irregularly polished pad.
        land(hull([(1168,345),(1255,345),(1280,357),(1280,377),(1247,393),(1168,393),(1154,377),(1154,359)],7),.059,2.34,1.21,-.064,.84,.79)
        land(rect(1200,369,68,24,9),.064,2.25,(.81,.82,.83),-.006,.9,.84)
        for i in range(3):press(rect(1182+9*i,369,.7,14,.34,.2),.025,1.22)
        boss(1220,369,6.8,None,False)
        land(rect(1050,394,307,6.9,3.35),.043,1.76,1.17,-.034,.65,.52)
        boss(743,354,8.5,-.34)
    elif name=='bridge':
        land(hull([(1317,342),(1654,342),(1672,374),(1661,389),(1318,389),(1304,377)],5),.061,2.42,1.14,-.053,.88,.79)
        impression(rect(1484,356,239,9,4),.049,2.3,.78,.75)
        boss(1333,362,9.3,.4)
        boss(1638,362,9.3,-.74)
        land(rect(1667,403,25,34,6),.056,2.27,(.76,.78,.79),-.05,.85,.82)
        for i in range(3):press(rect(1667,395+8*i,14,1,.45),.026,1.26)
    elif name=='shoulder':
        land(rect(1619,282,23,99,5),.055,2.41,1.22,-.083,1.,.86)
        for i in range(7):
            impression(rect(1619,247+11.5*i,13.8,5.5,2.7),.042,1.8,.63,.79)
    elif name=='cap':
        land(rect(776,287,22,72,8),.058,2.9,1.34,-.063,.84,.81)
        press(b-313,.023,1.78)
    elif name=='rearSight':
        impression(hull([(842,214),(842,186),(856,177),(906,177),(925,214)],4),.041,2.1,.85,.78)
        boss(855,200,7.3,-.65)
    elif name=='frontSight':
        boss(2195,216,6.,None,False)
    elif name=='rail':
        land(rect(1822,340,270,11,4),.041,1.95,1.17,-.051,.73,.66)
        for u in (1704,1944):impression(rect(u,340,19,4.1,2.0),.026,1.51,.7,.44)
    elif name=='guard':
        contact(side*pulse(b-498,1.7)*ss(1130,1143,a)*ss(1237,1227,a),.72)
    elif name.startswith('pin'):
        i=int(name[3])
        u,v,r=[(816,264,10),(816,301,10),(1399,279,9),(1555,283,13),(793,365,10),(848,365,10),(1261,365,10)][i]
        angle=[.25,-.65,.99,-.51,.39,1.03,-.08][i]
        if i in (0,1,3,6):impression(rect(u,v,r*1.09,2.64,1.28,angle),.031,1.16,.54,.24)
        colour(side,1.15,-.026)
    elif name in ('stem','ribs','bell'):
        side=ss(.83,.48,abs(N[:,0]))
        if name=='ribs':
            # Real geometry carries the corrugation. Wear only on interrupted outer lips.
            contact(pulse((a-1628)%13-7.15,1.31)*side,.65)
            colour(side*pulse((a-1628)%13-4,2.31),1.13,-.042)
        elif name=='stem':
            land(13.-abs(a-1963),.052,2.23,(.68,.7,.76),.024,.81,.82)
            press(a-1960,.036,1.64)
            press(a-1966,.023,1.42)
            land(6.6-abs(a-2098),.052,2.2,.77,.033,.78,.8)
        else:
            land(13.-abs(a-2131),.064,2.45,(1.24,1.23,1.20),-.062,.84,.86)
            for x0 in [2126,2134,2242,2250]:press(a-x0,.031,1.55)
            contact(pulse(a-2261.5,1.94)*side,.95)
    elif name=='drum':
        r=np.hypot(a-1477,b-540)
        dx,dy=a-1477,b-540
        # Keep both the face and the outer band continuous around the angular wrap.
        face=side.copy()
        side=ss(.66,.93,abs(N[:,1]))
        band=ss(.1,.66,1-abs(N[:,1]))*ss(193,199,r)
        for y0 in (-57,57):
            H[:]+=band*(.042*pulse(depth-y0,3.4)-.025*pulse(abs(depth-y0)-5,1.44))
            ao[:]*=1-band*.49*pulse(abs(depth-y0)-5,1.66)
            contact(band*pulse(depth-y0,2.27),.68)
        # Concentric relief follows the original stamped metal rather than a radial texture.
        H[:]*=1-side*.67
        ao[:]=ao+(1-ao)*side*.55
        tint[:]=tint*(1-side[:,None])+np.array([.99,1.,1.02])*side[:,None]
        for radius,bead in ((184,3.75),(157,3.9),(89,3.0)):
            land(bead-abs(r-radius),.042,2.44,1.11,-.052,.73,.6)
        for radius in (194,167,108,52):press(r-radius,.034,1.71)
        contact(face*(pulse(r-177,2.66)+pulse(r-201,1.71)),1.12)
        # Four stamped arcs leave solid lands for the small circular impressions.
        ar=np.arctan2(dy,dx)
        cyc=lambda n,phase:np.arctan2(np.sin(n*(ar-phase)),np.cos(n*(ar-phase)))/n
        t=cyc(4,.25)
        radius=137.5
        dist=np.hypot(r*np.sin(t-np.clip(t,-.60,.60)),r*np.cos(t-np.clip(t,-.60,.60))-radius)
        impression(10.-dist,.068,2.94,(.79,.81,.83),.73)
        land(3.18-dist,.027,1.88,1.05,-.029,.37,.45)
        dot=cyc(4,.25+np.pi/4)
        seat=np.hypot(r*np.sin(dot),r*np.cos(dot)-radius)
        impression(10.3-seat,.043,2.26,.84,.76)
        land(5.3-seat,.058,1.92,1.34,-.056,.74,.57)
        # Inner plate and worn, offset latch-shaped emboss. The reverse has the same hub
        # and a shorter centre pressing, so each side can be read independently.
        rear=ss(.08,.89,y)
        colour(side*ss(99,95,r),(1.15,1.135,1.094),-.046)
        for angle in (.47,2.56,4.65):
            boss(1477+76*np.cos(angle),540+76*np.sin(angle),7.44,angle+.95)
        colour(side*ss(43,39,r),(.63,.68,.73),-.03)
        press(34-r,.039,1.7)
        land(29-r,.042,2.3,(1.28,1.25,1.22),-.049,.67,.65,rear)
        # The dark pressed tab is carried entirely by the independently mapped drum.
        alpha=.58
        ca,sa=np.cos(alpha),np.sin(alpha)
        a,b=dx*ca+dy*sa,dy*ca-dx*sa
        slot=rect(0,0,58,27,11)
        tab=hull([(-23,-10),(3,-9),(13,-12),(25,-7),(25,7),(13,12),(3,9),(-23,10)],5)
        land(slot,.057,2.55,(.67,.7,.74),.017,.69,.8,1-rear)
        land(tab,.088,2.41,(1.97,1.93,1.84),-.072,.93,.91,1-rear)
        for i in range(3):press(rect(-18+6*i,0,1.05,12,.49),.022,1.03,1-rear)
        land(rect(0,0,44,21,6),.078,2.62,1.67,-.056,.96,.8,rear)
        boss(11*(1-rear),0,8.35+rear*2.1,-.79,False)
    # Local, nonsymmetric wear in the oxide and a little broken edge polish.
    if name=='drum':exposed*=.90
    bright=np.clip(exposed,0,1)*(.056+.45*rub+.40*chips)
    k=np.clip((.09+.92*rub)*exposed,0,1)
    H[:]-=.0064*bright*chips
    line[:]=np.maximum(line,np.clip(bright*1.24,0,.98))
    colour(k,(1.72,1.66,1.54),-.069)
    gloss[:]=np.maximum(gloss,-.145)

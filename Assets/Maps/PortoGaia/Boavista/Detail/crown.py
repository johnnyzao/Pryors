"""Sculpted bronze for the existing Boavista animals. Run in Blender 4.5."""
from math import cos, sin, tau, pi, sqrt
from pathlib import Path
import importlib.util
import json
import sys

import bpy
import bmesh
from mathutils import Vector as V

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('boavista_model', HERE/'model.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

UP = (0,0,1)
FRONT = (1,0,0)
SIDE = (0,1,0)
CAST = m.CAST


def curve(points, samples):
    """Catmull-Rom interpolation through the original sections of each casting."""
    last = len(points)-1
    for j in range(samples+1):
        u = last*j/samples
        k = min(last-1,int(u))
        f = u-k
        a,b,c,d = [points[max(0,min(i,last))] for i in range(k-1,k+3)]
        yield tuple(y+.5*f*((z-x)+f*((2*x-5*y+4*z-w)+f*(3*(y-z)+w-x)))
                    for x,y,z,w in zip(a,b,c,d))


def solid(part, rings):
    for i,ring in enumerate(rings):
        if i:
            m.join(part, CAST, prev, ring, True, True)
        else:
            m.surface(part, CAST, *reversed(ring))
        prev = ring
    m.surface(part, CAST, *prev)


def relief(part, sections, normal=UP, *, n=10, steps=None, groove=0, flat=False):
    """Lay out a closed, tapering ridge with optional longitudinal fluting."""
    n = max(4, round(n*(1,.67,.43)[m.LOD]))
    if steps:
        sections = list(curve(sections, max(3,round(steps*(1,.72,.48)[m.LOD]))))
    ps = [V(p[:3]) for p in sections]
    rings = []
    for i, (p, section) in enumerate(zip(ps, sections)):
        t = (ps[min(len(ps)-1,i+1)]-ps[max(0,i-1)]).normalized()
        out = V(normal)
        across = out.cross(t).normalized()
        outward = t.cross(across)
        if i and across.dot(last)<0:
            across, outward = -across, -outward
        last = across
        width, depth = max(.0025,section[3]), max(.002,section[4])
        ring = []
        for j in range(n):
            angle = tau*j/n
            a,b = cos(angle),sin(angle)
            if flat:
                # A shallow camber along each vane lifts its rachis.
                b += .54*(1-abs(a))-.25*a
            elif groove and b>0 and not m.LOD:
                b *= 1+groove*sin(8*angle+.23*i)
            ring.append(p+across*(a*width)+outward*(b*depth))
        rings.append(ring)
    solid(part,rings)


def pad(part, p, r, *, n=12, tilt=0):
    """Rounded swelling. Rotation in the median plane follows the muscles."""
    n = max(5,round(n*(1,.72,.48)[m.LOD]))
    h = max(4,round(n*.59))
    u,v,w = V((cos(tilt),0,sin(tilt)))*r[0],V(SIDE)*r[1],V((-sin(tilt),0,cos(tilt)))*r[2]
    rings = []
    for k in range(h+1):
        a = (k/h-.5)*2.86
        rings.append([V(p)+sin(a)*w+cos(a)*(cos(j*tau/n)*u+sin(j*tau/n)*v) for j in range(n)])
    solid(part,rings)


def lock(part, path, width, normal, *, fine=False):
    """Sculpt locks as broad, deeply rooted folds with a turned, broken end."""
    if fine and m.LOD:
        return
    widths = [.52,.90,.76,.41,.05]
    depths = [.42,.78,.70,.38,.04]
    relief(part,[(*p,width*w,width*d) for p,w,d in zip(path,widths,depths)],
           normal, steps=10 if not fine else 5, n=21 if not fine else 9, groove=.28)


def mane():
    # Irregular overlapping arcs sweep back over the shoulders, with a second
    # row bending down towards the throat. Keep the two sides slightly unequal.
    for s in (-1,1):
        for i in range(12):
            a = 1.47-.261*i+.03*s
            def arc(x,rad,turn,z=0):
                return (x, s*rad*.55*cos(a+turn),12.69+rad*.755*sin(a+turn)+z)
            j = sin(2.48*i+.86*s)
            lock('Lion / nape',
                 [arc(1.02,.68,.07),arc(.84,1.,0),arc(.54,1.04,-.11),
                  arc(.32+.058*j,.97,-.23,-.063),arc(.16+.08*j,.88,-.47,-.15+.065*j)],
                 .135+.015*j,(0,s*cos(a),sin(a)))
            if m.LOD<2:
                lock('Lion / nape',
                     [arc(.74,.91,.08),arc(.54,1.03,.04),arc(.32,1.025,-.03),
                      arc(.18+.05*j,.94,-.21,-.05),arc(.012+.048*j,.856,-.5,-.075)],
                     .094+.012*j,(-.2,s*cos(a),sin(a)))
        for i in range(8):
            a = 1.31-.33*i+.03*s
            def arc(x,rad,turn,z=0):
                return (x,s*rad*.51*cos(a+turn),12.82+rad*.645*sin(a+turn)+z)
            d = cos(1.7*i+.58*s)
            lock('Lion / ruff',
                 [arc(1.32,.56,0),arc(1.16,.83,.035),arc(.96,1.03,-.05),
                  arc(.82+.04*d,1.07,-.24),arc(.57+.095*d,1.19,-.37,-.065+.038*d)],
                 .144+.021*d,(.38,s*cos(a),sin(a)))
        for i in range(4):
            q = i/3
            def cheek(x,y,z):
                return (x,s*y,z)
            lock('Lion / whisker ruff',
                 [cheek(1.29,.21,13.18-.39*q),cheek(1.24,.344,13.06-.40*q),
                  cheek(1.12+.05*q,.47-.12*q,12.93-.45*q),
                  cheek(.99+.12*q,.52-.20*q,12.72-.43*q),
                  cheek(.86+.16*q,.59-.21*q,12.62-.54*q+.04*s)],
                 .125-.018*q,(.7,s,-.15))
        for i in range(5):
            q = i*.20+.085
            lock('Lion / breast',
                 [(1.26-.26*q,s*.35*q,12.67),(1.37-.24*q,s*.48*q,12.48),
                  (1.3-.22*q,s*.5*q,12.27),(1.15-.27*q,s*.53*q,12.09),
                  (1.04-.28*q,s*.56*q,11.86+.04*cos(i*2.7+s))],
                 .108+.01*sin(4*i+s),(1,s*q,-.3))
        for i in range(3):
            y = s*(.044+i*.105)
            lock('Lion / forehead',
                 [(1.37,y*.7,13.10),(1.31,y,13.26),(1.16,1.23*y,13.40-.044*i),
                  (.97,1.38*y,13.50-.06*i),(.71,1.69*y,13.50-.048*i+.03*s)],
                 .082+.009*i,(.54,y,1))


def lion_face():
    # The existing muzzle is retained inside the casting. The nasal plane drops
    # towards the mouth. The outer lips separate below the broad nose.
    p = 'Lion / muzzle'
    pad(p,(1.27,0,13.114),(.166,.272,.181),n=20)
    pad(p,(1.484,0,12.799),(.186,.221,.161),n=18)
    pad(p,(1.568,0,12.75),(.116,.144,.085),n=16)
    relief(p,[(1.295,0,13.15,.125,.082),(1.428,0,13.117,.102,.056),
              (1.536,0,13.039,.12,.064),(1.67,0,12.974,.15,.062)],n=16,steps=6)
    relief(p,[(1.628,0,13.021,.119,.047),(1.671,0,12.991,.158,.068),
              (1.705,0,12.923,.106,.066),(1.723,0,12.877,.026,.031)],FRONT,n=16,steps=7)
    for s in (-1,1):
        side = (0,s,0)
        oblique = (1,s*.57,.16)
        pad(p,(1.563,s*.114,12.83),(.159,.139,.118),tilt=-.23,n=16)
        pad(p,(1.357,s*.202,12.932),(.131,.137,.114),tilt=-.3,n=16)
        relief(p,[(1.34,.275*s,12.934,.095,.044),(1.49,.247*s,12.88,.113,.048),
                  (1.55,.204*s,12.78,.057,.046),(1.448,.201*s,12.733,.023,.024)],side,steps=6)
        if m.LOD==0:
            # Raised nostril rim returns into the pad and leaves a real recess.
            relief(p,[(1.712,.038*s,12.935,.012,.018),(1.742,.074*s,12.994,.022,.017),
                      (1.714,.143*s,12.978,.022,.021),(1.714,.128*s,12.933,.012,.015),
                      (1.731,.099*s,12.926,.004,.004)],oblique,n=8,steps=10)
            relief(p,[(1.702,.009*s,12.798,.012,.016),(1.63,.118*s,12.724,.024,.021),
                      (1.493,.19*s,12.733,.024,.017),(1.386,.261*s,12.825,.004,.005)],
                   (1,s,-.5),steps=8)
        q = 'Lion / brow'
        # Protruding malar arch below a sloping brow. The inset eyeball catches
        # only a narrow reflected strip of sky under the upper eyelid.
        relief(q,[(1.34,.052*s,13.24,.072,.077),(1.441,.122*s,13.136,.057,.058),
                  (1.403,.242*s,13.172,.071,.061),(1.307,.333*s,13.133,.075,.067),
                  (1.211,.334*s,13.064,.038,.028)],oblique,n=12,steps=8)
        relief(q,[(1.43,.133*s,13.04,.031,.034),(1.414,.223*s,12.992,.05,.052),
                  (1.345,.304*s,13.02,.067,.06),(1.249,.357*s,13.033,.036,.042)],
               oblique,steps=6)
        if m.LOD<2:
            pad(q,(1.413,s*.201,13.067),(.051,.074,.042),n=14)
            for k in (-1,1):
                relief(q,[(1.458,.139*s,13.046,.012,.016),(1.46,.197*s,13.069+.029*k,.014,.015),
                          (1.42,.258*s,13.083,.014,.017),(1.366,.285*s,13.096,.005,.006)],
                       oblique,n=7,steps=6)
            relief(q,[(1.424,.122*s,13.122,.023,.035),(1.457,.138*s,13.019,.025,.018),
                      (1.477,.178*s,12.97,.024,.024),(1.48,.21*s,12.901,.004,.006)],oblique,steps=6)
            lock(q,[(1.382,.052*s,13.147),(1.412,.078*s,13.21),(1.35,.094*s,13.267),
                    (1.306,.131*s,13.296),(1.251,.152*s,13.334)],.041,oblique,fine=True)
        for i in range(2):
            t = i*.08
            lock('Lion / beard',[(1.426,s*(.064+t),12.69),(1.466,s*(.058+t),12.61),
                 (1.395,s*(.058+t),12.547),(1.328,s*(.062+t),12.497),
                 (1.247,s*(.073+t),12.375+.045*i)],.081,(1,s*.43,-1))
        relief('Lion / ears',[(1.115,.297*s,13.147,.068,.054),(1.127,.397*s,13.271,.104,.046),
               (1.076,.437*s,13.312,.077,.037),(.992,.422*s,13.245,.085,.044),
               (.956,.364*s,13.155,.069,.05)],(0,s,.55),steps=8)
    pad(p,(1.473,0,12.641),(.185,.194,.084),n=14,tilt=.03)
    relief(p,[(1.485,-.204,12.70,.022,.024),(1.607,-.119,12.683,.026,.032),
              (1.661,0,12.692,.026,.019),(1.607,.119,12.683,.026,.032),
              (1.485,.204,12.70,.022,.024)],UP,steps=10)


def limbs():
    pad('Lion / haunches',(-.848,0,12.266),(.515,.48,.543),n=20)
    relief('Lion / tail brush',[(-1.07,0,12.42,.09,.093),(-1.49,.02,12.22,.072,.077),
           (-1.68,.04,12.35,.067,.067),(-1.72,.1,12.78,.061,.061),
           (-1.53,.16,13.04,.066,.066),(-1.32,.19,13.08,.085,.085)],SIDE,n=10,steps=22)
    for s in (-1,1):
        p = 'Lion / forelegs'
        k = s*.16
        side = (0,s,0)
        y = .31*s
        relief(p,[(.62,.28*s,12.44,.152,.19),(.479+k,.316*s,12.013,.177,.18),
                  (.687+k,.323*s,11.761,.139,.129),(.766+k,y,11.61,.12,.123),
                  (.934+k,y,11.522,.13,.115)],side,n=12,steps=8)
        relief('Lion / haunches',[(-.85,.22*s,12.52,.25,.24),(-.74+k,.30*s,12.157,.286,.24),
               (-.703+k,.319*s,12.033,.21,.189),(-1.005+k,.316*s,11.827,.141,.129),
               (-.948+k,y,11.534,.099,.107)],side,n=12,steps=9)
        for i,x in enumerate((-.85+k,.98+k)):
            # Flattened load-bearing toes across the slightly splayed paws.
            part = 'Lion / paws'
            h = 11.463+.029*i
            relief(part,[(x-.13,y,h+.12,.102,.094),(x+.017,y,h+.04,.155,.132),
                   (x+.13,y,h,.164,.102),(x+.191,y,h-.018,.135,.066)],steps=5)
            if m.LOD<2:
                for j in range(4):
                    f = (j-1.5)/1.5
                    a = x+.248-.042*f*f
                    relief(part,[(x+.026,y+f*.092,h+.082,.042,.044),
                           (a-.081,y+f*.132,h+.019,.061,.084),(a-.026,y+f*.145,h-.026,.055,.067),
                           (a+.011,y+f*.145,h-.036,.034,.038)],n=9,steps=5)
    for i in range(6 if m.LOD<2 else 3):
        a = i*tau/6
        dy,dz = .055*cos(a),.059*sin(a)
        lock('Lion / tail brush',[(-1.47,.156,13.057),(-1.352,.176+dy,13.088+dz),
             (-1.257,.19+dy,13.044+dz),(-1.203,.19+dy,12.987+dz),
             (-1.13+.043*sin(a),.19+dy,12.873+dz)],.061,(.3,cos(a),sin(a)))


def eagle():
    # The nearer paw holds the base of the neck. The head tips below the
    # capital rim. Set the hook clear of both the stone and the wing.
    head = 'Eagle / head'
    relief(head,[(.62,0,11.548,.306,.179),(.86,.05,11.491,.363,.136),
           (1.092,.106,11.41,.287,.117),(1.241,.029,11.319,.203,.139),
           (1.361,-.083,11.242,.18,.16),(1.461,-.154,11.235,.123,.123)],
           n=16,steps=11)
    # Work in the head's own horizontal axis to carry its facial ridges.
    def local(x,y,z):
        return 1.357+x*.894+y*.447,-.088-x*.447+y*.894,11.244+z
    beak = 'Eagle / hooked bill'
    relief(beak,[(*local(*xyz),w,h) for xyz,w,h in [
        ((.064,0,.026),.12,.096),((.167,0,.018),.114,.094),
        ((.269,0,-.013),.071,.068),((.32,0,-.076),.049,.045),
        ((.33,0,-.153),.029,.025),((.308,0,-.196),.005,.006)]],
        (.447,.894,0),n=14,steps=10)
    relief(beak,[(*local(*xyz),w,h) for xyz,w,h in [
        ((.061,0,-.057),.094,.056),((.173,0,-.10),.078,.038),
        ((.229,0,-.113),.041,.021),((.253,0,-.122),.013,.009)]],steps=6)
    for s in (-1,1):
        normal = (.447*s,.894*s,.5)
        if m.LOD<2:
            pad(head,local(.035,s*.154,.044),(.037,.035,.038))
            relief(head,[(*local(x,s*y,z),r,r*.86) for x,y,z,r in [
                (-.106,.102,.107,.038),(-.035,.152,.108,.042),(.038,.157,.081,.029),
                (.112,.132,.052,.025),(.147,.084,.027,.014)]],normal,steps=8)
            relief(head,[(*local(x,s*y,z),r,r*.86) for x,y,z,r in [
                (-.08,.146,.021,.022),(.028,.168,.006,.018),(.097,.107,.008,.01)]],normal)
            for i in range(5):
                a = .55*i
                lock('Eagle / hackles',[local(-.004,.116*s*cos(a),.12*sin(a)),
                     local(-.093,.165*s*cos(a),.173*sin(a)),
                     local(-.175,.185*s*cos(a),.18*sin(a)),
                     local(-.224,.195*s*cos(a),.173*sin(a)),
                     local(-.291,.215*s*cos(a),.153*sin(a))],.059,(.447*s*cos(a),.894*s*cos(a),sin(a)))
        relief('Eagle / shoulders',[(.652,.12*s,11.569,.311,.148),
               (.575,.432*s,11.61,.274,.134),(.522,.695*s,11.589,.207,.142),
               (.388,.99*s,11.478,.129,.072),(.209,1.187*s,11.331,.066,.049)],n=12,steps=8)
        wings(s)
    for i in range(7):
        a = (i-3)/3
        relief('Eagle / tail',[(-.16,.22*a,11.557,.111,.066),(-.51,.265*a,11.523,.105,.068),
               (-.92,.427*a,11.463,.102,.052),(-1.264,.541*a,11.414,.102,.038),
               (-1.477+.127*a*a,.59*a,11.481,.078,.028),(-1.513+.129*a*a,.595*a,11.52,.045,.02)],
               flat=True,n=8)


def wings(s):
    """Cover both surfaces of the original flight feathers, including the tips."""
    for i in range(11):
        q = i/10
        x = .75-.119*i
        end = 1.23+.23*sin(i*.36)
        z = 11.22+i*.023
        extra = .23+.18*sin(pi*q)+.044*cos(i*2.83+s)
        # Each cast flight feather bends back over the lip and flares away
        # from its neighbours. Long, separated ends remain at street distance.
        vane = [(x-.04,.32*s,11.57,.087,.089),
                (x-.093,.714*s,11.584,.108,.148),
                (x-.195,s*(end+.74)*.5,(z+11.57)*.5,.099,.098),
                (x-.325,s*end,z,.093,.057),
                (x-.405-.105*q,s*(end+.54*extra),z-.125,.078,.041),
                (x-.49-.18*q,s*(end+.93*extra),z-.199-.09*q,.063,.029),
                (x-.509-.20*q,s*(end+extra),z-.205-.09*q,.037,.019)]
        relief('Eagle / flight feathers',vane,n=10,flat=True)
        if not m.LOD:
            for d in (-1,1):
                rib = [(a,b,c+h*(.54+d),r,r) for (a,b,c,w,h),r in zip(vane[2:],[.012,.013,.011,.006,.003])]
                relief('Eagle / quills',rib,n=5)
        if m.LOD==2:
            continue
        for row in range(3 if not m.LOD else 1):
            # The coverts overlap like shingles and expose unequal scallops.
            f = .22*row
            a = x-.07+.04*(row%2)
            y = .74+(end-.74)*(.69-f)+.027*cos(13.71*i+row+s)
            h = 11.57+(z-11.57)*(.69-f)
            relief('Eagle / coverts',[
                (a,.317*s,11.58+.04*row,.08,.066),
                (a-.038,s*(.694-.109*row),11.74+.02*row,.102,.053),
                (a-.113,s*(y-.194),h+.192+.062*row,.092,.057),
                (a-.194,s*(y-.051),h+.138+.073*row,.079,.041),
                (a-.242,s*y,h+.117+.07*row,.037,.021)],n=9,flat=True)
        relief('Eagle / underwing',[
            (x-.04,s*.55,11.517,.097,.063),(x-.092,s*.779,11.449,.102,.055),
            (x-.15,s*(.74+.37*(end-.74)),11.409-.39*(11.57-z),.085,.04),
            (x-.22,s*(.74+.57*(end-.74)),11.449-.57*(11.57-z),.029,.023)],n=8,flat=True)


def chased_hair():
    """Chisel raised, wavy planes along the contours of the combined wax model."""
    if m.LOD==2:
        return
    from mathutils.bvhtree import BVHTree
    coords = [p for _,ps,_ in m.parts['Lion mane'] for p in ps]
    hull = BVHTree.FromPolygons(coords,[range(i,i+3) for i in range(0,len(coords),3)],all_triangles=True)

    def cut(centres, out, width, flute=False):
        axis = V(out).normalized()
        pts = []
        for i,p in enumerate(centres):
            hit = hull.ray_cast(V(p)+axis*1.35,-axis,2.1)[0]
            if hit is None:
                return
            pts.append(hit)
        # A smooth path over the remeshed folds. Avoid a ridge bridging two
        # distant clumps where the path crosses the outline.
        if any((a-b).length>.51 for a,b in zip(pts,pts[1:])):
            return
        profile = [.15,.88,1.,.61,.045]
        path = []
        for i,(p,f) in enumerate(zip(pts,profile)):
            if i in (0,4):
                p = p-axis*.024
            else:
                p = p*.72+(pts[i-1]+pts[i+1])*.14+axis*width*(.23 if i==3 else .10)
            path.append((*p,width*f,width*f*(.78 if flute else .93)))
        relief('Lion / chased locks',path,axis,n=7 if not flute else 11,steps=7,groove=.27)

    for s in (-1,1):
        for j in range(11):
            a = 1.37-j*.241+.023*s
            d = cos(j*2.7+.6*s)
            v = (0,s*cos(a),sin(a))
            u = V((0,-s*sin(a),cos(a)))
            def comb(x,q):
                return V((x,0,12.715))+u*q
            cut([comb(1.16,.071),comb(.905,.079+.035*d),comb(.716,-.034),
                 comb(.455,-.041+.043*d),comb(.202,-.144)],v,.064+.013*d,True)
            if not m.LOD:
                cut([comb(1.085,.134),comb(.87,.175+.029*d),comb(.632,.058),
                     comb(.432,.066+.042*d),comb(.268,-.054)],v,.028)
                cut([comb(.685,-.084),comb(.52,-.122),comb(.414,-.188),
                     comb(.326,-.235),comb(.201,-.305)],v,.033+.009*d)
        for j in range(5):
            q = j/4
            x = 1.288-.37*q
            z = 13.248-.127*q
            cut([(x,.22*s,z),(x-.073,.36*s,z-.148),(x-.14,.39*s,z-.314),
                 (x-.22,.48*s,z-.418),(x-.234,.45*s,z-.625)],(.32,s,0),.052+.012*q,True)
        for j in range(5):
            y = s*(.038+j*.088)
            def chest(k,z):
                return (1.1,y+k*s,z)
            cut([chest(.021,12.59),chest(-.011,12.414),chest(.049,12.292),
                 chest(.028,12.157),chest(.07,11.971+.024*cos(j*2+s))],(1,.27*s,-.18),.053,True)
        for i in range(3):
            y = s*(.044+i*.097)
            cut([(1.37,.7*y,13.16),(1.282,y,13.31),(1.149,y*1.35,13.389),
                 (.995,y*1.49,13.465),(.793,y*1.72,13.425)],(.49,0,1),.061,True)


def chase():
    if m.LOD==2:
        return
    chased_hair()
    for s in (-1,1):
        oblique = (1,s*.57,.16)
        p = 'Lion / eyelids'
        pad(p,(1.436,s*.203,13.064),(.042,.065,.037),n=10)
        for k in (-1,1):
            relief(p,[(1.459,.137*s,13.043,.009,.013),(1.47,.202*s,13.067+.028*k,.014,.017),
                      (1.428,.268*s,13.083,.014,.016),(1.352,.306*s,13.119,.006,.008)],
                   oblique,n=8,steps=7)
        relief(p,[(1.407,.062*s,13.217,.019,.02),(1.462,.132*s,13.145,.031,.033),
                  (1.428,.23*s,13.189,.028,.022),(1.361,.297*s,13.207,.018,.02),
                  (1.293,.335*s,13.216,.005,.005)],oblique,n=7,steps=7)
        p = 'Lion / lip and nostril'
        relief(p,[(1.73,.038*s,12.929,.011,.018),(1.766,.069*s,12.977,.022,.021),
                  (1.736,.144*s,12.983,.023,.022),(1.722,.135*s,12.926,.013,.016),
                  (1.727,.084*s,12.924,.004,.006)],oblique,n=8,steps=9)
        relief(p,[(1.697,.007*s,12.76,.013,.021),(1.665,.125*s,12.734,.018,.021),
                  (1.574,.202*s,12.726,.018,.023),(1.463,.245*s,12.748,.019,.017),
                  (1.36,.268*s,12.77,.008,.01)],(1,s,-.5),steps=8)
        relief(p,[(1.68,.006*s,12.685,.018,.017),(1.624,.104*s,12.687,.019,.018),
                  (1.548,.165*s,12.715,.01,.015)],(1,s,-.4),steps=5)
        # Keep the brow and hook distinct under the lion's shadow.
        def bird(x,y,z):
            return 1.357+x*.894+s*y*.447,-.088-x*.447+s*y*.894,11.244+z
        q = 'Eagle / orbital ridge'
        pad(q,bird(.032,.169,.041),(.036,.031,.035),n=10)
        relief(q,[(*bird(x,y,z),r,r) for x,y,z,r in [
            (-.106,.102,.107,.026),(-.035,.152,.108,.033),(.038,.177,.084,.025),
            (.112,.132,.052,.025),(.147,.084,.027,.014)]],(.447*s,.894*s,.5),steps=8)
        relief(q,[(*bird(x,y,z),r,r) for x,y,z,r in [
            (.048,.118,-.05,.011),(.141,.112,-.048,.013),(.218,.095,-.049,.011),
            (.312,.036,-.104,.004)]],(.447*s,.894*s,.5),steps=7)
        for i in range(4):
            a = .45*i
            lock('Eagle / collar',[bird(-.018,.126*cos(a),.12*sin(a)),
                 bird(-.094,.181*cos(a),.186*sin(a)),bird(-.146,.212*cos(a),.194*sin(a)),
                 bird(-.218,.222*cos(a),.198*sin(a)),bird(-.279,.28*cos(a),.173*sin(a))],
                 .054,(.447*s*cos(a),.894*s*cos(a),sin(a)),fine=True)


def bronze():
    """Approximate LandmarkFinishes/Cast.ush over the same source maps in Blender."""
    mat = m.source_material(CAST)
    tree = mat.node_tree
    bs = tree.nodes.get('Principled BSDF')
    tint = bs.inputs['Base Color'].links[0].from_node
    base = tint.inputs[1].links[0].from_socket
    rough = bs.inputs['Roughness'].links[0].from_node.inputs[0].links[0].from_socket
    bs.inputs['Normal'].links[0].from_node.inputs['Strength'].default_value = 1.35
    link = tree.links.new
    def node(kind):
        return tree.nodes.new('ShaderNode'+kind)
    def feed(s,v):
        if isinstance(v,bpy.types.NodeSocket):
            link(v,s)
        else:
            s.default_value = v
    def math(op,a,b):
        n = node('Math')
        n.operation = op
        feed(n.inputs[0],a)
        feed(n.inputs[1],b)
        return n.outputs[0]
    def blend(a,b,f):
        n = node('MixRGB')
        for s,v in zip(n.inputs,(f,a,b)):
            feed(s,v)
        return n.outputs[0]
    def weight(x,lo,hi):
        n = node('MapRange')
        n.interpolation_type = 'SMOOTHSTEP'
        link(x,n.inputs[0])
        n.inputs[1].default_value = lo
        n.inputs[2].default_value = hi
        return n.outputs[0]
    def shaded(color,constant,scale):
        n = node('VectorMath')
        n.operation = 'SCALE'
        n.inputs[0].default_value = color
        link(add(constant,mul(grey,scale)),n.inputs['Scale'])
        return n.outputs[0]
    add = lambda x,y:math('ADD',x,y)
    mul = lambda x,y:math('MULTIPLY',x,y)
    geo = node('NewGeometry')
    pos = node('SeparateXYZ')
    link(geo.outputs['Position'],pos.inputs[0])
    x,y,z = pos.outputs
    normal = node('SeparateXYZ')
    link(geo.outputs['Normal'],normal.inputs[0])
    nz = normal.outputs[2]
    plane = node('CombineXYZ')
    link(mul(add(x,mul(.46,z)),1/.94),plane.inputs[0])
    link(mul(add(y,mul(-.79,z)),1/.94),plane.inputs[1])
    tex = node('TexImage')
    noise = HERE.parents[3]/'Environments/Street/Ground/tex/T_GroundNoise.png'
    tex.image = bpy.data.images.load(str(noise),check_existing=True)
    tex.image.colorspace_settings.name = 'Non-Color'
    link(plane.outputs[0],tex.inputs[0])
    deposits = node('SeparateColor')
    link(tex.outputs[0],deposits.inputs[0])
    r,g = deposits.outputs[:2]
    lum = node('RGBToBW')
    link(base,lum.inputs[0])
    grey = lum.outputs[0]
    oxide = weight(add(add(mul(.63,r),mul(.29,g)),add(mul(.19,nz),.10)),.33,.79)
    wear = weight(add(g,mul(-.16,nz)),.55,.84)
    body = blend(tint.outputs[0],shaded((.042,.109,.089),.70,8),mul(.88,oxide))
    link(blend(body,shaded((.14,.081,.043),.82,4),mul(.67,wear)),bs.inputs['Base Color'])
    link(add(.73,mul(-.35,oxide)),bs.inputs['Metallic'])
    link(add(add(.27,mul(.52,rough)),mul(.18,oxide)),bs.inputs['Roughness'])
    # Arrange graph columns by distance to the material output.
    depth = {}
    def place(n,i):
        if depth.get(n,-1)>=i:
            return
        depth[n] = i
        for s in n.inputs:
            for l in s.links:
                place(l.from_node,i+1)
    place(tree.nodes['Material Output'],0)
    by_column = {}
    for n,i in depth.items():
        n.location = (720-310*i,by_column.get(i,0))
        by_column[i] = n.location.y-420
    return mat


def clear_cap():
    # Compress the hidden underside over the stone cap. Leave the wing tips
    # and hanging bill free once they have cleared the projecting rim.
    def adjust(point):
        x,y,z = point
        if z>11.46:
            return point
        r = sqrt(x*x+y*y)
        weight = min(1.,max(0.,(1.225-r)/.115))
        return (x,y,z+weight*.80*(11.46-z))
    for part in m.parts:
        m.parts[part] = [(k,tuple(map(adjust,ps)),smooth) for k,ps,smooth in m.parts[part]]


def cast_sections(name, groups, voxel, budgets, target):
    """Unify the new wax volumes, keeping original Boavista meshes out of the operation."""
    data = bpy.data.meshes.new(name)
    index = {}
    faces = [[index.setdefault(p,len(index)) for p in poly]
             for group in groups for _,poly,_ in m.parts.pop(group)]
    data.from_pydata(list(index),[],faces)
    data.update()
    obj = bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    data.remesh_voxel_size = voxel
    data.use_remesh_preserve_volume = False
    bpy.ops.object.voxel_remesh()
    # Remove tiny isolated wax crumbs at undercuts and tapered tips before
    # reduction, keeping the five separate limb and tail castings.
    bm = bmesh.new()
    bm.from_mesh(data)
    remaining = set(bm.verts)
    crumbs = []
    while remaining:
        seed = remaining.pop()
        island = [seed]
        for v in island:
            for edge in v.link_edges:
                w = edge.other_vert(v)
                if w in remaining:
                    island.append(w)
                    remaining.remove(w)
        if max((v.co-seed.co).length for v in island)<.10:
            crumbs.extend(island)
    bmesh.ops.delete(bm,geom=crumbs,context='VERTS')
    bm.to_mesh(data)
    bm.free()
    smooth = obj.modifiers.new('Wax','SMOOTH')
    smooth.factor = .77
    smooth.iterations = 3
    bpy.ops.object.modifier_apply(modifier=smooth.name)
    for i,budget in enumerate(budgets):
        dec = obj.modifiers.new('Chase','DECIMATE')
        dec.ratio = min(1.,budget/len(obj.data.loop_triangles))
        dec.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=dec.name)
        xyz = [tuple(v.co) for v in obj.data.vertices]
        facets = {}
        for tri in obj.data.loop_triangles:
            pts = tuple(xyz[j] for j in tri.vertices)
            # At the small internal returns Blender can collapse two faces
            # onto one plane. Keep a single non-degenerate face.
            if tri.area>1e-7:
                facets.setdefault(tuple(sorted(pts)),(CAST,pts,True))
        target[i][name] = list(facets.values())
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(data)


def castings():
    target = [{} for _ in range(3)]
    m.LOD = 0
    mane()
    lion_face()
    limbs()
    eagle()
    cast_sections('Lion mane',[key for key in m.parts if key.startswith('Lion / ') and
                  key.split(' / ')[1] in ('nape','ruff','whisker ruff','breast','forehead','beard','ears')],
                  .012,(8000,2700,760),target)
    cast_sections('Lion face',['Lion / muzzle','Lion / brow'],.006,(4200,1340,362),target)
    cast_sections('Lion gait',[key for key in m.parts if key.startswith('Lion / ')],
                  .012,(3200,1100,394),target)
    cast_sections('Eagle neck',['Eagle / head','Eagle / hooked bill','Eagle / hackles','Eagle / shoulders'],
                  .008,(3100,1060,380),target)
    return target


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials = {CAST:bronze()}
    levels = {}
    sculptures = castings()
    for m.LOD in (2,1,0):
        m.parts.clear()
        eagle()
        for group in ('head','hooked bill','hackles','shoulders'):
            m.parts.pop('Eagle / '+group,None)
        m.parts.update(sculptures[m.LOD])
        chase()
        clear_cap()
        levels[m.LOD] = m.export(materials)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Crown.blend'),compress=True)
    data = json.dumps([levels[i] for i in range(3)],separators=(',',':'))
    pending = HERE/'Crown.json.tmp'
    pending.write_text(data,encoding='utf8')
    pending.replace(HERE/'Crown.json')

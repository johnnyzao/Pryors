"""Adapt a read-only copy of Porto22 to an open foyer and a daylit recital hall."""
import math

C, S, D, A, G, P = 'Concrete', 'stone', 'lamp', 'steel', 'glass', 'pane'
W, L = 'wood', 'tube'
GROUND, FOYER = .025, 1.86
START, STEPS = -1.85, 17
TREAD, RISER = 3.41/(STEPS-1), (FOYER-GROUND)/STEPS
WALL, CORE = 5.08, 1.25
END = round(START+(STEPS-1)*TREAD, 4)
DOORS = [(-6.40,-1,-3.85,3.2,FOYER,4.405,8,2,6),
         (10.60,1,-3.50,3.5,GROUND,2.65,7,2,5)]
LIGHTS = [(-2.78,-4.70,4.385),(2.78,-4.70,4.385),
          (-3.26,-.38,4.04),(3.26,-.38,4.04),
          (-2.68,3.34,3.92),(2.68,3.34,3.92),
          (0,6.53,4.37),(0,9.17,3.40),
          (-3.35,7.28,3.82),(3.35,7.28,3.82)]


def contacts():
    routes = []
    loot = []
    for side in (-1,1):
        x = 3.0*side
        pickup = [4.10*side,-4.94,FOYER]
        loot.append(pickup)
        route = [[side*.74,-7.46,FOYER],[side*.74,-5.24,FOYER],[side*3.56,-4.94,FOYER],
                 [side*1.39,-4.63,FOYER],[side*1.39,-2.60,FOYER],
                 [x,-2.60,FOYER],[x,START-.155,FOYER]]
        route += [[x,round(START+(i+.5)*TREAD,6),round(FOYER-(i+1)*RISER,6)] for i in range(STEPS)]
        lane = -1.68 if side<0 else 4.20
        route += [[x,2.78,GROUND],[lane,3.55,GROUND],[lane,4.95,GROUND],
                  [side*3.05,6.32,GROUND],[side*3.05,7.96,GROUND],
                  [side*3.56,9.10,GROUND],[0,9.10,GROUND],[0,11.76,GROUND]]
        routes.append(route)
    return dict(routes=routes, loot=loot+[[s*4.10,9.10,GROUND] for s in (-1,1)], mission=[0,2.55,GROUND])


def keep(slot, points):
    """Keep the original roof, folded base, two smaller windows and entire approach."""
    lo, hi = [tuple(round(fn(v),5) for v in zip(*points)) for fn in (min,max)]
    x,y,z = lo
    X,Y,Z = hi
    if slot == C:
        if y == Y and y in (-6.4,10.6) and z < 4.60:
            return False  # Replace the two sealed end planes.
        if x == X and abs(x) == 8.40 and z >= 4.60:
            return False
    if slot in (D,G) and z >= 4.69 and min(abs(x),abs(X)) >= 8.405:
        # Keep the original transoms. Rebuild the glazing and its solid back.
        return slot == D and max(abs(x),abs(X)) > 8.50
    if slot in (D,G,A):
        if 10.608 <= y <= Y <= 10.731 and Z < 3.:
            return False
        if -6.65 <= y <= Y <= -6.408 and 1.8 <= z <= Z <= 4.38:
            return 2.53 <= min(abs(x),abs(X)) and max(abs(x),abs(X)) <= 2.59
    return True


def adapt(shell, detail, row, original_boxes):
    """Build the playable copy. All structural contacts live on the shell."""
    shell.group = 'Retained Porto22'
    for k,data in row.items():
        for i in range(0,len(data),24):
            pts = [tuple(v/100 for v in data[j:j+3]) for j in (i,i+8,i+16)]
            if keep(k,pts):
                shell.face(k,pts,data[i+3:i+6])
    shell.boxes = [list(b) for b in original_boxes[12:]]
    shell.slopes = []

    def solid(x,y,z,X,Y,Z):
        assert x<X and y<Y and z<Z
        shell.boxes.append([round(v*100,5) for v in (x,y,z,X,Y,Z)])

    def block(k,x,y,z,X,Y,Z):
        solid(x,y,z,X,Y,Z)
        shell.box(k,x,y,z,X,Y,Z)

    shell.group = 'Through entries'
    for y,sg,left,right,z,head,n,i0,i1 in DOORS:
        a,b = sorted((y,y-sg*.22))
        span = (right-left)/n
        x, X = left+i0*span, left+i1*span
        def end_plane(l,r,h,H):
            shell.face(C,[(l,y,h),(r,y,h),(r,y,H),(l,y,H)],(0,sg,0))
        for sign in (-1,1):
            shell.face(C,[(sign*5.25,y,-.25),(sign*8.4,y,4.6),(sign*5.25,y,4.6)],(0,sg,0))
        for lo,hi in ((-5.25,x),(X,5.25)):
            end_plane(lo,hi,-.25,4.6)
            solid(lo,a,GROUND,hi,b,4.6)
        end_plane(x,X,-.25,z)
        end_plane(x,X,head,4.6)
        solid(x,a,head,X,b,4.6)
        # Fill the inaccessible ends of the folded service void, below the rake.
        for sign in (-1,1):
            for j in range(9):
                h,H = .10+j*.5, .60+j*.5
                outer = 5.25+3.15*(h+.25)/4.85
                l,r = sorted([sign*5.25,sign*outer])
                solid(l,a,h,r,b,H)
        inner = y-sg*.22
        for l,r in ((-WALL,x),(X,WALL)):
            shell.face(C,[(l,inner,z),(r,inner,z),(r,inner,head),(l,inner,head)],(0,-sg,0))
        shell.face(C,[(-WALL,inner,head),(WALL,inner,head),(WALL,inner,4.6),(-WALL,inner,4.6)],(0,-sg,0))
        shell.face(D,[(x,y,head),(X,y,head),(X,inner,head),(x,inner,head)],(0,0,-1))
        for t,sign in ((x,1),(X,-1)):
            shell.face(D,[(t,y,z),(t,inner,z),(t,inner,head),(t,y,head)],(sign,0,0))
            l,r = sorted((t+sign*.003,t-sign*.076))
            detail.box(A,l,a-.006,z+.008,r,b+.006,head-.004)
        def panel(k,l,r,bottom,top,d,thickness):
            p,q = sorted((y+sg*d,y+sg*(d+thickness)))
            shell.box(k,l,p,bottom,r,q,top)
        for l,r in ((left,x),(X,right)):
            panel(D,l,r,z,head,.009,.035)
            panel(G,l,r,z,head,.048,.035)
            panel(A,l,r,head-.39,head-.35,.095,.035)
        for i in range(n+1):
            if i0 < i < i1:
                continue
            t = left+span*i
            panel(A,t-.023,t+.023,z,head,.095,.035)
        # The retracted leaf shoes sit entirely in the sidelights.
        for t,s in ((x,-1),(X,1)):
            l,r = sorted((t+s*.026,t+s*.093))
            panel(D,l,r,z+.012,head-.005,.084,.064)
        if sg > 0:
            # Roof of the service exit and the folded return above it.
            shell.face(C,[(-WALL,inner,4.6),(WALL,inner,4.6),(WALL,inner,11.2),
                          (-WALL,inner,11.2)],(0,-1,0))
        else:
            shell.face(C,[(-WALL,inner,4.6),(WALL,inner,4.6),(WALL,inner,11.2),
                          (-WALL,inner,11.2)],(0,1,0))
        for sign in (-1,1):
            l,r = sorted([sign*WALL,sign*8.4])
            shell.face(C,[(l,inner,4.6),(r,inner,4.6),(r,inner,11.2),(l,inner,11.2)],(0,-sg,0))
        solid(-8.4,a,4.6,8.4,b,11.8)

    shell.group = 'Hall enclosure'
    # Two opposed acoustic walls. The centre course looks into the room,
    # between the opaque spandrel and upper glass. Keep all original mullions.
    for sign,top in ((-1,11.8),(1,12.6)):
        side = sign*8.4
        def cheek(y,Y,z,Z,d,k,normal):
            u = side+sign*d
            shell.face(k,[(u,y,z),(u,Y,z),(u,Y,Z),(u,y,Z)],(sign*normal,0,0))
        for y,Y,z,Z in ((-6.4,-5.68,4.6,top),(8.25,10.6,4.6,top),
                         (-5.68,8.25,4.6,4.8),(-5.68,8.25,top-.35,top)):
            cheek(y,Y,z,Z,0,C,1)
            cheek(y,Y,z,Z,-.07,C,-1)
        for z,Z in ((4.8,7.10),(9.52,top-.35)):
            cheek(-5.68,8.25,z,Z,-.07,D,-1)
            cheek(-5.68,8.25,z,Z,.056,D,1)
        count = (29,15,7)[shell.lod]
        for j in range(count):
            y = -5.68 + j*13.93/count
            for low,high in ((0,.5),(.5,1.)):
                ya,yb = y+low*13.93/count,y+high*13.93/count
                a,b = (sign*(8.50+(.07 if p==.5 else 0)) for p in (low,high))
                for z,Z,k in ((4.8,7.10,G),(7.10,9.52,P),(9.52,top-.35,G)):
                    shell.face(k,[(a,ya,z),(b,yb,z),(b,yb,Z),(a,ya,Z)],(sign,0,0))
        for t in (7.10,9.52):
            u,v = sign*8.30,sign*8.52
            shell.face(D,[(u,-5.68,t),(v,-5.68,t),(v,8.25,t),(u,8.25,t)],
                       (0,0,1 if t<8 else -1))
        for y in (-5.68,8.25):
            u,v = sign*8.30,sign*8.50
            shell.face(D,[(u,y,7.1),(v,y,7.1),(v,y,9.52),(u,y,9.52)],(0,1 if y<0 else -1,0))
        l,r = sorted((sign*8.33,sign*8.44))
        solid(l,-6.4,4.6,r,10.6,top)
        l,r = sorted((sign*WALL,sign*5.36))
        block(C,l,-6.19,GROUND,r,10.39,4.60)
        # A non-uniform transform would skew a pitched box. Tuck each
        # horizontal section just inside the concrete, with no external lip.
        for j in range(40):
            low=GROUND+j*(4.60-GROUND)/40
            outer=5.25+3.15*(low+.25)/4.85
            l,r=sorted((sign*5.34,sign*outer))
            solid(l,-6.4,low,r,10.6,low+(4.60-GROUND)/40)
        l,r = sorted((sign*WALL,sign*8.36))
        shell.face(C,[(l,-6.18,4.60),(r,-6.18,4.60),(r,10.38,4.60),(l,10.38,4.60)],(0,0,1))
        solid(l,-6.18,4.43,r,10.38,4.60)
    shell.face(D,[(-8.33,-6.18,11.2),(8.33,-6.18,11.2),(8.33,10.38,11.2),(-8.33,10.38,11.2)],(0,0,-1))
    solid(-8.4,-6.4,11.2,8.4,10.6,11.82)
    solid(-5.25,10.6,4.6,5.25,12.55,9.30)

    shell.group = 'Foyer and twin stair'
    # The original landing stops at -6.39. The retained deck is the hall floor.
    solid(-WALL,-6.39,GROUND,WALL,START,FOYER)
    shell.face(S,[(-WALL,-6.39,FOYER),(WALL,-6.39,FOYER),(WALL,START,FOYER),
                  (-WALL,START,FOYER)],(0,0,1))
    block(C,-CORE,START,GROUND,CORE,END,4.93)
    for sign in (-1,1):
        l,r = sorted((sign*CORE,sign*WALL))
        for i in range(STEPS):
            y = START+TREAD*i
            h = FOYER-RISER*i
            shell.face(C,[(l,y,h-RISER),(r,y,h-RISER),(r,y,h),(l,y,h)],(0,1,0))
            if i:
                shell.face(S,[(l,y-TREAD,h),(r,y-TREAD,h),(r,y,h),(l,y,h)],(0,0,1))
                solid(l,y-TREAD,GROUND,r,y,h)
            if shell.lod < 2:
                detail.face(D,[(l+.025,y-.061,h+.003),(r-.025,y-.061,h+.003),
                               (r-.025,y-.025,h+.003),(l+.025,y-.025,h+.003)],(0,0,1))
        # Leave space for a full third-person turn behind each counter.
        for a,b,y,Y,h,H in [(2.17,3.92,-3.99,-3.55,FOYER,2.70)]:
            p,q = sorted((a*sign,b*sign))
            solid(p,y,h,q,Y,H+.014)
            shell.box(C,p,y,h,q,Y,H)
            detail.box(W,p-.012,y-.022,H-.022,q+.012,Y+.022,H+.014)
            if not shell.lod:
                detail.box(D,p+.02,y-.009,h+.012,q-.02,y+.009,h+.115)
        def limits(a,b):
            return sorted((sign*a,sign*b))
        p,q=limits(2.84,3.66)
        block(D,p,-3.756,2.71,q,-3.68,3.155)
        detail.box(W,p-.006,-3.769,2.734,q+.006,-3.665,3.132)
        # Acoustic baffles surround the orchestra without closing either
        # outer aisle. Their projecting low leaves leave an inner crossover.
        detail.group='Acoustic screens'
        p,q=limits(2.62,3.55)
        block(C,p,4.17,GROUND,q,4.51,1.83)
        detail.box(W,p-.013,4.152,.105,q+.013,4.527,1.852)
        detail.box(D,p-.019,4.146,1.826,q+.019,4.531,1.861)
        if shell.lod<2:
            for j in range(9):
                x=p+.047+j*.103
                for d in (4.144,4.538):
                    detail.box(D,x,d-.012,.15,x+.013,d+.012,1.801)
        a,b=limits(2.19,2.625)
        block(C,a,4.212,GROUND,b,4.467,.903)
        detail.box(W,a-.014,4.193,.887,b+.014,4.485,.926)
        # An independent low balustrade gives the long wing a fallback.
        p,q=limits(3.82,5.08)
        block(C,p,6.96,GROUND,q,7.305,.934)
        detail.box(W,p-.012,6.939,.913,q+.012,7.325,.960)
        # Cantilevered handrails are outside the continuous travel strips.
        for edge,delta in ((CORE,.062),(WALL,-.062)):
            p,q = sorted([sign*(edge+delta-.026),sign*(edge+delta+.026)])
            if shell.lod < 2:
                for t in (0,-.045):
                    detail.face(A,[(p,START,FOYER+.81+t),(q,START,FOYER+.81+t),
                                   (q,END,GROUND+.81+t),(p,END,GROUND+.81+t)],(0,0,1 if not t else -1))
                for x in (p,q):
                    detail.face(A,[(x,START,FOYER+.81),(x,END,GROUND+.81),
                                   (x,END,GROUND+.765),(x,START,FOYER+.765)],(-1 if x==p else 1,0,0))
                for f in (.055,.50,.945):
                    y,h = START+(END-START)*f,FOYER+(GROUND-FOYER)*f
                    x,X = sorted((sign*(edge-math.copysign(.005,delta)),sign*(edge+delta)))
                    detail.box(D,x,y-.016,h+.716,X,y+.016,h+.789)

    shell.group = 'Recital platform and cover'
    # The console is low cover, with the mission position on its protected side.
    solid(-1.04,3.45,GROUND,1.04,3.91,.943)
    shell.box(C,-1.04,3.45,GROUND,1.04,3.91,.924)
    detail.box(W,-1.055,3.435,.918,1.055,3.928,.943)
    solid(-1.90,5.75,GROUND,1.90,7.82,.186)
    shell.box(C,-1.90,5.75,GROUND,1.90,7.82,.183)
    detail.box(W,-1.904,5.746,.173,1.904,7.824,.186)
    start=len(detail.faces)
    block(D,-2.08,7.21,.183,2.08,7.78,5.69)
    detail.group = 'Pipe case'
    for sign in (-1,1):
        x,X = sorted((sign*1.89,sign*2.097))
        detail.box(W,x,7.155,.182,X,7.80,5.74)
    detail.box(W,-1.889,7.152,.188,1.889,7.22,1.058)
    detail.box(W,-1.895,7.775,.187,1.895,7.791,5.68)
    # Built-in access panels to the wind chest on the service side.
    detail.box(D,-1.742,7.786,.238,1.742,7.81,2.198)
    for sign in (-1,1):
        x,X = sorted((sign*.014,sign*1.694))
        detail.box(W,x,7.802,.294,X,7.823,2.151)
        if detail.lod < 2:
            p,q = sorted((sign*.074,sign*.109))
            detail.box(A,p,7.818,1.04,q,7.854,1.257)
            p,q = sorted((sign*.234,sign*1.51))
            detail.box(D,p,7.819,.427,q,7.831,.782)
            for j in range(5):
                h=.447+j*.067
                detail.face(A,[(p,7.843,h),(q,7.843,h),(q,7.830,h+.032),(p,7.830,h+.032)],(0,1,0))
            p,q = sorted((sign*1.645,sign*1.722))
            for h in (.512,1.854):
                detail.box(A,p,7.822,h,q,7.839,h+.094)
    if not detail.lod:
        for h in (2.54,4.087,5.42):
            detail.box(D,-1.893,7.787,h,1.893,7.815,h+.025)
        for j in range(9):
            x=-1.751+j*.43775
            detail.box(D,x-.008,7.789,2.20,x+.008,7.797,5.655)
    detail.box(A,-1.891,7.123,1.033,1.891,7.168,1.097)
    count = (25,17,9)[shell.lod]
    for i in range(count):
        x = (i-(count-1)/2)*3.69/count
        r = 1.63/count
        h = 3.11+1.86*abs(math.cos(2.85*x))+(.42 if abs(x)>1.30 else 0)
        # Faceted half-pipes rise out of a timber chest, no loose equipment.
        for a,b in zip((0,1,2,3),(1,2,3,4)):
            def point(step,t):
                return x+r*math.cos(step*math.pi/4),7.207-r*math.sin(step*math.pi/4),t
            detail.face(A,[point(a,1.07),point(b,1.07),point(b,h),point(a,h)],
                        (math.cos((a+.5)*math.pi/4),-1,0))
        if not shell.lod:
            detail.box(D,x-r*.6,7.196-r,1.30,x+r*.6,7.205,1.37)
    # Keep the instrument close to its original physical size.
    narrow(detail,start,.78)
    shell.boxes[-1][0]*=.78
    shell.boxes[-1][3]*=.78
    narrow(shell,len(shell.faces)-6,.78)
    dress(detail)


def narrow(part,start,factor):
    for _,points,_ in part.faces[start:]:
        for p in points:
            p.x*=factor


def dress(part):
    part.group = 'Acoustic lining'
    # The fins sit against the actual protected service wall. Keep the
    # centre clear under the high overlook and frame the two stair wells.
    for s in (-1,1):
        x,X = sorted((s*4.995,s*5.085))
        for y,Y,h in [(-6.175,-1.868,1.875),(1.60,6.93,.047),(7.33,10.37,.047)]:
            part.box(W,x,y,h,X,Y,3.93)
            if not part.lod:
                lo,hi = sorted((s*4.93,s*5.005))
                for j in range(round((Y-y)/.366)):
                    t = y+.118+j*.366
                    d = s*4.992
                    part.face(D,[(d,t,h+.084),(d,t+.06,h+.084),(d,t+.06,3.885),(d,t,3.885)],(-s,0,0))
                    part.box(W,lo,t+.061,h+.084,hi,t+.125,3.885)
        # Tie the two transoms back into a shadowed gallery.
        for z in (4.72,6.95,9.45):
            l,r = sorted((s*7.84,s*8.35))
            part.box(D,l,-6.184,z-.095,r,10.384,z+.095)
            l,r = sorted((s*7.78,s*7.85))
            part.box(A,l,-6.167,z-.062,r,10.367,z+.028)
        if part.lod < 2:
            for j in range(10):
                u = -5.58+j*1.485
                l,r = sorted((s*7.90,s*8.335))
                part.box(W,l,u,4.61,r,u+.11,11.205)
        # Tiered inner shell and reveals behind the foyer counter.
        l,r = sorted((s*1.76,s*4.98))
        part.box(C,l,-6.184,4.70,r,-1.81,4.86)
    part.box(C,-1.758,-6.184,4.70,1.758,-1.81,4.86)
    start=len(part.faces)
    part.box(W,-1.716,-1.883,1.89,1.716,-1.844,4.64)
    part.box(D,-1.294,-1.895,2.591,1.294,-1.879,3.848)
    part.box(G,-1.249,-1.913,2.66,1.249,-1.890,3.786)
    part.box(A,-1.392,-1.998,2.597,1.392,-1.875,2.656)
    for x in (-.43,.43):
        part.box(A,x-.016,-1.937,2.65,x+.016,-1.91,3.794)
    part.box(D,-1.341,-2.016,3.776,1.341,-1.878,3.816)
    if part.lod < 2:
        for x in (-.837,.837):
            part.box(D,x-.229,-1.922,2.651,x+.229,-1.908,2.756)
            part.box(A,x-.238,-2.033,2.645,x+.238,-1.906,2.663)
            for j in range(5):
                h=2.99+j*.026
                part.box(D,x-.072,-1.923,h,x+.072,-1.911,h+.011)
    part.box(W,-1.729,1.55,.060,1.729,1.59,4.91)
    if part.lod < 2:
        for i in range(15):
            x=-1.60+i*.226
            part.box(D,x-.020,1.587,.092,x+.020,1.618,4.823)
    narrow(part,start,CORE/1.75)
    if part.lod < 2:
        for sign in (-1,1):
            a,b = sorted((sign*1.622,sign*4.977))
            part.box(W,a,10.35,.052,b,10.394,3.88)
    part.group = 'Suspended acoustic reflectors'
    for i in range(7):
        y = -.96+1.645*i
        z = 7.72 + .57*math.cos(i*.93)
        for x in (-3.45,0.,3.45):
            part.box(W,x-1.575,y,z+.28*abs(x)/3.45,x+1.575,y+1.013,z+.28*abs(x)/3.45+.112)
            if part.lod < 2:
                for dx in (-1.20,1.20):
                    part.box(D,x+dx-.012,y+.51,z+.09+.28*abs(x)/3.45,
                             x+dx+.012,y+.535,11.21)
    part.group = 'Architectural light troughs'
    for i,(x,y,z) in enumerate(LIGHTS):
        w = 1.20 if i in (0,1,6,7) else .81
        h = z+.157
        part.box(D,x-w,y-.123,h,x+w,y+.123,h+.127)
        part.box(L,x-w+.065,y-.09,h-.021,x+w-.065,y+.09,h+.008)
        for s in (-1,1):
            u = x+s*(w-.094)
            part.box(A,u-.016,y-.023,h+.119,u+.016,y+.023,4.71 if i<2 else 11.21)

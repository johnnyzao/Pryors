"""Fixed spoon blades and oar ports for the two existing cast looms."""
from math import cos, sin, tau

from mathutils import Vector


def apply(lod, surface, join, tube, cast, rub):
    for x, pivot, roll in ((-.68,-.327,.155),(.64,-.441,-.10)):
        foot = Vector((x+.19,2.38,.88))
        inboard = (foot-Vector((x,1.42,1.73))).normalized()
        outboard = (Vector((x+.23,2.55,.69))-foot).normalized()

        def frame(axis, twist=0.):
            side = Vector((1,0,0)).cross(axis).normalized()
            edge = side.cross(axis)
            return edge*cos(twist)+side*sin(twist), side*cos(twist)-edge*sin(twist)

        def at(t):
            return foot+t*(inboard if t<0 else outboard)

        def loft(part, rows, material=cast, smooth=True):
            for i,ring in enumerate(rows):
                if i:
                    join(part,material,prev,ring,True,smooth)
                else:
                    surface(part,material,*reversed(ring))
                prev = ring
            surface(part,material,*prev)

        # The old hexagonal end remains as a buried core. Each shoulder
        # expands into two shallower cheeks, with a round spine down the
        # middle. The very end rolls into the thin edge of the spoon.
        across, front = frame(outboard,roll)
        stations = [
            # distance, half beam, rib height, edge thickness, dishing
            (-.157,.045,.045,.016,.000),
            (-.105,.051,.049,.015,.000),
            (-.056,.063,.050,.014,.001),
            (.010,.093,.055,.013,.002),
            (.094,.119,.072,.012,.003),
            (.196,.136,.092,.012,.002),
            (.261,.138,.105,.011,.000),
            (.289,.140,.082,.011,.004),
            (.334,.141,.048,.011,.012),
            (.366,.139,.029,.010,.016),
            (.388,.134,.021,.009,.019),
            (.391,.136,.024,.011,.020),
            (.411,.129,.019,.008,.024),
            (.423,.107,.013,.006,.026),
            (.426,.085,.010,.005,.027),
        ]
        if lod==1:
            stations = [stations[i] for i in (0,2,3,5,6,8,10,12,14)]
        if lod==2:
            stations = [stations[i] for i in (0,3,5,6,9,13)]
        # Facing and back meet along radiused arrises. The two outer strips
        # are fine enough to carry a grazing highlight at walking distance.
        heads = ((1,0),(.945,.18),(.795,.44),(.62,.67),(.31,.89),(0,1))
        if lod==1:
            heads = tuple(heads[i] for i in (0,1,3,4,5))
        if lod==2:
            heads = tuple(heads[i] for i in (0,2,4,5))
        field = list(heads)+[(-u,v) for u,v in reversed(heads[:-1])]
        contour = field+[(u,-v) for u,v in reversed(field[1:-1])]
        def blade(section,u,v):
            t,w,h,e,scoop = section
            q = at(t)
            amount = min(1.,max(0.,(t+.13)/.22))
            # The round stock fades into the blade. Keep the crowned
            # central section clear of the original flared end.
            depth = abs(v)*(h-e)+(e if v else 0)
            depth += (.78-abs(v))*.011*amount if .1<abs(v)<.8 else 0
            return q+across*(w*u)+front*(scoop*(.5+.5*u*u)+(depth if v>0 else -depth))
        # Turn the shoe around the whole tip. It shares the terminal edge
        # with the spoon, without a second face over the original surface.
        for i,section in enumerate(stations):
            material = rub if not lod and section[0]>.388 else cast
            row = [blade(section,u,v) for u,v in contour]
            if i:
                join('Oar blades',material,prev,row,True,True)
            else:
                surface('Oar blades',cast,*reversed(row))
            prev = row
        surface('Oar blades',material,*row)

        # Contact with the boat occurs below the rail at unequal stations.
        # The mouth of each port follows the shaft, leaving the cable above.
        u,v = frame(inboard)
        def ring(t,r,width=1.,height=1.):
            n = (12,9,7)[lod]
            return [at(t)+r*(width*u*cos(tau*j/n)+height*v*sin(tau*j/n)) for j in range(n)]
        def turned(name,sections,material=cast):
            loft(name,[ring(t,r) for t,r in sections],material)
        if lod==2:
            continue
        turned('Oar sleeves',[(pivot-.065,.042),(pivot-.029,.053),(pivot+.047,.054),
               (pivot+.092,.052),(pivot+.104,.049),(-.155,.048),(-.118,.046)])
        turned('Oar sockets',[(pivot-.063,.083),(pivot-.018,.099),(pivot+.009,.098),
               (pivot+.017,.087),(pivot+.027,.082),(pivot+.045,.062)])
        turned('Oar buttons',[(pivot+.049,.055),(pivot+.055,.067),(pivot+.063,.069),
               (pivot+.071,.066),(pivot+.074,.052)])
        if lod==1:
            continue
        turned('Oar wear',[(pivot+.056,.067),(pivot+.061,.070),(pivot+.067,.0675)],rub)
        # One continuous raised helix and two buried ends suggest the short
        # serving above the blade. No loose cable across the rowing port.
        line = []
        for j in range(37):
            f = j/36
            a = tau*(3*f+.6)
            r = .049 if 0<j<36 else .042
            line.append((at(-.213+f*.046)+r*(u*cos(a)+v*sin(a)),.008))
        tube('Oar serving',cast,line,5)
        turned('Oar cuffs',[(-.162,.047),(-.157,.056),(-.145,.055),(-.139,.048)])
        turned('Oar wear',[(-.158,.055),(-.155,.057),(-.151,.057),(-.149,.055)],rub)
        # Raised spine, fluted shoulders and a folded tip. Wear is confined
        # to the lower striking edge and the bearing surfaces of the shaft.
        path = []
        for i,section in enumerate(stations[1:11]):
            r = (.013,.018,.021,.022,.021,.018,.016,.013,.009,.003)[i]
            path.append((blade(section,0,1)-front*r*.38,r))
        tube('Oar spine',cast,path,7)
        for side in (-1,1):
            line = []
            for j,section in enumerate(stations[2:11]):
                line.append((blade(section,.62*side,.67),(.002,.005,.006,.006,.006,.005,.004,.003,.002)[j]))
            tube('Oar flutes',cast,line,5)
        for sign in (-1,1):
            centre = blade(stations[-3],.62*sign,.67)-outboard*.006
            tube('Oar shoe pins',cast,[(centre-front*.006,.011),(centre+front*.004,.011),
                 (centre+front*.008,.005)],7)

"""Guindais fixed fittings. Author in local metres, +X uphill, +Y toward the stairs."""
from math import cos, sin, pi
from mathutils import Vector

SIDES = (-1, 1)


class Fittings:
    def __init__(self, lod):
        self.lod = lod
        self.vertices, self.faces, self.slots, self.parts = [], [], [], []
        self.frame('origin')

    def frame(self, name, origin=(0, 0, 0), angle=0):
        self.name = name
        self.origin = Vector(origin)
        self.t, self.n = Vector((cos(angle), sin(angle), 0)), Vector((-sin(angle), cos(angle), 0))

    def solid(self, start, end, slot):
        """Two planar profiles. The Blender pass orients the closed surface."""
        first = len(self.vertices)
        n = len(start)
        self.parts.append((self.name, first, len(self.faces)))
        for x, y, z in [*start, *end]:
            p = self.origin + self.t*x + self.n*y + Vector((0, 0, z))
            self.vertices.append((p.x, -p.y, p.z))
        self.faces += [tuple(range(first, first+n)), tuple(range(first+n, first+2*n))]
        for i in range(n):
            a, b = first+i, first+(i+1) % n
            self.faces.append((a, b, b+n, a+n))
        self.slots.extend([slot]*(n+2))

    def relief(self, outline, depth, slot='Iron'):
        self.solid(*[[(x, y, z) for x, z in outline] for y in depth], slot)

    def box(self, x, y, z, width, depth, height, slot='Iron', chamfer=0):
        w, h = width/2, height/2
        r = chamfer if self.lod == 0 else 0
        assert min(w, h) > r and depth > 0
        outline = [(-w+r,-h), (w-r,-h), (w,-h+r), (w,h-r),
                   (w-r,h), (-w+r,h), (-w,h-r), (-w,-h+r)]
        self.relief([(x+u, z+v) for u, v in (outline if r else outline[::2])],
                    (y-depth/2, y+depth/2), slot)

    def strut(self, a, b, w, h, slot='Iron', sides=0):
        a, b = Vector(a), Vector(b)
        axis = (b-a).normalized()
        u = Vector((-axis.y, axis.x, 0)).normalized() if abs(axis.z)<.999 else Vector((1, 0, 0))
        v = axis.cross(u)
        pairs = [(-1,-1), (1,-1), (1,1), (-1,1)]
        if sides:
            pairs = [(cos(i*2*pi/sides), sin(i*2*pi/sides)) for i in range(sides)]
        self.solid(*[[p+u*(x*w/2)+v*(y*h/2) for x,y in pairs] for p in (a,b)], slot)

    def bolt(self, x, y, z, diam=.042, slot='Steel', height=.022):
        self.strut((x,y-.006,z), (x,y+height,z), diam, diam, slot, 6)

    def guard(self, width):
        # The existing rails at 48 and 103 cm and all three posts remain.
        self.box(0, 0, .102, width, .032, .046)
        for i in range(-4, 5):
            if self.lod == 2 and i%2:
                continue
            x = i * width/10
            self.box(x, 0, .557, .026, .027, .907)
            if self.lod == 0 and not i%2:
                self.box(x, 0, .504, .052, .048, .052, 'Steel')
        if self.lod == 2:
            return
        for sign in SIDES:
            x, z = sign*width*.2, .75
            # Open diamonds forged into the upper half of the guard.
            points = [(x,0,.996), (x+width*.19,0,z), (x,0,.514), (x-width*.19,0,z)]
            for a,b in zip(points, points[1:]+points[:1]):
                self.strut(a,b,.021,.028)
            if self.lod == 0:
                self.bolt(x,.014,z,.062,height=.014)

    def electrics(self, hand):
        # Supply from below the backplate. Feed the header light through
        # two pipes running back up under the roof, clear of the landing leaves.
        x = hand*1.73
        self.box(x,1.687,1.31,.715,.036,.985,chamfer=.052)
        self.box(x,1.762,1.31,.645,.128,.909,'Steel',.032)
        self.box(x,1.838,1.31,.596,.039,.849,chamfer=.018)
        self.box(x,1.856,1.31,.56,.024,.809,'Steel')
        self.box(x,1.785,1.783,.704,.222,.038)
        for d in (-.148,.148):
            px = x+d
            self.strut((px,1.751,1.77),(px,1.751,2.565),.05,.05,'Iron',8 if not self.lod else 0)
            self.strut((px,1.73,.866),(px,1.73,.075),.052,.052,'Iron',8 if not self.lod else 0)
            if self.lod < 2:
                self.strut((px,1.73,.086),(px,1.65,.03),.05,.05)
                for z in (.825,1.819):
                    self.strut((px,1.74,z-.032),(px,1.74,z+.032),.084,.084,'Steel',6)
                for z in (.36,2.18):
                    self.box(px,1.727,z,.106,.112,.049,'Steel')
        if self.lod == 2:
            return
        for h in (1.055,1.567):
            self.box(x-hand*.308,1.841,h,.043,.076,.133)
        self.box(x+hand*.191,1.874,1.283,.072,.036,.157)
        for i in range(5):
            self.box(x-hand*.047,1.874,1.1+.055*i,.306,.028,.026)
        if self.lod == 0:
            self.bolt(x+hand*.191,1.892,1.286)
            for dx in SIDES:
                for dz in SIDES:
                    self.bolt(x+.238*dx,1.868,1.31+.35*dz,.033,'Iron',.012)
            self.strut((x,1.76,2.528),(.57*hand,1.76,2.528),.034,.034)
            self.box(.57*hand,1.743,2.455,.08,.066,.19)

    def station(self, x, z, hand):
        self.frame('Front ironwork',(x,4.05,z))
        self.guard(1.87)
        self.frame('Return ironwork',(x-.94,2.93,z),pi/2)
        self.guard(2.24)
        self.frame('Electrical service',(x,0,z))
        self.electrics(hand)
        self.frame('Canopy',(x,0,z))
        for sign in SIDES:
            # Supports sit on the back of the sign, above the approach.
            self.box(sign*1.643,3.994,2.524,1.65,.098,.091)
            arc = [(sign*(.962+1.328*(1-cos(i*pi/12))),3.998,2.495-.351*(1-sin(i*pi/12)))
                   for i in range(7)]
            if self.lod:
                arc = arc[::3]
            for a,b in zip(arc,arc[1:]):
                self.strut(a,b,.064,.061)
            self.box(sign*.94,4.049,2.192,.119,.122,.201)
            self.box(sign*2.489,2.806,2.63,.045,2.625,.108)
            # Cover the raw joist ends without obscuring the Guindais name.
            self.box(sign*1.838,4.109,2.49,1.314,.032,.164,'Steel')
            if self.lod < 2:
                for i in range(6):
                    self.box(sign*(1.292+i*.211),4.112,2.50,.028,.064,.177)
                for y in (1.81,4.05) if sign < 0 else (4.05,):
                    self.box(.94*sign,y,.066,.145,.144,.139)
                    self.box(.94*sign,y,.144,.123,.123,.04,'Steel')
                for i in range(4):
                    self.box(sign*(.31+i*.615),2.799,2.733,.047,2.612,.027,'Steel')
                if not self.lod:
                    for side in SIDES:
                        self.bolt(.94*sign,4.107,2.192+.061*side,.043)
        self.box(0,2.756,2.522,4.95,.114,.092)
        if self.lod == 0:
            for i in range(7):
                self.box(-1.86+i*.62,2.906,2.51,.049,2.244,.053,'Steel')

    def service_run(self):
        self.frame('Step supports')
        # Bottom of the tread is at x*.25 - 1.45 m. The stringers and carrier
        # sit below it. The cantilevers engage the existing west track supports.
        def point(x, y, z):
            return (x,y,x*.25+z)
        for y in (-2.223,-1.695):
            self.strut(point(-.1,y,-1.492),point(23.8,y,-1.492),.1,.125)
        for x in (0,2.5,5,7.5,10,12.5,15,17.5,20,22.5):
            t = max(0,min(1,(min(x,24-x)-6)/3.36))
            column = -.93-.85*t*t*(3-2*t)
            self.strut(point(x,-2.262,-1.603),point(x,column,-1.603),.116,.147)
            if self.lod < 2:
                self.box(x,-2.267,x*.25-1.6,.184,.076,.201,'Steel',.021)
                # The outer stiffener terminates on the crossbeam.
                self.strut(point(x,-2.233,-1.668),point(x,-1.981,-1.53),.08,.063)
                if self.lod == 0:
                    for dx in SIDES:
                        self.strut(point(x+dx*.056,-2.296,-1.619),point(x+dx*.056,-2.32,-1.619),
                                   .043,.043,'Iron',6)
        self.frame('Signal conduit')
        self.strut(point(.01,-2.302,-1.492),point(23.62,-2.302,-1.492),.061,.061,
                   'Steel',8 if self.lod == 0 else 0)
        if self.lod < 2:
            for x in (.035,3.5,7.16,10.8,14.4,18,21.6,23.58):
                self.box(x,-2.292,x*.25-1.492,.085,.098,.109)
        for x in (0,23.62):
            self.box(x,-2.269,x*.25-1.521,.264,.14,.196,chamfer=.025)
            if self.lod == 0:
                self.box(x,-2.335,x*.25-1.521,.221,.018,.158,'Steel',.022)

    def portal(self):
        self.frame('Arch hood',(22.15,0,8.4),pi/2)
        # Match the 21 voussoirs on the downhill arris of the upper portal.
        count = 21 if self.lod < 2 else 11
        for i in range(count):
            crown = i == count//2
            a, b = i*pi/count+.002, (i+1)*pi/count-.002
            r = 2.008 if crown else 1.937
            s = 1.66 if crown else 1.814
            self.relief([(d*cos(t),d*sin(t)) for d,t in ((s,a),(r,a),(r,b),(s,b))],
                        (.211,.338 if crown else .296),'Granite')
            if self.lod == 0 and not crown:
                # Set back the drip lip ends so they do not coincide with
                # the radial faces of the larger granite blocks.
                a,b = a+.003,b-.003
                self.relief([(d*cos(t),d*sin(t)) for d,t in
                             ((1.904,a),(1.975,a),(1.975,b),(1.904,b))],(.287,.318),'Granite')
        for side in SIDES:
            self.box(1.78*side,.249,-.091,.39,.148,.204,'Granite',.035)
            if self.lod < 2:
                self.box(1.78*side,.28,-.225,.331,.056,.075)
                self.bolt(1.78*side,.304,-.225,.064)

    def line(self):
        self.station(0,0,-1)
        self.station(24,6,1)
        self.service_run()
        self.portal()

    def tie(self, x, z, skew):
        # A tapered bar hammered flat at both ends, held by a separate
        # pressure plate. Only the head and the top of the washer stand proud.
        r = .435
        def point(u,v):
            return x+u*cos(skew)-v*sin(skew), z+u*sin(skew)+v*cos(skew)
        end = [(-.048,-r),(.048,-r),(.03,-r+.11),(.03,r-.11),(.048,r),
               (-.048,r),(-.03,r-.11),(-.03,-r+.11)]
        self.relief([point(u,v) for u,v in end],(-.008,.022))
        self.box(x,.027,z,.185,.021,.185,chamfer=.037)
        if self.lod < 2:
            self.bolt(x,.036,z,.097,'Iron',.041)
            if not self.lod:
                self.bolt(x,.073,z,.047,'Iron',.022)

    def slit(self, z):
        # No hole or fictitious entry. Narrow blind slit with splayed returns.
        self.box(0,.004,z,.127,.016,.952)
        for side in SIDES:
            self.solid(*[[(side*u,d,z+t) for u,d in
                          ((.046,.009),(.086,.048),(.246,.046),(.247,-.01),(.052,-.01))]
                         for t in (-.489,.489)], 'Granite')
            self.box(0,.019,z+side*.565,.635,.066,.181,'Granite',.021)

    def tower(self, x, z, side):
        # All stone dressing stays inside the original 26 by 4 m reservation.
        for face in SIDES:
            self.frame('Tower dressings',(x,face*1.94,z),0 if face>0 else pi)
            self.slit(-2.282)
            if self.lod < 2:
                for s in SIDES:
                    for j in range(5):
                        width = .606 if (j+s*face+side)%2 else .394
                        self.box(s*(1.9-width/2),.012,-.688-.32*j,width,.046,.311,'Granite',.013)
            self.frame('Tower cap',(x,face*1.94,z),0 if face>0 else pi)
            self.box(0,.018,-.133,3.825,.065,.196,'Granite',.019)
            if self.lod < 2:
                self.box(0,.012,-.273,3.81,.046,.09,'Granite')
        # The lower end turns toward the river. Both blind end walls face
        # the long views from the stairway.
        self.frame('End slit',(x+side*1.94,0,z),-side*pi/2)
        self.slit(-2.282)
        self.box(0,.018,-.133,3.825,.065,.196,'Granite',.019)
        if self.lod < 2:
            for s in SIDES:
                for j in range(5):
                    w = .394 if j%2 else .606
                    self.box(s*(1.9-w/2),.012,-.688-.32*j,w,.046,.311,'Granite',.013)
        # A lower slit on the public face, above the toe of the hill.
        self.frame('Lower embrasure',(x,1.94,z))
        self.slit(-5.09)

    def spout(self, x, z):
        # Open stone trough through the parapet skirt. The nose and underside
        # fall toward the stair side. No new solid or visible way up.
        self.box(x,.005,z,.246,.021,.165)
        for side in SIDES:
            self.strut((x+side*.143,-.016,z-.021),(x+side*.143,.302,z-.095),
                       .076,.193,'Granite')
        self.strut((x,-.014,z-.082),(x,.309,z-.157),.24,.083,'Granite')
        if self.lod < 2:
            self.strut((x,-.014,z-.294),(x,.235,z-.171),.173,.126,'Granite')
            if not self.lod:
                for u in (-.074,0,.074):
                    self.box(x+u,.028,z,.021,.034,.204)

    def wall(self):
        for s,z in ((-1,9.24),(1,11.22)):
            self.tower(s*11,z,s)
        self.frame('Parapet drains',(0,1.06,0))
        for i in (1,4,7,10):
            self.spout(-8.305+i*1.51,6.27+.18*i-.122)
        self.frame('Stair side ties',(0,1.06,0))
        for i,angle in ((0,-.54),(3,.43),(5,-.51),(8,.49),(11,-.46)):
            self.tie(-8.305+i*1.51,4.355+.18*i,angle)
        if self.lod < 2:
            self.frame('Low repairs',(0,1.06,0))
            for i,angle in ((1,.19),(2,-.12),(9,.17)):
                self.tie(-8.305+i*1.51,2.142+.15*i,angle)
            self.frame('Upper return ties',(0,-1.06,0),pi)
            for i in (1,5,9):
                self.tie(8.305-i*1.51,4.355+.18*i,(-.57 if i==5 else .46))


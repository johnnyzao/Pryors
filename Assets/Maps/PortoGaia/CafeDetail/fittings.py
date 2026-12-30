"""Frontage joinery. Coordinates in host-local centimetres, +Y goes indoors."""
import math
from mathutils import Vector

S, I, M, A, G, C = 'Granite', 'Iron', 'Steel', 'Canvas', 'GreenCanvas', 'Ceramic'


class Parts:
    def __init__(self, lod):
        self.lod = lod
        self.groups = {}

    def begin(self, name):
        self.group = self.groups.setdefault(name, [])

    def prism(self, key, a, b):
        """Extrude a planar section. Ends may be tapered or concave."""
        n = len(a)
        a, b = list(map(Vector, a)), list(map(Vector, b))
        normal = sum(((p-a[0]).cross(a[(j+1) % n]-a[0]) for j, p in enumerate(a)), Vector())
        if normal.dot(b[0]-a[0]) < 0:
            a.reverse()
            b.reverse()
        faces = [list(reversed(range(n))), list(range(n, 2*n))]
        for j in range(n):
            k = (j+1) % n
            faces.append([j, k, k+n, j+n])
        self.group.append((key, a+b, faces))

    def box(self, key, left, right, front, back, low, high):
        assert right > left and back > front and high > low
        def end(z):
            return [(left, front, z), (right, front, z), (right, back, z), (left, back, z)]
        self.prism(key, end(low), end(high))

    def mould(self, key, left, right, section):
        self.prism(key, [(left, y, z) for y,z in section], [(right, y, z) for y,z in section])

    def rod(self, key, a, b, r, sides=6):
        a,b = Vector(a),Vector(b)
        w = (b-a).normalized()
        u = w.orthogonal().normalized() * r
        v = w.cross(u)
        ring = [u*math.cos(math.tau*j/sides) + v*math.sin(math.tau*j/sides) for j in range(sides)]
        self.prism(key, [a+p for p in ring], [b+p for p in ring])

    def strap(self, key, x, width, a, b, depth):
        """Flat forged strip following a line in the YZ plane."""
        dy,dz = b[0]-a[0], b[1]-a[1]
        q = depth / (2*math.hypot(dy,dz))
        self.mould(key, x-width/2, x+width/2,
                   [(y+f*dz*q, z-f*dy*q) for (y,z),f in ((a,1),(b,1),(b,-1),(a,-1))])

    def louvre(self, x, y, z, w, h):
        """Bolted register with sloping blades, fitted to the stone or a wall duct."""
        box = self.box
        l,r,b,t = x-w/2, x+w/2, z-h/2, z+h/2
        box(I,l,r,y-1.6,y+.4,b,t)
        if self.lod == 2:
            return
        for height in (b+1.6, t-1.6):
            box(M,l+1,r-1,y-2.25,y-1.4,height-.65,height+.65)
        for cx in (l+1.8,r-1.8):
            box(I,cx-1.2,cx+1.2,y-3.1,y-1.5,b+.5,t-.5)
            if not self.lod:
                for cz in (b+2.7,t-2.7):
                    self.rod(M,(cx,y-3,cz),(cx,y-3.8,cz),.83)
        count = round((h-6)/(3.6 if not self.lod else 6))
        for k in range(count):
            cz = b+3+(k+.5)*(h-6)/count
            self.mould(I,l+2.9,r-2.9,[(y-1.3,cz+.9),(y-1.3,cz+1.9),
                                     (y-4.9,cz-.6),(y-4.9,cz-1.6)])
        if not self.lod and w>54:
            box(I,x-.7,x+.7,y-5.3,y-1.55,b+1.5,t-1.5)

    def valance(self, key, edge, left, right, y, z, fall, n):
        """Folded, bound hem with shallow scallops. The original roller stays behind."""
        segments = (6,4,2)[self.lod]
        skirt, piping = [], []
        for j in range(n*segments+1):
            t = j/segments
            x = left+(right-left)*t/n
            h = z-fall-3.7*math.sin(math.pi*(t % 1))
            skirt.append((x,h))
            piping.append((x,h-1.8))
        def band(mat, path, front, back):
            self.prism(mat, [(x,front,h) for x,h in path], [(x,back,h) for x,h in path])
        band(key, [(left,z), (right,z)] + skirt[::-1], y,y+1.4)
        band(edge, skirt + piping[::-1], y-.28,y+1.7)

    def tavern(self):
        box,rod = self.box,self.rod
        # The original porch includes a cream shade and two stays. Bind its two
        # outer ends and leave the entire doorway and projecting sign alone.
        for j,(l,r) in enumerate(((-740,-545),(-295,-100))):
            self.begin(f'Porch {j}')
            self.valance(A,I,l+.5,r-.5,21.6,260.3,4,4)
            x = (-733,-107)[j]
            rod(I,(l+.6,21.7,276),(r-.6,21.7,276),1.85)
            rod(M,(x-4,24,273),(x+4,24,273),3.7,8)
            if self.lod<2:
                for z in (242,315):
                    box(I,x-5,x+5,89.8,94.5,z-7,z+7)
                    if not self.lod:
                        for dz in (-4,4):
                            rod(M,(x,88.4,z+dz),(x,90,z+dz),1.3)
                for k in range(1,4):
                    self.strap(A,l+k*(r-l)/4,1.8,(25,278.3),(93,309.35),1.25)
        # Recessed bays between the closed shutters. The sign swings clear
        # above the west dado. Stop before every existing stone surround.
        bays = [(-1006,-720),(-120,70),(110,207),(385,473),(651,740),(918,1006)]
        for j,(l,r) in enumerate(bays):
            self.begin(f'Tile return {j}')
            box(C,l,r,88,94.3,19,107)
            box('Plinth',l-1,r+1,83,94.4,4,20)
            self.mould(S,l-1,r+1,[(84,106),(83,111),(80,114),(80,117),(94.6,117),(94.6,106)])
            if self.lod<2:
                box(I,l+4.8,r-4.8,85.5,88.3,102,105.5)
                for x in (l+2.9,r-2.9):
                    box(S,x-2.5,x+2.5,85,89,20,106)
            if j in (0,1,4):
                self.louvre((-935,-29,696)[(0,1,4).index(j)],88,57,65,35)
        # Two lintel returns close the render/stone seam either side of the
        # shade. Their bottom edge stays above the projecting sign bracket.
        self.begin('Lintel ends')
        for l,r in ((-870.4,-740.6),(-99.4,30.4)):
            box(S,l,r,90.4,94.35,274.5,341.25)
            if self.lod<2:
                self.mould(S,l+.5,r-.5,[(90.7,275),(86,275),(83,280),(83,284),(90.7,284)])
        # Deep ogee brackets under the existing two balcony slabs.
        for j,x in enumerate((-932,-770,-66,40,432,695,960)):
            self.begin(f'Console {j}')
            shape = [(94.25,287),(94.25,346.2),(20,346.2),(20,334),(38,331),
                     (49,326),(55,317),(59,303),(66,294),(74,289)]
            if self.lod==2:
                shape = [(94.25,287),(94.25,346.2),(20,346.2),(20,334),(66,295)]
            self.mould(S,x-12,x+12,shape)
            if self.lod<2:
                box(S,x-17,x+17,14,85,339,346.5)
                box(S,x-13,x+13,66,95,284,291)
                box(I,x-12.5,x+12.5,17.8,21,334.5,337)
                if not self.lod:
                    # Rolled iron knee under the stone. The two shoulders
                    # are tied to the bearing stone by a cross pin.
                    for dx in (-8,8):
                        self.strap(I,x+dx,3.8,(26,335),(69,287),3.3)
                    rod(M,(x-12,44,315),(x+12,44,315),3.9,8)
        self.begin('East string course')
        self.mould(S,210,995,[(94.2,308),(86,308),(83,312),(83,317),(94.2,317)])
        if self.lod<2:
            for x in (296,562,829):
                self.mould(S,x-16,x+16,[(94.4,291),(82,291),(76,316),(94.4,316)])
                box(M,x-5,x+5,76,82,299,304)
        for j,(l,r) in enumerate(((-714,-540),(-300,-126))):
            self.begin(f'Display {j}')
            self.mould(S,l,r,[(94.5,57),(84,57),(79,61),(79,65),(94.5,65)])
            if self.lod<2:
                # Interior glazing beads and a small lock on the meeting rail.
                box(I,l,r,114.7,118,218,222)
                box(M,l+5,r-5,91.3,94,67.5,69.5)
                x = (l+r)/2
                box(I,x-1.65,x+1.65,93,95.3,70,219)
                if not self.lod:
                    for y in (91.6,115.9):
                        box(M,x-3.6,x+3.6,y-1.5,y+1.5,121,138)
                        rod(I,(x,y,129),(x+12,y,129),1.3)
        if self.lod<2:
            # Back bar ventilation over the splashback, seen through the
            # entrance. Ends at the beam. No fittings in the serving lane.
            self.begin('Back bar extraction')
            box(I,-402,-188,1037,1055,207,265)
            self.louvre(-295,1037,236,202,48)
            self.mould(M,-406,-184,[(1036,264),(1027,266),(1027,270),(1042,279),
                                    (1056,279),(1056,264)])
            box(M,-335,-255,1035,1058,278,310)
            if not self.lod:
                for x in (-333,-257):
                    box(I,x-1,x+1,1033,1036,279,309)
                box(I,-339,-251,1032.6,1059,301,306)

    def shade(self, left, right, extension):
        box,rod = self.box,self.rod
        y = -extension
        # Shaped cover over the roller, sloped cloth with a little catenary
        # between the roller and bottom bar. The paired arms have visible pivots.
        self.mould(I,left-3,right+3,[(13.8,287),(13.8,298),(-4,298),(-9,294),(-9,290),(-3,290),(-3,287)])
        z = 289-extension*.26
        steps = (5,3,1)[self.lod]
        top = [(1+(y-1)*j/steps,289+(z-289)*j/steps-2.1*math.sin(math.pi*j/steps))
               for j in range(steps+1)]
        self.mould(G,left,right,top+[(v,h-1.6) for v,h in top[::-1]])
        self.valance(G,A,left+.4,right-.4,y-.4,z-.6,9,10)
        rod(I,(left-2,y+2,z-1.6),(right+2,y+2,z-1.6),2.1)
        for x in (left+6,right-6):
            box(I,x-4,x+4,8,14,251,293)
            end = left-5 if x<left+10 else right+5
            box(I,min(x,end),max(x,end),10,14.4,253,263)
            self.strap(I,x,3.2,(10,258),(y+2,z-2.4),3.4)
            if self.lod<2:
                self.strap(I,x,2.4,(10,285),(y+2,z-2.4),2.5)
                for v,h in ((7,258),(y+2,z-2)):
                    rod(M,(x-3,v,h),(x+3,v,h),3.3,8)
                if not self.lod:
                    for h in (254,276,289):
                        rod(M,(x,6.6,h),(x,8.4,h),1.35)
        if not self.lod:
            for j in (2,4,6,8):
                x = left+(right-left)*j/10
                seam = [(v+.3 if v==y else v-.3 if v==1 else v,h) for v,h in top]
                self.mould(G,x-.8,x+.8,[(v,h+.52) for v,h in seam]+[(v,h-.4) for v,h in seam[::-1]])

    def vilar(self):
        box,rod = self.box,self.rod
        panes = [(-1170,-684),(-636,-164),(-116,356),(404,860)]
        for j,(l,r) in enumerate(panes):
            if j in (0,3):
                self.begin(f'Canvas {j}')
                self.shade(l+8,r-8,94 if j==0 else 71)
            self.begin(f'Drip sill {j}')
            # A stone weathering flush with the existing plinth, divided at
            # mullions. A stainless shoe protects the lower arris at foot level.
            pitch = (r-l)/3
            for i in range(3):
                a,b = l+i*pitch+.6,l+(i+1)*pitch-.6
                self.mould(S,a,b,[(1.35,35),(-2.2,35),(-3.1,38),(-6,39),(-6,44),(1.35,46)])
                box('Plinth',a+.2,b-.2,-1.7,1.3,2,35.6)
                box(M,a+.3,b-.3,-2.8,-1.5,4,7)
            # Shallow vent grilles belong to the two end bays only.
            if j in (0,3):
                self.louvre((l+r)/2,-1.7,22,82,20)
            if self.lod == 2:
                continue
            self.begin(f'Fanlight {j}')
            # Paired transom bars remain outside the glass on the street
            # side, with a second interior clamping bead and lift catches.
            for x in (l+pitch,r-pitch):
                box(I,x-1.7,x+1.7,15.4,19.65,249,293)
                box(I,x-1.45,x+1.45,20.35,24.5,249,293)
                if not self.lod:
                    box(M,x-1.45,x+1.45,13.3,15.2,57,241.5)
                    for z in (62,224):
                        box(I,x-3.8,x+3.8,11.8,16, z-4,z+4)
                        rod(M,(x,10.6,z),(x,12,z),1.45)
            for i in range(3):
                x = l+(i+.5)*pitch
                # A shallow lozenge beneath the lintel. Iron returns to the
                # glazing bars at both ends. The central open panes stay clear.
                for side in (-1,1):
                    for z in (249,293):
                        rod(I,(x,16.9,z),(x+side*35,16.9,271),1.6,4)
                    rod(I,(x+side*34,16.9,271),(x+side*(pitch/2-.9),16.9,271),1.45,4)
                if not self.lod:
                    box(I,x-10,x+10,25,29,245,251)
                    rod(M,(x-6,29,248),(x+6,29,248),1.9)
            self.begin(f'Inside lintel {j}')
            self.mould(I,l+2,r-2,[(31.7,305),(40,305),(44,310),(44,316),(31.7,316)])
            box(M,l+3,r-3,43.7,45.4,311,314)
            for x in (l+10,r-10):
                self.strap(I,x,4,(25,295),(40,310),3)
            if not self.lod:
                for x in (l+pitch,r-pitch):
                    rod(I,(x,25,246),(x,27,246),3.2)
                    rod(M,(x,26,246),(x+14,26,236),1.6)
        for j,x in enumerate((-1209,-660,-140,380,885)):
            self.begin(f'Pier {j}')
            # Dressed granite stops short of the right-hand door reveal.
            self.mould(S,x-21,x+21,[(3.4,258),(-2,258),(-3,264),(-7,270),(-7,278),(3.4,278)])
            half = 39.4 if j==0 else 23.5
            self.mould('Plinth',x-half,x+half,[(-3,.5),(-3,23.5),(1.6,23.5),(1.6,.5)])
            if self.lod<2:
                box(I,x-20,x+20,-6,1.4,278,281)
                box(S,x-22,x+22,-8.5,1.5,281,294)
                self.mould(S,x-21,x+21,[(-2.6,12),(-5,12),(-6,18),(-6,22),(-2.6,22)])
                if not self.lod:
                    # Punched straps, four heads and two returns on the
                    # exposed outer jambs. Keep the centre pilaster plain.
                    if j != 2:
                        box(I,x-5,x+5,.3,3.25,76,180)
                        box(M,x-1.6,x+1.6,-1,.6,80,176)
                        for h in (82,174):
                            box(I,x-7,x+7,-2.5,.4,h-4,h+4)
                            for dx in (-4,4):
                                rod(M,(x+dx,-3.9,h),(x+dx,-2.3,h),1.4)


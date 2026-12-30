"""Serra do Pilar fittings. Local XYZ in original centimetres, entrance at -Y."""
from math import cos, sin, tau, pi

CUT, BLOCK, IRON = 'Granite', 'Ashlar', 'Iron'
SPANS = {CUT: 80, BLOCK: 80, IRON: 100}
SCALE = 1.30


class Mason:
    """A local frame facing -Y. Profile rows are (height, half width, depth)."""

    def __init__(self, lod):
        self.lod = lod
        self.faces = []
        self.frame('Origin')

    def frame(self, section, x=0, y=0, angle=0):
        self.section = section
        self.x, self.y = x, y
        self.c, self.s = cos(angle), sin(angle)

    def face(self, material, *points):
        self.faces.append((self.section, material,
                           [(self.x + x*self.c - y*self.s,
                             self.y + x*self.s + y*self.c, z) for x, y, z in points]))

    def course(self, material, x, back, rows, ends='', omit_back=True):
        # The back is normally buried in masonry. The ends can die into a cornice.
        prev = None
        for z, half, depth in rows:
            ring = [(x-half, back-depth, z), (x+half, back-depth, z),
                    (x+half, back, z), (x-half, back, z)]
            if prev:
                for i in ((0, 1, 3) if omit_back else range(4)):
                    j = (i+1) % 4
                    self.face(material, prev[i], prev[j], ring[j], ring[i])
            elif 'b' in ends:
                self.face(material, *reversed(ring))
            prev = ring
        if 't' in ends:
            self.face(material, *prev)

    def slab(self, material, x, front, back, half, z0, z1, ends='bt', closed=False):
        assert front < back and z0 < z1 and half > 0
        self.course(material, x, back, [(z0, half, back-front), (z1, half, back-front)], ends, not closed)

    def lathe(self, material, x, y, rows, sides, ends='', axis='Z'):
        # XZ discs have their outward normal towards -Y. Use positive projection.
        prev = None
        circle = [(cos(tau*i/sides), sin(tau*i/sides)) for i in range(sides)]
        for z, r in rows:
            ring = ([(x+r*u, y+r*v, z) for u, v in circle] if axis == 'Z'
                    else [(x+r*u, -z, y+r*v/SCALE) for u, v in circle])
            if prev:
                for i in range(sides):
                    self.face(material, prev[i-1], prev[i], ring[i], ring[i-1])
            elif 'b' in ends:
                self.face(material, *reversed(ring))
            prev = ring
        if 't' in ends:
            self.face(material, *prev)

    def arch(self, x, y, z, ri, ro, depth, pieces, rise=1):
        for i in range(pieces):
            key = i == pieces//2
            start = pi*(i+.022)/pieces
            end = pi*(i+.978)/pieces
            def arc(at):
                return [(x+cos(t)*r, at, z+sin(t)*r*rise)
                        for t, r in ((start, ri), (start, ro+9*key), (end, ro+9*key), (end, ri))]
            face, bed = arc(y-depth-(5 if key else i%2)), arc(y)
            self.face(CUT, *face)
            for k in range(4):
                self.face(CUT, face[k], face[k-1], bed[k-1], bed[k])


def westwork(m):
    """The paired shafts spring from the existing four square jambs and pilasters."""
    lod = m.lod
    m.frame('Portal', -800)
    for s in (-1, 1):
        for offset, wall, reach, low, high in ((158, 1066, 12, 0, 365), (223, 1039, 18, 0, 490)):
            x = s*offset
            if lod == 2:
                m.slab(CUT, x, -wall-reach, -wall+5, 23, low, high)
                continue
            # Engaged shafts, no superimposed walls or extra doorway.
            base = 64 if offset == 158 else 124
            back = -wall+14
            m.course(BLOCK, x, back, [(low, 28, 29), (base-13, 28, 29),
                     (base-6, 30, 32), (base, 30, 32)], 't')
            m.lathe(CUT, x, -wall+8, [(base-.6, 22), (base+8, 22), (base+13, 18),
                      (high-35, 16), (high-30, 19), (high-25, 19)], 10 if not lod else 6)
            m.course(CUT, x, back, [(high-26, 19, 26), (high-12, 24, 33),
                     (high-6, 29, 34), (high+2, 29, 34)], 'bt')
            if not lod:
                for side in (-1, 1):
                    m.lathe(CUT, x+side*18, high-15,
                            [(wall+7, 9.5), (wall+20, 9.5), (wall+23, 7),
                             (wall+23.5, 4), (wall+25, 3)], 10, 't', 'Y')
        if not lod:
            # Fishtail strap hinges fitted to the four gaps between the door panels.
            for z in (10, 94, 178, 262, 346):
                a, b = sorted((s*124, s*67))
                m.slab(IRON, (a+b)/2, -1058, -1050, (b-a)/2, z-2.8, z+2.8)
                for x in (s*68, s*112):
                    m.lathe(IRON, x, z, [(1057, 4), (1060, 4), (1061.4, 2.5)], 6, 't', 'Y')
                m.lathe(IRON, s*126, -1055, [(z-4, 3.8), (z+4, 3.8)], 6, 'bt')
            for z in (120, 152):
                m.lathe(IRON, s*12, z, [(1058, 6), (1063, 6), (1064, 4.5)], 8, 't', 'Y')
        if lod < 2:
            # The granite sill and plain relief on the outer pair, below the entablature.
            m.course(CUT, 346*s, -999, [(158, 42, 12), (168, 53, 26), (176, 58, 26)], 'bt')
            for h in (465, 1034):
                m.course(CUT, s*469, -1035, [(h-12, 30, 10), (h, 42, 21),
                         (h+6, 42, 21)], 'bt')
    if lod < 2:
        m.course(CUT, 0, -1040, [(389, 192, 34), (397, 203, 44), (402, 203, 44)], 'bt')
        m.arch(0, -1037, 955, 99, 121, 13, 13)
        m.course(CUT, 0, -1000, [(604, 86, 13), (628, 105, 23), (642, 111, 28)], 'bt')
        # A shell of flush bosses over the lintel where the central pediment lands.
        for j in range(-4, 5):
            m.slab(BLOCK, j*42, -1075-4*(j == 0), -1067, 20, 367, 388)
        for i in range(-8, 9):
            m.slab(CUT, i*61, -1047, -1000, 9, 1086, 1114, '')
    # Offset cross rises out of the triangular pediment. The lantern's cross stays intact.
    m.course(CUT, 0, -968, [(1327, 27, 68), (1355, 27, 68),
             (1365, 16, 54), (1376, 16, 54)], 'bt', False)
    m.slab(IRON, 0, -1002, -991, 5.5, 1374, 1458, 't', True)
    m.slab(IRON, 0, -1004, -989, 33, 1426, 1435, 'bt', True)


def rotunda(m):
    lod = m.lod
    for i in range(16):
        # The existing balustrade has a large post at each sixteenth of a turn.
        a = i*tau/16
        if i % 2 and lod == 2:
            continue
        r = 841
        m.frame('Finials', -800+r*sin(a), -40-r*cos(a), a)
        large = i % 2 == 0
        size, height = (23, 100) if large else (15, 56)
        if lod == 2:
            profile = [(1284, size), (1314, size), (1388, 2)]
        else:
            profile = [(1284, size), (1302, size), (1306, size+3),
                       (1312, size+3), (1315, size*.67), (1288+height, 2.8)]
        m.lathe(CUT, 0, 0, profile, 4, 't')
    # Only the eight exposed piers are dressed below the main cornice.
    for i in range(6, 14):
        a = (i+.5)*tau/16
        m.frame('Drum', -800, -40, a)
        if lod < 2:
            m.course(BLOCK, 0, -826, [(0, 40, 35), (114, 40, 35),
                     (120, 36, 31), (168, 35, 31), (175, 38, 36),
                     (181, 38, 36), (187, 29, 30)], 't')
            m.course(CUT, 0, -833, [(674, 27, 23), (689, 36, 38),
                     (703, 42, 44), (736, 42, 44), (744, 38, 38)], 'bt')
            m.course(CUT, 0, -830, [(1086, 26, 24), (1097, 33, 38),
                     (1117, 45, 54), (1148, 45, 54), (1153, 43, 45)], 'bt')
        # A tapered outboard buttress and intermediate pinnacle.
        m.course(CUT, 0, -836, [(732, 31, 51), (849, 26, 46),
                 (860, 30, 56), (870, 30, 56)], 'bt')
        m.lathe(CUT, 0, -870, [(868, 18), (875, 19), (952, 2)], 4, 't')
    if lod == 0:
        # Projecting sill hoods on the exposed upper bays only.
        for i in range(5, 15):
            m.frame('Drum', -800, -40, i*tau/16)
            m.course(CUT, 0, -831, [(1034, 62, 16), (1044, 72, 32),
                     (1050, 72, 32), (1056, 62, 20)], 'bt')
            m.slab(CUT, 0, -855, -827, 12, 1024, 1044)


def belfry(m):
    for i in range(4):
        m.frame('Belfry', 110, -590, i*pi/2)
        m.lathe(CUT, 185, -185, [(1593, 31), (1619, 31), (1625, 23), (1699, 4)], 4, 't')
        if m.lod == 2:
            continue
        m.arch(0, -198, 1441, 97, 122, 15, 11)
        for s in (-1, 1):
            m.course(CUT, 156*s, -188, [(1414, 47, 21),
                     (1429, 54, 35), (1444, 54, 35)], 'bt')
        # Narrow ventilation slots below the bell chamber.
        m.slab(IRON, 0, -207, -203, 29, 1127, 1226)
        for side in (-1, 1):
            m.slab(CUT, 33*side, -217, -201, 6, 1121, 1231, '')
        for z in (1121, 1231):
            m.slab(CUT, 0, -224, -201, 46, z-7, z+7)
        if not m.lod:
            for j in range(5):
                m.slab(IRON, 0, -215, -205, 26, 1134+18*j, 1141+18*j)
    m.frame('Belfry', 110, -590)
    # The existing bell was open underneath and had no bearing.
    m.slab(IRON, 0, -24, 24, 125, 1508, 1539, 'bt', True)
    for sign in (-1, 1):
        m.slab(IRON, sign*103, -17, 17, 12, 1538, 1559, '', True)
        m.slab(IRON, sign*103, -23, 23, 22, 1551, 1559, 'b', True)
    m.lathe(IRON, 0, 0, [(1473, 16), (1511, 16)], 8)
    m.lathe(IRON, 0, 0, [(1367, 73), (1374, 73), (1383, 60)], 12, 'b')
    m.lathe(IRON, 0, 0, [(1337, 9), (1347, 16), (1355, 8), (1370, 6)], 6, 'b')


def wings(m):
    # The frames and glazing already exist. Keep every drip clear of a jamb.
    for sign, wall, h in ((-1, -1019, 672), (1, 1031, 710)):
        m.frame('Cloister', 0, wall, 0 if sign < 0 else pi)
        mid = -910*sign
        # Carry the drip 3 cm past the quoin faces and both pier returns.
        m.course(CUT, mid, 2, [(321, 980, 9), (332, 980, 19), (341, 980, 19)], 'bt')
        for side in (-1, 1):
            x = mid+side*941
            m.slab(BLOCK, x, -11, 4, 36, 76, h-28, '')
            if m.lod == 0:
                for j in range(7):
                    z = 89+j*79
                    m.slab(CUT, x, -14, -8, 35, z, z+42)
        if m.lod == 2:
            continue
        for j in range(10):
            if j in (4, 5):
                continue  # Both ground-floor bays now form a single public passage.
            x = -sign*(61+j*187)
            m.course(CUT, x, 2, [(103, 37, 7), (115, 49, 21), (120, 50, 21)], 'bt')
            if m.lod == 0:
                # The raised lattice sits between both sills in front of the existing muntins.
                for dx in (-23, 0, 23):
                    m.slab(IRON, x+dx, -14, -11, 1.7, 130, 278, '', True)
                for z in (164, 242):
                    m.slab(IRON, x, -15.5, -9, 35, z-1.6, z+1.6, 'bt', True)
        for j in (0, 2, 8):
            x = -sign*(154.5+j*187)
            # Round cast-iron rainwater pipe, flared hopper under the eave and shoe into deck.
            m.lathe(IRON, x, -14, [(0, 8.5), (72, 8.5), (78, 5.5),
                    (h-37, 5.5), (h-21, 14), (h-6, 14)], 8 if not m.lod else 5, 't')
            m.slab(IRON, x, -26, 1, 15, h-10, h-5)
            if not m.lod:
                for z in (67, 218, 453, h-58):
                    m.lathe(IRON, x, -14, [(z-2, 9), (z+2, 9)], 8, 'bt')
                    m.slab(IRON, x, -12, 1, 11, z-4, z+4)
    m.frame('Cloister', 1890, 0, pi/2)
    m.slab(CUT, 5, -13, 1, 1019, 323, 338)
    # The middle wall is set back at each break in the roof.
    for x in (-592, 598):
        m.slab(BLOCK, x, -10, 4, 15, 67, 649, 't')




def parapet(m):
    """Fixed terrace, in cm after scaling the host. Do not lift the coping."""
    # Existing coping starts at 106.6, height 123.5. Keep all stops inside the lip.
    for x, y, angle, half, count in ((0, 1318, 0, 2050, 10),
                                     (-2050, 134, pi/2, 1164, 6),
                                     (2050, 134, -pi/2, 1164, 6)):
        m.frame('Parapet', x, y, angle)
        # Exposed inner face at -16. Return each band into the stone at the corners.
        half -= 28
        m.course(CUT, 0, -13, [(0, half, 12), (13, half, 12), (19, half, 6)], 't')
        # A flush granite drainage channel runs to the scuppers. Mitre the
        # corners of the three runs so their beds never cover one another.
        if m.lod < 2:
            def edge(d):
                if not x:
                    return d-2050, 2050-d
                return (d-1184, 1164) if x > 0 else (-1164, 1184-d)
            for key, d, e in ((CUT, 54, 24), (BLOCK, 64, 54)):
                a, b = edge(d)
                c, f = edge(e)
                m.face(key, (a,-d,1.5), (b,-d,1.5), (f,-e,1.5), (c,-e,1.5))
                if key == BLOCK:
                    m.face(key, (a,-d,0), (b,-d,0), (b,-d,1.5), (a,-d,1.5))
                if x:
                    p, q = ((b,-d), (f,-e)) if x > 0 else ((c,-e), (a,-d))
                    m.face(key, (*p,0), (*q,0), (*q,1.5), (*p,1.5))
        if m.lod != 2:
            m.course(CUT, 0, -14, [(93, half, 4), (104, half, 9), (107, half, 9)], 'b')
        for j in range(count+1):
            u = (2*j/count-1)*(half-26)
            if m.lod == 2:
                m.slab(BLOCK, u, -25, -13, 19, 0, 107, '')
                continue
            m.course(BLOCK, u, -13, [(0, 23, 16), (19, 23, 16),
                     (25, 19, 11), (88, 19, 11), (97, 23, 15), (108, 23, 15)], 't')
            m.slab(CUT, u, -26, -18, 24, 106, 122)
            if m.lod == 0:
                m.slab(IRON, u, -26, -23, 3.8, 28, 84)
                for z in (33, 79):
                    m.lathe(IRON, u, z, [(25, 4.7), (28, 4.7), (30, 2.8)], 6, 't', 'Y')
            if j < count and m.lod == 0:
                # Flush iron scupper grilles in the kick course, always below the sight line.
                g = u+(half-26)/count
                m.slab(IRON, g, -26.5, -23, 16, 1.5, 13)
                for dx in (-10, 0, 10):
                    m.slab(IRON, g+dx, -28, -26, .9, 2, 12)
                    m.slab(IRON, g+dx, -49, -27, 1.7, .8, 2.2, 't')


def retaining_wall(m):
    """Shallow reinforcing bays. Tight north lot line leaves only 10 cm outside."""
    for x, y, angle, half, count in ((0, 1340, pi, 2078, 10),
                                     (-2080, 68, -pi/2, 1270, 6),
                                     (2080, 68, pi/2, 1270, 6)):
        m.frame('Retaining', x, y, angle)
        m.course(CUT, 0, 2, [(-52, half, 5), (-37, half, 10), (-18, half, 10),
                 (-14, half, 6)], 'bt')
        for j in range(count+1):
            u = (2*j/count-1)*(half-49)
            m.slab(BLOCK, u, -5, 3, 35, -683, -43, 'b')
            if m.lod == 2:
                m.slab(IRON, u, -7, -4, 4.5, -217, -140)
                continue
            m.course(CUT, u, 1, [(-122, 34, 7), (-85, 44, 10),
                     (-56, 44, 10), (-42, 38, 7)], 'bt')
            if m.lod < 2:
                # Fit tie plates on the masonry, away from the dressed bands.
                m.slab(IRON, u, -7, -4, 4.5, -217, -140)
                m.slab(IRON, u, -7.5, -4, 23, -183, -174)
                m.lathe(IRON, u, -178.5, [(7, 8), (8.9, 8)], 6, 't', 'Y')
                if j < count:
                    g = u+(half-49)/count
                    m.slab(CUT, g, -5, 1, 30, -85, -53)
                    m.slab(IRON, g, -6.5, -4, 19, -77, -60)
                    m.slab(CUT, g, -9, -4, 27, -82, -76)
    # South edge is interrupted by the 5.2 m stair, entirely outside these returns.
    for left, right in ((-2079, -1061), (-539, 2079)):
        m.frame('Apron', (left+right)/2, -1204)
        width = (right-left)/2
        m.course(CUT, 0, 3, [(-32, width, 8), (-20, width, 13),
                 (-6, width, 13), (-1, width, 6)], 'bt')
        if m.lod != 2:
            count = round(width*2/140)
            for i in range(count):
                u = width*((2*i+1)/count-1)
                m.slab(BLOCK, u, -7, 1, width/count-.8, -66, -33)


def generate(name, lod):
    m = Mason(lod)
    parts = ((westwork, rotunda, belfry, wings) if name == 'Orders' else
             (parapet, retaining_wall))
    for part in parts:
        part(m)
    return m.faces

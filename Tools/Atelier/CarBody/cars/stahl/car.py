"""Design lines of the Stahl Vektor, in source centimetres. side: (x,z), top: (x,y), front and rear: (y,z). y is positive here; assembly mirrors it.
Every line was read from the colour borders of the source sheets. The seams between sheets run on shut lines, lamp borders and crests, so no edge is cut by one."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from draw import AX, inside, soft, spline

A = lambda *q: np.array(q, float)
HALF = -3.0  # closed areas run past the centre line, so their edge never lies on it
AXLES = (148.7, -149.)
RADIUS, ARCH, ARCHZ = 38.5, 43., 40.5  # centre height, half length and height of the wheel openings: the wheel of the game is narrower than the source's
GRID = .9
NARROW = EXACT_SEAM = True
RECT = dict(side=(-254, 10, .5, 1016, 282), top=(-254, 0, .5, 1016, 206), front=(0, 11, .5, 206, 150), rear=(0, 15, .5, 206, 200))


def join(*parts):
    """Chain of lines whose shared end points count once."""
    out = [np.asarray(parts[0], float)]
    for q in parts[1:]:
        q = np.asarray(q, float)
        out.append(q[1:] if np.linalg.norm(q[0] - out[-1][-1]) < 1e-6 else q)
    return np.vstack(out)


def curve(*q):
    return spline(A(*q))


def at(q, x):
    """Point of a line at a given horizontal position. The line must be ordered in x."""
    o = np.argsort(q[:, 0])
    return np.array([x, np.interp(x, q[o, 0], q[o, 1])])


# ---------------------------------------------------------------- seams between sheets
# ST: crest of the front wing from the tip of the headlight, the bonnet shut line, the middle of the pillar, the roof rail, the border of the tailgate
TIP = (187, 82.3)
CORNER = (90, 98.4)
LIDTOP = (-172.6, 137.)
LIDFOOT = (-181, 131)
CREST = join(curve(TIP, (180, 86.6), (170, 89), (160, 90.4), (150, 91.6), (140, 92.9), (130, 94.4), (120, 95.9), (112, 96.9)), curve((112, 96.9), (100, 97.8), CORNER))
ST = join(CREST, curve(CORNER, (87.6, 100.2), (84.4, 102.8), (80, 105.6), (76, 108.2), (70, 112.2), (64, 115.9), (58, 119.4), (52, 122.8), (46, 126), (40, 129.1), (34, 132.1), (28, 134.9), (22, 137.2), (16, 138.8), (8, 140.1), (0, 140.9), (-20, 141.8),
                (-40, 142.1), (-60, 142), (-80, 141.7), (-100, 141.2), (-120, 140.4), (-140, 139.3), (-155, 138.4), (-165, 137.7), LIDTOP), curve(LIDTOP, (-177, 134.2), LIDFOOT),
          curve(LIDFOOT, (-184.5, 128.7), (-192, 123.5), (-200, 117.9), (-208, 112.2), (-215, 107.5), (-218.4, 105.7), (-221.5, 104.6)))
# SF: outer edge of the side intake and of the headlight
SF = join(A((213, 15.5), (212.4, 20.6)), A((212.4, 20.6), (204.6, 30.8)), curve((204.6, 30.8), (207.4, 39.4), (210.4, 48.5), (213, 57)), curve((213, 57), (208, 62.6), (202, 68.4)), curve((202, 68.4), (194.6, 75.2), TIP))
# SR: the shut line down to the tail lamp, out along its top, the corner of the bumper, then the border of the diffuser
SR = join(curve((66.8, 104.6), (66.1, 101.4), (65, 95.4)), curve((65, 95.4), (72, 95.5), (78.6, 95.4)), curve((78.6, 95.4), (80.2, 92.4), (80.8, 88), (80.8, 83), (81.2, 76), (82, 68), (83, 60), (83.5, 53), (83.7, 46.4)), curve((83.7, 46.4), (85.4, 40), (87.4, 32), (89.4, 24.6)))
TF = curve((91.8, 82.2), (88, 81.4), (80, 80.1), (72, 78.9), (64, 77.6), (56, 76.4), (49, 75.4), (44, 74.8), (36, 74.5), (24, 74.6), (12, 74.8), (0, 74.9))
TR = curve((66.8, 104.6), (60, 104), (50, 103.7), (30, 103.5), (0, 103.5))
SEAM = dict(ST=("side", ST), SF=("side", SF), SR=("rear", SR), TF=("front", TF), TR=("rear", TR))
ENDS = dict(TF=("ST", 0), TR=("ST", -1))
SEAM_FIXED = ("TF", "ST")
SEAM_SMOOTH = dict(ST=9, SF=9, SR=7, TF=9, TR=8)


def on_seam(name, axis, value, want):
    """Where a seam passes a height or a width, seen from the other sheet, so that a line goes on in it at the same point."""
    try:
        s = np.load("car/seams.npz")[name]
    except OSError:
        return -222.0
    o = np.argsort(s[:, axis])
    return float(np.interp(value, s[o, axis], s[o, want]))


# ---------------------------------------------------------------- side
def arch(x):
    t = np.linspace(0, np.pi, 45)
    return np.vstack(([x + ARCH, 5], np.c_[x + ARCH * np.cos(t), RADIUS + ARCHZ * np.sin(t)], [x - ARCH, 5]))


OPEN = [arch(x) for x in AXLES]
DTIP, PILLAR = (84, 99.4), -99.5  # front tip of the windows, and where the frame of the rear door meets the roof
UP = curve(DTIP, (80, 102.8), (76, 106), (70, 110.4), (64, 114.2), (58, 117.8), (52, 121.2), (46, 124.4), (40, 127.4), (34, 130.4), (28, 133), (22, 135.2), (16, 136.9), (10, 138.1), (0, 139.2), (-16, 140.1), (-40, 140.5), (-64, 140.4), (-88, 140),
           (-104, 139.4), (-120, 138.5), (-136, 137.3), (-146, 136.2), (-153, 134.6), (-160, 131.8), (-168, 127.2), (-176, 122), (-184, 116), (-190.4, 110.8), (-193.6, 107.6))
UP = np.vstack([UP[UP[:, 0] > PILLAR + .8], [at(UP, PILLAR)], UP[UP[:, 0] < PILLAR - .8]])
BELT = join(A((-193.6, 107.6), (-194, 106.4), (-192.6, 105.5)), curve((-192.6, 105.5), (-184, 105.3), (-160, 105), (-136, 104.6), (-112, 104.1), (-88, 103.6), (-64, 103.1), (-40, 102.5), (-16, 101.9), (4, 101.5), (22, 101.2), (40, 100.8), (58, 100.2), (74, 99.6), DTIP))
DLO = join(UP, BELT)[:-1]
SPLITU = np.vstack([at(UP, -30.5), at(BELT, -22.7)])
SPLIT = curve(tuple(at(BELT, -22.7)), (-20, 95.6), (-17.6, 88.6), (-16, 80), (-15.2, 70), (-15, 58), (-15.2, 46), (-15.7, 36), (-16, 29.3))
FEDGE = curve(DTIP, (85.8, 96.6), (87.6, 93), (89.1, 88.4), (90.2, 82.6), (91, 75.6), (91.6, 67), (92, 57), (92, 47), (91.8, 37), (91.4, 31), (91, 26))
REDGE = join(A(tuple(at(UP, PILLAR)), tuple(at(BELT, -119.6))), curve(tuple(at(BELT, -119.6)), (-122.4, 100.4), (-123.7, 96), (-122.4, 91.2), (-119, 85.4), (-113, 76.8), (-106, 65.4), (-99, 53), (-94.6, 44), (-92, 38.8), (-89.4, 35.4), (-86, 33.1), (-81.6, 31.9), (-76, 31.3)))
DOORB = curve((91, 26), (60, 26.9), (30, 27.9), (-16, 29.3), (-50, 30.4), (-76, 31.3))
_u = lambda xs, d: np.array([at(UP, x) - [0, d] for x in xs])
_b = lambda xs, d: np.array([at(BELT, x) + [0, d] for x in xs])
GF = soft(join(_u((68, 60, 52, 44, 36, 28, 20, 10, 0, -22.4), 3.2), _b((-13.4, 10, 40, 69), 3)), 1.4, True, 3)
GR = soft(join(_u((-37.6, -50, -65, -80, -93.8), 3.2), _b((-110.4, -90, -60, -32.4), 3)), 1.4, True, 3)
GQ = soft(join(_u((-106, -120, -136, -146, -152, -159, -167, -175, -183), 3.6), _b((-186.4, -170, -150, -122.8), 3)), 1.2, True, 3)
LAMPB = 83.  # height where the foot of the tail lamp passes the rear corner
_x = lambda z: on_seam("SR", 2, z, 0)
_y = lambda z: on_seam("SR", 2, z, 1)
TAIL = join(curve((-229, 95.5), (-216, 95.4), (-208, 95.3), (-204, 95)), A((-204, 95), (-202.2, 93.8), (-213.2, 83), (-214.6, 82.4)), curve((-214.6, 82.4), (-218, 82.6), (_x(LAMPB), LAMPB)))
SILL = join(curve((83, 14.9), (79.6, 16.9), (75, 19), (70, 20.6), (62, 21.6), (52, 21.9)), curve((52, 21.9), (20, 22.5), (-20, 23.3), (-60, 24)), curve((-60, 24), (-68, 23.9), (-75, 22.6), (-83, 20), (-88, 18.3), (-92, 17.2)))
WAIST = curve((87, 85), (50, 85.2), (0, 85.6), (-50, 86.4), (-108, 87.4))
BOTTOM = A((-217, 23.4), (-205, 21.2), (-192, 19.4), (-106, 17.2), (-92, 17.2), (-86, 14), (-60, 14), (-30, 14), (0, 14), (30, 14), (60, 14), (77, 14), (83, 14.9), (105.7, 14.9), (191.7, 15.4), (200, 15.5))

# ---------------------------------------------------------------- top
COWL = join(A((108.4, HALF), (108.4, 0)), curve((108.4, 0), (108.1, 12), (107.2, 24), (105.6, 36), (103.4, 47), (100, 57.4), (95.6, 67), (91.6, 72.6), (88.6, 75)))
HOODR = join(COWL, A((88.6, 75), (89.8, 80), (90, 90)))
HOODS = join(curve((112, 82.6), (124, 83.1), (138, 83.3), (152, 83.1), (166, 82.5), (180, 81.2), (190, 79.8), (200, 77.8), (207, 76.1), (211, 75)), A((211, 75), (216, 73.6)))
SIDEW = curve((88.6, 75), (80, 73), (70, 70.4), (60, 67.6), (50, 64.9), (40, 62.2), (29.4, 59.4))
ROOFF = join(curve((29.4, 59.4), (30.8, 50), (32.2, 40), (33.2, 30), (34, 16), (34.3, 0)), A((34.3, 0), (34.3, HALF)))
SCREEN = join(SIDEW, ROOFF)
PANE = join(A((102.6, HALF), (102.6, 0)), soft(join(curve((102.6, 0), (102.2, 14), (100.8, 28), (98.4, 42), (94.6, 55), (90, 64.6), (86, 70.8)), curve((86, 70.8), (74, 68), (60, 64.3), (48, 61), (34.4, 57.4)), curve((34.4, 57.4), (36, 44), (37, 30), (37.8, 14), (38, 0))), 3), A((38, 0), (38, HALF)))
LIDF = join(A((-173.6, HALF), (-173.6, 0)), curve((-173.6, 0), (-173.3, 20), (-172.6, 38), (-172.2, 50), (-172.6, 64)))
LIP = join(A((-200.6, HALF), (-200.6, 0)), curve((-200.6, 0), (-200.4, 18), (-199.8, 32), (-198.6, 42), (-196, 50.4), (-191.6, 55.2), (-186.4, 58), (-181, 60)), A((-181, 60), (-178.6, 60.8)))
GLASSB = join(A((-233.4, HALF), (-233.4, 0)), curve((-233.4, 0), (-232.5, 16), (-230.6, 29), (-228.4, 40), (-226.2, 50), (-223.8, 58.4), (-221, 64)), A((-221, 64), (-216.6, 70)))
RPANE = join(A((-204, HALF), (-204, 0)), soft(join(curve((-204, 0), (-203.8, 18), (-203, 34), (-201.8, 45), (-199, 53), (-194.6, 58.6)), A((-194.6, 58.6), (-214.4, 63.6)), curve((-214.4, 63.6), (-218.4, 59.6), (-222.4, 48), (-224.8, 38), (-227, 28), (-229, 15), (-229.8, 0))), 2.4), A((-229.8, 0), (-229.8, HALF)))

# ---------------------------------------------------------------- front
LENSB = join(curve((92, 68.4), (85, 67.2), (76, 66.2), (70, 65.7), (64, 65.3)), curve((64, 65.3), (57, 68.2), (50.6, 71.1)), A((50.6, 71.1), (47, 73), (44.6, 76.6)))
MOUTH = join(A((HALF, 70.2), (0, 70.2)), soft(A((0, 70.2), (20, 70.2), (39.4, 69.9), (56.6, 59.4), (44.8, 28), (24, 27.9), (0, 27.9)), 3.4, n=6), A((0, 27.9), (HALF, 27.9)))
MOUTHI = join(A((HALF, 68.7), (0, 68.7)), soft(A((0, 68.7), (20, 68.7), (39, 68.4), (54.8, 58.8), (43.7, 29.5), (24, 29.4), (0, 29.4)), 2.8, n=6), A((0, 29.4), (HALF, 29.4)))
INTAKE = join(A((96, 57.1), (91.2, 57)), soft(A((91.2, 57), (72.4, 55.3), (60.6, 32.6), (91, 20.6)), 2.6, n=6), A((91, 20.6), (96, 18.6)))
CHIN = join(A((HALF, 25.6), (0, 25.6)), curve((0, 25.6), (20, 25.5), (36, 25.7), (44, 25.9)), curve((44, 25.9), (52, 24.6), (60, 22.2), (70, 18.9), (77, 16.6), (82, 15.2)))
FBOT = A((80, 15.5), (70, 15.5), (60, 15.5), (50, 15.5), (38, 15.5), (26, 15.5), (13, 15.5), (0, 15.5))

# ---------------------------------------------------------------- rear
BOOTR = join(curve((65, 95.4), (64.3, 90), (63.3, 83.5)), curve((63.3, 83.5), (62.2, 77.6), (60.8, 72), (59, 68), (56.4, 65), (52.6, 62.6), (48, 61.4), (42, 61), (20, 60.8), (0, 60.8)), A((0, 60.8), (HALF, 60.8)))
LAMP = join(curve((65, 95.4), (56, 95.2), (48.6, 94.9), (43, 94.2), (38.4, 92.7), (34, 90.4)), curve((34, 90.4), (38.4, 87.4), (43, 84.6)), curve((43, 84.6), (45.6, 83.9), (50, 83.6), (63.3, 83.5)), curve((63.3, 83.5), (72, 83.3), (_y(LAMPB), LAMPB)))
SHELF = A((HALF, 90.4), (34, 90.4))
DIFF = join(A((HALF, 45.4), (0, 45.4)), curve((0, 45.4), (24, 45.4), (40, 45.5), (45, 45.9), (49, 47), (53, 48.2), (58, 48.8), (66, 48.8), (74, 48.5), (79, 48), (81.6, 47.3), (83.6, 46.4), (85.2, 45.4)))
REFL = A((79.8, 44.6), (77.4, 44.6), (82.4, 26), (85, 26))
RBOT = A((84, 22.4), (76, 21), (64, 20.4), (50, 20), (34, 20), (17, 20), (0, 20))
LEDGE = [A((HALF, 57.6), (0, 57.6), (40, 57.6), (60, 57.9), (80, 58.4)), A((56, 67.4), (0, 67.2), (HALF, 67.2)), A((61.8, 67.6), (79, 67.8))]

CRE = {k: [A((-8, -8), (-7, -8))] for k in RECT}
GUIDES = [(WAIST + [0, d], 7) for d in (-2.2, 2.2)]
LINES = dict(side=[(q, 5) for q in OPEN] + [(SPLITU, 6), (SPLIT, 6), (FEDGE, 6), (REDGE, 6), (DOORB, 9), (TAIL, 6), (SILL, 6)] + GUIDES,
             top=[(HOODR, 7), (HOODS, 7), (SIDEW, 7), (ROOFF, 7), (PANE, 7), (LIDF, 7), (LIP, 5), (GLASSB, 6), (RPANE, 7)],
             front=[(MOUTH, 5), (MOUTHI, 5), (LENSB, 5), (INTAKE, 5), (CHIN, 5)],
             rear=[(BOOTR, 5), (LAMP, 5), (SHELF, 7), (DIFF, 5)] + [(q, 8) for q in LEDGE] + [(A((64, 40.6), (44, 40.6), (22, 40.6), (0, 40.6)), 8)])
LOOPS = dict(side=[(DLO, 6), (GF, 6), (GR, 6), (GQ, 5)], top=[], front=[], rear=[(REFL, 6)])
CUT = dict(side=[FEDGE, SPLIT, REDGE, DOORB, ST[(ST[:, 0] > 89) & (ST[:, 0] < 113)], ST[ST[:, 0] < -172]], top=[HOODR, HOODS, LIDF], front=[TF], rear=[BOOTR])


def shut(lod):
    return [FEDGE, SPLIT, SPLITU, REDGE, DOORB, DLO, HOODR, HOODS, LIDF, BOOTR, LAMP, SHELF] + OPEN * (lod < 2)


def outline(S, sheet):
    h, v, *_ = AX[sheet]
    q = lambda k: S[k][:, [h, v]]
    if sheet == "side":
        return np.vstack([q("SF"), q("ST")[1:], q("SR")[1:], BOTTOM])
    if sheet == "top":
        return np.vstack([q("ST")[::-1], q("TF")[1:], q("TR")[::-1][:-1]])
    if sheet == "front":
        return np.vstack([q("SF")[::-1], FBOT, q("TF")[::-1][:-1]])
    return np.vstack([q("SR"), RBOT, q("TR")[::-1][:-1]])


# slots: 0 paint, 1 trim, 2 smoked lens, 3 mesh black, 4 chrome, 5 ruby, 6 window
def classify(sheet, P, O):
    """Region, slot and part per point. Regions are smooth surfaces; a slot is only a colour on them. Parts: body front rear hood boot."""
    r, slot, part = np.zeros((3, len(P)), int)
    I = lambda *q: inside(P, np.vstack(q))

    def area(mask, region, colour):
        r[mask] = region
        slot[mask] = colour

    if sheet == "side":
        x, z = P.T
        doors = I(FEDGE, DOORB[1:], REDGE[::-1][1:], UP[UP[:, 0] > PILLAR][::-1])
        line = join(SPLITU, SPLIT)
        front = x > np.interp(z, line[::-1, 1], line[::-1, 0])
        part[doors & front] = 1
        part[doors & ~front] = 2
        area(I(DLO), 1, 1)
        for q in (GF, GR, GQ):
            slot[I(q)] = 6
        slot[I(TAIL, [[-260, LAMPB], [-260, 95.5]])] = 5
        area(I(SILL, [[-92, 5], [83, 5]]), 2, 1)
        opened = np.logical_or.reduce([I(q) for q in OPEN])
        r[~I(O) | opened] = -1
        return r, slot, part
    if sheet == "top":
        hood = I(HOODR, [[112, 90]], HOODS, [[240, 74], [260, 60], [260, HALF]])
        lid = I(LIDF, [[-260, 80], [-260, HALF]])
        area(hood, 1, 0)
        part[hood] = 3
        area(I(COWL, SCREEN), 2, 1)
        area(lid, 4, 0)
        part[lid] = 4
        area(I(LIP, [[-216.6, 74]], GLASSB[::-1]), 5, 1)
        area(I(GLASSB, [[-260, 70], [-260, HALF]]), 6, 0)
        slot[I(PANE)] = slot[I(RPANE)] = 6
    elif sheet == "front":
        slot[I(LENSB, [(44.6, 90), (96, 90), (96, 68.4)])] = 2  # flush with the bumper: the depth of the lamp is made later
        slot[I(MOUTH)] = 1
        area(I(MOUTHI), 2, 3)
        area(I(INTAKE), 3, 3)
        area(I(CHIN, [(82, 5), (HALF, 5)]), 5, 3)
    else:
        lid = I(BOOTR, [(HALF, 115), (70, 115), (66.9, 104.7), (66.2, 101.4)])
        area(lid, 1, 0)
        area(lid & (P[:, 1] < 90.4), 2, 0)
        area(I(LAMP, [(95, LAMPB), (95, 95.5)]), 3, 5)
        area(I(DIFF, [(95, 45.4), (95, 10), (HALF, 10)]), 4, 1)
        slot[I(REFL)] = 5
        part[lid] = 4
    r[~I(O)] = -1
    return r, slot, part


NOSE = [0, 18, 30, 42, 54, 60, 66, 72, 78, 84, 90, 96], [244.6, 243.7, 242.3, 240.8, 238.5, 235, 229.6, 223.8, 218.4, 213.4, 208.6, 203]  # the bumper seen from above: y, x
VENT = [60, 66, 72, 78, 84, 90, 97], [226, 220.6, 216, 212.6, 209, 204.6, 200]  # floor of the side intakes
TAILY = [0, 12, 24, 36, 45, 56, 62, 70, 78, 84, 90], [249.4, 249.2, 248.8, 248, 246.9, 244.8, 243.4, 241.2, 237.6, 234, 226.4]  # upper lip of the diffuser
LAM = dict(side={0: 700, 1: 3000, 2: 3000}, top={0: 500, 1: 1200, 2: 9000, 4: 600, 5: 9000, 6: 200},
           front={0: 150, 2: 200, 3: 200, 5: 200}, rear={0: 700, 1: 250, 2: 250, 3: 900, 4: 200})


def fair(x, table):
    """Smooth curve through a table: straight pieces showed as facets."""
    return PchipInterpolator(*table)(np.clip(x, table[0][0], table[0][-1]))


def diffuser(y, z):
    """Rear depth of the diffuser: a lip, then it runs in under the car. Its corners stay out."""
    run = np.interp(z, [20, 24, 27, 30, 33, 36, 40.6, 48.8], [27, 21.5, 17.6, 13.4, 9.1, 5, 0, 0])
    return fair(y, TAILY) - run * np.interp(y, [62, 76], [1, .36])


def wall(sheet, up, down, slot):
    """Colour of the step between two regions."""
    if sheet == "front" or (sheet == "top" and up == 4):
        return 1
    return 0 if slot == 0 else 1


def seam_ok(k, P):
    return np.ones(len(P), bool)


def seam_depth(k, P, y):
    """Corners are drawn where the source ends right on them."""
    if k == "SF":
        return np.interp(P[:, 1], [15.5, 20.6, 30.8, 39.4, 48.5, 57, 68.4, 75.2, 82.3], [91.6, 91.2, 96.6, 95.2, 93.2, 91.4, 92, 92.3, 92.14])
    if k == "ST":
        q = np.interp(-P[:, 0], [172.6, 177, 181, 184.5, 192, 200, 208, 215, 218.4, 221.5], [57.2, 58.6, 60, 60.8, 62.8, 65, 67, 68, 67.8, 66.8])
        return np.where(P[:, 0] < -172.6, q, y)
    if k == "SR":
        z = P[:, 1]  # one even bend where the bumper steps out, not the kink of the source
        q = np.interp(z, [24.6, 32, 40, 46.4, 53, 58, 62, 66, 70, 75, 80], [219, 224.6, 230.4, 235.4, 232.8, 230.9, 228.7, 226.5, 224.8, 223.7, 223.2])
        q = np.where(z < 80, q, y)
        # over the lamp the line runs level round the corner: the depth follows the width there
        w = np.interp(P[:, 0], [65, 66.1, 68.1, 69.6, 71.6, 73, 75, 76.5, 78.5], [229.6, 229.4, 228.4, 227.6, 226.4, 225.3, 223.8, 222.8, 221.9])
        return np.where((z > 94.9) & (z < 96) & (P[:, 0] > 65.5), w, q)
    return y


def valid(k, X, Z, d, R):
    """Pixels of the sheet that really show the skin."""
    w = np.ones(X.shape, bool)
    if k == "side":
        w &= (d > 52) & (d < 105) & ~((X > 36) & (X < 78) & (Z > 94) & (Z < 118))
        for a, b in ((-1.6, 86.4), (-99.6, 88.8)):  # handles
            w &= ~((abs(X - a) < 16.5) & (abs(Z - b) < 6))
        for a in AXLES:
            w &= np.hypot((X - a) * ARCHZ / ARCH, Z - RADIUS) > ARCHZ + 1.6
        w &= ~((R == 0) & (Z < 90) & (d < 78) & (X > -210))
    if k == "top":
        w &= (d > 70) & ~((X < -145) & (X > -172) & (Z < 9)) & ~((R == 0) & (X < 22) & (X > -173.5) & (Z > 44) & (Z < 55)) & ~((R == 0) & (X > 36) & (X < 72) & (d < 112))
    if k == "front":
        w &= d > 180
    if k == "rear":
        w &= (d > 165) & ~((R == 2) & (X < 32) & (Z > 69.5) & (Z < 86.5))
    return w


def shelf(X, Z, R, Y, deep=6.):
    """The bumper stands some 8 cm behind the foot of the tailgate. Its top edge rounds in to the shut line, so both panels meet there with true normals."""
    from scipy.spatial import cKDTree
    q = BOOTR[(BOOTR[:, 0] <= 62) & (BOOTR[:, 1] < 78)]
    q = np.vstack([np.linspace(a, b, 12, False) for a, b in zip(q, q[1:])])
    q = q[q[:, 0] >= 0]
    t = np.gradient(q, axis=0)
    out = np.stack([t[:, 1], -t[:, 0]], 1)
    out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-9
    out *= np.where(out[:, 1:] > 0, -1, 1)  # down and away from the lid
    ok = np.isfinite(Y)
    grid, value, label = np.stack([X[ok], Z[ok]], 1), Y[ok], R[ok]
    near = lambda p, r: value[label == r][cKDTree(grid[label == r]).query(p)[1]]
    step = near(q + out * 1.2, 0) - near(q - out * 1.2, 2)
    step = np.clip(np.convolve(np.pad(step, 12, mode="edge"), np.ones(25) / 25, "valid"), 0, None)
    d, i = cKDTree(q).query(np.stack([X.ravel(), Z.ravel()], 1))
    d, i = d.reshape(X.shape), i.reshape(X.shape)
    return np.where(R == 0, Y - step[i] * np.clip(1 - d / deep, 0, 1) ** 2, Y)


def settle(k, X, Z, R, Y):
    if k == "front":  # the source shows bars and floors at many depths: the floors are drawn
        nose = fair(X, NOSE)
        Y = np.where(R == 2, nose - 7.4 + .04 * (Z - 30), Y)
        Y = np.where(R == 3, fair(X, VENT) + .03 * (45 - Z), Y)
        Y = np.where(R == 5, nose - 6.5, Y)
    if k == "rear":
        Y = np.where(R == 4, diffuser(X, Z), Y)
        Y = shelf(X, Z, R, Y)
    if k == "side":  # the flares end in an upright lip over the wheel, which the smoothing would carry on outwards
        Y = np.where((R == 0) & (Y > 90), 103.6 - .7 * np.log1p(np.exp(np.clip((103.6 - Y) / .7, -60, 60))), Y)
        Y = np.where(R == 2, 90. - .1 * (22 - Z), Y)
    return Y

"""Design lines of the Karsen Scout, in source centimetres. side: (x,z), top: (x,y), front and rear: (y,z). y is positive here; assembly mirrors it.
Every line was read from the colour borders of the source sheets. The seams between sheets run on real shut lines, so no lamp or grille edge is cut by one."""
import numpy as np
from draw import AX, inside, soft, spline

A = lambda *q: np.array(q, float)
HALF = -3.0  # closed areas run past the centre line, so their edge never lies on it
AXLES = (141.1, -126.3)
RADIUS, ARCH = 34.0, 38.0
GRID = .9
NARROW = EXACT_SEAM = True
RECT = dict(side=(-240, 14, .5, 960, 282), top=(-240, 0, .5, 960, 194), front=(0, 14, .5, 194, 150), rear=(0, 20, .5, 190, 190))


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
# ST: bonnet shut line from the tip of the headlight, its rear end, the middle of the pillar, the roof rail and the shoulder of the boot
TIP = (177, 81.4)
ST = join(curve(TIP, (170, 83.3), (160, 85.1), (150, 86.4), (140, 87.4), (120, 88.8), (108, 89.4), (98.5, 89.8)),
          curve((98.5, 89.8), (95.6, 95), (91.8, 100.6), (86, 105.8), (80, 110.2), (70, 117), (60, 123.2), (50, 129), (40, 134.2), (30, 138.4), (18, 142.3), (0, 145.2), (-20, 146.6), (-40, 146.8), (-70, 145.6),
                (-90, 142.6), (-110, 137), (-130, 129), (-150, 120.4), (-170, 112.6), (-190, 108), (-203, 106.6), (-211, 106.1), (-217.4, 106)))
# SF: outer edge of the lower intake and of the headlight
SF = join(curve((190.2, 20.4), (189.2, 25), (189.4, 31.3)), curve((189.4, 31.3), (194.4, 42.2), (199, 52.6)), curve((199, 52.6), (194.4, 60), (188.2, 68.7)), curve((188.2, 68.7), (182.8, 74.8), TIP))
# SR: the boot shut line down to the lamp, out along the top of the lamp, then the corner of the bumper
SR = join(curve((67.6, 106), (67.1, 102), (66, 98)), curve((66, 98), (71, 98.3), (76, 98.2)), curve((76, 98.2), (77.8, 95), (78.8, 91), (79, 86), (78.4, 80), (78, 74), (78.2, 66), (78.4, 58), (78.4, 50), (79, 44), (80, 38), (80.6, 32), (80.8, 27.4)))
TF = curve((86.6, 81.4), (78, 80.5), (66, 79), (54, 77.5), (46.5, 76.6), (36, 76.3), (24, 76.2), (17, 75.8), (11, 74.8), (6, 74.3), (0, 74.2))
TR = curve((67.6, 106), (62.6, 107.8), (56, 108.6), (40, 109), (20, 109.2), (0, 109.3))
SEAM = dict(ST=("side", ST), SF=("side", SF), SR=("rear", SR), TF=("front", TF), TR=("rear", TR))
ENDS = dict(TF=("ST", 0), TR=("ST", -1))
SEAM_FIXED = ("TF", "ST")
SEAM_SMOOTH = dict(ST=9, SF=9, SR=7, TF=9, TR=8)


def on_seam(name, axis, value, want):
    """Where a seam passes a height or a width, seen from the other sheet, so that a line goes on in it at the same point."""
    try:
        s = np.load("car/seams.npz")[name]
    except OSError:
        return -213.0
    o = np.argsort(s[:, axis])
    return float(np.interp(value, s[o, axis], s[o, want]))


# ---------------------------------------------------------------- side
def arch(x):
    t = np.linspace(0, np.pi, 45)
    return np.vstack(([x + ARCH, 5], np.c_[x + ARCH * np.cos(t), RADIUS + ARCH * np.sin(t)], [x - ARCH, 5]))


OPEN = [arch(x) for x in AXLES]
UP = curve((88.8, 100.8), (77, 109.9), (68, 116), (59, 121.9), (50, 127.2), (41, 131.8), (32, 135.7), (23, 138.7), (14, 140.8), (5, 142.1), (-8, 143.3), (-22, 144), (-40, 144), (-58, 143), (-76, 141), (-94, 136.6), (-103, 133), (-112, 128.4), (-121, 122.4), (-127, 117.6))
BELT = join(curve((-127, 117.6), (-121, 115.1), (-112, 110.7), (-103, 106.6), (-97, 105)), curve((-97, 105), (-85, 104.1), (-60, 103), (-30, 101.8), (0, 100.5), (23, 99.6), (45, 99), (68, 99.2), (88.8, 100.8))[1:])
DLO = join(UP, BELT)[:-1]
SPLITU = np.vstack([at(UP, -23.4), at(BELT, -16.2)])
SPLIT = join(curve(tuple(at(BELT, -16.2)), (-14, 94), (-12.3, 86), (-11, 78), (-10.4, 69), (-10.3, 58), (-10.4, 49), (-9.8, 41.5)), curve((-9.8, 41.5), (-11, 36.4), (-13.2, 30.4)))
FEDGE = curve((88.8, 100.8), (91.8, 94.8), (93.4, 89.6), (93.8, 80), (93.7, 68), (93, 54), (92.1, 42), (91.2, 34.6), (89, 29.3))
REDGE = curve((-127, 117.6), (-127.8, 113.8), (-126.6, 109), (-123.4, 103.4), (-117, 94.6), (-109, 84), (-100, 72.4), (-92, 61.2), (-85.2, 50), (-81.6, 42.6), (-77.6, 36.8), (-72.4, 33), (-65, 31.3))
DOORB = curve((89, 29.3), (40, 29.8), (-13.2, 30.4), (-40, 30.6), (-65, 31.3))
_u = lambda xs, d: np.array([at(UP, x) - [0, d] for x in xs])
_b = lambda xs, d: np.array([at(BELT, x) + [0, d] for x in xs])
GF = soft(join(_u((74, 66, 58, 50, 40, 30, 20, 10, 0, -14.6), 3.2), _b((-5.4, 20, 45, 74), 3)), 1.4, True, 3)
GR = soft(join(_u((-31.4, -45, -60, -75, -88.6), 3.2), _b((-83.4, -60, -27), 3)), 1.4, True, 3)
GQ = soft(join(_u((-94.2, -102, -110, -117), 3.4), A((-119.4, 118.8)), _b((-112, -104, -96, -89.2), 3)), 1.2, True, 3)
LAMPB, REFT, REFB = 80.6, 49.1, 45.3  # heights where the lamp and the reflector pass the rear corner
_x = lambda z: on_seam("SR", 2, z, 0)
_y = lambda z: on_seam("SR", 2, z, 1)
TAIL = join(curve((-212.6, 98.2), (-205, 98.4), (-196, 98.2), (-187, 97.5), (-182, 95.6)), A((-182, 95.6), (-196, 79.4)), curve((-196, 79.4), (-203, 80), (_x(LAMPB), LAMPB)))
REFS = soft(A((_x(REFT), REFT), (-207.6, 48.6), (-209.6, 45), (_x(REFB), REFB)), .8)
C_BELT = curve((86, 90.6), (50, 92.4), (0, 94.4), (-50, 96.4), (-100, 98), (-150, 98.6), (-176, 98.2))
BOTTOM = A((-196, 28.3), (-180, 26.5), (-164.6, 24.6), (-158, 24), (-94, 21.5), (-88, 21.5), (-60, 21.5), (-30, 21.5), (0, 21.5), (30, 21.5), (60, 21.5), (90, 21.4), (103.4, 21.4), (110, 20), (172, 20), (179.4, 20.2))

# ---------------------------------------------------------------- top
COWL = join(A((122.1, HALF), (122.1, 0)), curve((122.1, 0), (121.8, 14), (120.8, 26), (118.4, 41), (114.6, 55), (110.6, 64.8), (104.4, 72), (97.6, 78.6)))
HOODR = join(COWL, A((97.6, 78.6), (98.4, 84), (98.5, 95)))
SIDEW = curve((97.6, 78.6), (81.2, 75.8), (69.5, 73.2), (49, 66.6), (34.4, 61.8))
ROOFF = join(curve((34.4, 61.8), (36, 56), (38, 48), (39.7, 40), (41, 32), (42, 24), (42.7, 16), (43, 0)), A((43, 0), (43, HALF)))
SCREEN = join(SIDEW, ROOFF)
BASE = join(A((109.6, HALF), (109.6, 0)), curve((109.6, 0), (109, 16), (107.4, 31), (104.6, 46), (100.6, 60), (95.4, 73.4), (94.6, 78.1)))
PANE = join(A((106.6, HALF), (106.6, 0)), soft(join(curve((106.6, 0), (106, 16), (104.4, 30), (101.6, 45), (97.6, 58), (92.6, 71.6)), curve((92.6, 71.6), (80, 69.8), (68, 67), (50, 61.2), (40.4, 58)), curve((40.4, 58), (42.6, 47), (44.6, 32), (46, 16), (46.2, 0))), 3), A((46.2, 0), (46.2, HALF)))
REARF = join(A((-119, HALF), (-119, 0)), curve((-119, 0), (-118.8, 16), (-117.5, 32), (-115.3, 48), (-112.8, 58.2)))
REARS = curve((-112.8, 58.2), (-130, 60.4), (-155, 63.8), (-170, 65.4), (-185.2, 66.8))
REARB = join(curve((-185.2, 66.8), (-189.3, 56), (-191.3, 48), (-192.8, 40), (-194.5, 24), (-195.5, 8), (-195.8, 0)), A((-195.8, 0), (-195.8, HALF)))
RPANE = join(A((-123, HALF), (-123, 0)), soft(join(curve((-123, 0), (-122.8, 16), (-121.6, 32), (-118.6, 53.6)), curve((-118.6, 53.6), (-140, 56.8), (-160, 59.6), (-180.6, 62)), curve((-180.6, 62), (-186, 50), (-188.8, 40), (-191, 24), (-192.2, 0))), 3), A((-192.2, 0), (-192.2, HALF)))
BOOTS = curve((-185.2, 66.8), (-200, 67.2), (-210, 67.5), (-217.4, 67.6))

# ---------------------------------------------------------------- front
CHROME = join(A((46.5, 76.6), (55.6, 67.2)), curve((55.6, 67.2), (53.4, 62.6), (50.2, 57.8), (46.6, 54.2), (42, 52.4), (36, 51.7), (24, 51.4), (0, 51.2)), A((0, 51.2), (HALF, 51.2)))
MOUTH = join(A((HALF, 71.8), (0, 71.8)), curve((0, 71.8), (8, 72), (14, 72.8), (22, 73.6), (34, 73.9), (43.6, 73.9)), curve((43.6, 73.9), (47.4, 71.2), (50.6, 67.6)), curve((50.6, 67.6), (48.4, 62.2), (45.4, 57.2), (42, 55), (36, 54), (24, 53.5), (0, 53.2)), A((0, 53.2), (HALF, 53.2)))
WEDGE = curve((60.4, 66.9), (56.6, 62.2), (52.8, 56.6), (48.6, 53), (42, 52.4))
LENSB = join(A((46.5, 76.6), (55.6, 67.2)), curve((55.6, 67.2), (60.4, 66.9), (72, 67.7), (80, 68.1), (93, 68.9)))
LENS_S = A((55.6, 67.2), (60.4, 66.9))
INTAKE = join(A((HALF, 41.4), (0, 41.4)), curve((0, 41.4), (30, 41.5), (48, 41.9), (57.6, 42.4)), curve((57.6, 42.4), (61, 44.8), (65, 48), (70, 49.5), (78, 51), (92, 53.2)))
CHIN = join(curve((95, 31.6), (87, 31), (80, 30), (72, 29), (62, 27.9), (50, 27.4), (30, 27), (0, 26.9)), A((0, 26.9), (HALF, 26.9)))
FBOT = A((80, 20.3), (72, 20.7), (65, 21.1), (59, 23.4), (53, 24.6), (44, 24.9), (30, 24.7), (15, 24.5), (0, 24.4))

# ---------------------------------------------------------------- rear
BOOTR = join(curve((66, 98), (63.6, 90), (61.2, 80.9)), curve((61.2, 80.9), (59.6, 75.4), (57.4, 70.8), (54, 67.6), (49.4, 66.2), (42, 65.8), (20, 65.6), (0, 65.5)), A((0, 65.5), (HALF, 65.5)))
LAMP = join(curve((66, 98), (56, 96.9), (47, 95.9), (43, 94.8), (39.2, 93)), curve((39.2, 93), (45, 89.4), (52, 85.4), (58, 82.4), (61.2, 80.9)), curve((61.2, 80.9), (68, 80.9), (74, 80.8), (_y(LAMPB), LAMPB)))
SHELF = A((HALF, 93), (39.2, 93))
REFR = soft(A((_y(REFT), REFT), (56, 49.4), (59.4, 46), (_y(REFB), REFB)), .8)
DIFF = join(A((HALF, 43.2), (0, 43.2)), curve((0, 43.2), (30, 43.1), (50, 42.9), (60, 42.6), (66, 42.1), (70, 40.8), (73, 38), (74.4, 34.4), (75.4, 29.6)))
RBOT = A((75.4, 29.6), (74.6, 25.6), (66, 25.4), (50, 25.4), (34, 25.4), (17, 25.4), (0, 25.4))

CRE = dict(side=[C_BELT], top=[A((-8, -8), (-7, -8))], front=[A((-8, -8), (-7, -8))], rear=[A((-8, -8), (-7, -8))])
GUIDES = [(C_BELT + [0, d], 7) for d in (-1.8, 1.8)]
LINES = dict(side=[(q, 5) for q in OPEN] + [(SPLITU, 6), (SPLIT, 6), (FEDGE, 6), (REDGE, 6), (DOORB, 9), (TAIL, 6), (REFS, 5)] + GUIDES,
             top=[(HOODR, 7), (SIDEW, 7), (ROOFF, 7), (BASE, 7), (PANE, 7), (REARF, 7), (REARS, 7), (REARB, 7), (RPANE, 7), (BOOTS, 7)],
             front=[(CHROME, 5), (MOUTH, 5), (WEDGE, 5), (LENSB[1:], 6), (INTAKE, 6), (CHIN, 6)],
             rear=[(BOOTR, 5), (LAMP, 5), (SHELF, 7), (REFR, 5), (DIFF, 5)])
LOOPS = dict(side=[(DLO, 6), (GF, 6), (GR, 6), (GQ, 5)], top=[], front=[], rear=[])
CUT = dict(side=[FEDGE, SPLIT, REDGE, DOORB, ST[ST[:, 0] > 98]], top=[HOODR, REARF, REARS, BOOTS], front=[TF], rear=[BOOTR])


def shut(lod):
    return [FEDGE, SPLIT, SPLITU, REDGE, DOORB, DLO, HOODR, REARF, REARS, BOOTS, BOOTR, LAMP, SHELF] + OPEN * (lod < 2)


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
        doors = I(FEDGE, DOORB[1:], REDGE[::-1][1:], UP[::-1][1:])
        line = join(SPLITU, SPLIT)
        front = x > np.interp(z, line[::-1, 1], line[::-1, 0])
        part[doors & front] = 1
        part[doors & ~front] = 2
        area(I(DLO), 1, 1)
        for q in (GF, GR, GQ):
            slot[I(q)] = 6
        slot[I(TAIL, [[-250, LAMPB], [-250, 98.2]])] = 5  # flush with the wing: a surface of its own left a step on the corner of the car
        slot[I(REFS, [[-250, REFB], [-250, REFT]])] = 5
        opened = np.logical_or.reduce([I(q) for q in OPEN])
        r[~I(O) | opened] = -1
        return r, slot, part
    if sheet == "top":
        hood = I(HOODR, [[240, 95], [240, HALF]])
        lid = I(REARF, REARS, BOOTS, [[-250, 67.6], [-250, HALF]])
        area(hood, 1, 0)
        part[hood] = 3
        area(lid, 4, 0)
        part[lid] = 4
        glass = I(COWL, SCREEN)
        area(glass, 2, 1)
        area(glass & (P[:, 0] > np.interp(P[:, 1], BASE[:, 1], BASE[:, 0])), 3, 1)
        area(I(REARF, REARS, REARB), 5, 1)
        slot[I(PANE)] = slot[I(RPANE)] = 6
    elif sheet == "front":
        above = [(HALF, 90), (46.5, 90)]
        area(I(CHROME, above), 1, 4)
        area(I(MOUTH), 2, 3)
        area(I(WEDGE, CHROME[(CHROME[:, 0] >= 42) & (CHROME[:, 1] < 67.3)][::-1]), 3, 3)
        area(I(LENSB, [(93, 90), (46.5, 90)]), 4, 2)
        area(I(INTAKE, CHIN), 5, 3)
    else:
        lid = I(BOOTR, [(HALF, 115), (69, 115), (69, 98.3)])
        area(lid, 1, 0)
        area(lid & (P[:, 1] < 93), 2, 0)
        area(I(LAMP, [(95, LAMPB), (95, 98.4)]), 3, 5)
        slot[I(REFR, [(95, REFB), (95, REFT)])] = 5
        area(I(DIFF, [(75, 10), (HALF, 10)]), 4, 1)
        part[lid] = 4
    r[~I(O)] = -1
    return r, slot, part


NOSE = [0, 16, 32, 44, 52, 60, 68, 76, 84, 92], [231, 230.4, 228.6, 226.2, 223.4, 219.4, 214.6, 208.8, 202, 191]  # the bumper seen from above: y, x
LAM = dict(side={0: 300, 1: 3000, 2: 250}, top={0: 500, 1: 1200, 2: 9000, 3: 300, 4: 300, 5: 9000},
           front={0: 150, 1: 100, 2: 200, 3: 60, 4: 200, 5: 200}, rear={0: 200, 1: 250, 2: 250, 3: 200, 4: 200})


def wall(sheet, up, down, slot):
    """Colour of the step between two regions."""
    if sheet == "front":
        return 4 if slot == 4 else 1
    return 0 if slot == 0 else 1


def seam_ok(k, P):
    return np.ones(len(P), bool)


def seam_depth(k, P, y):
    """The nose corner is drawn: chrome, lamp and grille of the source end right on it."""
    if k == "SF":
        return np.interp(P[:, 1], [20.4, 26, 31.3, 42.2, 52.6, 60, 68.7, 74.8, 81.4], [87.4, 89.6, 90.7, 89.8, 87.2, 88, 88.7, 88, 86.6])
    if k == "TR":  # lip of the boot, measured at 108.5 cm: the pixels on the edge itself fall off it
        return np.interp(P[:, 0], [0, 12, 24, 36, 48, 54, 60, 67.6], [226.4, 226.2, 225.6, 224.3, 222.3, 220.9, 219.3, 217.4])
    if k == "ST":  # it ends on the corner of the boot
        return np.where(P[:, 0] < -196, np.interp(-P[:, 0], [196, 203, 211, 217.4], [np.interp(196, -P[:, 0], y), 73.4, 71, 67.6]), y)
    if k == "SR":
        up = P[:, 1] > 97.9
        return np.where(up, np.where(P[:, 0] < 67.7, np.where(P[:, 1] > 98.4, 217.4, 218), 0) + (P[:, 0] >= 67.7) * np.interp(P[:, 0], [66, 70, 73, 76], [218, 217, 215, 212.6]), y)
    return y


def valid(k, X, Z, d, R):
    """Pixels of the sheet that really show the skin."""
    w = np.ones(X.shape, bool)
    if k == "side":
        w &= (d > 48) & (d < 97) & ~((X > 41) & (X < 84) & (Z > 96) & (Z < 118))
        for a, b in ((3, 85.6), (-94, 88.6)):  # handles
            w &= ~((abs(X - a) < 15.5) & (abs(Z - b) < 5))
        for a in AXLES:
            w &= np.hypot(X - a, Z - RADIUS) > ARCH + 1.4
        w &= ~((R == 0) & (Z < 90) & (d < 80) & (X > -200))
    if k == "top":
        w &= (d > 70) & ~((X < -90) & (X > -122) & (Z < 9) & (R == 0)) & ~((R == 0) & (X > 40) & (X < 86) & (d < 110))
    if k == "front":
        w &= (d > 170) & ~((X < 32) & (Z > 35) & (Z < 52))
    if k == "rear":
        w &= (d > 165) & ~((R == 4) & (d < 205)) & ~((X < 31) & (Z > 75) & (Z < 92.6)) & ~((R == 2) & (X < 7))
    return w


def settle(k, X, Z, R, Y):
    if k == "front":  # the source shows slats and lamps at many depths: the floor behind them is drawn
        nose = np.interp(X, *NOSE)
        Y = np.where(R == 2, nose - 4.4 - .1 * np.maximum(Z - 60, 0), Y)
        Y = np.where(R == 5, nose - 5 - .05 * np.maximum(Z - 30, 0), Y)
    return Y

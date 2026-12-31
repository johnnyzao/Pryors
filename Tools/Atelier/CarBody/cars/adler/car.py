"""Design lines of the Adler Blitz, in source centimetres. side: (x,z), top: (x,y), front and rear: (y,z). y is positive here; assembly mirrors it.
Every line was read from the colour borders of the source sheets. The seams between sheets run on the bonnet and boot shut lines, down the outer edge of the
bumper vents and across each lamp where the skin turns from one sheet to the other."""
import numpy as np
from draw import AX, inside, soft, spline

A = lambda *q: np.array(q, float)
HALF = -3.0  # closed areas run past the centre line, so their edge never lies on it
AXLES = (153.9, -135.6)
RADIUS, ARCH = 35.0, 38.5
GRID = .9
NARROW = EXACT_SEAM = True
RECT = dict(side=(-240, 14, .5, 960, 280), top=(-240, 0, .5, 960, 202), front=(0, 14, .5, 200, 150), rear=(0, 22, .5, 194, 186))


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
# ST: bonnet shut line from the headlight, the middle of the pillar, the roof rail and the shut line of the boot lid
TIP, LID, TAILUP = (201, 79.9), (-179, 110.7), (-214.3, 104.7)
ST = join(curve(TIP, (194, 82.7), (187, 85.3), (180, 87.4), (170, 89.7), (160, 91.4), (150, 92.9), (140, 94.2), (130, 95.3), (120, 96.4), (110, 97.5), (98, 98.8), (87, 100.1)),
          curve((87, 100.1), (82, 100.2), (77.6, 101), (74, 103.4), (68, 107.9), (60, 113.8), (50, 120.9), (40, 127.2), (30, 132.8), (20, 137.2), (10, 140.2), (0, 142.1), (-20, 143.8), (-40, 144.1), (-60, 143.5),
                (-80, 141.9), (-100, 138.8), (-120, 133.4), (-140, 126.4), (-160, 117.9), (-171, 113.2), LID),
          curve(LID, (-188, 108.8), (-200, 107.1), (-208, 105.8), TAILUP))
# SF: outer edge of the vent in the bumper, then across the headlight where the nose turns into the wing
LENSZ = 63.8
SF = join(curve((206.4, 17.8), (207.5, 22), (208.5, 26.8)), curve((208.5, 26.8), (210, 34), (211.4, 43), (212.8, 50)), curve((212.8, 50), (212.2, 56), (209.7, LENSZ), (208.2, 68), (207.4, 72), (205.4, 76), TIP))
# SR: the boot shut line down to the lamp, out along the top of the lamp, down where red meets smoke, then the corner of the bumper outside the reflector and the slit
LAMPB = 80.2
SR = join(curve((66.6, 104.7), (66.4, 102), (65.6, 97.6), (64.6, 93.9)), curve((64.6, 93.9), (72, 94.7), (79, 95.3)), curve((79, 95.3), (78.6, 92), (77.7, 88), (77.4, 84), (78, LAMPB)),
          curve((78, LAMPB), (80.6, 76), (83, 72), (84.4, 68), (85.6, 64), (87.2, 58), (88.5, 52), (88.7, 44), (88.1, 36), (86.7, 30.6), (85, 27.4)))
TF = join(curve((80.7, 79.9), (70, 78.2), (60, 76.4), (51.6, 74.8), (49.8, 74.2)), curve((49.8, 74.2), (46, 76.3), (42, 77.9), (37, 78.8), (25, 79), (13, 78.7), (7, 78), (3, 77.2), (0, 77)))
TR = curve((66.6, 104.7), (62, 105.5), (54, 106.4), (46, 107.1), (36, 107.7), (20, 108.1), (0, 108.2))
SEAM = dict(ST=("side", ST), SF=("side", SF), SR=("rear", SR), TF=("front", TF), TR=("rear", TR))
ENDS = dict(TF=("ST", 0), TR=("ST", -1))
SEAM_FIXED = ("TF", "ST")
SEAM_SMOOTH = dict(ST=9, SF=9, SR=7, TF=9, TR=8)


def seam_points(name):
    try:
        return np.load("car/seams.npz")[name]
    except OSError:
        return None


def on_seam(name, axis, value, want):
    """Where a seam passes a height or a width, seen from the other sheet, so that a line goes on in it at the same point."""
    s = seam_points(name)
    if s is None:
        return -213.0
    if name == "SR":  # below the corner of the lamp only: above it the seam runs along the lamp
        s = s[np.linalg.norm(s[:, 1:] - [79, 95.3], axis=1).argmin():]
    o = np.argsort(s[:, axis])
    return float(np.interp(value, s[o, axis], s[o, want]))


# ---------------------------------------------------------------- side
def arch(x):
    t = np.linspace(0, np.pi, 45)
    return np.vstack(([x + ARCH, 5], np.c_[x + ARCH * np.cos(t), RADIUS + ARCH * np.sin(t)], [x - ARCH, 5]))


OPEN = [arch(x) for x in AXLES]
UP = join(curve((78.4, 95), (72, 101.3), (62, 109.1), (55, 114.4), (47, 119.9), (40, 124.4), (30, 130.2), (20, 134.6), (10, 137.3), (0, 139), (-10, 140.1), (-20, 140.8), (-40, 141.3), (-55, 141), (-70, 140.1), (-85, 138.4),
                (-100, 135.8), (-110, 133.3), (-120, 129.9), (-130, 125.6), (-137, 121.6), (-141.4, 117.6), (-143.2, 113), (-142.2, 109), (-139.2, 105.8), (-135.4, 103.6), (-130, 102.9)))
BELT = curve((-130, 102.9), (-100, 102.1), (-60, 101), (-28.4, 99.7), (0, 98.3), (40, 96.6), (70, 95.3), (78.4, 95))
DLO = join(UP, BELT)[:-1]
TOPUP = UP[UP[:, 0] > -128]
SPLITU = np.vstack([at(TOPUP, -34.4), at(BELT, -28.4)])
SPLIT = join(curve(tuple(at(BELT, -28.4)), (-26.4, 94), (-24.8, 88), (-23.3, 81), (-22.1, 74), (-21.5, 66), (-21.4, 56), (-21.6, 46), (-22.2, 38), (-23.6, 30.8)))
FEDGE = curve((78.4, 95), (81.6, 91.8), (84.4, 87.8), (86.2, 81), (87.3, 74), (87.5, 66), (87.1, 58), (86.2, 48), (85.2, 39), (84, 28.7))
REDGE = curve((-130, 102.9), (-125.4, 95.6), (-120, 87), (-115, 79.7), (-110, 72.8), (-105, 66.1), (-100, 59), (-95, 51.4), (-90, 43.3), (-87, 38.9), (-83.4, 35.4), (-79, 33.5), (-73, 32.4), (-66, 32))
DOORB = curve((84, 28.7), (40, 29.2), (0, 30), (-23.6, 30.8), (-45, 31.4), (-66, 32))
_u = lambda xs, d: np.array([at(TOPUP, x) - [0, d] for x in xs])
_b = lambda xs, d: np.array([at(BELT, x) + [0, d] for x in xs])
GF = soft(join(_u((55, 47, 40, 30, 20, 10, 0, -10, -26.4), 3.2), _b((-18.6, 0, 25, 49), 3.4)), 1.4, True, 3)
GR = soft(join(_u((-41.4, -55, -70, -85, -97.4), 3.2), _b((-94.4, -70, -38.8), 3.2)), 1.4, True, 3)
GQ = soft(join(_u((-102.8, -110, -118, -125), 3.6), A((-131, 119.4), (-134.6, 116.2), (-135.4, 113), (-133.2, 108.4), (-129.4, 106)), _b((-115, -100.6), 3.2)), 1.2, True, 3)
_s = seam_points("SR")
CORNER = _s[np.linalg.norm(_s[:, 1:] - [79, 95.3], axis=1).argmin()][[0, 2]] if _s is not None else A((-204.5, 95.3))[0]
TAIL = join([CORNER - [.5, .12]], curve(tuple(CORNER), (-199, 96.1), (-194.4, 95.7), (-191.2, 93.9)), curve((-191.2, 93.9), (-193.4, 90.8), (-197.4, 86.6), (-202, 82.8), (-207, 80.8), (-212, LAMPB), (on_seam("SR", 2, LAMPB, 0), LAMPB)))
LENS_S = join([TIP], curve(TIP, (195, 79.8), (188.6, 79.3), (184.2, 78.5), (181.2, 77.3)), curve((181.2, 77.3), (186, 74.4), (190.4, 71.8), (199.6, 67.2), (205, 64.8), (209.7, LENSZ)), [(212, LENSZ)])
C_LOW = curve((106, 32.4), (70, 33.4), (36, 34.6), (0, 36.3), (-24, 37.9), (-40, 40), (-58, 43.4), (-76, 47.4))
BOTTOM = A((-203, 26.7), (-190, 24.8), (-175.6, 23.8), (-171, 20), (-101, 19), (-97, 19), (-60, 19), (-20, 19), (30, 18.8), (60, 18.5), (100, 17.8), (115.4, 17.5), (119, 17), (189, 17.4), (192.6, 18), (200, 17.8))

# ---------------------------------------------------------------- top
CORN = (82.5, 75.4)  # corner of the wind-screen
COWL = join(A((104, HALF), (104, 0)), curve((104, 0), (103.8, 10), (103, 20), (101.4, 30), (99, 40), (95.8, 50), (91.6, 60), (87, 69.2), CORN))
HOODR = join(COWL, A(CORN, (89.2, 82.8), (90, 95)))
SIDEW = curve(CORN, (78, 75.5), (70, 73.1), (60, 69.9), (50, 66.6), (40, 63.3), (30, 60), (23.3, 57.8))
ROOFF = join(curve((23.3, 57.8), (24.3, 50), (25.6, 40), (26.6, 30), (27.4, 20), (28, 10), (28.2, 0)), A((28.2, 0), (28.2, HALF)))
SCREEN = join(SIDEW, ROOFF)
BASE = join(A((95.6, HALF), (95.6, 0)), curve((95.6, 0), (95.2, 14), (94, 28), (91.6, 42), (87.8, 56), (82.4, 69), (79.6, 75.8)))
PANE = join(A((92.4, HALF), (92.4, 0)), soft(join(curve((92.4, 0), (92, 14), (90.8, 28), (88.2, 42), (84.4, 55), (79, 68.6)), curve((79, 68.6), (70, 69.4), (60, 66.4), (50, 63.1), (40, 59.8), (27.6, 55.6)), curve((27.6, 55.6), (29.4, 42), (31, 24), (31.8, 0))), 3), A((31.8, 0), (31.8, HALF)))
REARF = join(A((-123.2, HALF), (-123.2, 0)), curve((-123.2, 0), (-123, 12), (-122.2, 26), (-121, 40), (-119, 56.6)))
REARS = curve((-119, 56.6), (-130, 59), (-140, 61), (-150, 62.9), (-160, 64.5), (-170, 65.7), (-179, 66.4))
REARB = join(curve((-179, 66.4), (-181.4, 60), (-184, 50), (-186, 40), (-187.4, 30), (-188.3, 18), (-188.8, 8), (-188.9, 0)), A((-188.9, 0), (-188.9, HALF)))
LIDF = join(A((-179.2, 95), (-179, 66.4)), REARB)
RPANE = join(A((-127, HALF), (-127, 0)), soft(join(curve((-127, 0), (-126.8, 14), (-126, 28), (-123.4, 53.6)), curve((-123.4, 53.6), (-140, 57), (-160, 60.4), (-175.6, 62)), curve((-175.6, 62), (-180, 50), (-182.6, 38), (-184.6, 20), (-185.2, 0))), 3), A((-185.2, 0), (-185.2, HALF)))

# ---------------------------------------------------------------- front
FRAME = join(curve((49.8, 74.2), (49.9, 71), (49, 67), (46.6, 61.9)), curve((46.6, 61.9), (42, 58.4), (37, 56), (30, 54.7), (20, 54.1), (10, 53.8), (0, 53.7)), A((0, 53.7), (HALF, 53.7)))
FRAMET = join(A((HALF, 72.2), (0, 72.2)), curve((0, 72.2), (14, 72.4), (26, 72.7), (38, 73.1), (49.8, 74.2)))
MOUTH = join(A((HALF, 70.8), (0, 70.8)), curve((0, 70.8), (14, 71), (26, 71.3), (38, 71.7), (47.6, 72.3)), curve((47.6, 72.3), (47.8, 70), (47, 66.6), (45.2, 62.8)), curve((45.2, 62.8), (41.2, 59.8), (36.4, 57.4), (30, 56.1), (20, 55.5), (10, 55.2), (0, 55.1)), A((0, 55.1), (HALF, 55.1)))
LENSB = join(FRAME[FRAME[:, 1] > 61.8], curve((46.6, 61.9), (54, 62), (62.4, 62.4), (71.6, 62.9), (76, 63.3), (81.2, LENSZ)), A((81.2, LENSZ), (95, LENSZ)))
VENTT = curve((62.2, 29.2), (65.6, 35), (68.6, 40.6), (71.4, 45.2), (74.6, 48.2), (79, 49.6), (85, 50), (95, 50))
VENTB = curve((95, 26.8), (89, 26.6), (84, 25.7), (80, 25.4), (73, 26.5), (66, 28), (62.2, 29.2))
INTAKE = join(A((HALF, 40.7), (0, 40.7)), curve((0, 40.7), (30, 40.8), (57.2, 41.1)), curve((57.2, 41.1), (54, 35.6), (50.4, 29.8), (47, 26.2), (42.6, 24.4), (36, 23.8), (20, 23.6), (0, 23.5)), A((0, 23.5), (HALF, 23.5)))
FBOT = A((78, 18.4), (66, 18.8), (56, 19), (47, 19.2), (30, 19.3), (15, 19.3), (0, 19.3))

# ---------------------------------------------------------------- rear
BOOTR = join(curve((64.6, 93.9), (63.4, 87.4), (62.2, 80.3)), curve((62.2, 80.3), (61, 75.8), (59.4, 71.6), (56.9, 68.4), (53, 66.6), (48, 65.8), (40, 65.4), (20, 65.1), (0, 65)), A((0, 65), (HALF, 65)))
LAMP = join(curve((64.6, 93.9), (54, 92.9), (43, 91.9), (32.4, 91.1)), curve((32.4, 91.1), (34.6, 86.9), (37.2, 83.1), (39.6, 81.2), (43, 80.5), (52, 80.3), (62.2, 80.3)), A((62.2, 80.3), (70, LAMPB), (78, LAMPB)))
SHELF = A((HALF, 91.1), (32.4, 91.1))
REFR = soft(curve((57.8, 66.9), (68, 66.9), (76, 67.3), (80, 68), (82.6, 69.9)), .3)
REFR = soft(join(REFR, A((82.6, 69.9), (72, 70), (60.6, 69.9), (57.8, 66.9)))[:-1], .7, True, 3)
DIFF = join(A((HALF, 41.1), (0, 41.1)), curve((0, 41.1), (20, 41.1), (36, 41.3)), curve((36, 41.3), (39, 43.6), (43.4, 46), (50, 46.8), (60, 47), (67.6, 46.7), (72, 45.4), (76, 41.8), (79.4, 36.4), (81, 31.6), (81.4, 25)))
SLIT = soft(curve((83.4, 52.6), (85.3, 51.2), (86, 47.6), (86.6, 42), (86.7, 39), (85.5, 36.6), (84.2, 39.4), (82.8, 44.6), (81.7, 49.4), (82, 51.8), (83.4, 52.6))[:-1], .4, True, 2)
RBOT = A((81.4, 27.2), (74, 27), (60, 27), (40, 27), (20, 27), (0, 27))

CRE = dict(side=[C_LOW], top=[A((-8, -8), (-7, -8))], front=[A((-8, -8), (-7, -8))], rear=[A((-8, -8), (-7, -8))])
GUIDES = [(C_LOW + [0, d], 7) for d in (-1.8, 1.8)]
LINES = dict(side=[(q, 5) for q in OPEN] + [(SPLITU, 6), (SPLIT, 6), (FEDGE, 6), (REDGE, 6), (DOORB, 9), (TAIL, 5), (LENS_S, 5)] + GUIDES,
             top=[(HOODR, 7), (SIDEW, 7), (ROOFF, 7), (BASE, 7), (PANE, 7), (REARF, 7), (REARS, 7), (LIDF, 7), (RPANE, 7)],
             front=[(FRAME, 5), (FRAMET, 6), (MOUTH, 5), (LENSB[len(FRAME[FRAME[:, 1] > 61.8]) - 1:], 4), (VENTT, 5), (VENTB, 5), (INTAKE, 6)],
             rear=[(BOOTR, 5), (LAMP, 5), (SHELF, 7), (DIFF, 5)])
LOOPS = dict(side=[(DLO, 6), (GF, 6), (GR, 6), (GQ, 5)], top=[], front=[], rear=[(REFR, 5), (SLIT, 4)])
CUT = dict(side=[FEDGE, SPLIT, REDGE, DOORB, ST[ST[:, 0] > 87], ST[ST[:, 0] < -179]], top=[HOODR, LIDF], front=[TF], rear=[BOOTR])


def shut(lod):
    return [FEDGE, SPLIT, SPLITU, REDGE, DOORB, DLO, HOODR, REARF, REARS, LIDF, BOOTR, LAMP, SHELF] + OPEN * (lod < 2)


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
        glass = I(DLO)
        doors = I(FEDGE, DOORB[1:], REDGE[::-1][1:], BELT[1:-1]) | glass  # the rear door carries the quarter window
        line = join(SPLITU, SPLIT)
        front = x > np.interp(z, line[::-1, 1], line[::-1, 0])
        part[doors & front] = 1
        part[doors & ~front] = 2
        area(glass, 1, 1)
        for q in (GF, GR, GQ):
            slot[I(q)] = 6
        slot[I(TAIL, [[-250, LAMPB], [-250, 93.9], [-218.74, 93.9]])] = 5  # flush with the wing: a surface of its own left a step on the corner of the car
        slot[I(LENS_S, [[230, LENSZ], [230, 79.9]])] = 2
        opened = np.logical_or.reduce([I(q) for q in OPEN])
        r[~I(O) | opened] = -1
        return r, slot, part
    if sheet == "top":
        hood = I(HOODR, [[245, 95], [245, HALF]])
        lid = I(LIDF, [[-250, HALF], [-250, 95]])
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
        area(I(FRAMET, FRAME[1:]), 1, 1)
        area(I(MOUTH), 2, 3)
        area(I(LENSB, [(95, 95), (49.8, 95)]), 4, 2)
        area(I([(50, 74.1), (49.2, 74.9), (46.4, 73.9), (48, 73.4)]), 1, 1)  # tip of the strip over the grille: a white crumb at the corner of the lamp
        area(I(VENTT, VENTB), 3, 3)
        area(I(INTAKE), 5, 3)
    else:
        lid = I(BOOTR, [(HALF, 115), (74, 115), (74, 102)])
        area(lid, 1, 0)
        area(lid & (P[:, 1] < 91.1), 2, 0)
        area(I(LAMP, [(95, LAMPB), (95, 101.4)]), 3, 5)
        slot[I(REFR)] = 5
        area(I(DIFF, [(81.4, 10), (HALF, 10)]), 4, 1)
        area(I(SLIT), 5, 3)
        part[lid] = 4
    r[~I(O)] = -1
    return r, slot, part


NOSE = [0, 16, 32, 44, 52, 60, 68, 76, 84, 90], [235.3, 234.8, 233.6, 232.5, 231.3, 229.6, 225.6, 220.8, 215.6, 211]  # the bumper seen from above: y, x
GRILLE = [0, 12, 24, 36, 48, 52], [235, 234.8, 234.2, 232.6, 230, 228.6]  # the same where the grille starts, at 54 cm
LAM = dict(side={0: 300, 1: 3000}, top={0: 500, 1: 1200, 2: 9000, 3: 300, 4: 300, 5: 9000},
           front={0: 150, 1: 100, 2: 200, 3: 60, 4: 200, 5: 200}, rear={0: 200, 1: 250, 2: 250, 3: 200, 4: 200, 5: 60})


def wall(sheet, up, down, slot):
    """Colour of the step between two regions."""
    return 0 if slot == 0 else 1


def seam_ok(k, P):
    return ~((P[:, 0] > 39) & (P[:, 0] < 66) & (P[:, 1] < 119)) if k == "ST" else np.ones(len(P), bool)


def seam_depth(k, P, y):
    """Where the source shows grooves, lamps or the edge of a panel at another depth, the line is drawn with measured points."""
    if k == "SF":
        return np.interp(P[:, 1], [17.8, 22, 26.8, 34, 43, 50, 56, 60, LENSZ, 68, 72, 76, 79.9], [84, 89.2, 90.7, 91, 91, 90.4, 89, 86, 81.4, 79.9, 80, 80.8, 80.7])
    if k == "TR":
        return np.interp(P[:, 0], [0, 12, 20, 36, 46, 54, 62, 66.6], [228.4, 228, 227.5, 225.6, 223.8, 221.2, 217.2, 214.3])
    if k == "ST":
        ahead = np.interp(P[:, 0], [87, 95, 110, 130, 150, 165, 180, 190, 201], [78.7, 79.3, 80.2, 81, 81.7, 81.9, 81.7, 81.2, 80.7])
        lid = np.interp(-P[:, 0], [174, 179, 190, 200, 207, 214.3], [np.interp(174, -P[:, 0], y), 67.9, 67.6, 67.2, 66.9, 66.6])
        return np.where(P[:, 0] > 87, ahead, np.where(P[:, 0] < -174, lid, y))
    if k == "SR":  # the points are not evenly spaced: smoothed by number the line bends at the corner of the lid, and the mesh puts three points there
        from scipy.ndimage import gaussian_filter1d
        u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        even = np.arange(0, 12, .1)
        by_length = np.interp(u, even, gaussian_filter1d(np.interp(even, u, y), 14, mode="nearest"))
        far = np.clip((u - 5) / 3, 0, 1)
        out = np.where(u < 11, by_length * (1 - far) + y * far, y)
        return np.r_[y[0], out[1:]] if abs(out[0] - y[0]) < .01 else out + (214.3 - out[0]) * np.clip(1 - u / 4, 0, 1)
    return y


def valid(k, X, Z, d, R):
    """Pixels of the sheet that really show the skin."""
    w = np.ones(X.shape, bool)
    if k == "side":
        w &= (d > 48) & (d < 98) & ~((X > 38) & (X < 66) & (Z > 96) & (Z < 119))
        for a, b in ((-5, 87.4), (-103.3, 92.2)):  # handles
            w &= ~((abs(X - a) < 15) & (abs(Z - b) < 6.4))
        for a in AXLES:
            w &= np.hypot(X - a, Z - RADIUS) > ARCH + 1.4
        w &= ~((R == 0) & (Z < 90) & (d < 78) & (X > -200) & (X < 200))
    if k == "top":
        w &= (d > 70) & ~((X < -96) & (X > -124) & (Z < 9) & (R == 0)) & ~((R == 0) & (X > 38) & (X < 66) & (d < 110))
    if k == "front":
        w &= (d > 170) & ~((abs(X - 46) < 5.4) & (abs(Z - 49) < 5.4))
    if k == "rear":
        w &= (d > 165) & ~((R == 4) & ((d < 205) | (np.hypot(X - 61.8, Z - 30) < 9.5))) & ~((X < 9) & (abs(Z - 90) < 3))
    return w


def settle(k, X, Z, R, Y):
    if k == "front":  # the source shows slats and vents at many depths: the floor behind them is drawn
        nose, grille = np.interp(X, *NOSE), np.interp(X, *GRILLE) - .3 * (Z - 54)
        Y = np.where(R == 1, grille - .5, Y)
        Y = np.where(R == 2, grille - 4.6, Y)
        Y = np.where((R == 3) | (R == 5), nose - 5 - .04 * np.maximum(Z - 30, 0), Y)
    if k == "rear":  # slit of the bumper
        Y = np.where(R == 5, 212.6 - 1.5 * (X - 84) - .28 * (50 - Z), Y)
    return Y

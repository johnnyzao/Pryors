"""Police records cabinet, 92 x 63 x 138 cm: eight drawers, one for each letter group. Only the player's own opens."""
import sys; from pathlib import Path
sys.path.append(str(next(p for p in Path(__file__).resolve().parents if (p/'Assets/Environments/Shared').is_dir())/'Assets/Environments/Shared/SteelProps'))
from steel import Steel
K = Steel(__file__)

F, FR = 29.6, 30.6                     # face of the case, face of the drawers
TOP, FOOT, STEP = 134, 7, 31.4
OWN = (1, 2)                           # column from the viewer's left, row from the floor
COL = [(1.2, 44.4), (-44.4, -1.2)]
row = lambda i: (FOOT + 1 + STEP*i, FOOT + 1 + STEP*i + 30.4)


def front(m, y0, y1, z0, z1, x0, lod):
    """Drawer front with its label, pull and lock."""
    K.bx(m, (x0, y0, z0), (FR, y1, z1), {'f': 'p_grey', **({'lrtb': ('p_grey', (.1, .1, .16, .9))} if lod < 2 else {})}, .3 if lod == 0 else 0, 'grey' if lod == 0 else None)
    y = (y0 + y1)/2; s = {'lrtb': ('steel', (0, 0, .2, 1))} if lod == 0 else {}
    K.bx(m, (FR, y - 7, z0 + 18.4), (FR + .4, y + 7, z0 + 26), {'f': 'label', **s})
    K.bx(m, (FR, y - 7, z0 + 7), (FR + 1, y + 7, z0 + 14), {'f': 'pull', **s})
    if lod < 2: K.bx(m, (FR, y0 + 3.2, z1 - 7.2), (FR + .3, y0 + 6.4, z1 - 4), {'f': 'lock'})


def build(lod):
    b, d, f = K.mesh(), K.mesh(), K.mesh(); c = .5 if lod == 0 else 0
    y0, y1 = COL[OWN[0]]; z0, z1 = row(OWN[1])
    hole = (y0 + 1, y1 - 1, z0 + 1, z1 - 1)
    K.shell(b, (-31, -46, FOOT), (F, 46, TOP), [hole], c, 'navy', 'dark', lod < 2, inner=lod < 2)
    K.bx(b, (-29, -44, 0), (F - 2.5, 44, FOOT), {'flr': ('black', (0, 0, 1, 1))})
    for col in (0, 1):
        for i in range(4):
            if (col, i) != OWN: front(b, *COL[col], *row(i), F, lod)
    # Two files somebody left on top.
    if lod < 2:
        K.bx(b, (-20, 8, TOP), (7, 42, TOP + 1.6), {'t': 'card', 'flrk': ('light', (0, 0, 1, .3))})
        K.bx(b, (-17, 11, TOP + 1.6), (8.5, 43.5, TOP + 3.4), {'t': 'cardgreen', 'flrk': ('light', (0, 0, 1, .3))})
    else: K.bx(b, (-20, 8, TOP), (8.5, 43.5, TOP + 3.4), {'t': 'card', 'fr': ('light', (0, 0, 1, .3))})
    front(d, y0, y1, z0, z1, F, lod)
    ty0, ty1, tz = hole[0] + .5, hole[1] - .5, hole[2] + .8
    K.tray(d, -22, F, ty0, ty1, tz, tz + 13, 'p_navy', 'dark', lod)
    if lod < 2:
        # Files standing in a row, leaning by turns. The gap in the middle is the player's.
        for k, x in enumerate((-19, -15.5, -12.2, -8.6, -5.4, -1.6, 9, 12.4, 16, 19.2, 22.8)):
            h = 22.6 + (k*7 % 4)*.5; g = 'cardgreen' if k % 4 == 1 else 'card'; a, e = ty0 + 1.4, ty1 - 1.4
            K.bx(d, (x, a, tz + .6), (x + 1.4, e, tz + h), {'f': g, 't': ('light', (0, 0, 1, .25)), **({'k': g} if lod == 0 else {})})
            if lod == 0:
                t = a + 3 + (k*11 % 24)
                K.bx(d, (x + .4, t, tz + h), (x + .9, t + 8, tz + h + 1.8), {'fk': ('p_cream', (.2, .2, .5, .4))})
    # The player's file, as on the desk of the basement: 26 x 34 cm.
    ym = (ty0 + ty1)/2; x = 3
    K.bx(f, (x, ym - 17.1, tz + .7), (x + 2.2, ym + 17.1, tz + 25.6), {'fk': ('card', (0, 0, 1, .7)), **({'lrt': ('light', (0, 0, 1, .4))} if lod < 2 else {})})
    if lod < 2: K.bx(f, (x + .9, ym + 4, tz + 25.6), (x + 1.3, ym + 14, tz + 27), {'fk': ('l_red', (0, .25, 1, .75))})
    return {'Body': b, 'Drawer': d, 'File': f}


K.done(build)

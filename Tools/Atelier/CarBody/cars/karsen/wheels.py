"""The Scout's wheel: ten broad silver spokes that open towards the rim, five bolt pockets, steel disc. Clean faces, in game centimetres.

Drawn with the outside at +y, then turned over for the left side. The undressed car and the light car use the same one.
"""
import numpy as np

from light import crease, normals

R, HALF = 32.5, 10.1  # radius and half width of the tyre


def ring(r, d, sides):
    a = 2 * np.pi * np.arange(sides) / sides
    return np.stack([r * np.cos(a), np.full(sides, float(d)), r * np.sin(a)], 1)


def strip(a, b, closed=True):
    a2, b2 = np.roll(a, -1, 0), np.roll(b, -1, 0)
    t = np.stack([np.stack([a, a2, b2], 1), np.stack([a, b2, b], 1)], 1)
    return (t if closed else t[:-1]).reshape(-1, 3, 3)


def aim(p, heart):
    """Faces that look away from a point each."""
    ok = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) > 1e-6
    p, heart = p[ok], heart[ok]
    turn = (normals(p) * (p.mean(1) - heart)).sum(1) < 0
    p[turn] = p[turn][:, [0, 2, 1]]
    return p


def lathe(profile, core, sides):
    """core: a point (radius, depth) inside the solid, or on the far side of a single skin."""
    out = []
    for a, b in zip(profile, profile[1:]):
        p = strip(ring(*a, sides), ring(*b, sides))
        c = p.mean(1)
        r = np.maximum(np.hypot(c[:, 0], c[:, 2]), 1e-6)
        out.append(aim(p, np.c_[c[:, 0] / r * core[0], np.full(len(c), float(core[1])), c[:, 2] / r * core[0]]))
    return np.vstack(out)


def spokes():
    """Stations from hub to rim: radius, half width, depth of the face. A narrow bevel catches the light."""
    face, side = [], []
    for k in range(10):
        a = np.pi / 5 * (k + .5)
        out, across, up = np.array([np.cos(a), 0, np.sin(a)]), np.array([-np.sin(a), 0, np.cos(a)]), np.array([0, 1., 0])
        rows = []
        for r, w, d in ((4.6, 1.3, 7.7), (9, 1.6, 7.6), (15, 2., 8.), (22.6, 2.75, 9.3)):
            c = out * r + up * d
            rows.append([c - across * w * 1.12 - up * 4, c - across * w - up * .45, c - across * w * .8, c + across * w * .8, c + across * w - up * .45, c + across * w * 1.12 - up * 4])
        rows = np.array(rows)
        heart = np.repeat((rows[1:, 2:4].mean(1) + rows[:-1, 2:4].mean(1)) / 2 - [0, 2.4, 0], 2, 0)
        for i in range(5):
            (face if i in (1, 2, 3) else side).append(aim(strip(rows[:, i], rows[:, i + 1], False), heart))
    return np.vstack(face), np.vstack(side)


def wheel():
    out = []

    def add(slot, p, angle):
        p = p[:, [0, 2, 1]] * [1, -1, 1]  # turned over: outwards is -y
        out.append((slot, p, crease(p, angle)))
    dark = "Bay1A1D22"
    add("rubber", lathe([(23.3, -8.9), (25.4, -9.9), (29.6, -10.1), (31.6, -9.1), (R, -7.2), (R, 7.2), (31.6, 9.1), (29.6, 10.1), (25.4, 9.9), (23.3, 8.8)], (27.5, 0), 40), 50)
    add("rim", lathe([(21.9, 7.6), (22.3, 9.3), (23.6, 9.5), (23.6, 8.6)], (23, 7.6), 40), 35)
    add(dark, lathe([(21.9, 7.6), (21.3, -2.6)], (30, 0), 40), 35)
    add(dark, lathe([(23.4, -8.9), (21.8, -8.7), (21.4, -3.6)], (22.8, -7), 24), 35)
    add(dark, lathe([(21.6, -3.6), (.01, -3.6)], (10, 0), 24), 35)
    add("Bay15181C", lathe([(21.6, -2.6), (.01, -2.6)], (10, -7), 24), 35)
    add("Bay7C828A", lathe([(15.8, -.9), (15.8, .4), (7, .4)], (11.5, -.6), 32), 35)
    add(dark, lathe([(7.2, -1), (7.2, 5.8), (5.6, 6.6)], (1, 0), 20), 35)
    add("rim", lathe([(6.3, 5.2), (6.1, 7.1), (3.6, 7.5)], (1, 5), 30), 35)
    add("rim", lathe([(3.6, 7.3), (3.4, 8.3), (2.8, 8.6), (.01, 8.7)], (1, 5), 20), 35)
    face, side = spokes()
    add("rim", face, 20)
    add("rim", side, 20)
    return out


WHEEL = wheel()
WHEELS = {"Roda_DE": WHEEL, "Roda_TE": WHEEL}

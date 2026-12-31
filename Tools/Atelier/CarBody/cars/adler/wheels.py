"""The Blitz's wheel: five pairs of slim graphite spokes on a wide rim, bolt circle, steel disc. Clean faces, in game centimetres.

Drawn with the outside at +y, then turned over for the left side. The undressed car and the light car use the same one.
"""
import numpy as np

from light import crease, normals

R, HALF = 34., 10.5  # radius and half width of the tyre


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
    """Stations from hub to rim: distance along the spoke, half width, depth of the face. A pair stands on both sides of its middle line and opens towards the rim."""
    face, side = [], []
    for k in range(5):
        a = np.pi / 2 + 2 * np.pi / 5 * k
        along, away, up = np.array([np.cos(a), 0, np.sin(a)]), np.array([-np.sin(a), 0, np.cos(a)]), np.array([0, 1., 0])
        for s in (-1, 1):
            line = [along * r + away * s * o + up * d for r, o, d in ((4.4, 2.3, 7.4), (14, 4., 7.6), (25.4, 6.3, 9.2))]
            out = line[-1] - line[0]
            out[1] = 0
            out /= np.linalg.norm(out)
            across = np.cross(up, out)
            rows = []
            for c, w in zip(line, (1.25, 1.1, 1.6)):
                rows.append([c - across * w * 1.15 - up * 4, c - across * w - up * .4, c - across * w * .72, c + across * w * .72, c + across * w - up * .4, c + across * w * 1.15 - up * 4])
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
    add("rubber", lathe([(26, -9.2), (27.8, -10.2), (31.4, -10.5), (33.1, -9.4), (R, -7.4), (R, 7.4), (33.1, 9.4), (31.4, 10.5), (27.8, 10.2), (26, 9.2)], (29.6, 0), 30), 50)
    add("rim", lathe([(24.6, 7.6), (25, 9.4), (26.3, 9.7), (26.3, 8.9)], (25.7, 7.6), 32), 35)
    add(dark, lathe([(24.6, 7.6), (24, -2.6)], (32, 0), 32), 35)
    add(dark, lathe([(26.1, -9.2), (24.5, -9), (24.1, -3.6)], (25.5, -7), 20), 35)
    add(dark, lathe([(24.3, -3.6), (.01, -3.6)], (10, 0), 20), 35)
    add("Bay15181C", lathe([(24.3, -2.6), (.01, -2.6)], (10, -7), 20), 35)
    add("Bay7C828A", lathe([(17.4, -.9), (17.4, .4), (7, .4)], (12, -.6), 32), 35)
    add(dark, lathe([(7.4, -1), (7.4, 5.4), (5.8, 6.3)], (1, 0), 20), 35)
    add("rim", lathe([(6.2, 5.2), (6., 6.9), (3.6, 7.2)], (1, 5), 30), 35)
    add("rim", lathe([(3.6, 7), (3.4, 8.), (2.8, 8.3), (.01, 8.4)], (1, 5), 20), 35)
    face, side = spokes()
    add("rim", face, 20)
    add("rim", side, 20)
    return out


WHEEL = wheel()
WHEELS = {"Roda_DE": WHEEL, "Roda_TE": WHEEL}

"""The Vektor's wheel: ten slim graphite spokes joined in five pairs at the hub, wide low tyre, steel disc. Clean faces, in game centimetres.

Drawn with the outside at +y, then turned over for the left side. The undressed car and the light car use the same one.
"""
import numpy as np

from light import crease, normals

R, HALF = 37.5, 11.6  # radius and half width of the tyre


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
    """Stations from hub to rim: share of the way, half width, depth of the face. A narrow bevel catches the light."""
    face, side = [], []
    for k in range(10):
        middle = np.pi / 2 + 2 * np.pi / 5 * (k // 2) + np.pi / 5
        way = 1 if k % 2 else -1
        a, b = [r * np.array([np.cos(t), 0, np.sin(t)]) for r, t in ((5.4, middle + way * .30), (29.8, middle + way * np.pi / 10))]
        out = (b - a) / np.linalg.norm(b - a)
        across, up = np.array([-out[2], 0, out[0]]), np.array([0, 1., 0])
        rows = []
        for s, w, d in ((0, 1.35, 7.4), (.3, 1.35, 7.5), (.68, 1.5, 8.6), (1, 1.95, 10.4)):
            c = a + (b - a) * s + up * d
            rows.append([c - across * w * 1.12 - up * 4, c - across * w - up * .45, c - across * w * .74, c + across * w * .74, c + across * w - up * .45, c + across * w * 1.12 - up * 4])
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
    add("rubber", lathe([(30.4, -10.3), (32, -11.2), (34.6, -11.6), (36.6, -10.6), (R, -8.4), (R, 8.4), (36.6, 10.6), (34.6, 11.6), (32, 11.2), (30.4, 10.2)], (33.6, 0), 44), 50)
    add("rim", lathe([(28.8, 8.6), (29.2, 10.5), (30.8, 10.8), (30.8, 9.8)], (30.2, 8.6), 44), 35)
    add(dark, lathe([(28.8, 8.6), (28, -3)], (38, 0), 44), 35)
    add(dark, lathe([(30.6, -10.3), (28.8, -10), (28.2, -4)], (29.8, -8), 28), 35)
    add(dark, lathe([(28.4, -4), (.01, -4)], (12, 0), 28), 35)
    add("Bay15181C", lathe([(28.4, -3), (.01, -3)], (12, -8), 28), 35)
    add("Bay7C828A", lathe([(21.4, -1.2), (21.4, .2), (9, .2)], (15, -.9), 36), 35)
    add(dark, lathe([(9.2, -1.2), (9.2, 5.6), (7, 6.4)], (1, 0), 20), 35)
    add("rim", lathe([(7.4, 5), (7.1, 7), (4, 7.5)], (1, 5), 30), 35)
    add("rim", lathe([(4, 7.3), (3.8, 8.4), (3.1, 8.8), (.01, 8.9)], (1, 5), 20), 35)
    face, side = spokes()
    add("rim", face, 20)
    add("rim", side, 20)
    return out


WHEEL = wheel()
WHEELS = {"Roda_DE": WHEEL, "Roda_TE": WHEEL}

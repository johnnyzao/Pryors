"""Separate small parts of the Karsen Scout, in source centimetres. extras() gives (part, slot, soup) on the y<0 half; whole() holds what crosses the centre.
Every one of them is a solid or a joint of its own: nothing of it is a picture on the skin."""
import numpy as np
import car
import detail
from draw import *
from detail import depth, ribbon
from soup import blob, flip, pack

TRIM, MESH, LIGHT, GLASS = "Bay121820", "Bay131920", "BayECF6FF", "Bay9EAAB6"
SHUT = .24  # the gap that assemble.py leaves between two panels
# corner of each lamp to the wheel arch, and the filler flap on the right side
JOINTS = ([(188.9, 68.5), (180, 68.1), (172, 67.2), (164.2, 65.6)], [(-195.2, 79.7), (-180, 75.8), (-165, 71.6), (-148.6, 66.6)])


def box(lo, hi):
    lo, hi = np.array(lo, float), np.array(hi, float)
    T, N = [], []
    for a in range(3):
        for side, w in ((-1, lo), (1, hi)):
            u, v = [i for i in range(3) if i != a]
            q = []
            for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = np.zeros(3)
                p[a], p[u], p[v] = w[a], (lo, hi)[i][u], (lo, hi)[j][v]
                q.append(p)
            n = np.zeros(3)
            n[a] = side
            T += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
            N += [[n] * 3] * 2
    return pack(T, N)


def rounded(x0, x1, z0, z1, r, n=4):
    q = []
    for cx, cz, a in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)):
        t = np.radians(np.linspace(a, a + 90, n))
        q += list(np.stack([cx + r * np.cos(t), cz + r * np.sin(t)], 1))
    return np.array(q + q[:1])


def joint(shell, side, q, rise=.04, sink=.3):
    """Dark line as wide as a shut line, laid on the finished skin of one side. It bends at every edge it crosses, so it
    never leaves the paint, and it stops where the skin stops. q is (x, z)."""
    q = np.array(q, float)
    closed = np.allclose(q[0], q[-1])
    d = np.diff(q, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    before, after = np.vstack([d[-1:] if closed else d[:1], d]), np.vstack([d, d[:1] if closed else d[-1:]])
    m = before + after
    m = np.stack([-m[:, 1], m[:, 0]], 1) / (1 + (before * after).sum(1))[:, None] * SHUT / 2  # mitred corners
    t = shell[:, :, :3]
    lo, hi = q.min(0) - 1, q.max(0) + 1
    f = t[:, :, [0, 2]]
    t = t[(t[:, :, 1] * side > 0).all(1) & (f.max(1) > lo).all(1) & (f.min(1) < hi).all(1)]
    f = t[:, :, [0, 2]]
    cross = lambda a, b: a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
    size = cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])
    t, f, size = t[abs(size) > 1e-4], f[abs(size) > 1e-4], size[abs(size) > 1e-4]

    def skin(p):
        w = np.stack([cross(f[:, (k + 1) % 3] - p, f[:, (k + 2) % 3] - p) / size for k in range(3)], 1)
        on = np.flatnonzero((w > -1e-4).all(1))
        return max(abs((w[on] * t[on, :, 1]).sum(1))) if len(on) else None
    a, e = f.reshape(-1, 2), (f[:, [1, 2, 0]] - f).reshape(-1, 2)
    T, N = [], []
    for i in range(len(q) - 1):
        cuts = [0., 1.]
        for k in (-1, 0, 1):
            p, g = q[i] + k * m[i], q[i + 1] + k * m[i + 1] - q[i] - k * m[i]
            with np.errstate(all="ignore"):
                u, v = cross(a - p, e) / cross(g, e), cross(a - p, g) / cross(g, e)
            cuts += list(u[(u > 0) & (u < 1) & (v >= 0) & (v <= 1)])
        cuts = np.unique(np.round(cuts, 5))
        cuts = cuts[np.r_[True, np.diff(cuts) * np.linalg.norm(q[i + 1] - q[i]) > .03]]
        cuts[-1] = 1
        rows = []
        for u in cuts:
            rail = []
            for k in (-1, 1):
                p = (q[i] + k * m[i]) * (1 - u) + (q[i + 1] + k * m[i + 1]) * u
                y = skin(p)
                rail.append(None if y is None else np.array([p[0], y, p[1]]))
            rows.append(None if rail[0] is None or rail[1] is None else rail)
        for r0, r1 in zip(rows, rows[1:]):
            if r0 is None or r1 is None:
                continue
            n = np.cross(r1[0] - r0[0], r0[1] - r0[0])
            n *= np.sign(n[1]) / np.linalg.norm(n)
            top, root = [[x + n * h for x in (r0[0], r1[0], r1[1], r0[1])] for h in (rise, -sink)]
            out = (r0[1] - r0[0]) / np.linalg.norm(r0[1] - r0[0])
            for c, way in ((top, n), ([root[0], root[1], top[1], top[0]], n - out), ([root[3], root[2], top[2], top[3]], n + out)):
                T += [[c[0], c[1], c[2]], [c[0], c[2], c[3]]]
                N += [[way] * 3] * 2
    o = pack(T, N)
    return o if side < 0 else flip(o)


def joints(shell):
    """Bumper to wing at both ends of each side, and the filler flap on the right side only."""
    return [joint(shell, s, spline(np.array(q, float))[::3]) for q in JOINTS for s in (-1, 1)] + [joint(shell, 1, rounded(-146.5, -130.5, 90.5, 103.5, 3.4))]


def drawn(sheet, a, b):
    """Floor of the grille as car.settle draws it. Near its border the sheet would give the frame."""
    return float(np.interp(a, car.NOSE[0], car.NOSE[1]) - 4.4 - .1 * max(b - 60, 0))


def line(q, n):
    q = np.asarray(q, float)
    t = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    u = np.linspace(0, t[-1], n)
    return np.stack([np.interp(u, t, q[:, 0]), np.interp(u, t, q[:, 1])], 1)


def extras(lod):
    nu, nv = ((20, 10), (12, 6), (8, 4))[lod]
    n = (13, 7, 4)[lod]
    o = []
    # mirror on the front door: painted cap, dark lower half, foot and glass
    for slot, cap in (("paint", blob((61.4, 96, 108.6), (10.6, 9.6, 6.1), (2.7, 2.5), nu, nv, .3)),
                      (TRIM, blob((61.4, 95.2, 104.6), (9.4, 8.2, 3.6), (2.7, 2.5), nu, max(4, nv // 2), .3))):
        back = np.maximum(0, 61.4 - cap[:, :, 0] - .3 * (-cap[:, :, 1] - 96))  # along the slant of the mirror, on the left side
        cap[:, :, 0] += back * (1 - 7 / back.max())  # shorter behind: a round back came out through the glass
        o.append(("Front", slot, cap))
    o.append(("Front", TRIM, blob((66.5, 85.4, 102.6), (5.4, 6.4, 2.6), (3, 2.6), max(8, nu // 2), 4)))
    frame = blob((55.3, 96.2, 107.8), (1.9, 8.1, 4.9), (8, 2.6), nu, max(4, nv // 2), .3)
    glass = blob((53.5, 96.2, 107.8), (.6, 7.3, 4.2), (8, 2.6), nu, max(4, nv // 2), .3)
    for slot, t, most in ((TRIM, frame, .3), (GLASS, glass, -.5)):  # only what looks back: the sides of the glass came out of the casing from far away
        way = np.cross(t[:, 1, :3] - t[:, 0, :3], t[:, 2, :3] - t[:, 0, :3])
        way *= np.sign((way * t[:, :, 3:6].sum(1)).sum(1))[:, None]
        o.append(("Front", slot, t[way[:, 0] < most * np.linalg.norm(way, axis=1)]))
    # handles: a painted grip over a dark hollow, clear of every shut line
    for part, x, z in (("Front", 3.4, 86.2), ("Rear", -94, 89.2)):
        y = depth("side", x, z - 3)
        o.append((part, "paint", blob((x, y + 1., z), (11.4, 1.7, 1.75), (4, 2.4), nu, max(4, nv // 2))))
        if lod < 2:
            o.append((part, "onyx", blob((x, y - .05, z - 1.9), (7.4, .5, 1.5), (2.4, 2.4), 14, 4)))
    # grille: five slats and the uprights behind them, on the drawn floor
    edge = lambda z: np.interp(z, [53.4, 57.2, 62.2, 67.6, 71.2, 73.9], [35, 44.4, 47.6, 49.8, 46.4, 42])
    seen, detail.depth = detail.depth, drawn
    for z in (56.6, 60., 63.4, 66.8, 70.2):
        o.append(("Body", TRIM, ribbon("front", [(a, z + .0003 * a * a) for a in np.linspace(1e-6, edge(z) + .3, n)], 1.5, 2.7)))
    if lod < 2:
        for a in np.arange(5.5, 42, 7.2 * (1 + lod)):
            o.append(("Body", MESH, ribbon("front", [(a, z) for z in np.linspace(53.9, 72.2, 4)], .7, 1.5)))
    detail.depth = seen
    # lower intake: three bars, and the fog lamp in its corner
    if lod < 2:
        for z in (30.6, 34.4, 38.2):
            o.append(("Body", TRIM, ribbon("front", [(a, z) for a in np.linspace(1e-6, 56, n)], 1.1, 1.5)))
    o.append(("Body", GLASS, ribbon("front", line([(63.4, 37.6), (70, 38.9), (81.6, 40.2)], 5), 2.8, 1.)))
    # lamps: day light along the foot of the headlight, white strip through the tail lamp
    o.append(("Body", LIGHT, ribbon("front", line([(59, 69.2), (70, 69.7), (84, 70.3)], n), 1.5, .3)))
    for part, a, b in (("Boot", 47, 62.4), ("Body", 66.2, 76.6)):
        o.append((part, LIGHT, ribbon("rear", [(y, 90.2) for y in np.linspace(a, b, 5)], 3.2, .3)))
    # aerial, half of it: the other half comes from the mirror
    z = depth("top", -105, 1.)
    fin = blob((-105, 0, z + 1), (6.4, 1.6, 4.), (2.2, 2.2), nu, max(4, nv // 2 * 2))
    fin[:, :, 0] -= np.maximum(0, fin[:, :, 2] - z) * .75
    o.append(("Body", TRIM, fin[(fin[:, :, 1] <= 1e-6).all(1)]))
    if not lod:  # wipers at rest
        o.append(("Body", "onyx", ribbon("top", line([(107.6, 7), (105.6, 28), (101.6, 47)], 7), 1.2, 1.1)))
    return o


def whole(lod):
    """Blank number plates, as on the source, each in a dark frame."""
    o = []
    front, rear = depth("front", 3, 50) + .4, depth("rear", 12, 83)
    for part, x, z, d in (("Body", front, 43.9, 1), ("Boot", -rear, 83.4, -1)):
        lo, hi = sorted((x - d * 5, x + d * .7))
        o.append((part, MESH, box((lo, -27.4, z - 6.1), (hi, 27.4, z + 6.1))))
        lo, hi = sorted((x + d * .6, x + d * .95))
        o.append((part, "BayD8DFE4", box((lo, -26.8, z - 5.6), (hi, 26.8, z + 5.6))))
    return o

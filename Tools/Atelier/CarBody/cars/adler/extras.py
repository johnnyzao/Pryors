"""Separate small parts of the Adler Blitz, in source centimetres. extras() gives (part, slot, soup) on the y<0 half; whole() holds what crosses the centre.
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
JOINTS = ([(181.4, 77.2), (177.6, 75.4), (174.4, 73.4), (170.2, 70)], [(-200.6, 83.6), (-199.4, 79.8), (-197, 76), (-193, 73.2), (-186, 70.8), (-176, 68), (-163, 63.6)])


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
    return [joint(shell, s, spline(np.array(q, float))) for q in JOINTS for s in (-1, 1)] + [joint(shell, 1, rounded(-158.5, -143, 86.5, 99.5, 3.4))]


def drawn(sheet, a, b):
    """Floor of the grille as car.settle draws it. Near its border the sheet would give the frame."""
    return float(np.interp(a, *car.GRILLE) - .3 * (b - 54) - 4.6)


def pipe(y, z, rows, core, k):
    """Turned piece round an axis along the car. rows: (x, radius); core: a point (x, radius) inside the metal."""
    a = 2 * np.pi * np.arange(k + 1) / k
    ring = [np.stack([np.full(k + 1, float(x)), y + r * np.cos(a), z + r * np.sin(a)], 1) for x, r in rows]
    heart = np.stack([np.full(k + 1, float(core[0])), y + core[1] * np.cos(a), z + core[1] * np.sin(a)], 1)
    T, N = [], []
    for p, q in zip(ring, ring[1:]):
        for i in range(k):
            f = [p[i], p[i + 1], q[i + 1], q[i]]
            for t in ((0, 1, 2), (0, 2, 3)):
                c = np.array([f[j] for j in t])
                n = np.cross(c[1] - c[0], c[2] - c[0])
                size = np.linalg.norm(n)
                if size > 1e-6:
                    T.append(c)
                    N.append([n * (np.sign(n @ (c.mean(0) - (heart[i] + heart[i + 1]) / 2)) or 1) / size] * 3)
    return pack(T, N)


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
    for slot, cap in (("paint", blob((52.6, 97, 108.6), (10.2, 10.2, 5.9), (2.7, 2.5), nu, nv, .3)),
                      (TRIM, blob((52.6, 96.2, 104.7), (9, 8.8, 3.5), (2.7, 2.5), nu, max(4, nv // 2), .3))):
        back = np.maximum(0, 52.6 - cap[:, :, 0] - .3 * (-cap[:, :, 1] - 97))  # along the slant of the mirror, on the left side
        cap[:, :, 0] += back * (1 - 6.6 / back.max())  # shorter behind: a round back came out through the glass
        o.append(("Front", slot, cap))
    o.append(("Front", TRIM, blob((57.6, 86, 102.4), (5.4, 6.8, 2.6), (3, 2.6), max(8, nu // 2), 4)))
    o.append(("Front", TRIM, blob((46.9, 97.2, 107.8), (1.9, 8.5, 4.7), (8, 2.6), nu, max(4, nv // 2), .3)))  # dark frame round the glass
    o.append(("Front", GLASS, blob((45.1, 97.2, 107.8), (.6, 7.7, 4.), (8, 2.6), nu, max(4, nv // 2), .3)))
    # handles: a painted grip over a dark hollow, where the source has them
    for part, x, z in (("Front", -5, 87.6), ("Rear", -103.3, 92.2)):
        y = depth("side", x, z - 3)
        o.append((part, "paint", blob((x, y + 1., z), (11.4, 1.7, 1.75), (4, 2.4), nu, max(4, nv // 2))))
        if lod < 2:
            o.append((part, "onyx", blob((x, y - .05, z - 1.9), (7.4, .5, 1.5), (2.4, 2.4), 14, 4)))
    # grille: five slats and the uprights behind them, on the drawn floor
    edge = lambda z: np.interp(z, [55.1, 56.1, 57.4, 59.8, 62.8, 66.6, 70, 72.3], [10, 30, 36.4, 41.2, 45.2, 47, 47.8, 47.6])
    seen, detail.depth = detail.depth, drawn
    for z in (57.7, 60.5, 63.3, 66.1, 68.9):
        o.append(("Body", TRIM, ribbon("front", [(a, z + .0003 * a * a) for a in np.linspace(1e-6, edge(z) + .3, n)], 1.35, 3.2)))
    if lod < 2:
        for a in np.arange(6.5, 42, 7.2 * (1 + lod)):
            o.append(("Body", MESH, ribbon("front", [(a, z) for z in np.linspace(max(55.5, np.interp(a, [30, 36.4, 41.2], [56.3, 57.6, 60])), 71.2, 4)], .8, 1.6)))
    detail.depth = seen
    # lower intake: the two slanted posts of the source, and two bars between them
    o.append(("Body", TRIM, ribbon("front", line([(34.4, 24.2), (37.6, 32), (41, 40.4)], 5), 3.2, 3.6)))
    if lod < 2:
        for z, a in ((29.4, 34.6), (34.8, 37)):
            o.append(("Body", TRIM, ribbon("front", [(y, z) for y in np.linspace(1e-6, a, n)], 1.1, 1.6)))
    # side vent: a shelf across it with the small lamp on top
    o.append(("Body", TRIM, ribbon("front", line([(67.6, 36), (77, 36.6), (87, 37)], 5), 1.6, 3.)))
    o.append(("Body", GLASS, ribbon("front", line([(69.6, 39), (77, 39.4), (84.6, 39.7)], 5), 2.6, 1.6)))
    # lamps of the undressed car: the light car draws its own
    o.append(("Body", LIGHT, ribbon("front", line([(54, 73.2), (66, 75.4), (77, 77.2)], n), 1.2, .3)))
    for part, a, b in (("Boot", 42, 60), ("Body", 66, 75)):
        o.append((part, LIGHT, ribbon("rear", [(y, 89.2) for y in np.linspace(a, b, 5)], 1.8, .3)))
    # exhaust: bright mouth, dark inside
    x = -depth("rear", 61.8, 34) - 1.8
    k = (20, 14, 10)[lod]
    o.append(("Body", "aluminium", pipe(61.8, 30.4, [(x + 14, 5.1), (x + .5, 5.4), (x, 5.2), (x, 4.7), (x + .6, 4.5)], (x + 4, 4.9), k)))
    o.append(("Body", "onyx", pipe(61.8, 30.4, [(x + .6, 4.5), (x + 9, 4.5)], (x + 4, 9), k)))
    o.append(("Body", "onyx", pipe(61.8, 30.4, [(x + 9, 4.5), (x + 9, .01)], (x + 14, 2), k)))
    # aerial, half of it: the other half comes from the mirror
    z = depth("top", -110, 1.)
    fin = blob((-110, 0, z + 1), (7.4, 1.7, 4.4), (2.2, 2.2), nu, max(4, nv // 2 * 2))
    fin[:, :, 0] -= np.maximum(0, fin[:, :, 2] - z) * .75
    o.append(("Body", "paint", fin[(fin[:, :, 1] <= 1e-6).all(1)]))
    if not lod:  # wipers at rest
        o.append(("Body", "onyx", ribbon("top", line([(97.4, 7), (95.8, 28), (91.8, 47)], 7), 1.2, 1.1)))
    return o


def whole(lod):
    """Blank number plates, each in a dark frame. The one behind leans with the lid."""
    o = []
    front, rear = depth("front", 3, 47) + .4, depth("rear", 12, 78.6) + .3
    for part, x, z, d, lean in (("Body", front, 47.7, 1, 0), ("Boot", -rear, 78.6, -1, .34)):
        for slot, inner, outer, y, h in ((MESH, -5, .7, 27.4, 5.8), ("BayD8DFE4", .6, .95, 26.8, 5.3)):
            lo, hi = sorted((x + d * inner, x + d * outer))
            t = box((lo, -y, z - h), (hi, y, z + h))
            t[:, :, 0] += lean * (t[:, :, 2] - z)
            o.append((part, slot, t))
    return o

"""Separate small parts of the Stahl Vektor, in source centimetres. extras() gives (part, slot, soup) on the y<0 half; whole() holds what crosses the centre.
Every one of them is a solid or a joint of its own: nothing of it is a picture on the skin."""
import numpy as np
import car
import detail
from draw import *
from detail import depth, ribbon
from soup import blob, flip, pack

TRIM, MESH, LIGHT, GLASS, HONEY = "Bay121820", "Bay131920", "BayECF6FF", "Bay9EAAB6", "Bay1A1D22"
SHUT = .24  # the gap that assemble.py leaves between two panels
# corner of each lamp to the wheel arch
JOINTS = ([(201, 67.6), (195, 66.5), (189, 65), (183.3, 63.1)], [(-213.4, 81.4), (-212, 76), (-208.6, 71.8), (-203, 69.2), (-194, 66.8), (-183.3, 64.2)])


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
    """Bumper to wing at both ends of each side."""
    return [joint(shell, s, spline(np.array(q, float))) for q in JOINTS for s in (-1, 1)]


def line(q, n):
    q = np.asarray(q, float)
    t = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    u = np.linspace(0, t[-1], n)
    return np.stack([np.interp(u, t, q[:, 0]), np.interp(u, t, q[:, 1])], 1)


def tri(quads, heart):
    """Two faces per quad, looking away from a heart each."""
    T, N = [], []
    for q, h in zip(quads, heart):
        q = np.asarray(q, float)
        n = np.cross(q[2] - q[0], q[3] - q[1])
        n *= np.sign(n @ (q.mean(0) - h)) or 1
        T += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
        N += [[n] * 3] * 2
    return pack(T, N)


def sweep(rows):
    """Closed solid through rows of points (station, corner, xyz)."""
    rows = np.asarray(rows, float)
    m = rows.shape[1]
    quads, heart = [], []
    for a, b in zip(rows, rows[1:]):
        for i in range(m):
            j = (i + 1) % m
            quads.append([a[i], b[i], b[j], a[j]])
            heart.append((a.mean(0) + b.mean(0)) / 2)
    out = [tri(quads, heart)]
    for k, l in ((0, 1), (-1, -2)):
        c = rows[k].mean(0)
        T = [[c, rows[k][i], rows[k][(i + 1) % m]] for i in range(m)]
        out.append(pack(T, [[c - rows[l].mean(0)] * 3] * m))
    return np.vstack(out)


def within(a, b, border):
    """The pieces of the straight line a-b inside a closed outline."""
    c, d = border, np.roll(border, -1, 0)
    e, f = b - a, d - c
    k = e[0] * f[:, 1] - e[1] * f[:, 0]
    k = np.where(abs(k) < 1e-9, 1e-9, k)
    w = c - a
    t, u = (w[:, 0] * f[:, 1] - w[:, 1] * f[:, 0]) / k, (w[:, 0] * e[1] - w[:, 1] * e[0]) / k
    cuts = np.unique(np.r_[0, t[(t > 0) & (t < 1) & (u >= 0) & (u < 1)], 1])
    return [(a + e * p, a + e * q) for p, q in zip(cuts, cuts[1:]) if inside(np.array([a + e * (p + q) / 2]), border)[0] and (q - p) * np.hypot(*e) > .25]


CELL, TALL = 11.2, 5.8  # a cell of the honeycomb, wide and low as on the source


def honeycomb(border, floor, high, width):
    """Bars of a honeycomb that stands on a drawn floor. border is (y, z) on y > 0."""
    y0, z0, y1, z1 = *border.min(0), *border.max(0)
    step = CELL * .72
    seen, out = set(), []
    for i in range(-1, int(y1 / step) + 2):
        for j in range(int(z0 / TALL) - 1, int(z1 / TALL) + 2):
            c = np.array([i * step, (j + .5 * (i % 2)) * TALL])
            if (c < border.min(0) - CELL).any() or (c > border.max(0) + CELL).any():
                continue
            h = c + np.array([(CELL * .5, 0), (CELL * .22, TALL / 2), (-CELL * .22, TALL / 2), (-CELL * .5, 0), (-CELL * .22, -TALL / 2), (CELL * .22, -TALL / 2)])
            for a, b in zip(h, np.roll(h, -1, 0)):
                key = tuple(sorted((tuple(np.round(a, 1) + 0.), tuple(np.round(b, 1) + 0.))))
                if key in seen:
                    continue
                seen.add(key)
                out += within(a, b, border)
    quads, heart = [], []
    for a, b in out:
        t = (b - a) / np.linalg.norm(b - a)
        s = np.array([-t[1], t[0]]) * width / 2
        put = lambda q, d: np.array([floor(q) + d, q[0], q[1]])
        rail = [[put(q + s * k, d) for q in (a, b)] for k, d in ((-1.5, -.6), (-1, high), (1, high), (1.5, -.6))]
        c = (put(a, 0) + put(b, 0)) / 2
        for p, q in zip(rail, rail[1:]):
            quads.append([p[0], p[1], q[1], q[0]])
            heart.append(c)
    return tri(quads, heart)


grille = lambda q: float(car.fair(q[0], car.NOSE) - 7.4 + .04 * (q[1] - 30))
vent = lambda q: float(car.fair(q[0], car.VENT) + .03 * (45 - q[1]))
ROOF = [(15.5, 54.2, 0, .7), (11, 53.6, 1.4, 1.1), (4, 52.8, 2.7, 1.5), (-6, 52, 3.5, 1.7), (-25, 51.1, 3.8, 1.8), (-50, 50.5, 3.8, 1.8), (-80, 50, 3.8, 1.8), (-110, 49.7, 3.8, 1.8), (-140, 49.6, 3.7, 1.8), (-154, 49.6, 3.2, 1.8), (-162, 49.7, 2, 1.7), (-168, 49.8, 0, 1.2)]  # x, y, height, half width


def rail(lod):
    rows = []
    for x, y, h, w in ROOF[::1 if lod < 2 else 2] + ([] if lod < 2 else ROOF[-1:]):
        z = depth("top", x, y)
        rows.append([(x, y - w, z - .8), (x, y - w * .95, z + h * .6), (x, y - w * .5, z + h), (x, y + w * .5, z + h), (x, y + w * .95, z + h * .55), (x, y + w, z - 1.6)])
    return sweep(rows)


SPLIT_ = [(0, 249.6), (12, 249.4), (24, 248.7), (36, 247.5), (48, 245.4), (54, 243.6), (60, 240.8), (66, 237.2), (72, 233), (78, 228.6), (84, 223.6), (90, 217), (95, 209), (98.4, 200), (99.6, 193.4)]  # front lip from above: y, x


def lip(n):
    q = np.array(SPLIT_, float)
    if n > 1:
        q = np.vstack([q[:-1:n], q[-1:]])
    rows = []
    for y, x in q:
        back = np.array([-1., 0]) if y < 40 else np.array([-.75, -.66])
        a, b = np.array([x, y]) + back * 1.1, np.array([x, y]) + back * 15
        b[1] = max(b[1], 0)
        rows.append([(*b, 16), (*a, 15.8), (x, y, 14.9), (x, y, 14), (*a, 13), (*b, 13)])
    return sweep(rows)


def blade(lod):
    """Lower blade of the sill."""
    rows = [[(x, y - 14, 15.6), (x, y - .8, 15.6), (x, y, 15), (x, y, 14.2), (x, y - .8, 13.4), (x, y - 14, 13.4)] for x, y in ((82, 91), (74, 95.4), (60, 97.4), (20, 97.8), (-30, 97.6), (-66, 97.2), (-82, 95.2), (-91, 91))]
    return sweep(rows)


PIPE = (61.4, 29.2)  # middle of the oval exhaust: y, z


def pipe(lod):
    n = (28, 18, 12)[lod]
    t = 2 * np.pi * np.arange(n + 1) / n
    ring = lambda a, b, x: np.stack([np.full(n + 1, float(x)), PIPE[0] + a * np.cos(t), PIPE[1] + b * np.sin(t)], 1)
    round_ = np.stack([0 * t, np.cos(t) / 12.6, np.sin(t) / 6.3], 1)
    round_ /= np.linalg.norm(round_, axis=1)[:, None]
    back = np.array([-1., 0, 0])
    outside, edge, inner = (round_, round_), (round_ + back, back - round_ * .2), (-round_, -round_)
    rings = [ring(12, 5.8, -224), ring(12.6, 6.3, -240.4), ring(11.6, 5.3, -241.6), ring(10.8, 4.6, -240.6), ring(10.4, 4.3, -228)]
    out = []
    for slot, a, b, (na, nb) in zip(("aluminium", "aluminium", "aluminium", "Bay15181C"), rings, rings[1:], (outside, edge, (back - round_ * .2, back - round_), inner)):
        T, N = [], []
        for i in range(n):
            T += [[a[i], b[i], b[i + 1]], [a[i], b[i + 1], a[i + 1]]]
            m = [na + 0 * a, nb + 0 * a]
            N += [[m[0][i], m[1][i], m[1][i + 1]], [m[0][i], m[1][i + 1], m[0][i + 1]]]
        out.append((slot, pack(T, N)))
    c = np.array([-228, *PIPE])
    out.append(("onyx", pack([[c, rings[-1][i], rings[-1][i + 1]] for i in range(n)], [[(-1, 0, 0)] * 3] * n)))
    return out


def extras(lod):
    nu, nv = ((20, 10), (12, 6), (8, 4))[lod]
    n = (13, 7, 4)[lod]
    o = []
    # mirror on the front door: painted cap, dark lower half, foot and glass
    for slot, cap in (("paint", blob((54.6, 92.4, 109.4), (12.2, 10, 6.2), (2.7, 2.5), nu, nv, .4)),
                      (TRIM, blob((54.8, 91.8, 105.2), (10.8, 8.8, 4), (2.7, 2.5), nu, max(4, nv // 2), .4))):
        back = np.maximum(0, 54.6 - cap[:, :, 0] - .4 * (-cap[:, :, 1] - 92.4))  # along the slant of the mirror, on the left side
        cap[:, :, 0] += back * (1 - 8.2 / back.max())  # shorter behind: a round back came out through the glass
        o.append(("Front", slot, cap))
    o.append(("Front", TRIM, blob((60, 82.6, 102.4), (6, 6.4, 2.8), (3, 2.6), max(8, nu // 2), 4)))
    frame = blob((47.3, 92.8, 108.2), (1.9, 8.5, 5.2), (8, 2.6), nu, max(4, nv // 2), .4)
    glass = blob((45.5, 92.8, 108.2), (.6, 7.7, 4.5), (8, 2.6), nu, max(4, nv // 2), .4)
    for slot, t, most in ((TRIM, frame, .3), (GLASS, glass, -.5)):  # only what looks back: the sides of the glass came out of the casing from far away
        way = np.cross(t[:, 1, :3] - t[:, 0, :3], t[:, 2, :3] - t[:, 0, :3])
        way *= np.sign((way * t[:, :, 3:6].sum(1)).sum(1))[:, None]
        o.append(("Front", slot, t[way[:, 0] < most * np.linalg.norm(way, axis=1)]))
    # handles: a painted grip over a dark hollow, clear of every shut line
    for part, x, z in (("Front", -1.4, 87), ("Rear", -99.4, 89.4)):
        y = depth("side", x, z - 3)
        o.append((part, "paint", blob((x, y + .6, z), (11.4, 1.7, 1.75), (4, 2.4), nu, max(4, nv // 2))))
        if lod < 2:
            o.append((part, "onyx", blob((x, y + .1, z - 1.9), (7.4, .5, 1.5), (2.4, 2.4), 14, 4)))
    o.append(("Body", TRIM, rail(lod)))
    # honeycomb of the grille and of the side intakes, with the upright blade at their outer end
    o.append(("Body", HONEY, honeycomb(np.vstack([car.MOUTHI[(car.MOUTHI[:, 0] > 0)], [(1e-6, 29.4), (1e-6, 68.7)]]), grille, 3.6, .8)))
    o.append(("Body", HONEY, honeycomb(np.array([(87.4, 56.4), (73, 55), (71.4, 53.4), (61.4, 34), (61.8, 32.6), (89, 21.8)]), vent, 2.6, .7)))
    o.append(("Body", TRIM, sweep([[(vent((y, z)) - 2, y - 1.1, z), (vent((y, z)) + 4, y - .5, z), (vent((y, z)) + 4, y + .5, z), (vent((y, z)) - 2, y + 1.1, z)] for y, z in ((87.4, 56.2), (88.4, 40), (89.6, 21.8))])))
    # lower mouth: two uprights; splitter and sill blade
    for y in (17, 45.4):
        x = float(np.interp(y, *car.NOSE)) - 6.5
        o.append(("Body", TRIM, box((x - 1, y - .8, 15), (x + 4.4, y + .8, 25.4))))
    o.append(("Body", TRIM, lip((1, 2, 3)[lod])))
    o.append(("Body", TRIM, blade(lod)))
    # diffuser fins and exhaust
    for y in (17.4, 40.2):
        o.append(("Body", TRIM, sweep([[(-car.diffuser(y, z) + 1, y - .9, z), (-car.diffuser(y, z) - k, y - .6, z), (-car.diffuser(y, z) - k, y + .6, z), (-car.diffuser(y, z) + 1, y + .9, z)] for z, k in ((40, .3), (36, 3.4), (30, 6), (24, 7), (20.4, 6))])))
    o += [("Body", slot, t) for slot, t in pipe(lod)]
    # lamps: light strokes of the undressed car. lamps.py makes the real ones
    o.append(("Body", LIGHT, ribbon("front", line([(62, 67.4), (70, 67.9), (84, 69.4)], n), 1.3, .3)))
    for part, a, b in (("Boot", 44, 62), ("Body", 66.6, 77)):
        o.append((part, LIGHT, ribbon("rear", [(y, 88.6) for y in np.linspace(a, b, 5)], 1.2, .3)))
    # aerial, half of it: the other half comes from the mirror
    z = depth("top", -142, 1.)
    fin = blob((-155, 0, z + .6), (9, 1.9, 5), (2.2, 2.2), nu, max(4, nv // 2 * 2))
    fin[:, :, 0] -= np.maximum(0, fin[:, :, 2] - z) * .75
    o.append(("Body", "paint", fin[(fin[:, :, 1] <= 1e-6).all(1)]))
    if not lod:  # wipers at rest
        o.append(("Body", "onyx", ribbon("top", line([(105.4, 6), (103.4, 28), (99.4, 46)], 7), 1.2, 1.1)))
    return o


def whole(lod):
    """Blank number plate in a dark frame, the high brake light under the spoiler and the rear wiper."""
    ys = np.linspace(-27.4, 27.4, 9)
    # the plate follows the curve of the lid
    grid = np.array([(y, z, depth("rear", max(abs(y), 1), z)) for y in ys for z in (71, 74, 78, 82, 85)])
    form = lambda y, z: np.stack([np.ones_like(y), y * y, z - 78], -1)
    k = np.linalg.lstsq(form(grid[:, 0], grid[:, 1]), grid[:, 2], rcond=None)[0]
    lid = lambda y, z: -float(form(np.array(y, float), np.array(z, float)) @ k)
    plate = lambda w, h, out, root: sweep([[(lid(y, 78 + s * h) - o, y, 78 + s * h) for s, o in ((-1, -root), (-1, out), (1, out), (1, -root))] for y in ys * w / 27.4])
    o = [("Boot", MESH, plate(27.4, 6.1, .7, 2.5)), ("Boot", "BayD8DFE4", plate(26.8, 5.6, 1., 0.)),
         ("Boot", "Bay3C0A10", box((-201.2, -18, 133.2), (-199, 18, 134.8)))]
    if not lod:
        q = ribbon("top", line([(-231, 1), (-229.6, 16), (-227.6, 31)], 5), 1.2, 1.1)
        o.append(("Boot", "onyx", q))
    return o

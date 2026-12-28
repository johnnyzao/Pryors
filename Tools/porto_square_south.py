"""Geometry for the three southern Porto squares, in local metres with north +Y."""

from math import degrees
from random import Random


# L0 heights, including roots, measured on the Pipas V2 imports.
_HEIGHT = {"Oak": 4.83881, "Cork": 5.47302, "Olive": 4.91090,
           "Rosemary": 0.50992, "Shrub": 1.37936}


def _cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def _split(poly, axis, cut):
    """Split once, sharing the interpolated terrain points between both sides."""
    low, high = [], []
    a = poly[-1]
    for b in poly:
        da, db = a[axis] - cut, b[axis] - cut
        if da * db < 0:
            p = tuple(u + (v-u)*da/(da-db) for u, v in zip(a, b))
            low.append(p)
            high.append(p)
        if db <= 0:
            low.append(b)
        if db >= 0:
            high.append(b)
        a = b
    return low, high


def _strips(poly, axis, cuts):
    lo, hi = min(p[axis] for p in poly), max(p[axis] for p in poly)
    for cut in cuts:
        if lo + 1e-8 < cut < hi - 1e-8:
            part, poly = _split(poly, axis, cut)
            yield part, (lo+cut)/2
            lo = cut
    yield poly, (lo+hi)/2


def _paving(site, triangles, face):
    # Partition each source triangle instead of layering coplanar decals.
    if site == 4:
        bands = range(-20, 21, 5)
        rows = sorted({y+d for y in bands for d in
                       (-1.69, -1.51, -.809, -.791, -.009, .009, .791, .809, 1.51, 1.69)})
        joints = [[j*1.6 + offset + edge for j in range(-20, 21) for edge in (-.009, .009)]
                  for offset in (0, .8)]
    else:
        rows = [-21.7, -21.5, -21.3, 21.3, 21.5, 21.7]
        columns = [-24.7, -24.5, -24.3, 24.3, 24.5, 24.7]
        if site == 6:
            rows = sorted(rows + [-13.8, -2.2, -1.7, 1.7, 2.2, 13.8])
            columns = sorted(columns + [-21.8, -18.2, -17, -3, -1.8, 1.8, 3, 17, 18.2, 21.8])

    def emit(material, poly):
        face(material, [(x, y, z + .015) for x, y, z in poly])

    for tri in triangles:
        for strip, y in _strips(tri, 1, rows):
            if site == 4:
                delta = y - 5*round(y/5)
                if abs(delta) >= 1.69:
                    emit("cobble", strip)
                elif abs(delta) > 1.51 or abs(delta - .8*round(delta/.8)) < .009:
                    emit("dark", strip)
                else:
                    lane = int((delta + 1.6)/.8) % 2
                    for part, x in _strips(strip, 0, joints[lane]):
                        distance = abs((x - lane*.8 + .8) % 1.6 - .8)
                        emit("dark" if distance < .009 else "stone", part)
                continue
            for part, x in _strips(strip, 0, columns):
                dx, dy = abs(x)-24.5, abs(y)-21.5
                material = "pave" if max(dx, dy) < 0 else ("cool" if site == 6 else "cobble")
                if (abs(dx) < .2 and dy < 0) or (abs(dy) < .2 and dx < 0):
                    material = "dark"
                if site == 6:
                    if x*y > 0 and 3 < abs(x) < 17 and 2.2 < abs(y) < 13.8:
                        material = "cool"
                    if abs(y) < 1.7 or min(abs(x), abs(abs(x)-20)) < 1.8:
                        material = "cobble"
                emit(material, part)


def build(site, triangles, face, place):
    """Emit the approved paving, raised beds, wall collisions and vegetation."""
    if site not in (4, 5, 6):
        raise ValueError(f"Unknown southern square: {site}")
    terrain = []
    for a, b, c in triangles:
        area = _cross(a, b, c)
        if abs(area) > 1e-9:
            terrain.append((a, b, c) if area > 0 else (a, c, b))
    _paving(site, terrain, face)
    rng = Random(site)

    def ground(x, y):
        for a, b, c in terrain:
            p = (x, y)
            weights = _cross(b, c, p), _cross(c, a, p), _cross(a, b, p)
            if min(weights) >= -1e-8:
                return sum(w*v[2] for w, v in zip(weights, (a, b, c))) / sum(weights)
        raise ValueError(f"Missing terrain in square {site} at {(x, y)}")

    def plant(x, y, height, kind, lift):
        place(kind, x, y, ground(x, y)+lift, degrees(rng.uniform(0, 6.28)), height/_HEIGHT[kind])

    def block(material, x, y, width, depth, bottom, top):
        corners = [(x+sx*width/2, y+sy*depth/2) for sx, sy in
                   ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        low = [(u, v, bottom) for u, v in corners]
        high = [(u, v, top) for u, v in corners]
        face(material, high)
        for j in range(4):
            face(material, [low[j-1], low[j], high[j], high[j-1]])

    def bed(x, y, width, depth, height):
        for tri in terrain:
            poly = tri
            for axis, center, size in ((0, x, width), (1, y, depth)):
                _, poly = _split(poly, axis, center-size/2)
                if len(poly) < 3:
                    break
                poly, _ = _split(poly, axis, center+size/2)
                if len(poly) < 3:
                    break
            if len(poly) >= 3:
                face("grass", [(u, v, z+height-.08) for u, v, z in poly])
        # Support feet on the planted soil, not just the surrounding stone.
        # Split the sloping river beds into shorter contact patches.
        rows = 4 if site == 4 else 1
        inside = depth - .4
        for row in range(rows):
            v = y + inside * ((row + .5) / rows - .5)
            place("Box", x, v, ground(x, v)+height-.08-.25, 0,
                  (width-.4, inside/rows, .5))
        for sign in (-1, 1):
            for vertical in (False, True):
                length = depth if vertical else width
                count = round(length)
                step = length/count
                for j in range(count):
                    along = (j+.5)*step - length/2
                    u = x + (sign*width/2 if vertical else along)
                    v = y + (along if vertical else sign*depth/2)
                    z = ground(u, v)
                    body = (.36, step) if vertical else (step, .36)
                    cap = (.43, step-.012) if vertical else (step-.012, .43)
                    block("dark", u, v, *body, z-.22, z+height-.07)
                    block("stone", u, v, *cap, z+height-.07, z+height+.02)
                    if site == 4:
                        place("Box", u, v, z+height/2-.10, 0, (*cap, height+.24))
                # The two nearly level sites only need one collider per side.
                if site != 4:
                    u = x + (sign*width/2 if vertical else 0)
                    v = y + (0 if vertical else sign*depth/2)
                    size = (.43, length) if vertical else (length, .43)
                    place("Box", u, v, ground(u, v)+height/2-.10, 0, (*size, height+.24))
        for _ in range(int(width*depth*.31)):
            plant(x+rng.uniform(.45-width/2, width/2-.45),
                  y+rng.uniform(.45-depth/2, depth/2-.45),
                  rng.uniform(.32, .89), rng.choice(("Rosemary", "Shrub")), height-.11)

    if site == 4:
        for x in (-23, 22):
            for y in (-12.5, -2.5, 7.5, 17.5):
                bed(x, y, 2, 1.6, .27)
                plant(x, y, rng.uniform(5, 7), "Oak", .12)
    elif site == 5:
        for y in (-10, 10):
            bed(-13, y, 16, 15, .47)
            for dx, dy in ((-5, 3), (3, 4), (-2, -4), (5, -4)):
                plant(-13+dx, y+dy, rng.uniform(6, 9), rng.choice(("Oak", "Cork")), .32)
        for y in (-15, 0, 15):
            bed(20, y, 2, 2, .19)
            plant(20, y, 6, "Olive", .1)
    else:
        for sign in (-1, 1):
            bed(10*sign, 8*sign, 13, 10, .26)
            for dx, dy in ((-4, -2), (0, 2.7), (4, -1)):
                plant(10*sign+dx, 8*sign+dy, rng.uniform(6.6, 9), "Oak", .12)

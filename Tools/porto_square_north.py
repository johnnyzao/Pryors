"""Approved paving and street furniture for Ribeira, São Domingos and Batalha.

Local metres, north along +Y, absolute heights. The exporter owns pavement UVs.
"""


# Position, yaw (degrees), scale from the approved Pipas V2 oak instances.
_OAKS = {
    1: (),
    2: (
        (-18, 14, 163.254, 1.75999), (-10, 16, 244.052, 1.70609),
        (-18, 6, 250.691, 1.37794), (-10, 7, 3.674, 1.37826),
        (-2, 16, 198.642, 1.45183),
    ),
    3: (
        (-17, -16, 350.905, 1.70381), (-17, -8, 166.451, 1.71125),
        (-17, 0, 307.150, 1.52527), (-17, 8, 59.002, 1.47244),
        (-17, 16, 34.972, 1.37768), (17, -16, 100.589, 1.71038),
        (17, -8, 176.783, 1.64139), (17, 0, 313.822, 1.42305),
        (17, 8, 269.521, 1.37107), (17, 16, 294.030, 1.71606),
    ),
}


def _height(triangles, x, y):
    for (ax, ay, az), (bx, by, bz), (cx, cy, cz) in triangles:
        det = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(det) < 1e-12:
            continue
        u = ((x - ax) * (cy - ay) - (y - ay) * (cx - ax)) / det
        v = ((bx - ax) * (y - ay) - (by - ay) * (x - ax)) / det
        if min(u, v, 1 - u - v) >= -1e-7:
            return az + u * (bz - az) + v * (cz - az)
    raise ValueError(f"No terrain under street furniture at {(x, y)}")


def _split(poly, axis, line, sign):
    """Split an ordered polygon at a paving seam, interpolating the terrain Z."""
    inside, outside = [], []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da, db = (a[axis] - line) * sign, (b[axis] - line) * sign
        if da >= -1e-8:
            inside.append(a)
        if da <= 1e-8:
            outside.append(a)
        if min(da, db) < -1e-8 and max(da, db) > 1e-8:
            p = tuple(i + (j - i) * da / (da - db) for i, j in zip(a, b))
            inside.append(p)
            outside.append(p)
    return inside, outside


def _paving(site, triangles, face, half_x, half_y):
    cuts = [(0, 4 - half_x, 1, 'cobble'), (0, half_x - 4, -1, 'cobble'),
            (1, 3 - half_y, 1, 'cobble'), (1, half_y - 3, -1, 'cobble')]
    if site == 3:
        for y in range(-16, 17, 8):
            cuts.extend([(1, y - .16, 1, 'pave'), (1, y + .16, 1, 'cobble')])

    def emit(material, poly):
        area = sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(poly, poly[1:] + poly[:1]))
        if abs(area) > 1e-9:
            face(material, poly if area > 0 else poly[::-1])

    for triangle in triangles:
        poly = [(x, y, z + .015) for x, y, z in triangle]
        for axis, line, sign, material in cuts:
            poly, strip = _split(poly, axis, line, sign)
            emit(material, strip)
            if len(poly) < 3:
                break
        else:
            emit('pave', poly)


def _planter(x, y, z, face, place):
    def rim(radius, height):
        return [(x + i * radius, y + j * radius, z + height)
                for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

    # One continuous granite surround, with no overlapping faces at the corners.
    bottom, outer = rim(1.60, -.12), rim(1.60, .44)
    inner, soil = rim(1.22, .44), rim(1.22, .15)
    for a, b in ((bottom, outer), (outer, inner), (inner, soil)):
        for i in range(4):
            face('stone', [a[i - 1], a[i], b[i], b[i - 1]])
    face('soil', soil)
    place('Box', x, y, z - .05, 0, (2.44, 2.44, .40))
    for side in (-1, 1):
        place('Box', x + side * 1.41, y, z + .16, 0, (.38, 3.2, .56))
        place('Box', x, y + side * 1.41, z + .16, 0, (2.44, .38, .56))


def build(site, triangles, face, place):
    """Emit convex, outward-facing polygons and instance placements for one site."""
    if site not in _OAKS:
        raise ValueError(f"Unknown northern square {site}")
    half_x, half_y = (35, 27.5) if site == 1 else (27.5, 24.5)
    _paving(site, triangles, face, half_x, half_y)
    for x, y, yaw, scale in _OAKS[site]:
        z = _height(triangles, x, y)
        _planter(x, y, z, face, place)
        place('Oak', x, y, z + .12, yaw, scale)
    for side, yaw in ((-1, 180), (1, 0)):
        x = side * (half_x - 5)
        for y in (6 - half_y, 0, half_y - 6):
            place('StreetLamp', x, y, _height(triangles, x, y) - .035, yaw, 1)
    if site == 1:
        y = .6 - half_y
        for x in range(-33, 34, 4):
            place('Bollard', x, y, _height(triangles, x, y) - .035, 0, 1)
        benches = [(x, 3.8 - half_y, 90) for x in (-25, -21, 21, 25)]
    elif site == 2:
        benches = [(-18, 3.9, 90), (-10, 4.9, 90), (-2, 13.9, 90),
                   (12, 18, 90), (16, 18, 90)]
    else:
        benches = [(x, y, yaw) for x, yaw in ((-15, 180), (15, 0)) for y in (-16, 0, 16)]
    for x, y, yaw in benches:
        place('Bench', x, y, _height(triangles, x, y) - .035, yaw, 1)

"""Join the City Hall landing to the through passage in the built street plan.

The Porto09_Aliados actor stays at its original datum. Work in world metres
until the last conversion to actor-local centimetres. No route IDs are fixed.
"""
import numpy as np
import shapely as s

from plan_links import districts, direction, rect


ORIGIN = np.array([-22., -701.])
AXIS = direction(ORIGIN, [-16., -660.])
RIGHT = np.array([AXIS[1], -AXIS[0]])
GRID = .00001


def at(x, y):
    return ORIGIN + RIGHT*x + AXIS*y


def landing(x, y):
    lot, sx, sy, _, dx, dy = districts.SITES[9]
    cx, cy, yaw = districts.axes(lot)
    # The Hall faces the opposite direction to the original lot.
    return np.array([cx, cy]) + districts.offset(yaw, dx-x*sx, dy-y*sy)


def faces(rows):
    return s.polygons(np.asarray(rows).reshape(-1, 3, 3)[:, :, :2]/100)


def footprint(route):
    # Use the final centimetre vertices, including the terrain cuts on bends.
    return s.union_all([s.union_all(faces(route[k])) for k in ('Walk', 'Granite')])


def boundaries(city, paths):
    # Porto09/build.py ends the apron at local y=12.22. Follow its outer
    # edge, then meet the angled alley inside its width at both corners.
    apron = s.Polygon([landing(x, y) for x, y in (
        (-7, 9.8), (7, 9.8), (7, 12.22), (-7, 12.22))])
    shape = s.Polygon([landing(0, 12.22), landing(7, 12.22),
                       at(3.64, 6.42), at(3.41, 33.73), at(.45, 38.52),
                       at(-1.90, 41.57), at(-3.24, 37.4), at(-3.78, 11.3),
                       at(-3.79, 6.42)])
    contacts = []
    for path in paths:
        line = s.LineString(np.asarray(path['walk'])[:, :2])
        if shape.distance(line) > 1.1:
            continue
        lane = footprint(path)
        if shape.intersection(lane).area > .001:
            shape = shape.difference(lane)
            contacts.append((path, lane, line))
    assert contacts, 'The avenue must end at a through passage'
    # Return the border around the fitted planter, including its recessed
    # soil. Derive this recess from the survey, not the group number.
    beds = []
    for group in city.groups:
        if group['role'] != 'court' or not shape.intersects(s.box(*group['bounds'])):
            continue
        walls = [rect(np.array([x, y]), np.array(districts.offset(a, 1, 0)), w, d)
                 for kind, x, y, _, a, w, d, _ in group['parts'] if kind == 'Wall']
        if walls:
            bed = s.union_all(walls).convex_hull
            shape = shape.difference(bed)
            beds.append(bed)
    shape = s.set_precision(shape, GRID)
    assert shape.geom_type == 'Polygon' and shape.is_valid and not shape.interiors
    return shape, contacts, apron, beds


def bake(city, paths):
    shape, contacts, _, _ = boundaries(city, paths)
    # One uninterrupted perimeter, a thin iron return and complete stone
    # crossings. Partition the surface instead of stacking flush meshes.
    edge = shape.buffer(-.39, join_style='mitre', mitre_limit=2)
    inner = shape.buffer(-.456, join_style='mitre', mitre_limit=2)
    assert edge.geom_type == inner.geom_type == 'Polygon'
    ties = s.union_all([rect(at(0, y), AXIS, .26, 12) for y in (12.2, 18.1, 24., 29.9)])
    pieces = {'Walk': inner.difference(ties),
              'Granite': shape.difference(edge).union(inner.intersection(ties)),
              'Iron': edge.difference(inner)}

    # Blend the first five metres to the scaled apron. The common alley
    # edge is exactly 13 mm above the original level ground.
    start = landing(0, 12.22)
    forward = direction(start, landing(0, 13.22))
    transition = s.set_precision(rect(start, forward, 10, 48), GRID)
    top = .021*districts.SITES[9][3]

    # Node every joint once, including the break of slope. Reusing these
    # vertices on both materials avoids cracks from independent clipping.
    joints = s.union_all([shape.boundary, edge.boundary, inner.boundary,
                          transition.boundary, ties.boundary], grid_size=GRID)
    tiles = {key: [] for key in pieces}
    for tile in s.get_parts(s.polygonize(s.get_parts(joints))):
        point = tile.representative_point()
        if not shape.contains(point):
            continue
        key, = [name for name, region in pieces.items() if region.contains(point)]
        tiles[key].append(tile)

    def vertices(polygons):
        triangles = s.get_parts(s.constrained_delaunay_triangles(polygons))
        xy = s.get_coordinates(s.orient_polygons(triangles, exterior_cw=True))
        xy = xy.reshape(-1, 4, 2)[:, :3].reshape(-1, 2)
        lift = .013 + (top-.013)*np.clip(1-((xy-start) @ forward)/5, 0, 1)
        return (np.column_stack((xy-ORIGIN, lift))*100).round(4).tolist()

    # Start on the transverse apron, pass between the planted edges and
    # finish on the actual centre line of the connecting street.
    end = contacts[0][2]
    mouth = end.interpolate(end.project(s.Point(at(-2.4, 40))))
    probes = []
    for shift in (-.68, 0., .68):
        line = s.LineString([landing(3.5+shift, 11.5), landing(3.5+shift, 12.22),
                             at(.45+shift, 7), at(.45+shift, 11), at(shift, 18),
                             at(shift, 32), at(-1.25+shift, 36.5), mouth.coords[0]])
        samples = s.get_coordinates(s.segmentize(line, .55))
        heights = city.floor.sample(samples)
        assert heights is not None and np.max(abs(heights-45.)) < .001
        probes.append(np.column_stack((samples, heights)).round(5).tolist())
    return dict(origin=[*ORIGIN, 45.], passages=[q['group'] for q, _, _ in contacts],
                probes=probes, **{k: vertices(v) for k, v in tiles.items()})

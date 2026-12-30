"""Furnish the sides of the Clérigos and Carmo approaches.

Coordinates are metres along each enlarged facade, measured from its fitted
pivot. Preserve the existing cobbles, kerb profiles and raised crossing.
"""
from collections import defaultdict
import math

import plan


TAG = "PortoArcades"
ROUTES = {
    # Two walks beside the benches and the link from the raised crossing
    # to the foot of the stairs. The upper end stays clear for arrival 7.
    3: (((-20, 11.95), (21, 11.95)),
        ((-20, 16.04), (21, 16.04)),
        ((23.8, 16.1), (23.8, 0), (19.3, 0)),
        ((19.3, 0), (21, -6.5), (25, -6.5))),
    # The portal is on -X. Keep the whole side panel visible from +Y.
    13: (((-24.05, 0), (-18.5, 0), (-18.5, 14.4), (17.5, 14.4)),
         ((-23.2, 5.86), (-25.7, 6), (-25.7, 18.5)),
         ((-21.1, 17.4), (-18.5, 14.4), (-18.5, 0)),
         ((-13, 19.2), (-4, 19.2), (-3, 16.3),
          (5, 16.3), (6, 19.2), (17.5, 19.2))),
}


def frame(site):
    if site in plan.MOVED:
        return plan.MOVED[site]
    lot, _, _, _, dx, dy = plan.SITES[site]
    x, y, angle = plan.axes(lot)
    u, v = plan.offset(angle, dx, dy)
    return x+u, y+v, plan.LOTS[lot]["base"], angle


def point(site, u, v):
    x, y, z, angle = frame(site)
    a, b = plan.offset(angle, u, v)
    return x+a, y+b, z


def layout(site):
    yaw = frame(site)[3]
    parts = []

    def add(kind, x, y, z, turn=0, size=(1, 1, 1)):
        a, b, floor = point(site, x, y)
        parts.append((kind, a, b, floor+z, yaw+turn, *size))

    def stone(kind, x, y, w, d, low, high):
        add(kind, x, y, (low+high)/2, size=(w, d, high-low))

    def bed(x, y, w, d, height, plants):
        edge = .24
        soil = height-.15
        stone("Soil", x, y, w-2*edge, d-2*edge, -.05, soil)
        for kind, low, high, lip in (("Wall", -.05, height-.09, 0),
                                     ("Coping", height-.09, height, .03)):
            for sign in (-1, 1):
                stone(kind, x, y+sign*(d-edge)/2,
                      w+2*lip, edge+2*lip, low, high)
                stone(kind, x+sign*(w-edge)/2, y,
                      edge+2*lip, d-2*(edge+lip), low, high)
        for i, (kind, u, v, scale) in enumerate(plants):
            add(kind, x+u, y+v, soil-.025, 19*site+i*137, (scale,)*3)

    if site == 3:
        # Keep the second planter low across the oblique view of the tower.
        bed(-11, 14.46, 3.84, 1.75, .83,
            [("Olive", -.37, 0, .91), ("Rosemary", .92, .09, .53),
             ("Shrub", -1.14, -.13, .43)])
        add("Bench", -10.87, 13.15, 0, -90)
        bed(14.55, 14.4, 4.12, 1.68, .68,
            [("Rosemary", -1.19, -.04, .52), ("Shrub", -.24, .12, .55),
             ("Rosemary", .45, -.13, .42), ("Rosemary", 1.19, .06, .48)])
        add("PortoCorujeira", 14.38, 13.16, 0, -90)
        add("StreetLamp", -.78, 13.94, 0, -90)
    elif site == 13:
        # The west bed turns with the facade. The low bed sits beyond the
        # east end of the mural and leaves the entrance to the side lane free.
        bed(-23.3, 12.4, 2.26, 4.15, .85,
            [("Cork", .03, -.29, .92), ("Rosemary", -.24, .79, .58),
             ("Shrub", .26, 1.28, .52), ("Rosemary", .17, -1.32, .48)])
        add("Bench", -21.71, 12.25, 0)
        bed(12.53, 17.13, 4.25, 2.01, .64,
            [("Rosemary", -1.26, -.12, .57), ("Shrub", -.42, .16, .5),
             ("Shrub", .52, -.11, .46), ("Rosemary", 1.29, .14, .44)])
        add("PortoCorujeira", 12.62, 15.72, 0, -90)
        add("StreetLamp", 16.46, 17.64, 0, -145)
    return parts


def batches(street):
    rows = defaultdict(list)
    for site in ROUTES:
        for kind, *pose in street.components({"parts": layout(site)}):
            rows[kind].append(pose)
    return rows


def place(ue):
    import install_links as street

    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name() == "PortoGaia"
    actors = street.ACTORS
    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    if old:
        assert actors.destroy_actors(old)
    for kind, poses in batches(street).items():
        street.batch(kind, "Ribeira", "Facade", poses, tag=TAG)
    actors.select_nothing()
    return verify(world)


def verify(world):
    import install_links as street
    import unreal as ue

    expected = batches(street)
    counts = {}
    probes = routes = 0
    for actor in street.ACTORS.get_all_level_actors():
        if not actor.actor_has_tag(TAG):
            continue
        kind = actor.get_actor_label().split()[1]
        rows = expected.pop(kind)
        comp = actor.get_editor_property("pieces")
        assert comp.get_editor_property("static_mesh").get_path_name().split(".")[0] == street.mesh(kind)
        assert comp.get_num_materials() and all(comp.get_material(i) for i in range(comp.get_num_materials()))
        if kind in street.SURFACES:
            assert comp.get_material(0).get_name() == street.SURFACES[kind].rsplit("/", 1)[1]
        if kind == "SeatContact":
            assert comp.get_editor_property("hidden_in_game")
        assert bool(comp.is_query_collision_enabled()) == (kind not in street.SOFT and kind != "Bench")
        assert comp.get_instance_count() == len(rows)
        counts[kind] = len(rows)
        for i, (x, y, z, angle, w, d, h) in enumerate(rows):
            p = comp.get_instance_transform(i, world_space=True).translation
            assert math.dist((x, y, z), (p.x/100, p.y/100, p.z/100)) < .002, (kind, i)
            if kind not in ("Wall", "SeatContact"):
                continue
            # Cross the seat and backrest separately, and each wall between
            # the recessed soil and the bottom of the projecting granite cap.
            a = math.radians(angle + (90 if w > d else 0))
            r = min(w, d)/2+.08
            u, v = r*math.cos(a), r*math.sin(a)
            level = 100*(z+h/2-.025 if kind == "Wall" else z)
            start = ue.Vector(100*(x-u), 100*(y-v), level)
            end = ue.Vector(100*(x+u), 100*(y+v), level)
            assert ue.SystemLibrary.line_trace_single(world, start, end, *street.TRACE), (kind, x, y)
            probes += 1
    assert not expected, list(expected)
    for site, paths in ROUTES.items():
        for path in paths:
            walk = []
            for (x, y), (a, b) in zip(path, path[1:]):
                n = math.ceil(math.hypot(a-x, b-y))
                for i in range(int(bool(walk)), n+1):
                    walk.append(point(site, x+(a-x)*i/n, y+(b-y)*i/n))
            assert street.walkable(world, {"walk": walk}), ("Arcade", site, path)
            routes += 1
    return dict(pieces=counts, instances=sum(counts.values()), cover_probes=probes, routes=routes)

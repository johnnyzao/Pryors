"""Join the three front portals and both side exits of the fitted station.

Dimensions are world metres in the rotated entrance frame. The pavement
remains walkable on the original ground. The central installer saves the map.
"""
from collections import defaultdict
import math

import courts
import plan


TAG = "PortoStationWalk"
LOT, SX, SY, SZ, DX, DY = plan.SITES[5]
X, Y, YAW = plan.axes(LOT)
DU, DV = plan.offset(YAW, DX, DY)
Z = plan.LOTS[LOT]["base"]
# The thresholds are the outer edges of the StationHall floor contacts.
FRONT, SIDE = 6.46*SY, 17.26*SX
DOORS = (-7.6*SX, 0, 7.6*SX)
EXIT = -1.27*SY
INNER, OUTER = 13.21, 16.19
WEST, EAST = -29.48, 32.35
LINK = (INNER + OUTER)/2


def point(u, v):
    dx, dy = plan.offset(YAW, u, v)
    return X + DU + dx, Y + DV + dy


def layout():
    parts = []

    def add(kind, x, y, z, turn=0, size=(1, 1, 1)):
        parts.append((kind, *point(x, y), Z+z, YAW+turn, *size))

    def block(kind, x, y, w, d, low, top):
        add(kind, x, y, (low+top)/2, size=(w, d, top-low))

    def strip(x0, x1, y0, y1, along_x):
        # Break long runs into short courses. Side bands abut the slabs.
        edge = .18
        length, width = (x1-x0, y1-y0) if along_x else (y1-y0, x1-x0)
        def slab(kind, u, v, w, d):
            x, y, a, b = (u, v, w, d) if along_x else (v, u, d, w)
            block(kind, x0+x, y0+y, a, b, -.04, courts.PAVE)
        n = math.ceil(length/3.6)
        for i in range(n):
            slab("Paving", length*(i+.5)/n, width/2, length/n, width-2*edge)
        for v in (edge/2, width-edge/2):
            slab("Band", length/2, v, length, edge)

    # Keep both east-west access lines clear. The central approach stops
    # short of the existing street bench. The outer two reach the kerb lane.
    strip(WEST-1.32, EAST+1.65, INNER, OUTER, True)
    for x in DOORS:
        strip(x-1.74, x+1.74, FRONT, INNER, False)
        if x:
            strip(x-1.74, x+1.74, OUTER, 18.94, False)

    # On the bookshop side there is only room for a through lane. The east
    # door connects across the pocket between the two larger planted beds.
    for x, half in ((WEST, 1.32), (EAST, 1.65)):
        strip(x-half, x+half, -20.717, EXIT-1.5, False)
        strip(x-half, x+half, EXIT+1.5, INNER, False)
    strip(WEST-1.32, -SIDE, EXIT-1.5, EXIT+1.5, True)
    strip(SIDE, 41, EXIT-1.5, EXIT+1.5, True)
    strip(WEST-1.32, -SIDE, -23.717, -20.717, True)
    strip(SIDE, EAST+1.65, -23.717, -20.717, True)

    def bed(x, y, w, d, height, tree=None, angle=0, scale=1):
        edge, soil = .23, height-.14
        block("Soil", x, y, w-2*edge, d-2*edge, -.04, soil)
        for kind, low, high, lip in (("Wall", -.04, height-.09, 0),
                                     ("Coping", height-.09, height, .03)):
            for sign in (-1, 1):
                block(kind, x, y+sign*(d-edge)/2, w+2*lip, edge+2*lip, low, high)
                block(kind, x+sign*(w-edge)/2, y, edge+2*lip, d-2*(edge+lip), low, high)
        if tree:
            add(tree, x, y, soil, angle, (scale,)*3)
        if d > 3:
            plants = [(-.98, -1.32), (.83, -1.48), (1.03, .3), (.64, 1.54), (-1, 1.26)]
        else:
            plants = [(-w*.26, -.05), (w*.26, .05)] if tree else [(-1, .05), (0, -.05), (1, .05)]
        for i, (a, b) in enumerate(plants):
            kind = "Shrub" if d > 3 and i in (0, 3) else "Rosemary"
            size = (.58 if d > 3 else .4) + .05*(i%2)
            add(kind, x+a, y+b, soil-.025, angle+137*i, (size,)*3)

    # Between fanlights, low seats keep the three doorways visible. Only
    # the outer piers carry lamp posts. The crowns sit closer to the kerb.
    for sign in (-1, 1):
        bed(sign*7.2, 10.96, 3.8, 1.46, .74, angle=sign*38)
        add("Bench", sign*7.2, 12.26, 0, 90)
        add("StreetLamp", sign*24.45, 11.75, 0, 90)
        add("Bench", sign*21.05, 11.82, 0, 90)
        bed(sign*18, 17.92, 3.8, 1.81, .81, "Oak", 2-sign*10, 1.13)

    # Two bypasses flank the deeper pair, with a clear cross aisle to the
    # side exit. The short parapet ends before the turn into the front lane.
    bed(36.8, 8.35, 3.8, 5.3, .92, "Cork", 32, 1.1)
    bed(36.8, -8, 3.8, 4.85, .79, "Olive", 114, 1.12)
    add("Bench", 34.34, 8.35, 0, 180)
    add("Bench", 34.34, -8, 0, 180)
    block("Wall", 30.25, 6.1, .40, 4.45, -.04, .86)
    block("Coping", 30.25, 6.1, .46, 4.51, .86, .95)
    return parts


def routes():
    # Cross the actual thresholds inside the hall, retaining every original
    # district sweep and the three loot clearances.
    return [
        *[[(x, 6.1*SY), (x, 18.65 if x else OUTER)] for x in DOORS],
        [(WEST, -11), (WEST, LINK), (EAST, LINK), (EAST, -11)],
        [(WEST,-11), (WEST,-22.217), (-26.076,-22.217)],
        [(EAST,-11), (EAST,-22.217), (26.076,-22.217)],
        [(-16.4*SX, EXIT), (WEST, EXIT)],
        [(16.4*SX, EXIT), (40.65, EXIT)],
        [(40.65, -11), (40.65, LINK), (EAST, LINK)],
        # Behind the east parapet and back in front of the pier, then
        # around the front gardens, clear of the street benches and bin.
        [(28.75, EXIT), (28.75, 10.9), (EAST, LINK)],
        [(-7.6*SX, LINK), (-3.15, 16.65), (3.15, 16.65), (7.6*SX, LINK)],
    ]


def batches(street):
    by_kind = defaultdict(list)
    for kind, *pose in street.components({"parts": layout()}):
        by_kind[kind].append(pose)
    return by_kind


def place(ue):
    import install_links as street

    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name() == "PortoGaia"
    actors = street.ACTORS
    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    if old:
        assert actors.destroy_actors(old)
    for kind, rows in batches(street).items():
        if kind not in ("Paving", "Band"):
            street.batch(kind, "Ribeira", "Station", rows, tag=TAG)
            continue
        path, material, _ = courts.resources(street, kind)
        mesh = ue.EditorAssetLibrary.load_asset(path)
        surface = ue.EditorAssetLibrary.load_asset(material)
        assert mesh and surface
        actor = actors.spawn_actor_from_class(ue.PryorsScenery, ue.Vector(), ue.Rotator())
        actor.set_actor_label(f"{TAG} {kind}")
        actor.set_editor_property("tags", ["FozWorld", TAG])
        comp = actor.get_editor_property("pieces")
        comp.set_static_mesh(mesh)
        comp.set_material(0, surface)
        comp.set_cast_shadow(False)
        comp.set_collision_profile_name("NoCollision")
        transforms = [ue.Transform(location=ue.Vector(100*x, 100*y, 100*z),
                                   rotation=ue.Rotator(yaw=a), scale=ue.Vector(w, d, h))
                      for x, y, z, a, w, d, h in rows]
        comp.add_instances(transforms, False, False, False)
    actors.select_nothing()
    return verify(world)


def verify(world):
    import install_links as street
    import unreal as ue

    expected = batches(street)
    counts = {}
    probes = 0
    for actor in street.ACTORS.get_all_level_actors():
        if not actor.actor_has_tag(TAG):
            continue
        kind = actor.get_actor_label().split()[1]
        rows = expected.pop(kind)
        comp = actor.get_editor_property("pieces")
        path, material, solid = courts.resources(street, kind)
        assert comp.get_editor_property("static_mesh").get_path_name().split(".")[0] == path
        assert comp.get_num_materials() and all(comp.get_material(i) for i in range(comp.get_num_materials()))
        if material:
            assert comp.get_material(0).get_name() == material.rsplit("/", 1)[1]
        if kind == "SeatContact":
            assert comp.get_editor_property("hidden_in_game")
        assert bool(comp.is_query_collision_enabled()) == solid
        assert comp.get_instance_count() == len(rows)
        counts[kind] = len(rows)
        for i, (x, y, z, angle, w, d, h) in enumerate(rows):
            p = comp.get_instance_transform(i, world_space=True).translation
            assert math.dist((x, y, z), (p.x/100, p.y/100, p.z/100)) < .002, (kind, i)
            if kind == "Wall":
                a = math.radians(angle + (90 if w > d else 0))
                u, v = .29*math.cos(a), .29*math.sin(a)
                level = 100*(z+h/2-.025)
                start = ue.Vector(100*(x-u), 100*(y-v), level)
                end = ue.Vector(100*(x+u), 100*(y+v), level)
                assert ue.SystemLibrary.line_trace_single(world, start, end, *street.TRACE), (x, y)
                probes += 1
    assert not expected, list(expected)
    for route in routes():
        samples = []
        for (u, v), (a, b) in zip(route, route[1:]):
            n = math.ceil(math.hypot(u-a, v-b))
            for i in range(int(bool(samples)), n+1):
                samples.append((*point(u+(a-u)*i/n, v+(b-v)*i/n), Z))
        assert street.walkable(world, {"walk": samples}), ("Station approach", route)
    return dict(pieces=counts, instances=sum(counts.values()), cover_probes=probes, routes=len(routes()))

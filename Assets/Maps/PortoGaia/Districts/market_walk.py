"""Lay out the Bolhão approaches from the fitted hall and K1 building.

All lengths are in world metres. +Y faces Rua dos Clérigos. The north court
serves the two side lanes of K1, whose only door faces Rua de Passos Manuel.
The central installer owns the map, the lighting pass and every save.
"""
from collections import defaultdict
import math

import courts
import plan


TAG = "PortoMarketWalk"
LOT, SX, SY, SZ, DX, DY = plan.SITES[10]
X, Y, YAW = plan.axes(LOT)
DU, DV = plan.offset(YAW, DX, DY)
Z = plan.LOTS[LOT]["base"]
THRESHOLD = 9.325*SY
WEST, EAST = -44.28, 41.4
FRONT, REAR = 23.55, -28.15
LEFT, RIGHT = -18.45, 18.62


def point(u, v):
    dx, dy = plan.offset(YAW, u, v)
    return X + DU + dx, Y + DV + dy


def layout():
    parts = []

    def add(kind, x, y, z, turn=0, size=(1, 1, 1)):
        parts.append((kind, *point(x, y), Z+z, YAW+turn, *size))

    def block(kind, x, y, w, d, low, top, turn=0):
        add(kind, x, y, (low+top)/2, turn, (w, d, top-low))

    def strip(x0, x1, y0, y1, along_x=False):
        # The edge courses meet at T joints. There are no overlapping tiles.
        edge = .18
        length, width = (x1-x0, y1-y0) if along_x else (y1-y0, x1-x0)

        def slab(kind, u, v, w, d):
            x, y, a, b = (u, v, w, d) if along_x else (v, u, d, w)
            block(kind, x0+x, y0+y, a, b, -.04, courts.PAVE)

        n = math.ceil(length/3.6)
        for i in range(n):
            slab("Paving", length*(i+.5)/n, width/2, length/n, width-2*edge)
        for offset in (edge/2, width-edge/2):
            slab("Band", length/2, offset, length, edge)

    # A full circuit, fed by both street crossings on the west corner.
    # The long sides touch neither the awning piers nor the corner towers.
    strip(WEST-1.42, 45.3, FRONT-1.15, FRONT+1.15, True)
    strip(-49.3, 46.5, REAR-1.55, REAR+1.55, True)
    for x in (WEST, EAST):
        strip(x-1.42, x+1.42, REAR+1.55, FRONT-1.15)
    strip(-2.87, 2.87, THRESHOLD, FRONT-1.15)
    strip(-2.87, 2.87, FRONT+1.15, 28.36)
    strip(WEST-1.42, WEST+1.42, FRONT+1.15, 28.35)
    strip(-2.87, 2.87, REAR+1.55, -THRESHOLD)

    # The view through the arch ends in a planted court. The opening to
    # its right continues into a transverse walk, then either side of K1.
    strip(.15, 3.35, -39.35, REAR-1.55)
    strip(LEFT-1.33, RIGHT+1.33, -42.07, -39.35, True)
    for x in (LEFT, RIGHT):
        strip(x-1.33, x+1.33, -68.24, -42.07)
        strip(x-1.33, x+1.33, -39.35, REAR-1.55)

    def wall(x, y, length, height, turn):
        block("Wall", x, y, length, .42, -.055, height-.09, turn)
        block("Coping", x, y, length+.07, .49, height-.09, height, turn)

    def bed(x, y, w, d, top, turn, plants):
        edge, soil = .25, top-.16

        def at(u, v):
            a, b = plan.offset(turn, u, v)
            return x+a, y+b

        block("Soil", x, y, w-2*edge, d-2*edge, -.05, soil, turn)
        for kind, low, high, lip in (("Wall", -.05, top-.09, 0),
                                     ("Coping", top-.09, top, .03)):
            for sign in (-1, 1):
                block(kind, *at(0, sign*(d-edge)/2),
                      w+2*lip, edge+2*lip, low, high, turn)
                block(kind, *at(sign*(w-edge)/2, 0),
                      edge+2*lip, d-2*(edge+lip), low, high, turn)
        for i, (kind, u, v, size) in enumerate(plants):
            add(kind, *at(u, v), soil-.025, turn+i*137+int(x*7), (size,)*3)

    # Leave the fanlight, the actual portal and a clear aisle under the
    # awnings. The two outer resting places differ in length and height.
    bed(-30.8, 26.81, 4.65, 2.1, .77, 0,
        [("Olive", -.51, .03, 1.03), ("Shrub", .75, .21, .53),
         ("Rosemary", 1.45, -.24, .45), ("Rosemary", -1.5, -.11, .38)])
    add("Bench", -30.62, 25.26, 0, -90)
    wall(-14.65, 26.02, 4.1, .89, 0)
    add("PortoCorujeira", -14.33, 25.32, 0, -90)
    add("StreetLamp", -8.67, 27.01, 0, -35)
    add("StreetLamp", 8.67, 27.01, 0, -145)
    bed(19.2, 26.74, 6.05, 2.02, .66, 0,
        [("Rosemary", -2.04, .13, .52), ("Shrub", -1.01, -.16, .64),
         ("Rosemary", .22, .06, .48), ("Olive", 1.24, 0, .87),
         ("Rosemary", 2.14, -.25, .46)])
    add("Bench", 18.41, 25.25, 0, -90)
    add("LitterBin", 23.51, 26.38, 0, -90)
    add("PortoCorujeira", 32.84, 26.27, 0, -90)

    # Return walls, not a row of identical islands along the flanks.
    bed(-48.47, 9.5, 5.94, 2.9, .93, 90,
        [("Cork", .77, 0, 1.08), ("Rosemary", -2.1, .44, .54),
         ("Shrub", -1.37, -.35, .59), ("Rosemary", -.21, .48, .57),
         ("Shrub", 2.04, -.44, .49)])
    add("Bench", -46.54, 9.2, 0)
    wall(-40.34, -9.93, 6.12, 1.08, 90)
    add("StreetLamp", -48.6, -20.45, 0, 24)
    wall(45.18, 12.77, 5.58, .92, 90)
    add("StreetLamp", 46.63, 7.16, 0, -153)
    bed(47.26, -9.62, 6.2, 3.34, 1.05, 64,
        [("Oak", -.54, -.28, 1.06), ("Olive", 1.76, .25, .79),
         ("Rosemary", -1.95, .53, .59), ("Shrub", .72, -.64, .62),
         ("Rosemary", -.16, .76, .51)])
    add("PortoCorujeira", 44.65, -9.07, 0, 180)

    # At the back of the market, a tall central oak frames the arch.
    # Low side cover leaves the line to the eastern passage open.
    bed(-4.84, -34.04, 6.5, 4.12, 1.05, -4,
        [("Oak", 1.33, .02, 1.39), ("Olive", -1.72, -.35, .86),
         ("Rosemary", -2.31, .87, .62), ("Shrub", -.78, 1.18, .56),
         ("Rosemary", .35, -.99, .61), ("Shrub", 2.26, 1.07, .65),
         ("Rosemary", 2.35, -1.17, .61), ("Shrub", -1.72, 1.02, .72),
         ("Rosemary", .53, 1.09, .64), ("Shrub", -.68, -.94, .64)])
    add("Bench", -4.25, -31.43, 0, 86)
    wall(-10.93, -36.21, 4.36, .86, 17)
    add("StreetLamp", -11.48, -31.83, 0, 17)
    bed(10.98, -35.12, 5.52, 2.95, .71, -19,
        [("Rosemary", -1.91, .21, .65), ("Shrub", -.82, -.41, .61),
         ("Rosemary", .28, .36, .58), ("Shrub", 1.42, -.39, .57),
         ("Rosemary", 1.94, .46, .45), ("Oak", .73, -.21, 1.21)])
    add("PortoCorujeira", 11.49, -33.15, 0, 71)
    add("StreetLamp", 7.24, -32.17, 0, 132)

    # The outer beds turn towards the two streets. Keep the corner shop
    # perimeter and the approaches to the neighbouring doors free.
    bed(-32.71, -35.61, 6.36, 3.65, .88, 39,
        [("Cork", .67, .14, 1.17), ("Shrub", -1.66, -.62, .68),
         ("Rosemary", -2.27, .57, .51), ("Rosemary", -.67, .78, .65),
         ("Shrub", 2.13, -.83, .67)])
    add("Bench", -34.42, -33.96, 0, 129)
    wall(-25.78, -24.59, 5.23, .95, 0)
    add("StreetLamp", -38.49, -31.95, 0, 35)
    bed(31.52, -33.81, 5.54, 3.14, 1.12, -32,
        [("Olive", -.83, 0, 1.17), ("Rosemary", -1.82, -.59, .54),
         ("Rosemary", .09, .66, .46), ("Shrub", 1.52, -.56, .63),
         ("Rosemary", 1.79, .53, .48)])
    wall(25.46, -24.81, 4.32, .76, 0)
    add("StreetLamp", 36.68, -32.58, 0, 148)
    # K1 faces north. Shade the approaches without implying a door in its
    # rear wall. The paired western beds leave a shortcut towards lot 226.
    bed(-23.06, -47.82, 6.41, 3.32, .91, 83,
        [("Cork", .81, .02, 1.34), ("Shrub", -2.05, -.68, .69),
         ("Rosemary", -2.18, .45, .68), ("Shrub", -1.32, .24, .81),
         ("Rosemary", -.67, -.66, .7), ("Shrub", .12, .51, .62),
         ("Rosemary", 1.76, -.59, .54), ("Shrub", 2.25, .48, .57)])
    add("Bench", -20.88, -48.2, 0, -7)
    bed(-21.86, -60.04, 5.18, 2.49, .72, 91,
        [("Olive", -.92, .08, 1.02), ("Rosemary", -1.61, -.45, .58),
         ("Shrub", .1, -.37, .62), ("Rosemary", .37, .38, .68),
         ("Shrub", 1.31, .12, .73), ("Rosemary", 1.78, -.43, .39)])
    add("StreetLamp", -21.6, -55.34, 0, 27)
    bed(22.84, -49.51, 8.88, 3.52, .78, 82,
        [("Oak", 2.41, .47, 1.29), ("Cork", -2.03, .41, 1.16),
         ("Rosemary", -3.48, .41, .69), ("Shrub", -3.14, -.56, .64),
         ("Rosemary", -1.47, -.74, .67), ("Shrub", -.74, .62, .72),
         ("Rosemary", -.25, -.45, .79), ("Shrub", .4, .58, .77),
         ("Rosemary", 1.01, -.56, .63), ("Shrub", 1.39, .55, .61),
         ("Rosemary", 2.41, -.71, .72), ("Shrub", 3.5, .28, .63)])
    add("PortoCorujeira", 20.65, -49.14, 0, 172)
    return parts


def routes():
    # Keep both actual doors, both flanks, and exits to all four streets.
    return [
        [(0, 28.97), (0, 8.65*SY)],
        [(0, -8.65*SY), (0, REAR), (1.75, -32), (1.75, -40.71)],
        [(WEST, 28.95), (WEST, REAR), (EAST, REAR), (EAST, FRONT),
         (WEST, FRONT), (-51.63, 21.18)],
        [(-50.64, REAR), (48.36, REAR)],
        [(-42.25, 28.64), (44.62, 28.64)],
        [(-38.63, 21.41), (-38.63, -23.15), (-32, -25), (-31, REAR)],
        [(38.43, 22.14), (38.43, -23.9), (34, REAR)],
        [(LEFT, REAR), (LEFT, -68.25), (2, -68.25),
         (RIGHT, -68.25), (RIGHT, REAR)],
        [(LEFT, -40.71), (RIGHT, -40.71)],
        [(LEFT, -54.03), (-29, -54.03), (-30.7, -43.2), (-28, -40.71)],
        [(RIGHT, -56.2), (25.7, -56.2), (27, -46.6), (27, -40.71)],
        [(-42.8, REAR), (-42.8, -38.8), (-25, -40.71), (LEFT, -40.71)],
        [(RIGHT, -40.71), (31, -40.71), (37, -37), (43, REAR)],
        [(0, REAR), (-14.4, -31.18), (-14.4, -40.71)],
        [(0, REAR), (14.84, -31.38), (14.84, -40.71)],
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
            street.batch(kind, "Ribeira", "Market", rows, tag=TAG)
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
            if kind in ("Wall", "SeatContact"):
                a = math.radians(angle + (90 if w > d else 0))
                r = min(w, d)/2+.07
                u, v = r*math.cos(a), r*math.sin(a)
                level = 100*(z+h/2-.025 if kind == "Wall" else z)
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
        assert street.walkable(world, {"walk": samples}), ("Market approach", route)
    return dict(pieces=counts, instances=sum(counts.values()), cover_probes=probes, routes=len(routes()))

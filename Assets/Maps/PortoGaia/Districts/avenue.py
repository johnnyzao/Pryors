"""Fit the Câmara, Boavista and Sé footways to the current Porto streets.

Metres along and across each street segment. The central installer owns the
level save. All walks use the existing level ground and keep both kerbs open.
"""
from collections import defaultdict
import math

import courts
import plan


TAG = "PortoAvenue"
Z = plan.JUNCTION[2]
ROADS = plan.DATA["roads"]
WEST, BEND, NORTH, HALL, SOUTH = (
    ROADS[12]["p"][3:5], ROADS[33]["p"][:2], ROADS[33]["p"][1:3],
    ((-3, -717), (21, -721)), ROADS[27]["p"][-1:-3:-1],
)


def bearing(line):
    (x, y), (a, b) = line
    return math.degrees(math.atan2(b-y, a-x))


def at(line, along, across):
    x, y = line[0]
    dx, dy = plan.offset(bearing(line), along, across)
    return x + dx, y + dy


def layout():
    parts, walks = [], []

    def add(kind, line, u, v, z, turn=0, scale=(1, 1, 1)):
        parts.append((kind, *at(line, u, v), Z+z, bearing(line)+turn, *scale))

    def block(kind, line, u, v, w, d, low, high):
        add(kind, line, u, v, (low+high)/2, scale=(w, d, high-low))

    def path(line, start, end, side, width=2.85):
        # Abutting strips leave a gap at the existing StreetLinks crossing.
        n = math.ceil((end-start)/3.4)
        length = (end-start)/n
        edge = .18
        for i in range(n):
            u = start + length*(i+.5)
            block("Paving", line, u, side, length, width-2*edge, -.04, courts.PAVE)
        for sign in (-1, 1):
            block("Band", line, (start+end)/2, side+sign*(width-edge)/2,
                  end-start, edge, -.04, courts.PAVE)
        return at(line, start, side), at(line, end, side)

    def turn(previous, following, margin, width):
        line = previous[1], following[0]
        path(line, margin, math.dist(*line)-margin, 0, width)

    # Follow the west pavement around the curve to the side of City Hall.
    # The break between the two garden walls opens onto the diagonal alley.
    west = path(WEST, 17.4, 67.5, -17.2)
    low = path(BEND, 16, 31.4, -17.15)
    high = path(BEND, 42, 63.4, -17.15)
    north = path(NORTH, 7, 57, -17.15)
    hall = path(HALL, -1, 16.6, .7, 3)
    turn(west, low, .94, 2.3)
    turn(high, north, .51, 2.5)
    walks.append((*west, *low, *high, *north, *reversed(hall)))

    # The opposite footway serves the two frontages above the east fork.
    east = path(BEND, 39, 68, 17.15)
    row = path(NORTH, 2, 47.5, 17.15)
    turn(east, row, .63, 2.5)
    walks.append((*east, *row))

    # Keep both the centre and the diagonal of the cathedral court clear.
    south = path(WEST, 6.8, 65.7, 17.1)
    side = path(SOUTH, 20.25, 65, 16.57, 2.4)
    walks.append((*south, *side))

    def bed(line, u, v, length, width, top, tree, yaw, size):
        # Granite on all four sides. The coping projects beyond the courses.
        edge = .24
        soil = top - .14
        block("Soil", line, u, v, length-2*edge, width-2*edge, -.04, soil)
        for kind, bottom, height, lip in (("Wall", -.04, top-.09, 0),
                                          ("Coping", top-.09, top, .03)):
            for sign in (-1, 1):
                block(kind, line, u, v+sign*(width-edge)/2, length+2*lip,
                      edge+2*lip, bottom, height)
                block(kind, line, u+sign*(length-edge)/2, v, edge+2*lip,
                      width-2*(edge+lip), bottom, height)
        add(tree, line, u, v, soil, yaw, (size,)*3)
        for sign in (-1, 1):
            scale = min(.67, (width-2*edge)*.38)
            herb = "Shrub" if sign == 1 and length > 4.5 else "Rosemary"
            add(herb, line, u+sign*length*.28, v-sign*.10, soil-.025,
                yaw+sign*138, (scale,)*3)

    def wall(line, u, v, length, top):
        # End the parapet in a taller pier facing the opening.
        block("Wall", line, u-.22, v, length-.44, .36, -.04, top-.09)
        block("Coping", line, u-.235, v, length-.41, .42, top-.09, top)
        block("Wall", line, u+(length-.44)/2, v, .44, .46, -.04, top+.08)
        block("Coping", line, u+(length-.44)/2, v, .50, .52, top+.08, top+.18)

    # Stagger the short walls and trees on either side of Rua dos Clérigos.
    # The wider triangle at the inner corner has a seat back from the kerb.
    bed(WEST, 21.8, -14.4, 3.4, 1.90, .64, "Olive", 114, .97)
    wall(WEST, 35.9, -14.35, 2.8, .91)
    bed(WEST, 51.25, -14, 4.4, 2.1, .96, "Oak", 17, 1.08)
    bed(WEST, 54.8, -22.4, 5.05, 2.5, .76, "Olive", 46, 1.1)
    add("Bench", WEST, 54.05, -14, 0)
    add("Bench", WEST, 54.8, -20.56, 0, 90)
    bed(WEST, 9, 14.4, 4.1, 2.12, .87, "Oak", 134, 1.05)
    bed(WEST, 22.5, 14.22, 4.4, 2.05, .72, "Oak", -38, 1.15)
    bed(WEST, 42, 14, 3.85, 2.1, .53, "Olive", 89, .93)
    add("Bench", WEST, 39.46, 14, 0, 180)
    wall(WEST, 58.8, 15, 3, .81)
    wall(SOUTH, 45, 13.3, 4.7, .92)
    add("Bench", SOUTH, 41.95, 13.3, 0, 180)

    # Leave an escape on either side of the bend. The lower olive crowns
    # face the roundabout and the larger cork oak sits in the eastern pocket.
    bed(BEND, 22.65, -14.4, 3.85, 1.9, .64, "Olive", -61, .94)
    bed(BEND, 49, -14, 4.7, 2.15, .95, "Oak", 71, 1.16)
    add("Bench", BEND, 52, -14, 0)
    wall(BEND, 57.3, -14, 4.7, .98)
    bed(BEND, 46, 14, 4.7, 2.15, .84, "Oak", -12, 1.06)
    add("Bench", BEND, 49.05, 14, 0)
    bed(BEND, 50, 24, 6.6, 2.9, .89, "Cork", 147, 1.15)
    add("Bench", BEND, 50, 22, 0, -90)
    bed(BEND, 67, 14, 4.7, 2.15, .89, "Oak", 123, 1.11)

    # The doorway opposite the western pair and the north exit remain open.
    bed(NORTH, 24.3, -14, 3.85, 1.95, .75, "Olive", 166, 1.04)
    wall(NORTH, 33.3, -14, 3.55, .94)
    bed(NORTH, 7, 14, 4.7, 2.15, .92, "Oak", -45, 1.13)
    bed(NORTH, 28, 14, 4.7, 2.15, .81, "Oak", 62, 1.07)
    add("Bench", NORTH, 31, 14, 0)
    bed(HALL, 4, 3.68, 6.6, 2.5, .96, "Cork", 78, 1.04)
    add("Bench", HALL, 7.9, 3.68, 0)
    bed(HALL, 7, -3.47, 4.7, 2.15, .72, "Olive", 26, 1.11)

    # Test the passages between cover and the back of each planted corner.
    for line, along, start, end in (
            (WEST, 48, -22, -11.8), (WEST, 35.4, 11.8, 23),
            (BEND, 53.62, -18.3, -11.8), (BEND, 42.15, 11.8, 23),
            (NORTH, 29, -18.3, -11.8), (HALL, 11, -.8, 4.8),
            (SOUTH, 38, 11.8, 19.8)):
        walks.append((at(line, along, start), at(line, along, end)))
    return parts, walks


def batches(street):
    parts, walks = layout()
    rows = defaultdict(list)
    for kind, *pose in street.components({"parts": parts}):
        rows[kind].append(pose)
    return rows, walks


def place(ue):
    import install_links as street

    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name() == "PortoGaia"
    actors = street.ACTORS
    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    if old:
        assert actors.destroy_actors(old)
    for kind, rows in batches(street)[0].items():
        if kind not in ("Paving", "Band"):
            street.batch(kind, "Ribeira", "Centre", rows, tag=TAG)
            continue
        path, material, _ = courts.resources(street, kind)
        asset = ue.EditorAssetLibrary.load_asset(path)
        surface = ue.EditorAssetLibrary.load_asset(material)
        assert asset and surface
        actor = actors.spawn_actor_from_class(ue.PryorsScenery, ue.Vector(), ue.Rotator())
        actor.set_actor_label(f"{TAG} {kind}")
        actor.set_editor_property("tags", ["FozWorld", TAG])
        comp = actor.get_editor_property("pieces")
        comp.set_static_mesh(asset)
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

    expected, walks = batches(street)
    counts = {}
    probes = 0
    for actor in street.ACTORS.get_all_level_actors():
        if not actor.actor_has_tag(TAG):
            continue
        kind = actor.get_actor_label().split()[1]
        rows = expected.pop(kind)
        path, material, solid = courts.resources(street, kind)
        comp = actor.get_editor_property("pieces")
        assert comp.get_editor_property("static_mesh").get_path_name().split(".")[0] == path
        assert comp.get_instance_count() == len(rows) and bool(comp.is_query_collision_enabled()) == solid
        assert comp.get_num_materials() and all(comp.get_material(i) for i in range(comp.get_num_materials()))
        if material:
            assert comp.get_material(0).get_name() == material.rsplit("/", 1)[1]
        if kind == "SeatContact":
            assert comp.get_editor_property("hidden_in_game")
        counts[kind] = len(rows)
        for i, (x, y, z, a, w, d, h) in enumerate(rows):
            p = comp.get_instance_transform(i, world_space=True).translation
            assert math.dist((x, y, z), (p.x/100, p.y/100, p.z/100)) < .002, (kind, i)
            if kind == "Wall":
                # Check the wall itself above the soil and below its coping.
                u, v = plan.offset(a + (90 if w > d else 0), min(w, d)/2+.06, 0)
                level = 100*(z+h/2-.025)
                start = ue.Vector(100*(x-u), 100*(y-v), level)
                end = ue.Vector(100*(x+u), 100*(y+v), level)
                assert ue.SystemLibrary.line_trace_single(world, start, end, *street.TRACE), (x, y)
                probes += 1
    assert not expected, list(expected)
    for route in walks:
        samples = []
        for (x, y), (a, b) in zip(route, route[1:]):
            n = math.ceil(math.hypot(a-x, b-y))
            for i in range(int(bool(samples)), n+1):
                samples.append((x+(a-x)*i/n, y+(b-y)*i/n, Z))
        assert street.walkable(world, {"walk": samples}), ("Blocked avenue", route)
    return dict(pieces=counts, instances=sum(counts.values()), routes=len(walks), cover_probes=probes)

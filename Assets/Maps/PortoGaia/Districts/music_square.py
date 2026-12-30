"""Plant the two approaches and side walks of the expanded Casa da Música.

Use the built street profiles, deck and approaches. All dimensions below are
metres in the entrance frame. The district installer handles lights and saving.
"""
from collections import defaultdict
import math

import music_walk as walk


TAG = "PortoMusicSquare"
DECK = .025 * walk.SZ
# Follow the expansion joints in CasaDaMusica/build.py, including the offset
# of the first transverse joint from the edge of the deck.
BAY = 1.04 * walk.SX
INNER = 5 * BAY
OUTER = 8 * BAY
CENTRE = (INNER + OUTER) / 2


def joint(index):
    return (-14.6 + index * 1.04) * walk.SY


def layout():
    parts = []

    def add(kind, x, y, z, turn=0, size=(1, 1, 1)):
        parts.append((kind, *walk.point(x, y), walk.Z + z, walk.YAW + turn, *size))

    def block(kind, x, y, width, depth, low, high):
        add(kind, x, y, (low+high)/2, size=(width, depth, high-low))

    def plant(kind, x, y, surface, turn, scale):
        add(kind, x, y, surface, turn, (scale,)*3)

    def bed(x, y, width, depth, floor, height):
        edge = .24
        upper = floor + height
        soil = upper - .14
        block("Soil", x, y, width-2*edge, depth-2*edge, floor-.10, soil)
        for kind, low, high, lip in (("Wall", floor-.10, upper-.09, 0),
                                     ("Coping", upper-.09, upper, .03)):
            for sign in (-1, 1):
                block(kind, x, y+sign*(depth-edge)/2,
                      width+2*lip, edge+2*lip, low, high)
                block(kind, x+sign*(width-edge)/2, y,
                      edge+2*lip, depth-2*(edge+lip), low, high)
        return soil

    # Shorten the western bed by one course to leave the diagonal from
    # Boavista clear. One seat in each pair looks out, the other faces in.
    for sign, start, height, tree, turn, scale in (
            (-1, 2, .78, "Oak", 110, 1.36), (1, 1, .91, "Cork", 60, 1.23)):
        x = sign*CENTRE
        y = (joint(start)+joint(4))/2
        depth = joint(4) - joint(start)
        soil = bed(x, y, OUTER-INNER, depth, DECK, height)
        plant(tree, x, y, soil, turn, scale)
        for i, (u, v) in enumerate(((-1.04, -.48), (1.1, -.37), (1.12, .43),
                                    (.22, .45), (-1.12, .39))):
            kind = "Shrub" if i == 2 else "Rosemary"
            plant(kind, x+sign*u, y+v*depth/2, soil-.025, turn+i*137, .49 if i%2 else .57)
        add("Bench", x, joint(start)-.57, DECK, -90)
        add("Bench", sign*(INNER-.57), joint(3), DECK, 180 if sign > 0 else 0)

    # Keep both lamp arms outside the crowns and away from the handrails.
    add("StreetLamp", -8.6*BAY, joint(1)+.42, DECK, -90)
    add("StreetLamp", 8.6*BAY, joint(5)+.33, DECK, 0)

    # Keep both angles of the stair visible from the street. Vary the
    # heights and offset the walls opposite the main north-south opening.
    for x, y, width, height, count in (
            (-5*BAY, walk.DECK-7.22, 2.4*BAY, .79, 3),
            (6*BAY, walk.DECK-8.75, 3.65*BAY, .95, 5),
            (11.85, walk.REAR+2.92, 4.85, .86, 3),
            (-12.80, walk.REAR+3.00, 5.85, .76, 4)):
        soil = bed(x, y, width, 1.58, walk.courts.PAVE, height)
        for i in range(count):
            u = (i/(count-1)-.5)*(width-1.42)
            plant("Rosemary", x+u, y+(-1)**i*.08, soil-.025, 53+i*137, .41+.05*(i%3))

    # Leave an uninterrupted inner lane on each side of the building.
    # Stagger the end seats and tree trunks to break the long sight lines
    # from the avenue without blocking the rear door or the handrails.
    for x, y, width, depth, height, tree, turn, scale, end in (
            (-23.40, -11.60, 1.88, 5.30, .88, "Olive", 132, 1.04, -1),
            (-23.36, 9.20, 1.86, 4.68, .69, "Olive", 23, .95, 1),
            (24.90, -8.0, 2.58, 4.78, .76, "Oak", 167, 1.10, 1),
            (24.78, 10.1, 2.66, 5.10, .95, "Cork", 63, 1.02, -1)):
        soil = bed(x, y, width, depth, walk.courts.PAVE, height)
        plant(tree, x, y+.18*end, soil, turn, scale)
        for sign in (-1, 1):
            plant("Rosemary", x+.08*sign, y+sign*depth*.30, soil-.025,
                  turn+sign*73, .49 if x < 0 else .58)
        add("Bench", x, y+end*(depth/2+.58), walk.courts.PAVE, 90*end)
    add("StreetLamp", -23.90, 19.80, walk.courts.PAVE, 0)
    add("StreetLamp", 25., -18.95, walk.courts.PAVE, 180)
    return parts


def routes():
    # Keep the original public crossing, the rear entrance and both flanks
    # open after placing the street furniture and the bench contacts.
    return [
        *walk.routes(),
        [(0, 11.76*walk.SY), (0, walk.BACK), (0, walk.SOUTH)],
        [(-21.05, walk.BACK), (22., walk.BACK)],
        *[[(sign*6.70, walk.CROSS), (sign*6.70, -15.30), (sign*18., -15.30)]
          for sign in (-1, 1)],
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
        street.batch(kind, "Ribeira", "Music", rows, tag=TAG)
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
        assert comp.get_editor_property("static_mesh").get_path_name().split(".")[0] == street.mesh(kind)
        assert comp.get_num_materials() and all(comp.get_material(i) for i in range(comp.get_num_materials()))
        if kind in street.SURFACES:
            assert comp.get_material(0).get_name() == street.SURFACES[kind].rsplit("/", 1)[1]
        if kind == "SeatContact":
            assert comp.get_editor_property("hidden_in_game")
        solid = kind not in street.SOFT and kind != "Bench"
        assert bool(comp.is_query_collision_enabled()) == solid
        assert comp.get_instance_count() == len(rows)
        counts[kind] = len(rows)
        for i, (x, y, z, angle, w, d, h) in enumerate(rows):
            p = comp.get_instance_transform(i, world_space=True).translation
            assert math.dist((x, y, z), (p.x/100, p.y/100, p.z/100)) < .002, (kind, i)
            if kind == "Wall":
                # Probe below the cap but above the recessed soil.
                a = math.radians(angle + (90 if w > d else 0))
                u, v = .21*math.cos(a), .21*math.sin(a)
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
                samples.append((*walk.point(u+(a-u)*i/n, v+(b-v)*i/n), walk.Z))
        assert street.walkable(world, {"walk": samples}), ("Music square", route)
    return dict(pieces=counts, instances=sum(counts.values()), cover_probes=probes, routes=len(routes()))

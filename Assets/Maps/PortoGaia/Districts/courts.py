"""Fit two furnished courts to the level ground left by the Porto site moves.

The caller places the new landmarks first and owns all level saves. Distances
are in metres. In each lot local +X faces its street, +Y points along the kerb.
"""
from collections import defaultdict
import math

import plan


TAG = "PortoCourts"
SURFACES = {
    "Paving": "Environments/PortoBridge/M_Bridge_Walk",
    "Band": "Environments/PortoBridge/M_Bridge_Granite",
    "Turf": "Environments/Ground/M_Ground_Pad",
}
# The existing landscape remains the walking surface, as in the six squares.
PAVE = .015
ROUTES = {
    241: (
        ((13, 0), (-13, 0)),                  # Rua de Belomonte to the rear lane
        ((6, -18), (-6, 18)),                 # diagonal between the two islands
        ((13, 11.6), (-12, 11.6)),
        ((-11.6, -12), (-11.6, 17)),
    ),
    454: (
        ((13, 0), (-14, 0)),                  # avenue to the western lane
        ((1, -14), (1, 7.8), (13, 7.8)),      # Rua dos Clérigos to the cathedral
        ((12, -12), (0, 0), (-13, 0)),        # approach from the roundabout
        ((-10.4, -13), (-10.4, 7.8), (1, 7.8)),
    ),
}


def point(lot, x, y):
    cx, cy, angle = plan.axes(lot)
    u, v = plan.offset(angle + 90, x, y)
    return cx + u, cy + v


def layout(lot):
    """Keep the planting behind actual masonry. No invisible cover volumes."""
    parts = []
    floor = plan.LOTS[lot]["base"]
    yaw = plan.axes(lot)[2] + 90

    def add(kind, x, y, z, angle=0, size=(1, 1, 1)):
        parts.append((kind, *point(lot, x, y), floor + z, yaw + angle, *size))

    def stone(kind, x, y, width, depth, bottom, top):
        add(kind, x, y, (bottom + top) / 2, size=(width, depth, top - bottom))

    def island(x, y, width, depth, height, trees, bushes):
        # A recessed planting bed with V3 granite courses and a projecting cap.
        edge = .27
        soil = height - .14
        stone("Turf", x, y, width - 2*edge, depth - 2*edge, -.04, soil)
        for kind, bottom, top, lip in (("Wall", -.04, height - .09, 0),
                                       ("Coping", height - .09, height, .035)):
            for side in (-1, 1):
                stone(kind, x, y + side*(depth - edge)/2,
                      width + 2*lip, edge + 2*lip, bottom, top)
                stone(kind, x + side*(width - edge)/2, y,
                      edge + 2*lip, depth - 2*(edge + lip), bottom, top)
        for kind, u, v, angle, scale in trees:
            add(kind, x + u, y + v, soil, angle, (scale,)*3)
        for i, (u, v, scale) in enumerate(bushes):
            kind = "Shrub" if i % 3 == 1 else "Rosemary"
            add(kind, x + u, y + v, soil, (lot + i*137) % 360, (scale,)*3)

    # Flush, abutting stone strips run out to the pavement. The two granite
    # courses continue on either side of the uninterrupted cross passage.
    reach = 14.5 if lot == 241 else 9.5
    for side in (-1, 1):
        stone("Band", 0, side*(reach - .12), 19, .24, -.04, PAVE)
        stone("Band", 0, side*1.86, 19, .20, -.04, PAVE)
        stone("Paving", 0, side*(reach + 1.72)/2, 19, reach - 2.20, -.04, PAVE)
    stone("Paving", 0, 0, 19, 3.52, -.04, PAVE)

    if lot == 241:
        # Opposite corners leave the long view down the diagonal. The lower
        # seat backs face the stonework and both seats look into the crossing.
        island(-4.3, -7.2, 6.3, 4.4, .94,
               [("Oak", -1.54, -.28, 29, 1.14), ("Olive", 1.61, .44, 153, .92)],
               [(-2.2, 1.02, .65), (-.6, 1.1, .53), (.04, -.92, .74),
                (1.19, -1.05, .61), (2.27, -.63, .49), (.46, .74, .6)])
        island(4.1, 6.1, 5.8, 4.6, .84,
               [("Cork", .32, .15, 135, 1.12)],
               [(-1.86, -.93, .61), (-1.71, .35, .57), (-.84, 1.22, .62),
                (1.6, 1.08, .74), (1.91, -.46, .55), (.9, -1.15, .55)])
        add("Bench", -4.25, -4.46, PAVE, 90)
        add("Bench", 4.1, 3.26, PAVE, -90)
        add("StreetLamp", -7.8, 9.5, PAVE, -32)
        add("StreetLamp", 7.8, -9.5, PAVE, 148)
    else:
        # A split garden against the western lane keeps the cathedral side
        # open. The central break connects the avenue straight to the lane.
        island(-4.65, -4.9, 5.5, 4.6, .99,
               [("Cork", -.45, -.23, 24, 1.05)],
               [(-1.61, 1.1, .69), (-.41, 1.31, .48), (.93, .88, .66),
                (1.56, -.38, .69), (1.07, -1.3, .46)])
        island(-4.65, 4.28, 5.5, 3.4, .78,
               [("Oak", .67, -.18, -38, 1.1)],
               [(-1.73, -.64, .62), (-1.4, .5, .61), (-.34, .71, .43),
                (1.62, .62, .54)])
        island(6.32, 4.28, 2.55, 2.55, .46,
               [("Olive", 0, 0, 195, .93)], [(-.55, .48, .33), (.52, -.48, .34)])
        add("Bench", -1.37, -4.92, PAVE)
        add("Bench", -1.37, 4.28, PAVE)
        add("Bench", 4.51, 4.28, PAVE, 180)
        add("StreetLamp", 8.22, -2.94, PAVE, 194)
        add("StreetLamp", -8.13, 2.59, PAVE, -55)
    return parts


def batches(street):
    rows = defaultdict(list)
    for lot in ROUTES:
        # Use the same authored bench seat and backrest contacts as StreetLinks.
        for kind, *pose in street.components({"parts": layout(lot)}):
            rows[kind].append(pose)
    return rows


def resources(street, kind):
    path = street.BOX if kind in SURFACES else street.mesh(kind)
    material = SURFACES.get(kind) or street.SURFACES.get(kind)
    solid = kind not in street.SOFT and kind not in ("Paving", "Band", "Bench")
    return path, "/Game/Pryors/" + material if material else None, solid


def place(ue):
    import install_links as street

    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name() == "PortoGaia"
    previous = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    if previous:
        assert actors.destroy_actors(previous)
    for kind, poses in batches(street).items():
        path, material, solid = resources(street, kind)
        asset = ue.EditorAssetLibrary.load_asset(path)
        assert asset, path
        actor = actors.spawn_actor_from_class(ue.PryorsScenery, ue.Vector(), ue.Rotator())
        actor.set_actor_label(f"{TAG} {kind}")
        actor.set_editor_property("tags", ["FozWorld", TAG])
        comp = actor.get_editor_property("pieces")
        comp.set_static_mesh(asset)
        if material:
            mat = ue.EditorAssetLibrary.load_asset(material)
            assert mat, material
            comp.set_material(0, mat)
        comp.set_cast_shadow(kind in street.TREES or kind == "Wall")
        if kind == "SeatContact":
            comp.set_editor_property("hidden_in_game", True)
        if kind in street.SOFT:
            comp.set_cull_distances(12500, 16000)
        actor.set_actor_enable_collision(solid)
        comp.set_collision_profile_name("BlockAll" if solid else "NoCollision")
        if solid:
            comp.set_collision_enabled(ue.CollisionEnabled.QUERY_AND_PHYSICS)
        transforms = [ue.Transform(location=ue.Vector(x*100, y*100, z*100),
                                   rotation=ue.Rotator(yaw=a), scale=ue.Vector(w, d, h))
                      for x, y, z, a, w, d, h in poses]
        comp.add_instances(transforms, False, False, False)
    actors.select_nothing()
    return verify(world)


def verify(world):
    import install_links as street
    import unreal as ue

    expected = batches(street)
    counts = {}
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if not actor.actor_has_tag(TAG):
            continue
        kind = actor.get_actor_label().split()[1]
        rows = expected.pop(kind)
        path, material, solid = resources(street, kind)
        comp = actor.get_editor_property("pieces")
        assert comp.get_editor_property("static_mesh").get_path_name().split(".")[0] == path
        assert comp.get_instance_count() == len(rows) and bool(comp.is_query_collision_enabled()) == solid
        assert comp.get_num_materials() and all(comp.get_material(i) for i in range(comp.get_num_materials()))
        if material:
            assert comp.get_material(0).get_name() == material.rsplit("/", 1)[1]
        if kind == "SeatContact":
            assert comp.get_editor_property("hidden_in_game")
        for i, (x, y, z, *_) in enumerate(rows):
            p = comp.get_instance_transform(i, world_space=True).translation
            assert math.dist((x, y, z), (p.x/100, p.y/100, p.z/100)) < .002, (kind, i)
        counts[kind] = len(rows)
    assert not expected, list(expected)
    probes = routes = 0
    for lot, paths in ROUTES.items():
        base = plan.LOTS[lot]["base"]
        for path in paths:
            walk = [(*point(lot, u, v), base) for u, v in path]
            assert street.walkable(world, {"walk": walk}), ("Blocked court", lot, walk)
            routes += 1
        for kind, x, y, z, a, w, d, h in layout(lot):
            if kind != "Wall":
                continue
            # Cross each stone face just below the cap, above the soil.
            theta = math.radians(a + (90 if w > d else 0))
            dx, dy = .26*math.cos(theta), .26*math.sin(theta)
            level = (z + h/2 - .025) * 100
            start = ue.Vector((x-dx)*100, (y-dy)*100, level)
            end = ue.Vector((x+dx)*100, (y+dy)*100, level)
            assert ue.SystemLibrary.line_trace_single(world, start, end, *street.TRACE), (lot, x, y)
            probes += 1
    return dict(pieces=counts, instances=sum(counts.values()), routes=routes, cover_probes=probes)

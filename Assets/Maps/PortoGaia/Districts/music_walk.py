"""Join the Casa da Música stair to the Rua do Pilar pavements.

Use the existing street and deck collision. Only the central installer saves
the world. All distances below are in metres in the rotated entrance frame.
"""
import math

import courts
import plan


TAG = "PortoMusicWalk"
X, Y, Z, YAW = plan.MUSIC
SX, SY, SZ = plan.SITES[22][1:4]
# Authored deck, first riser and guard centres in CasaDaMusica/build.py.
DECK = -14.85 * SY
STEP = -11.94 * SY
RAIL = 2.56 * SX
# Surveyed tie-in on the Rua do Pilar approach.
WEST, NORTH = -27.40, -48.5
HALF = 9.85 * SX
LEFT, EAST = -24.80, 26.80
REAR = -DECK
CROSS = DECK - 2.06
BACK = REAR + .98
SOUTH = 34.30
BAND = .22


def point(u, v):
    a, b = plan.offset(YAW, u, v)
    return X + a, Y + b


def layout():
    """Partition the forecourt without coplanar overlaps or new kerbs."""
    groups = {"Paving": [], "Band": []}

    def slab(kind, left, right, far, near, top=courts.PAVE):
        assert left < right and far < near
        x, y = point((left + right) / 2, (far + near) / 2)
        # On the south-east corner the terrain falls away by five centimetres.
        # Sink the sides below grade. The original ground remains the collider.
        bottom = -.10
        groups[kind].append((x, y, Z + (top+bottom)/2, right-left, near-far, top-bottom))

    def lengthwise(left, right, far, near):
        slab("Band", left, left+BAND, far, near)
        slab("Paving", left+BAND, right-BAND, far, near)
        slab("Band", right-BAND, right, far, near)

    def across(left, right, far, near):
        slab("Band", left, right, far, far+BAND)
        slab("Paving", left, right, far+BAND, near-BAND)
        slab("Band", left, right, near-BAND, near)

    # Offset the two stone shoulders to follow the diagonal of the avenue.
    # Their ends stop before the full street reservation. The main axis
    # continues to the outer pavement, exactly in line with both handrails.
    edge = RAIL + BAND / 2
    turn = DECK - 4.12
    lengthwise(-edge, edge, NORTH, turn)
    for left, right, far in ((-HALF, -edge, DECK-12.40), (edge, HALF, DECK-17.00)):
        slab("Band", left, right, far, far+BAND)
        slab("Paving", left, right, far+BAND, turn)

    # The crossing stays uninterrupted from the ring to the east lane.
    across(WEST, EAST, turn, DECK)
    for side in (-1, 1):
        slab("Band", side*RAIL - BAND/2, side*RAIL + BAND/2, DECK, STEP, .025*SZ + .014)

    # The two walks meet outside the back doors. Keep a second way out
    # to the next block rather than ending the loop at the side elevations.
    lengthwise(LEFT, -HALF, DECK, REAR)
    lengthwise(HALF, EAST, DECK, REAR)
    across(LEFT, EAST, REAR, REAR+4.48)
    lengthwise(-2.40, 2.40, REAR+4.48, SOUTH)
    return groups


def routes():
    return [
        [(WEST, CROSS), (0, CROSS), (0, STEP-.85)],
        [(0, NORTH), (0, STEP-.85)],
        [(WEST, CROSS), (EAST, CROSS)],
        [(-21.05, CROSS), (-21.05, BACK), (0, BACK), (0, SOUTH)],
        [(22., CROSS), (22., BACK), (0, BACK), (0, REAR-1.)],
    ]


def place(ue):
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name() == "PortoGaia"
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    previous = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    if previous:
        assert actors.destroy_actors(previous)
    mesh = ue.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cube")
    assert mesh
    for kind, poses in layout().items():
        material = ue.EditorAssetLibrary.load_asset("/Game/Pryors/" + courts.SURFACES[kind])
        assert material
        actor = actors.spawn_actor_from_class(ue.PryorsScenery, ue.Vector(), ue.Rotator())
        actor.set_actor_label(f"{TAG} {kind}")
        actor.set_editor_property("tags", ["FozWorld", TAG])
        comp = actor.get_editor_property("pieces")
        comp.set_static_mesh(mesh)
        comp.set_material(0, material)
        comp.set_collision_profile_name("NoCollision")
        comp.set_cast_shadow(False)
        poses = [ue.Transform(location=ue.Vector(100*x, 100*y, 100*z),
                              rotation=ue.Rotator(yaw=YAW), scale=ue.Vector(w, d, h))
                 for x, y, z, w, d, h in poses]
        comp.add_instances(poses, False, False, False)
    actors.select_nothing()
    return verify(world)


def verify(world):
    import install_links as street
    import unreal as ue

    groups = layout()
    count = 0
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if not actor.actor_has_tag(TAG):
            continue
        kind = actor.get_actor_label().split()[1]
        rows = groups.pop(kind)
        comp = actor.get_editor_property("pieces")
        assert comp.get_editor_property("static_mesh").get_name() == "Cube"
        assert not comp.is_query_collision_enabled() and comp.get_instance_count() == len(rows)
        assert comp.get_material(0).get_name() == courts.SURFACES[kind].rsplit("/", 1)[1]
        for i, (x, y, z, *_) in enumerate(rows):
            at = comp.get_instance_transform(i, world_space=True).translation
            assert math.dist((x, y, z), (at.x/100, at.y/100, at.z/100)) < .002, (kind, i)
        count += len(rows)
    assert not groups, list(groups)
    approaches = routes()
    for route in approaches:
        samples = []
        for (u, v), (a, b) in zip(route, route[1:]):
            n = math.ceil(math.hypot(u - a, v - b))
            for i in range(int(bool(samples)), n + 1):
                samples.append((*point(u + (a-u)*i/n, v + (b-v)*i/n), Z))
        assert street.walkable(world, {"walk": samples}), ("Music approach", route)
    return dict(instances=count, routes=len(approaches))

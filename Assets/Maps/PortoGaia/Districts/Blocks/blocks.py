"""Install the north-bank neighbourhood courts into the current Porto world.

Coordinates and contacts are baked on the same road, terrain and building
survey as StreetLinks. The main assembler owns the world and package saves.
"""
from collections import defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path


TAG = "PortoBlocks"
DATA = json.loads(gzip.decompress(Path(__file__).with_suffix(".json.gz").read_bytes()))
SITES = DATA["sites"]
SURFACE = DATA["mesh"]
# Keep each revision separate so a trial never changes a live surface.
REVISION = hashlib.sha256(json.dumps(SURFACE, sort_keys=True).encode()).hexdigest()[:12]
NAME = "PortoBlocks_" + REVISION
TRIANGLES = sum(len(p)//3 for p in SURFACE.values())


def build(ue):
    import install_links as street
    return street.import_paving(NAME, [SURFACE])


def owned(street):
    return [actor for actor in street.ACTORS.get_all_level_actors() if actor.actor_has_tag(TAG)]


def batches(street, sites):
    by_kind = defaultdict(list)
    for site in sites:
        for kind, *pose in street.components(site):
            by_kind[kind].append(pose)
    return by_kind


def place(ue):
    import install_links as street
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name() == "PortoGaia"
    asset = build(ue)
    old = owned(street)
    if old:
        assert street.ACTORS.destroy_actors(old)

    # Keep a complete ensemble together if an uncharted solid occupies it.
    # The flush paving beneath it stays walkable on the original ground.
    selected = []
    for site in SITES:
        reason = street.fits(world, {"parts": site["parts"], "walk": site["routes"][0]})
        if not reason and all(street.walkable(world, {"walk": r}) for r in site["routes"][1:]):
            selected.append(site)
        else:
            ue.log_warning(f"{TAG} omitted {site['key']} ({reason or 'passage'})")
    assert selected, "No available Porto courts"
    path = street.ACTORS.spawn_actor_from_class(ue.StaticMeshActor, ue.Vector(), ue.Rotator())
    path.set_actor_label(TAG + " Paths")
    path.set_editor_property("tags", ["FozWorld", TAG, *(s["key"].removeprefix("Porto") for s in selected)])
    comp = path.static_mesh_component
    comp.set_static_mesh(asset)
    comp.set_collision_profile_name("NoCollision")
    comp.set_cast_shadow(False)
    for kind, rows in batches(street, selected).items():
        street.batch(kind, "Ribeira", "Courts", rows, tag=TAG)
    for actor in owned(street):
        if actor.get_actor_label() != TAG + " Paths":
            kind = actor.get_actor_label().split()[1]
            # Keep masonry and other hard cover visible across a long street.
            if kind not in street.SOFT and kind != "SeatContact":
                actor.get_editor_property("pieces").set_cull_distances(23000, 29000)
    street.ACTORS.select_nothing()
    return verify(world)


def verify(world):
    import install_links as street
    import unreal as ue
    actors = owned(street)
    paths, = [a for a in actors if a.get_actor_label() == TAG + " Paths"]
    c = paths.static_mesh_component
    mesh = c.get_editor_property("static_mesh")
    assert mesh.get_path_name().split(".")[0] == street.ART + NAME
    assert mesh.get_num_triangles(0) == TRIANGLES and not c.is_query_collision_enabled()
    assert [c.get_material(i).get_name() for i in range(c.get_num_materials())] == [
        "M_Bridge_Walk", "M_Bridge_Granite"]
    sites = [s for s in SITES if paths.actor_has_tag(s["key"].removeprefix("Porto"))]
    assert sites
    expected = batches(street, sites)
    counts, probes = {}, 0
    for actor in actors:
        if actor.get_actor_label() == TAG + " Paths":
            continue
        kind = actor.get_actor_label().split()[1]
        rows = expected.pop(kind)
        comp = actor.get_editor_property("pieces")
        assert comp.get_editor_property("static_mesh").get_path_name().split(".")[0] == street.mesh(kind)
        assert comp.get_num_materials() and all(comp.get_material(i) for i in range(comp.get_num_materials()))
        if kind in street.SURFACES:
            assert comp.get_material(0).get_name() == street.SURFACES[kind].split("/")[-1]
        if kind == "SeatContact":
            assert comp.get_editor_property("hidden_in_game")
        assert bool(comp.is_query_collision_enabled()) == (kind not in street.SOFT and kind != "Bench")
        assert comp.get_instance_count() == len(rows)
        counts[kind] = len(rows)
        for i, (x, y, z, angle, w, d, h) in enumerate(rows):
            p = comp.get_instance_transform(i, world_space=True).translation
            assert math.dist((x, y, z), (p.x/100, p.y/100, p.z/100)) < .002, (kind, i)
            if kind not in ("Wall", "SeatContact") and kind not in street.TREES:
                continue
            a = math.radians(angle + (90 if w > d else 0))
            r = min(w, d)/2 + .12
            u, v = r*math.cos(a), r*math.sin(a)
            level = z+.62 if kind in street.TREES else z+h/2-.022 if kind == "Wall" else z
            start = ue.Vector(100*(x-u), 100*(y-v), 100*level)
            end = ue.Vector(100*(x+u), 100*(y+v), 100*level)
            assert ue.SystemLibrary.line_trace_single(world, start, end, *street.TRACE), (kind, x, y)
            probes += 1
    assert not expected, list(expected)
    for site in sites:
        for route in site["routes"]:
            assert street.walkable(world, {"walk": route}), ("Porto passage", site["key"], route[0], route[-1])
    return dict(courts=len(sites), omitted=[s["key"] for s in SITES if s not in sites],
                routes=sum(len(s["routes"]) for s in sites), batches=len(counts),
                pieces=counts, instances=sum(counts.values()), cover_probes=probes,
                triangles=TRIANGLES, mesh=street.ART + NAME)

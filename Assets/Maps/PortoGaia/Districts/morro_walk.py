"""Garden exits, planted terraces and the passages under Ponte Luís I.

Run place(ue) after StreetLinks. The central assembler owns any level save.
Only the offline bake uses NumPy and Shapely.
"""
from collections import defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path


TAG = "PortoMorroWalk"
PATH_TAG = "PortoMorroPaths"
DATA = json.loads(gzip.decompress(Path(__file__).with_suffix(".json.gz").read_bytes()))
MATERIALS = dict(Grass="/Game/Pryors/Art/PortoGaia/Porto01/MI_Porto01_Turf",
                 Walk="/Game/Pryors/Environments/PortoBridge/M_Bridge_Walk",
                 Granite="/Game/Pryors/Environments/PortoBridge/M_Bridge_Granite")
UV_CM = dict(Grass=200, Walk=200, Granite=80)
REVISION = hashlib.sha256(json.dumps([UV_CM,DATA["mesh"]],sort_keys=True).encode()).hexdigest()[:12]
MESH = "/Game/Pryors/Art/PortoGaia/StreetLinks/SM_MorroWalk_" + REVISION
TRIANGLES = sum(len(p)//3 for p in DATA["mesh"].values())


def surface(ue):
    """Create only a missing revision, leaving earlier map packages intact."""
    lib = ue.EditorAssetLibrary
    path = MESH
    if lib.does_asset_exist(path):
        stored = lib.load_asset(path)
        assert stored and stored.get_num_triangles(0) == TRIANGLES
        return stored
    dynamic = ue.DynamicMesh()
    materials = []
    for slot, key in enumerate(MATERIALS):
        vertices = DATA["mesh"][key]
        assert vertices and len(vertices) % 3 == 0
        material = lib.load_asset(MATERIALS[key])
        assert material
        materials.append(material)
        for i in range(0, len(vertices), 18000):
            part = vertices[i:i+18000]
            buf = ue.GeometryScriptSimpleMeshBuffers()
            buf.vertices = [ue.Vector(*p) for p in part]
            tile = UV_CM[key]
            buf.uv0 = [ue.Vector2D(x/tile, y/tile) for x, y, _ in part]
            # Fix the projection frame on XY to keep stones aligned where the
            # grade changes. The height is clipped to the actual ground planes.
            buf.normals = [ue.Vector(0, 0, 1)] * len(part)
            buf.triangles = [ue.IntVector(j, j+1, j+2) for j in range(0, len(part), 3)]
            dynamic.append_buffers_to_mesh(buf, slot)
    opts = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
    opts.enable_collision = False
    asset, status = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dynamic, path, opts)
    assert asset and status == ue.GeometryScriptOutcomePins.SUCCESS, path
    options = ue.GeometryScriptCopyMeshToAssetOptions()
    options.replace_materials = True
    options.new_materials = materials
    options.new_material_slot_names = list(MATERIALS)
    _, status = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
        dynamic, asset, options, ue.GeometryScriptMeshWriteLOD())
    assert status == ue.GeometryScriptOutcomePins.SUCCESS and lib.save_loaded_asset(asset, False)
    return asset


def actors(street):
    return [a for a in street.ACTORS.get_all_level_actors() if a.actor_has_tag(TAG) or a.actor_has_tag(PATH_TAG)]


def batches(street):
    result = defaultdict(list)
    for kind, *coords in street.components(DATA):
        result[kind].append(coords)
    return result


def place(ue):
    import install_links as street
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name() == "PortoGaia"
    mesh = surface(ue)
    old = actors(street)
    if old:
        assert street.ACTORS.destroy_actors(old)
    a = street.ACTORS.spawn_actor_from_class(ue.StaticMeshActor, ue.Vector(), ue.Rotator())
    a.set_actor_label(PATH_TAG + " Paths")
    a.set_editor_property("tags", ["FozWorld", PATH_TAG])
    c = a.static_mesh_component
    c.set_static_mesh(mesh)
    c.set_collision_profile_name("NoCollision")
    c.set_cast_shadow(False)
    for kind, rows in batches(street).items():
        street.batch(kind, "Gaia", "Morro", rows, tag=TAG)
    street.ACTORS.select_nothing()
    return verify(world)


def verify(world):
    import unreal as ue
    import install_links as street
    expected = batches(street)
    counts = {}
    probes = paths = 0
    for actor in actors(street):
        kind = actor.get_actor_label().split()[1]
        if kind == "Paths":
            c = actor.static_mesh_component
            mesh = c.get_editor_property("static_mesh")
            assert mesh.get_path_name().split(".")[0] == MESH
            assert mesh.get_num_triangles(0) == TRIANGLES
            assert not c.is_query_collision_enabled()
            assert [c.get_material(i).get_path_name().split(".")[0]
                    for i in range(c.get_num_materials())] == list(MATERIALS.values())
            paths += 1
            continue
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
            assert math.dist((x,y,z), (p.x/100,p.y/100,p.z/100)) < .002, (kind, i)
            if kind not in ("Wall","SeatContact") and kind not in street.TREES:
                continue
            a = math.radians(angle+(90 if w>d else 0))
            r = min(w,d)/2+.11
            u,v = r*math.cos(a),r*math.sin(a)
            level = z+.62 if kind in street.TREES else z+h/2-.022 if kind == "Wall" else z
            start = ue.Vector(100*(x-u),100*(y-v),100*level)
            end = ue.Vector(100*(x+u),100*(y+v),100*level)
            hit = ue.SystemLibrary.line_trace_single(world, start, end, *street.TRACE)
            assert hit, ("Missing cover",kind,x,y)
            probes += 1
    assert paths == 1 and not expected, (paths,list(expected))
    for i, route in enumerate(DATA["walks"]):
        assert street.walkable(world, {"walk":route}), ("Gaia approach",i,route[0],route[-1])
    return dict(pieces=counts,instances=sum(counts.values()),cover_probes=probes,
                routes=len(DATA["walks"]),triangles=TRIANGLES,mesh=MESH)

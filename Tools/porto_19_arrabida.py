"""Porto19. Call place() after the river pass. The caller owns the level save."""
from pathlib import Path
import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Assets/Maps/PortoGaia/Arrabida"
DEST = "/Game/Pryors/Environments/Arrabida"
NAME = "SM_Arrabida"
ASSET = DEST + "/" + NAME
TAG = "Porto19"
STOP = "Porto19EndStop"
BARRIER = "/Game/Pryors/Environments/Interiors/SM_Barrier"
LIB = ue.EditorAssetLibrary
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
EDITOR = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
MATERIALS = {k: "/Game/Pryors/Environments/PortoBridge/M_Bridge_" + k
             for k in ("Iron", "Road", "White", "Granite", "Walk")}
MATERIALS["Concrete"] = "/Game/Pryors/Environments/Studies/KnollPolyHaven/M_Knoll_Concrete_PH"


def configure(obj, **properties):
    for key, value in properties.items():
        obj.set_editor_property(key, value)
    return obj


def slots(mesh):
    for i, slot in enumerate(mesh.get_editor_property("static_materials")):
        key = str(slot.get_editor_property("material_slot_name")).split(".")[0]
        material = LIB.load_asset(MATERIALS[key])
        assert material, key
        yield i, key, material


def check(mesh):
    assert mesh and EDITOR.get_lod_count(mesh) == 3
    counts = [mesh.get_num_triangles(i) for i in range(3)]
    bounds = mesh.get_bounding_box()
    hulls = mesh.get_editor_property("body_setup").get_editor_property(
        "agg_geom").get_editor_property("convex_elems")
    ue.log(f"PORTO19 bounds={bounds.min} {bounds.max} triangles={counts} hulls={len(hulls)}")
    assert counts[0] > counts[1] > counts[2] > 0 and len(hulls) >= 5
    assert set(k for _, k, _ in slots(mesh)) == set(MATERIALS)
    assert all(mesh.get_material(i) == mat for i, _, mat in slots(mesh))
    for end in (bounds.min, bounds.max):
        length, width = sorted((abs(end.x), abs(end.y)), reverse=True)
        assert 17140 <= length <= 17143 and 999 <= width <= 1200
    assert bounds.min.z < 0 and bounds.max.z > 4500
    return 90 if bounds.max.x > bounds.max.y else 0


def import_bridge():
    ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    options = configure(ue.FbxImportUI(), automated_import_should_detect_type=False,
                        import_mesh=True, mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH,
                        import_as_skeletal=False, import_materials=False,
                        import_textures=False, import_animations=False)
    configure(options.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False,
              build_nanite=False, generate_lightmap_u_vs=False, convert_scene=True,
              force_front_x_axis=False, one_convex_hull_per_ucx=True,
              normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task = configure(ue.AssetImportTask(), filename=str(SOURCE / (NAME + ".fbx")),
                     destination_path=DEST, destination_name=NAME, automated=True,
                     save=False, replace_existing=True, options=options)
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert task.get_editor_property("imported_object_paths")
    mesh = LIB.load_asset(ASSET)
    for i in (1, 2):
        assert EDITOR.import_lod(mesh, i, str(SOURCE / f"{NAME}_LOD{i}.fbx")) == i
    assert EDITOR.set_lod_screen_sizes(mesh, [1., .68, .32])
    for i, _, material in slots(mesh):
        mesh.set_material(i, material)
    check(mesh)
    assert LIB.save_loaded_asset(mesh, False)


def place(*, protected=True):
    mesh = LIB.load_asset(ASSET)
    yaw = check(mesh)
    old = [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)]
    stops = [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(STOP)]
    barrier = LIB.load_asset(BARRIER)
    assert barrier and all(isinstance(a, ue.StaticMeshActor) and
                           a.static_mesh_component.static_mesh == barrier for a in stops)
    assert all(isinstance(a, ue.StaticMeshActor) and
               a.static_mesh_component.static_mesh == mesh for a in old)
    actor = ACTORS.spawn_actor_from_object(mesh, ue.Vector(-48000, 0, 0), ue.Rotator(yaw=yaw))
    assert actor
    actor.set_actor_label("Porto19 Arrabida")
    configure(actor, tags=[ue.Name(TAG)])
    actor.static_mesh_component.set_collision_profile_name("BlockAll")
    if protected:
        bounds = barrier.get_bounding_box()
        size = bounds.max - bounds.min
        assert abs(max(size.x, size.y)-200) < 2 and abs(size.z-100) < 2, size
        angle = 90 if size.y > size.x else 0
        for side in (-1, 1):
            for x in range(-900, 901, 200):
                p = ue.Vector(-48000+x, side*17080, 4500 - bounds.min.z*1.4)
                block = ACTORS.spawn_actor_from_object(barrier, p, ue.Rotator(yaw=angle))
                block.set_actor_scale3d(ue.Vector(1, 1, 1.4))
                block.set_actor_label(f"Arrabida stop {side} {x}")
                configure(block, tags=[ue.Name(STOP)])
                block.static_mesh_component.set_collision_profile_name("BlockAll")
    for previous in old + stops:
        assert ACTORS.destroy_actor(previous)
    return actor


def verify(world, *, protected=True):
    bridges = [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)]
    assert len(bridges) == 1
    check(bridges[0].static_mesh_component.static_mesh)
    assert sum(a.actor_has_tag(STOP) for a in ACTORS.get_all_level_actors()) == (20 if protected else 0)
    trace = ue.SystemLibrary
    args = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], ue.DrawDebugTrace.NONE, False)

    def point(x, y, z):
        return ue.Vector(-48000 + x, y, z)

    for x in (-825, -550, -200, 200, 550, 825):
        walk = abs(x) > 750
        floor = 4515 if walk else 4500
        for y in range(-16900, 16901, 295):
            hit = trace.line_trace_single(world, point(x, y, 4600), point(x, y, 4400), *args)
            assert hit and abs(hit.to_tuple()[4].z - floor) < 3, (x, y, hit)
        start, end = point(x, -16800, floor+105), point(x, 16800, floor+105)
        if walk:
            hit = trace.capsule_trace_single(world, start, end, 42, 96, *args)
        else:
            hit = trace.box_trace_single(world, start, end, ue.Vector(102, 220, 95),
                                         ue.Rotator(), *args)
        assert not hit, (x, hit.to_tuple() if hit else '')
    for sign in (-1, 1):
        if protected:
            for x in range(-900, 901, 100):
                if x:
                    hit = trace.capsule_trace_single(world, point(x, sign*16700, 4620),
                                                     point(x, sign*17200, 4620), 42, 96, *args)
                    assert hit and abs(hit.to_tuple()[4].y) > 17000, (sign, x, hit)
            for x in (-550, -200, 200, 550):
                assert trace.box_trace_single(world, point(x, sign*16600, 4605),
                                              point(x, sign*17200, 4605), ue.Vector(102, 220, 95),
                                              ue.Rotator(), *args)
        assert trace.capsule_trace_single(world, point(sign*825, 0, 4620),
                                          point(sign*1100, 0, 4620), 42, 96, *args)
        assert not trace.box_trace_single(world, point(-1600, sign*19302, 650),
                                          point(1600, sign*19302, 650),
                                          ue.Vector(220, 102, 95), ue.Rotator(), *args)
    assert not trace.box_trace_single(world, point(-2000, 0, 800), point(2000, 0, 800),
                                      ue.Vector(500, 500, 600), ue.Rotator(), *args)
    ue.log(f"PORTO19 PASS: 690 heights, four lanes, two walks, rails, quays and channel protected={protected}")


def trial():
    import runpy
    ed = ue.EditorLoadingAndSavingUtils
    target = "/Game/Developers/Porto19/PortoGaia19Safe"
    world = ed.load_map("/Game/Pryors/Maps/PortoGaia")
    assert world and ed.save_map(world, target)
    world = ed.load_map(target)
    assert world.get_name() == "PortoGaia19Safe"
    place()
    place()
    cameras = ROOT / "output/porto19-art/cameras.py"
    if cameras.exists():
        runpy.run_path(str(cameras))["cameras"]()
    ACTORS.select_nothing()
    assert ed.save_map(world, target)
    verify(ed.load_map(target))


if __name__ == "__main__":
    if not LIB.does_asset_exist(ASSET):
        import_bridge()
    trial()

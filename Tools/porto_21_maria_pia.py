"""Install the railway bridge after the river. Only the coordinator saves PortoGaia."""
from pathlib import Path
import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Assets/Maps/PortoGaia/MariaPia"
DEST = "/Game/Pryors/Environments/MariaPia"
NAME = "SM_MariaPia"
ASSET = DEST + "/" + NAME
TAG = "Porto21"
MATERIALS = {
    "Iron": "/Game/Pryors/Environments/PortoBridge/M_Bridge_Iron",
    "Granite": "/Game/Pryors/Environments/PortoBridge/M_Bridge_Granite",
    "Rail": "/Game/Pryors/Environments/Interiors/PortoD2/M_Bridge_steel",
    "Sleeper": "/Game/Pryors/Equipment/Cash/M_CashTable_Wood",
}
LIB = ue.EditorAssetLibrary
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)


def configure(obj, **fields):
    for key, value in fields.items():
        obj.set_editor_property(key, value)
    return obj


def check(mesh):
    assert mesh and ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem).get_lod_count(mesh) == 3
    counts = [mesh.get_num_triangles(i) for i in range(3)]
    assert counts[0] > counts[1] > counts[2] > 0, counts
    bounds = mesh.get_bounding_box()
    hulls = mesh.get_editor_property("body_setup").get_editor_property(
        "agg_geom").get_editor_property("convex_elems")
    ue.log(f"PORTO21 bounds={bounds.min} {bounds.max} triangles={counts} hulls={len(hulls)}")
    assert len(hulls) == 207, len(hulls)
    assert -16701 <= bounds.min.x < -14000 and 14000 < bounds.max.x <= 16701
    assert -901 <= bounds.min.y < 0 < bounds.max.y <= 901
    assert bounds.min.z < -4505 and 0 < bounds.max.z < 400
    keys = set()
    for i, slot in enumerate(mesh.get_editor_property("static_materials")):
        key = str(slot.get_editor_property("material_slot_name")).split(".")[0]
        assert mesh.get_material(i) == LIB.load_asset(MATERIALS[key]), key
        keys.add(key)
    assert keys == set(MATERIALS)


def import_bridge():
    ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    options = configure(ue.FbxImportUI(), automated_import_should_detect_type=False,
                        import_mesh=True, mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH,
                        import_as_skeletal=False, import_materials=False,
                        import_textures=False, import_animations=False)
    configure(options.static_mesh_import_data, combine_meshes=True,
              auto_generate_collision=False, build_nanite=False, generate_lightmap_u_vs=False,
              convert_scene=True, force_front_x_axis=False,
              normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task = configure(ue.AssetImportTask(), filename=str(SOURCE / (NAME + ".fbx")),
                     destination_path=DEST, destination_name=NAME, automated=True,
                     save=False, replace_existing=True, options=options)
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert task.get_editor_property("imported_object_paths")
    mesh = LIB.load_asset(ASSET)
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    for i in (1, 2):
        path = SOURCE / f"{NAME}_LOD{i}.fbx"
        assert editor.import_lod(mesh, i, str(path)) == i
    for level in range(3):
        settings = editor.get_lod_build_settings(mesh, level)
        configure(settings, use_full_precision_u_vs=True)
        editor.set_lod_build_settings(mesh, level, settings)
    assert editor.set_lod_screen_sizes(mesh, [1., .68, .32])
    for i, slot in enumerate(mesh.get_editor_property("static_materials")):
        key = str(slot.get_editor_property("material_slot_name")).split(".")[0]
        material = LIB.load_asset(MATERIALS[key])
        assert material, key
        mesh.set_material(i, material)
    check(mesh)
    assert LIB.save_loaded_asset(mesh, False)
    ue.log("PORTO21_IMPORT_PASS")


def place():
    mesh = LIB.load_asset(ASSET)
    check(mesh)
    previous = [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)]
    assert all(isinstance(a, ue.StaticMeshActor) and
               a.static_mesh_component.static_mesh == mesh for a in previous)
    actor = ACTORS.spawn_actor_from_object(mesh, ue.Vector(55500, 0, 4500),
                                          ue.Rotator(yaw=90))
    assert actor
    actor.set_actor_label("Porto21 Maria Pia")
    configure(actor, tags=[ue.Name(TAG)])
    actor.static_mesh_component.set_collision_profile_name("BlockAll")
    for old in previous:
        assert ACTORS.destroy_actor(old)
    ue.log("PORTO21_PLACED")
    return actor

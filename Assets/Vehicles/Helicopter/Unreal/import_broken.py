"""Import the broken hub and the loose blade with the materials already in the helicopter folder."""
import json
import os
import traceback
from pathlib import Path
import unreal as u

OUT = Path(os.environ["PRYORS_FLIGHT_OUTPUT"])
DEST = "/Game/Pryors/Art/Helicopter"
LIB = u.EditorAssetLibrary
SM = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)


def props(obj, **values):
    for k, v in values.items():
        obj.set_editor_property(k, v)
    return obj


try:
    u.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    for name, part in json.loads((OUT / "broken.json").read_text()).items():
        opts = props(u.FbxImportUI(), automated_import_should_detect_type=False,
                     mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_as_skeletal=False,
                     import_materials=False, import_textures=False, import_animations=False)
        props(opts.get_editor_property("static_mesh_import_data"), combine_meshes=True, auto_generate_collision=False,
              generate_lightmap_u_vs=False, build_nanite=False,
              normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        task = props(u.AssetImportTask(), filename=str(OUT / (name + ".fbx")), destination_path=DEST, automated=True,
                     save=False, replace_existing=True, replace_existing_settings=True, options=opts)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        mesh = LIB.load_asset(f"{DEST}/{name}")
        assert isinstance(mesh, u.StaticMesh), name
        box = mesh.get_bounding_box()
        for value, target in ((box.min, part["minimum"]), (box.max, part["maximum"])):
            assert all(abs(n - t) < .1 for n, t in zip((value.x, value.y, value.z), target)), (name, value, target)
        for i, slot in enumerate(mesh.get_editor_property("static_materials")):
            key = str(slot.get_editor_property("material_slot_name"))
            found = [p for p in (f"{DEST}/M_Flight_{key}", f"{DEST}/MI_Flight_{key}") if LIB.does_asset_exist(p)]
            assert len(found) == 1, (name, key, found)
            mesh.set_material(i, LIB.load_asset(found[0]))
        levels = [(1., 1.), (.5, .12), (.2, .04)]
        options = props(u.StaticMeshReductionOptions(), auto_compute_lod_screen_size=False, reduction_settings=[
            props(u.StaticMeshReductionSettings(), percent_triangles=p, screen_size=s) for p, s in levels])
        assert SM.set_lods(mesh, options) == len(levels)
        SM.remove_collisions(mesh)
        assert LIB.save_loaded_asset(mesh, False), name
        u.log(f"FLIGHT_BROKEN {name} {[mesh.get_num_triangles(i) for i in range(len(levels))]}")
    u.log("FLIGHT_BROKEN_OK")
except Exception:
    u.log_error(traceback.format_exc())
    raise
finally:
    u.SystemLibrary.quit_editor()

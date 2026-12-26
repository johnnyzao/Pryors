"""Reimports in place only the three medkit meshes that carry the lid (see lid_cross.py). Unreal 5.9, pythonscript commandlet.

Runs through Tools/RunTest.py like import_hd.py (see HANDOFF.md). Reads output/medkit-cross/closed and output/medkit-cross/open.
Materials, collision, Nanite and every reference stay. A mesh that comes out different is not saved.
"""
import json
import traceback
from pathlib import Path
import unreal as ue

SRC = Path(__file__).resolve().parents[3] / "output" / "medkit-cross"
FOLDER = "/Game/Pryors/Equipment/MedicKit"
LIB = ue.EditorAssetLibrary
ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")


def state(mesh):
    # The editor subsystem for static meshes does not exist in a commandlet.
    slots = mesh.get_editor_property("static_materials")
    box = mesh.get_bounding_box()
    shapes = mesh.get_editor_property("body_setup").get_editor_property("agg_geom")
    return dict(slots=[s.get_editor_property("material_interface").get_name() for s in slots],
                names=[str(s.get_editor_property("material_slot_name")).replace("M_Posto_HD", "M_MedicKit_HD") for s in slots],
                sections=mesh.get_num_sections(0), lods=mesh.get_num_lods(),
                collision=[len(shapes.get_editor_property(k)) for k in ("box_elems", "convex_elems", "sphere_elems", "sphyl_elems")],
                nanite=mesh.get_editor_property("nanite_settings").enabled,
                bounds=[round(getattr(p, a), 1) + 0. for p in (box.min, box.max) for a in "xyz"])


def reimport(name, part):
    path = f"{FOLDER}/{name}"
    mesh = LIB.load_asset(path)
    assert mesh, path
    before = state(mesh)
    materials = [s.get_editor_property("material_interface") for s in mesh.get_editor_property("static_materials")]
    nanite = mesh.get_editor_property("nanite_settings")
    options = ue.FbxImportUI()
    for key in ("automated_import_should_detect_type", "import_materials", "import_textures", "import_as_skeletal", "import_animations"):
        options.set_editor_property(key, False)
    options.set_editor_property("mesh_type_to_import", ue.FBXImportType.FBXIT_STATIC_MESH)
    data = options.get_editor_property("static_mesh_import_data")
    for key, value in dict(combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False, build_nanite=True,
                           normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():
        data.set_editor_property(key, value)
    task = ue.AssetImportTask()
    for key, value in dict(filename=str(SRC / part / f"{name}.fbx"), destination_path=FOLDER, destination_name=name, automated=True,
                           save=False, replace_existing=True, replace_existing_settings=True, options=options).items():
        task.set_editor_property(key, value)
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh = LIB.load_asset(path)
    for index in range(min(len(materials), len(mesh.get_editor_property("static_materials")))):
        mesh.set_material(index, materials[index])
    mesh.set_editor_property("nanite_settings", nanite)
    after = state(mesh)
    ue.log(f"MEDKIT_LID {name} before={json.dumps(before)}")
    ue.log(f"MEDKIT_LID {name} after={json.dumps(after)}")
    assert before == after, f"{name} changed more than the lid"
    assert LIB.save_loaded_asset(mesh, only_if_is_dirty=False), f"{name} was not saved"
    ue.log(f"MEDKIT_LID {name} SAVED")


failed = []
for name, part in (("SM_MedicKit_Closed", "closed"), ("SM_MedicKit_Lid", "closed"), ("SM_OpenKit_Lid", "open")):
    try:
        reimport(name, part)
    except Exception:
        failed.append(name)
        ue.log_error(traceback.format_exc())
if failed:
    raise RuntimeError(f"Medkit lids not imported: {', '.join(failed)}")
ue.log("MEDKIT_LID PASS")

"""Import the approved Pipas Miradouro meshes and atlas into Unreal Engine."""
import json
from pathlib import Path
import unreal as u

ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
SRC = ROOT / "Assets/Environments/Pipas/Miradouro"
DEST = "/Game/Pryors/Environments/Pipas"
GEOMETRY = DEST + "/Valley"
TOOLS = u.AssetToolsHelpers.get_asset_tools()
LIB = u.EditorAssetLibrary
EDIT = u.MaterialEditingLibrary
PROP = u.MaterialProperty
LAYOUT = json.loads((SRC / "out/a.json").read_text(encoding="utf-8"))


import runpy
LAYOUT = runpy.run_path(str(SRC / "runtime_layout.py"))["adapt"](LAYOUT)


def verify_bounds(mesh, name):
    key = name.rsplit("_", 1)[1].lower()
    stride = {"land": 4, "road": 5, "cards": 8}[key]
    bounds = mesh.get_bounding_box()
    for axis, offset in (("x", 1), ("y", 0), ("z", 2)):
        values = LAYOUT[key][offset::stride]
        for corner, operation in ((bounds.min, min), (bounds.max, max)):
            expected = operation(values) * 100
            actual = getattr(corner, axis)
            if abs(actual - expected) > 1:
                raise ValueError(f"{name} {axis}: expected {expected} cm, got {actual} cm")
    u.log(f"PIPAS_BOUNDS PASS {name} {bounds}")


def put(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def import_file(path, options=None, destination=DEST):
    task = put(u.AssetImportTask(), filename=str(path), destination_path=destination,
               automated=True, save=True, replace_existing=True,
               replace_existing_settings=True)
    if options:
        put(task, options=options)
    TOOLS.import_asset_tasks([task])
    asset = LIB.load_asset(f"{destination}/{path.stem}")
    assert asset, path
    return asset


# Still rendered from the actual basement, with labels and the moving lamp disabled.
relief_only = "-PipasReliefOnly" in u.SystemLibrary.get_command_line()
if not relief_only and "-PipasLandOnly" not in u.SystemLibrary.get_command_line():
    table = import_file(SRC.parent / "PipasTable.png")
    put(table, srgb=True, compression_settings=u.TextureCompressionSettings.TC_DEFAULT,
    compression_no_alpha=True, lod_group=u.TextureGroup.TEXTUREGROUP_UI,
    mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    assert LIB.save_loaded_asset(table, False)

mat_path = DEST + "/M_Pipas_Miradouro_Cards"
# Geometry revisions reuse the loaded atlas and material.
if not LIB.does_asset_exist(mat_path):
    texture = import_file(SRC / "out/atlas.png")
    put(texture, srgb=True, compression_settings=u.TextureCompressionSettings.TC_BC7,
        lod_group=u.TextureGroup.TEXTUREGROUP_WORLD, never_stream=False)
    assert LIB.save_loaded_asset(texture, False)

    mat_path = DEST + "/M_Pipas_Miradouro_Cards"
    cards_mat = LIB.load_asset(mat_path) if LIB.does_asset_exist(mat_path) else TOOLS.create_asset(
        "M_Pipas_Miradouro_Cards", DEST, u.Material, u.MaterialFactoryNew())
    EDIT.delete_all_material_expressions(cards_mat)
    put(cards_mat, blend_mode=u.BlendMode.BLEND_MASKED, two_sided=True,
        shading_model=u.MaterialShadingModel.MSM_UNLIT, opacity_mask_clip_value=0.08)
    sample = put(EDIT.create_material_expression(
        cards_mat, u.MaterialExpressionTextureSampleParameter2D, -500, 0),
        parameter_name="Atlas", texture=texture,
        sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR)
    assert EDIT.connect_material_property(sample, "RGB", PROP.MP_EMISSIVE_COLOR)
    assert EDIT.connect_material_property(sample, "A", PROP.MP_OPACITY_MASK)
    EDIT.recompile_material(cards_mat)
    assert LIB.save_loaded_asset(cards_mat, False)

for name, collision, material_path in (
    ("SM_Pipas_Miradouro_Cards", False, mat_path),
    ("SM_Pipas_Miradouro_Land", False, "/Game/Pryors/Environments/Ground/M_Ground_Pad"),
    ("SM_Pipas_Miradouro_Road", False, "/Game/Pryors/Environments/Ground/M_Ground_Road"),
):
    if relief_only and name.endswith("_Road"):
        continue
    if u.SystemLibrary.get_command_line().find("-PipasLandOnly") >= 0 and not name.endswith("_Land"):
        continue
    options = put(u.FbxImportUI(), automated_import_should_detect_type=False,
                  import_mesh=True, import_as_skeletal=False,
                  mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,
                  import_materials=False, import_textures=False, import_animations=False)
    put(options.static_mesh_import_data, combine_meshes=True,
        auto_generate_collision=collision,
        normal_import_method=u.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS)
    mesh = import_file(SRC / f"Exports/{name}.fbx", options, GEOMETRY)
    assert isinstance(mesh, u.StaticMesh), (name, mesh)
    verify_bounds(mesh, name)
    surface = LIB.load_asset(material_path)
    assert surface, material_path
    for index in range(len(mesh.get_editor_property("static_materials"))):
        mesh.set_material(index, surface)
    assert LIB.save_loaded_asset(mesh, False)
    u.log(f"PIPAS_MIRADOURO {name} triangles={mesh.get_num_triangles(0)} collision={collision}")

u.SystemLibrary.execute_console_command(None, "AssetCompilingManager.FinishAllCompilation")
u.log("PIPAS_MIRADOURO_IMPORT PASS")

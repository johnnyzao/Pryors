"""Import the Poly Haven iron and concrete of the bollard study, used by the Basement and the plantation.

Run as a commandlet (see Assets/Environments/Foz/Models/Studies/KnollPolyHaven/README.md):
  UnrealEditor-Cmd.exe Pryors.uproject -run=pythonscript -script=Tools/import_knoll_polyhaven.py
      -AllowCommandletRendering -unattended -nosplash -nop4 -NoSound -NoLiveCoding
"""
from pathlib import Path

import unreal as u

project = Path(__file__).resolve().parent.parent
study = project / "Assets/Environments/Foz/Models/Studies/KnollPolyHaven"
textures = study / "Textures"
destination = "/Game/Pryors/Environments/Studies/KnollPolyHaven"
assets = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
mel = u.MaterialEditingLibrary


def run_import(path, folder):
    task = u.AssetImportTask()
    task.filename = str(path)
    task.destination_path = folder
    task.automated = True
    task.replace_existing = True
    task.save = True
    tools.import_asset_tasks([task])
    assert task.imported_object_paths, f"import failed: {path}"
    return assets.load_asset(task.imported_object_paths[0])


def texture(stem, kind):
    tex = run_import(textures / f"{stem}_{kind}_1k.jpg", destination + "/Textures")
    if kind == "nor_gl":
        tex.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("flip_green_channel", True)  # OpenGL -> DirectX
        tex.set_editor_property("srgb", False)
    elif kind == "arm":
        tex.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", False)
    tex.set_editor_property("never_stream", True)
    assets.save_loaded_asset(tex)
    return tex


def pbr_material(name, stem, tiling):
    path = f"{destination}/{name}"
    if assets.does_asset_exist(path):
        assets.delete_asset(path)
    mat = tools.create_asset(name, destination, u.Material, u.MaterialFactoryNew())
    uv = mel.create_material_expression(mat, u.MaterialExpressionTextureCoordinate, -900, 0)
    uv.set_editor_property("utiling", tiling)
    uv.set_editor_property("vtiling", tiling)
    samplers = {}
    for i, (kind, sampler) in enumerate((("diff", u.MaterialSamplerType.SAMPLERTYPE_COLOR),
                                        ("arm", u.MaterialSamplerType.SAMPLERTYPE_MASKS),
                                        ("nor_gl", u.MaterialSamplerType.SAMPLERTYPE_NORMAL))):
        node = mel.create_material_expression(mat, u.MaterialExpressionTextureSample, -600, i * 260)
        node.set_editor_property("texture", texture(stem, kind))
        node.set_editor_property("sampler_type", sampler)
        mel.connect_material_expressions(uv, "", node, "UVs")
        samplers[kind] = node
    mel.connect_material_property(samplers["diff"], "RGB", u.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(samplers["arm"], "R", u.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(samplers["arm"], "G", u.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(samplers["arm"], "B", u.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(samplers["nor_gl"], "RGB", u.MaterialProperty.MP_NORMAL)
    mel.recompile_material(mat)
    assets.save_loaded_asset(mat)
    return mat


pbr_material("M_Knoll_Iron_PH", "rusty_metal_04", 1.0)
pbr_material("M_Knoll_Concrete_PH", "brushed_concrete", 1.0)
u.log("PRYORS_KNOLL OK")

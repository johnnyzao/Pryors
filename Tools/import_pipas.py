"""Import the Pipas horizon and ground artwork into Unreal Engine.

Run with UnrealEditor.exe -ExecutePythonScript. The source images are kept in
Assets/Environments/Pipas/Textures. Safe to repeat.
"""
from pathlib import Path
import sys

import unreal as ue

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Assets/Environments/Pipas/Textures"
DEST = "/Game/Pryors/Environments/Pipas"
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
ASSETS = ue.EditorAssetLibrary
EDIT = ue.MaterialEditingLibrary
PROP = ue.MaterialProperty
COMP = ue.TextureCompressionSettings
SAMPLER = ue.MaterialSamplerType


def set_props(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def picture(name, alpha=False):
    path = SOURCE / f"{name}.png"
    assert path.is_file(), path
    task = set_props(ue.AssetImportTask(), filename=str(path), destination_path=DEST,
                     destination_name=f"T_Pipas_{name}", automated=True, save=False,
                     replace_existing=True, replace_existing_settings=True)
    TOOLS.import_asset_tasks([task])
    texture = ASSETS.load_asset(f"{DEST}/T_Pipas_{name}")
    assert texture, name
    set_props(texture, srgb=True, compression_settings=COMP.TC_BC7,
              lod_group=ue.TextureGroup.TEXTUREGROUP_WORLD,
              mip_gen_settings=ue.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP,
              never_stream=False, address_x=ue.TextureAddress.TA_WRAP,
              address_y=ue.TextureAddress.TA_CLAMP if alpha else ue.TextureAddress.TA_WRAP)
    assert ASSETS.save_loaded_asset(texture, False), name
    return texture


def material(name, unlit=False):
    path = f"{DEST}/{name}"
    if ASSETS.does_asset_exist(path):
        result = ASSETS.load_asset(path)
        EDIT.delete_all_material_expressions(result)
    else:
        result = TOOLS.create_asset(name, DEST, ue.Material, ue.MaterialFactoryNew())
    set_props(result, two_sided=False, blend_mode=ue.BlendMode.BLEND_OPAQUE,
              shading_model=ue.MaterialShadingModel.MSM_UNLIT if unlit else ue.MaterialShadingModel.MSM_DEFAULT_LIT)
    return result


def node(mat, kind, x, y, **values):
    return set_props(EDIT.create_material_expression(mat, kind, x, y), **values)


def scalar(mat, name, value, y):
    return node(mat, ue.MaterialExpressionScalarParameter, -800, y,
                parameter_name=name, default_value=value)


def make_surface_master(texture):
    mat = material("M_Pipas_Surface")
    uv = node(mat, ue.MaterialExpressionTextureCoordinate, -1100, 0)
    u = scalar(mat, "U Scale", 1.0, 180)
    v = scalar(mat, "V Scale", 1.0, 360)
    pair = node(mat, ue.MaterialExpressionAppendVector, -800, 240)
    assert EDIT.connect_material_expressions(u, "", pair, "A")
    assert EDIT.connect_material_expressions(v, "", pair, "B")
    scaled = node(mat, ue.MaterialExpressionMultiply, -560, 0)
    assert EDIT.connect_material_expressions(uv, "", scaled, "A")
    assert EDIT.connect_material_expressions(pair, "", scaled, "B")
    sample = node(mat, ue.MaterialExpressionTextureSampleParameter2D, -300, 0,
                  parameter_name="Surface", texture=texture, sampler_type=SAMPLER.SAMPLERTYPE_COLOR)
    assert EDIT.connect_material_expressions(scaled, "", sample, "UVs")
    assert EDIT.connect_material_property(sample, "RGB", PROP.MP_BASE_COLOR)
    EDIT.connect_material_property(scalar(mat, "Roughness", .92, 520), "", PROP.MP_ROUGHNESS)
    EDIT.connect_material_property(scalar(mat, "Metallic", 0.0, 680), "", PROP.MP_METALLIC)
    EDIT.set_material_usage(mat, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    EDIT.recompile_material(mat)
    assert ASSETS.save_loaded_asset(mat, False)
    return mat


def surface_instance(name, master, texture, u, v):
    path = f"{DEST}/MI_Pipas_{name}"
    item = ASSETS.load_asset(path) if ASSETS.does_asset_exist(path) else TOOLS.create_asset(
        f"MI_Pipas_{name}", DEST, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    EDIT.set_material_instance_parent(item, master)
    EDIT.set_material_instance_texture_parameter_value(item, "Surface", texture)
    EDIT.set_material_instance_scalar_parameter_value(item, "U Scale", u)
    EDIT.set_material_instance_scalar_parameter_value(item, "V Scale", v)
    EDIT.set_material_instance_scalar_parameter_value(item, "Roughness", .92)
    EDIT.set_material_instance_scalar_parameter_value(item, "Metallic", 0.0)
    EDIT.update_material_instance(item)
    assert ASSETS.save_loaded_asset(item, False), name


def make_backdrop_master(texture):
    mat = material("M_Pipas_Backdrop", unlit=True)
    set_props(mat, two_sided=True, blend_mode=ue.BlendMode.BLEND_MASKED,
              opacity_mask_clip_value=.08)
    uv = node(mat, ue.MaterialExpressionTextureCoordinate, -1100, 0)
    u = scalar(mat, "U Scale", 1.0 / 64.0, 180)
    v = scalar(mat, "V Scale", 1.0, 360)
    offset = node(mat, ue.MaterialExpressionPerInstanceCustomData, -1100, 540,
                  data_index=0, const_default_value=0.0)
    inputs = [set_props(ue.CustomInput(), input_name=name) for name in ("UV", "U", "V", "Offset")]
    scaled = node(mat, ue.MaterialExpressionCustom, -760, 0, output_type=ue.CustomMaterialOutputType.CMOT_FLOAT2,
                  code="return float2(UV.x*U+Offset,UV.y*V);", inputs=inputs)
    for source, pin in ((uv, "UV"), (u, "U"), (v, "V"), (offset, "Offset")):
        assert EDIT.connect_material_expressions(source, "", scaled, pin)
    sample = node(mat, ue.MaterialExpressionTextureSampleParameter2D, -420, 0,
                  parameter_name="Panorama", texture=texture, sampler_type=SAMPLER.SAMPLERTYPE_COLOR)
    assert EDIT.connect_material_expressions(scaled, "", sample, "UVs")
    assert EDIT.connect_material_property(sample, "RGB", PROP.MP_EMISSIVE_COLOR)
    assert EDIT.connect_material_property(sample, "A", PROP.MP_OPACITY_MASK)
    EDIT.set_material_usage(mat, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    EDIT.recompile_material(mat)
    assert ASSETS.save_loaded_asset(mat, False)
    return mat


def backdrop_instance(name, master, texture):
    path = f"{DEST}/MI_Pipas_Backdrop_{name}"
    item = ASSETS.load_asset(path) if ASSETS.does_asset_exist(path) else TOOLS.create_asset(
        f"MI_Pipas_Backdrop_{name}", DEST, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    EDIT.set_material_instance_parent(item, master)
    EDIT.set_material_instance_texture_parameter_value(item, "Panorama", texture)
    EDIT.set_material_instance_scalar_parameter_value(item, "U Scale", 1.0 / 64.0)
    EDIT.set_material_instance_scalar_parameter_value(item, "V Scale", 1.0)
    EDIT.update_material_instance(item)
    assert ASSETS.save_loaded_asset(item, False), name


def main():
    panoramas = {key: picture(f"panorama_{key}_v2_8k", alpha=True) for key in ("far", "city", "near")}
    grounds = {key: picture(f"ground_{key}") for key in ("earth", "grass", "tire_tracks", "transition", "edge")}

    surface_master = make_surface_master(grounds["earth"])
    # Repeat counts are set for the corresponding world patches in PryorsMatine.cpp.
    for name, u, v in (("Earth", 8, 8), ("Grass", 16, 16), ("TireTracks", 1, 1),
                       ("Transition", 3, 1), ("Edge", 3, 1)):
        source = {"Earth": "earth", "Grass": "grass", "TireTracks": "tire_tracks",
                  "Transition": "transition", "Edge": "edge"}[name]
        surface_instance(name, surface_master, grounds[source], u, v)

    backdrop_master = make_backdrop_master(panoramas["far"])
    for key, texture in panoramas.items():
        backdrop_instance(key.title(), backdrop_master, texture)
    world = ue.EditorLevelLibrary.get_editor_world()
    ue.SystemLibrary.execute_console_command(world, "AssetCompilingManager.FinishAllCompilation")
    ue.SystemLibrary.execute_console_command(world, "Editor.AsyncAssetCompilationFinishAll")
    ue.log("PIPAS_IMPORT PASS panoramas=3 ground_surfaces=5")


main()

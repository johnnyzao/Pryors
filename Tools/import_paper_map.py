"""Import the four Paper II layers with the Unreal Python commandlet."""
import os
from pathlib import Path
from struct import unpack

import unreal as ue

SOURCE = Path(__file__).resolve().parents[1] / "Assets/Interface/HUD/PaperMap"
TARGET = "/Game/Pryors/Art/HUD/PaperMap"

# Interchange rejects the non-power-of-two plate and label PNGs.
ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.PNG 0")
layers = ("Chart",) if os.getenv("PORTO_CHART_ONLY") == "1" else ("Chart", "Streets", "Icons", "Grain")
for name in layers:
    task = ue.AssetImportTask()
    task.filename = str(SOURCE / f"{name}.png")
    task.destination_path = TARGET
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = True
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = next((obj for obj in task.get_objects() if obj.get_name() == name), None)
    if not isinstance(texture, ue.Texture2D):
        raise RuntimeError(f"Failed to import {name}")
    ue.SystemLibrary.execute_console_command(None, "Editor.AsyncTextureCompilationFinishAll")
    with open(task.filename, "rb") as png:
        expected = unpack(">II", png.read(24)[16:])
    if (texture.blueprint_get_size_x(), texture.blueprint_get_size_y()) != expected:
        raise RuntimeError(f"Incorrect dimensions for {name}, expected {expected}")
    address = ue.TextureAddress.TA_WRAP if name == "Grain" else ue.TextureAddress.TA_CLAMP
    for key, value in dict(
        srgb=True, never_stream=True, filter=ue.TextureFilter.TF_BILINEAR,
        lod_group=ue.TextureGroup.TEXTUREGROUP_UI,
        mip_gen_settings=ue.TextureMipGenSettings.TMGS_NO_MIPMAPS,
        address_x=address, address_y=address,
        compression_settings=ue.TextureCompressionSettings.TC_BC7 if name == "Chart"
        else ue.TextureCompressionSettings.TC_EDITOR_ICON,
    ).items():
        texture.set_editor_property(key, value)
    if not ue.EditorAssetLibrary.save_loaded_asset(texture, only_if_is_dirty=False):
        raise RuntimeError(f"Failed to save {name}")
    ue.log(f"PAPER_MAP {name} {texture.blueprint_get_size_x()}x{texture.blueprint_get_size_y()}")

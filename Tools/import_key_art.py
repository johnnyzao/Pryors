"""Import the painted keys of the prompts with the Python commandlet of Unreal. Paint them first with Tools/build_key_art.py."""
from pathlib import Path

import unreal as ue

SOURCE = Path(__file__).resolve().parents[1] / "Assets/Interface/HUD/Keys/T_KeyInk.png"
TARGET = "/Game/Pryors/Art/Clay/HUD/Keys"

task = ue.AssetImportTask()
for k, v in dict(filename=str(SOURCE), destination_path=TARGET, destination_name=SOURCE.stem, automated=True, save=False,
                 replace_existing=True, replace_existing_settings=True).items():
    task.set_editor_property(k, v)
ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
t = ue.EditorAssetLibrary.load_asset(f"{TARGET}/{SOURCE.stem}")
if not isinstance(t, ue.Texture2D):
    raise RuntimeError("Did not import the keys")
for k, v in dict(srgb=True, never_stream=True, filter=ue.TextureFilter.TF_TRILINEAR, lod_group=ue.TextureGroup.TEXTUREGROUP_UI,
                 mip_gen_settings=ue.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE, address_x=ue.TextureAddress.TA_CLAMP,
                 address_y=ue.TextureAddress.TA_CLAMP, compression_settings=ue.TextureCompressionSettings.TC_BC7).items():
    t.set_editor_property(k, v)
if not ue.EditorAssetLibrary.save_loaded_asset(t, only_if_is_dirty=False):
    raise RuntimeError("Did not save the keys")
ue.log(f"KEY_ART {t.blueprint_get_size_x()}x{t.blueprint_get_size_y()}")

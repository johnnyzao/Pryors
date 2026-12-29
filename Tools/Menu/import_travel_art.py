"""Import the full-screen paintings of the loading pages without baking UI into them.

What is already in the project stays as it is. To replace a painting, delete its texture first.
"""
from pathlib import Path
import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
dest = "/Game/Pryors/Art/Menu/Travel"
for name in ("T_PipasV4", "T_PortoV4", "T_Base", "T_TestZone", "T_FFA"):
    if u.EditorAssetLibrary.does_asset_exist(dest + "/" + name):
        continue
    task = u.AssetImportTask()
    task.filename = str(root / "Assets/Interface/Menu/Travel" / (name + ".png"))
    task.destination_path = dest
    task.automated = True
    task.replace_existing = True
    task.save = True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    art = u.EditorAssetLibrary.load_asset(dest + "/" + name)
    assert art and art.blueprint_get_size_x() > 1200
    art.set_editor_property("srgb", True)
    art.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_EDITOR_ICON)
    art.set_editor_property("lod_group", u.TextureGroup.TEXTUREGROUP_UI)
    art.set_editor_property("mip_gen_settings", u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    art.set_editor_property("never_stream", True)
    assert u.EditorAssetLibrary.save_loaded_asset(art, False)
    u.log("TRAVEL_ART PASS " + name)

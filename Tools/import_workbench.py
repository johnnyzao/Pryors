"""Import the approved Workbench photographs for the basement menu."""
from pathlib import Path
import unreal as ue

folder = Path(__file__).resolve().parents[1] / 'Assets/Interface/Menu/Workbench'
destination = '/Game/Pryors/Art/Menu/Workbench'
for source in sorted(folder.glob('T_Workbench*')):
    name = source.stem
    assert source.is_file(), source
    task = ue.AssetImportTask()
    for key, value in {'filename': str(source), 'destination_path': destination, 'destination_name': name,
                       'automated': True, 'save': False, 'replace_existing': True, 'replace_existing_settings': True}.items():
        task.set_editor_property(key, value)
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = ue.EditorAssetLibrary.load_asset(f'{destination}/{name}')
    assert isinstance(texture, ue.Texture2D)
    for key, value in {'compression_settings': ue.TextureCompressionSettings.TC_EDITOR_ICON,
                       'lod_group': ue.TextureGroup.TEXTUREGROUP_UI,
                       'mip_gen_settings': ue.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,
                       'filter': ue.TextureFilter.TF_TRILINEAR, 'never_stream': True, 'srgb': True}.items():
        texture.set_editor_property(key, value)
    texture.set_editor_property('max_texture_size', 512)
    assert ue.EditorAssetLibrary.save_loaded_asset(texture, False)

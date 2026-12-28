"""Import the pictures of the house and safe screens with UnrealEditor-Cmd -run=pythonscript.

Assets/Interface/HUD/Home is packed by output/bairro/protecao/casa/render/atlas.py. They land in
/Game/Pryors/Art/HUD/Home, compressed: only one of the two screens is open at a time.
"""

from pathlib import Path

import unreal as ue

source = Path(__file__).resolve().parents[1] / 'Assets/Interface/HUD/Home'
destination = '/Game/Pryors/Art/HUD/Home'
sizes = {'T_Safe': (3072, 2368), 'T_Safe_Money': (1152, 768), **{f'T_House_{phase}': (1560, 1040) for phase in (1, 2, 3, 4)}}
if '-FourthPlanOnly' in ue.SystemLibrary.get_command_line():
    sizes = {'T_House_4': sizes['T_House_4']}
pictures = [source / f'{name}.png' for name in sizes]
assert all(picture.is_file() for picture in pictures), f'Home pictures missing in {source}'

tasks = []
for picture in pictures:
    task = ue.AssetImportTask()
    for key, value in {
        'filename': str(picture),
        'destination_path': destination,
        'automated': True,
        'save': False,
        'replace_existing': True,
        'replace_existing_settings': True,
    }.items():
        task.set_editor_property(key, value)
    tasks.append(task)

ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for name, size in sizes.items():
    path = f'{destination}/{name}'
    texture = ue.EditorAssetLibrary.load_asset(path)
    assert isinstance(texture, ue.Texture2D), path
    texture.set_editor_property('compression_settings', ue.TextureCompressionSettings.TC_BC7)
    texture.set_editor_property('lod_group', ue.TextureGroup.TEXTUREGROUP_UI)
    texture.set_editor_property('mip_gen_settings', ue.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    texture.set_editor_property('never_stream', True)
    texture.set_editor_property('srgb', True)
    assert (texture.blueprint_get_size_x(), texture.blueprint_get_size_y()) == size, path
    assert ue.EditorAssetLibrary.save_loaded_asset(texture, False), path
    ue.log(f'PRYORS_HOME_PICTURE imported {path}')

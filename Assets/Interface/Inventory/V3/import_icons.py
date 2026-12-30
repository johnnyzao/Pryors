"""Import the approved inventory artwork and verify the saved UI textures in Unreal."""
import hashlib
import json
from pathlib import Path
import unreal as ue

root = Path(__file__).resolve().parent
entries = json.loads((root / 'textures.json').read_text(encoding='utf-8'))
assert len({entry['target'] for entry in entries}) == len(entries)
# -OnlyIcons=139,T_Vest leaves the other textures alone. A number is a T_Field.
only = ue.SystemLibrary.get_command_line().split('-OnlyIcons=')[1:]
if only:
    names = ['T_Field_' + name if name.isdigit() else name for name in only[0].split()[0].strip('"').split(',')]
    entries = [entry for entry in entries if Path(entry['target']).name in names]
    assert len(entries) == len(names), names
tasks = []
for entry in entries:
    source = root / entry['file']
    assert source.is_file() and source.stem == Path(entry['target']).name
    task = ue.AssetImportTask()
    for key, value in dict(filename=str(source), destination_path='/Game/Pryors/' + str(Path(entry['target']).parent.as_posix()),
                           automated=True, save=False, replace_existing=True, replace_existing_settings=True).items():
        task.set_editor_property(key, value)
    tasks.append(task)

verify = '-CheckInventoryIcons' in ue.SystemLibrary.get_command_line()
if not verify:
    # Interchange refuses the hotbar sizes, which are not powers of two.
    ue.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.PNG 0')
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for entry, task in zip(entries, tasks):
    target = '/Game/Pryors/' + entry['target']
    if not verify:
        assert task.get_editor_property('imported_object_paths'), target
    tex = ue.EditorAssetLibrary.load_asset(target)
    assert isinstance(tex, ue.Texture2D), target
    assert (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == (entry['width'], entry['height']), target
    # Cash is 512 wide and drawn at about 45, so it keeps its mipmaps. The game no longer draws 50k.
    # The level strokes are 128 wide and drawn at 36.
    cash = target.endswith(('T_Cash_5k', 'T_Cash_10k', 'T_Cash_25k')) or '/T_Level_' in target
    settings = dict(compression_settings=ue.TextureCompressionSettings.TC_EDITOR_ICON,
                    lod_group=ue.TextureGroup.TEXTUREGROUP_UI, mip_gen_settings=ue.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE if cash else ue.TextureMipGenSettings.TMGS_NO_MIPMAPS,
                    never_stream=True, srgb=True)
    if cash:
        settings['filter'] = ue.TextureFilter.TF_TRILINEAR
    for key, value in settings.items():
        if not verify:
            tex.set_editor_property(key, value)
        assert tex.get_editor_property(key) == value, (target, key)
    if not verify:
        assert ue.EditorAssetLibrary.save_loaded_asset(tex, False), target
    # The saved package names the picture it came from, so an old one cannot pass.
    saved = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_content_dir())) / 'Pryors' / (entry['target'] + '.uasset')
    assert hashlib.md5((root / entry['file']).read_bytes()).hexdigest().encode() in saved.read_bytes(), f'{target} holds another picture'
ue.log(f"INVENTORY_V3 {'verified' if verify else 'imported'} {len(entries)} textures")

"""Run via UnrealEditor-Cmd -run=pythonscript -script=.../Tools/import_hud.py."""
from pathlib import Path
import unreal as ue
import struct

dest = '/Game/Pryors/Art/HUD'
args = ue.SystemLibrary.get_command_line().split()
if '-PortoCharts' in args:
    names = ['PortoGaiaChart','PortoGaiaMini']
elif '-PortoGaiaChart' in args:
    names = ['PortoGaiaChart']
elif '-CityMini' in args:
    names = ['PortoGaiaMini','MarinaMini']
elif '-MarinaChart' in args:
    names = ['MarinaChart']
elif '-DefaultChart' in args:
    names = ['DefaultChart']
else:
    names = ['MapIcons']
for name in names:
    src = Path(__file__).resolve().parents[1]/'Assets/Interface/HUD'/(name+'.png')
    # Keep the chart aspect ratio. Interchange rejects non-power-of-two PNGs
    # by default and load_asset can silently return the previous city.
    if name.startswith('PortoGaia'):
        ue.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.PNG 0')
    asset_name = name
    task = ue.AssetImportTask()
    for key,value in dict(filename=str(src),destination_path=dest,destination_name=asset_name,automated=True,save=False,
                          replace_existing=True,replace_existing_settings=True).items():
        task.set_editor_property(key,value)
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex = next((obj for obj in task.get_objects() if obj.get_name() == asset_name), None)
    if not tex:
        raise RuntimeError(f'No texture imported for {name}')
    with src.open('rb') as png:
        width, height = struct.unpack('>II', png.read(24)[16:])
    if (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) != (width, height):
        raise RuntimeError(f'Unexpected dimensions for {name}, expected {width} x {height}')
    # The minimap is a flat drawing: BC7 keeps it at a quarter of the memory.
    tex.set_editor_property('compression_settings',ue.TextureCompressionSettings.TC_BC7 if name.endswith('Mini') else ue.TextureCompressionSettings.TC_EDITOR_ICON)
    tex.set_editor_property('lod_group',ue.TextureGroup.TEXTUREGROUP_UI)
    tex.set_editor_property('mip_gen_settings',ue.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property('never_stream',True)
    tex.set_editor_property('srgb',True)
    assert ue.EditorAssetLibrary.save_loaded_asset(tex,False)
    ue.log('HUD_C2 imported '+name)


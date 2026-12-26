"""Imports the menu opening of PRYORS: pictures, the material of the cell wall and its two sounds.

    UnrealEditor-Cmd.exe <Pryors.uproject> -run=pythonscript -script=<this file> -AllowCommandletRendering -unattended -nosplash -NoSound

Sources: Assets/Interface/Menu/Entry (build_entry_wall.py), entry_wall.hlsl beside this file and the Audio folder of the basement.
-only=material redoes the material alone.
"""
from pathlib import Path
import sys

import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / 'Assets/Interface/Menu'
ART, AUDIO = '/Game/Pryors/Art/Menu/Entry', '/Game/Pryors/Audio/Menu'
lib, assets, tools = u.MaterialEditingLibrary, u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
MASK, GREY = u.MaterialSamplerType.SAMPLERTYPE_MASKS, u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE
COLOUR, LINEAR = u.MaterialSamplerType.SAMPLERTYPE_COLOR, u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
# Picture: compression, sRGB, smaller copies, nearest texel, sampler in the material.
PICTURES = {'Wall': ('TC_BC7', True, True, False, COLOUR), 'Painted': ('TC_BC7', True, True, False, COLOUR),
            'Ink': ('TC_BC7', False, True, False, LINEAR), 'Light': ('TC_EDITOR_ICON', False, False, False, LINEAR),
            'Order': ('TC_GRAYSCALE', False, False, False, GREY), 'Runs': ('TC_GRAYSCALE', False, False, True, GREY),
            'Marks': ('TC_EDITOR_ICON', False, False, False, LINEAR), 'Number': ('TC_GRAYSCALE', False, True, False, GREY),
            'Bar': ('TC_BC7', True, True, False, COLOUR), 'Dust': ('TC_EDITOR_ICON', True, True, False, None)}
SCALARS = {'On': 1, 'Brush': 1, 'Dry': 0, 'Count': 100, 'NumberOn': 1, 'Sway': 0}
VECTORS = {'Eye': (0, 0, 4, 0), 'Fit': (1.7778, 1, 0, 0), 'BarAt': (0, 0, 0, 0), 'BarX': (1, 0, 0, 0), 'BarY': (0, 1, 0, 0)}


def store(asset):
    if not assets.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError(f'Did not save {asset.get_path_name()}')


def bring(file, name, target):
    task = u.AssetImportTask()
    for k, v in dict(filename=str(file), destination_path=target, destination_name=name, automated=True, replace_existing=True,
                     replace_existing_settings=True, save=False).items():
        task.set_editor_property(k, v)
    tools.import_asset_tasks([task])
    asset = assets.load_asset(f'{target}/{name}')
    if not asset:
        raise RuntimeError(f'Did not import {file}')
    return asset


def pictures():
    for name, (kind, srgb, mips, nearest, _) in PICTURES.items():
        t = bring(ROOT / f'Entry/T_Entry{name}.png', f'T_Entry{name}', ART)
        for k, v in dict(compression_settings=getattr(u.TextureCompressionSettings, kind), srgb=srgb, never_stream=True,
                         mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE if mips else u.TextureMipGenSettings.TMGS_NO_MIPMAPS,
                         filter=u.TextureFilter.TF_NEAREST if nearest else u.TextureFilter.TF_TRILINEAR,
                         address_x=u.TextureAddress.TA_CLAMP, address_y=u.TextureAddress.TA_CLAMP, lod_group=u.TextureGroup.TEXTUREGROUP_UI,
                         power_of_two_mode=u.TexturePowerOfTwoSetting.NONE).items():
            t.set_editor_property(k, v)
        store(t)
        print('ENTRY', t.get_name(), t.blueprint_get_size_x(), t.blueprint_get_size_y())


def material():
    path = f'{ART}/M_EntryCell'
    m = assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset('M_EntryCell', ART, u.Material, u.MaterialFactoryNew())
    lib.delete_all_material_expressions(m)
    m.set_editor_property('material_domain', u.MaterialDomain.MD_UI)
    m.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT)

    def node(kind, **props):
        e = lib.create_material_expression(m, getattr(u, 'MaterialExpression' + kind))
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e
    feeds = {'UV': node('TextureCoordinate')}
    for name, spec in PICTURES.items():
        if spec[4] is not None:
            feeds[name] = node('TextureObject', texture=u.load_asset(f'{ART}/T_Entry{name}'), sampler_type=spec[4])
    # Written every frame by PryorsIntro.cpp: one texel for each run of paint.
    feeds['Drips'] = node('TextureObjectParameter', parameter_name='Drips', texture=u.load_asset(f'{ART}/T_EntryLight'), sampler_type=LINEAR)
    for name, value in SCALARS.items():
        feeds[name] = node('ScalarParameter', parameter_name=name, default_value=value)
    for name, value in VECTORS.items():
        feeds[name] = node('VectorParameter', parameter_name=name, default_value=u.LinearColor(*value))
    look = node('Custom', code=(HERE / 'entry_wall.hlsl').read_text(encoding='utf8'), output_type=u.CustomMaterialOutputType.CMOT_FLOAT3, description='Cell')
    inputs = []
    for name in feeds:
        i = u.CustomInput()
        i.set_editor_property('input_name', name)
        inputs.append(i)
    look.set_editor_property('inputs', inputs)
    for name, e in feeds.items():
        if not lib.connect_material_expressions(e, 'RGBA' if name in VECTORS else '', look, name):
            raise RuntimeError('Did not connect ' + name)
    if not lib.connect_material_property(look, '', u.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError('Did not connect the colour')
    # The panel ignores the tint of a material, so the fade is a number of its own.
    if not lib.connect_material_property(node('ScalarParameter', parameter_name='Shown', default_value=1), '', u.MaterialProperty.MP_OPACITY):
        raise RuntimeError('Did not connect the fade')
    lib.recompile_material(m)
    cost = lib.get_statistics(m).get_editor_property('num_pixel_shader_instructions')
    print('ENTRY_MATERIAL', cost)
    if cost < 1:
        raise RuntimeError('M_EntryCell did not compile')
    store(m)


def sounds():
    for name in ('Cave_Spray', 'Cave_Bar'):
        wave = bring(ROOT / f'Basement/Audio/{name}.wav', name, AUDIO)
        wave.set_editor_property('looping', name == 'Cave_Spray')
        wave.set_editor_property('loading_behavior', u.SoundWaveLoadingBehavior.FORCE_INLINE)
        wave.set_sound_asset_compression_type(u.SoundAssetCompressionType.PCM)
        store(wave)
        print('ENTRY_SOUND', name, round(wave.get_editor_property('duration'), 2), wave.get_editor_property('looping'))


if '-only=material' not in u.SystemLibrary.get_command_line():
    pictures()
    sounds()
material()
print('ENTRY OK')

"""For Unreal, after the player approves: new textures and the light of the lamps in M_LiftProps. Run like import_prop.py, before importing the meshes.
PRYORS_LIFT is the folder with the three T_LiftProps files and T_LiftLight.png. Not run yet."""
import os
from pathlib import Path
import unreal as u
tools, lib, edit = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialEditingLibrary
HERE, DEST, P, C = Path(os.environ['PRYORS_LIFT']), '/Game/Pryors/Environments/Interiors', u.MaterialProperty, u.TextureCompressionSettings


def picture(name, srgb, kind, flip=False):
    task = u.AssetImportTask()
    for k, v in dict(filename=str(HERE/f'{name}.png'), destination_path=DEST, destination_name=name, automated=True, save=False, replace_existing=True, replace_existing_settings=True).items(): task.set_editor_property(k, v)
    tools.import_asset_tasks([task]); t = lib.load_asset(f'{DEST}/{name}'); assert t, name
    for k, v in dict(srgb=srgb, compression_settings=kind, flip_green_channel=flip).items(): t.set_editor_property(k, v)
    if name in ('T_LiftProps_BaseColor', 'T_LiftLight'): t.set_editor_property('never_stream', True)      # small numbers, and light that must not blur into its neighbours
    assert lib.save_loaded_asset(t, False); return t


def node(kind, x, y, **values):
    n = edit.create_material_expression(m, kind, x, y)
    for k, v in values.items(): n.set_editor_property(k, v)
    return n


S = u.MaterialSamplerType; m = lib.load_asset(f'{DEST}/M_LiftProps'); assert m; edit.delete_all_material_expressions(m)
base = node(u.MaterialExpressionTextureSample, -700, 0, texture=picture('T_LiftProps_BaseColor', True, C.TC_DEFAULT), sampler_type=S.SAMPLERTYPE_COLOR)
norm = node(u.MaterialExpressionTextureSample, -700, 300, texture=picture('T_LiftProps_Normal', False, C.TC_NORMALMAP, True), sampler_type=S.SAMPLERTYPE_NORMAL)
orm = node(u.MaterialExpressionTextureSample, -700, 600, texture=picture('T_LiftProps_ORM', False, C.TC_MASKS), sampler_type=S.SAMPLERTYPE_MASKS)
light = node(u.MaterialExpressionTextureSample, -700, 900, texture=picture('T_LiftLight', True, C.TC_BC7), sampler_type=S.SAMPLERTYPE_COLOR)
place = node(u.MaterialExpressionTextureCoordinate, -950, 900, coordinate_index=1); level = node(u.MaterialExpressionScalarParameter, -700, 1150, parameter_name='LampLevel', default_value=1.6)
lit, out = node(u.MaterialExpressionMultiply, -400, 800), node(u.MaterialExpressionMultiply, -200, 900)
for a, pin, b, to in ((place, '', light, 'UVs'), (base, 'RGB', lit, 'A'), (light, 'RGB', lit, 'B'), (lit, '', out, 'A'), (level, '', out, 'B')): assert edit.connect_material_expressions(a, pin, b, to)
for n, pin, to in ((base, 'RGB', P.MP_BASE_COLOR), (norm, 'RGB', P.MP_NORMAL), (orm, 'R', P.MP_AMBIENT_OCCLUSION), (orm, 'G', P.MP_ROUGHNESS), (orm, 'B', P.MP_METALLIC), (out, '', P.MP_EMISSIVE_COLOR)): assert edit.connect_material_property(n, pin, to)
edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES); edit.recompile_material(m); assert lib.save_loaded_asset(m, False); u.log('LIFT_MATERIAL PASS')

"""For Unreal, after the player approves: textures of a family and the light worked out by roomlight.py, in its material. Run like import_prop.py, after it
made the material and before the look is judged. Import the meshes without generating lightmap UVs over channel 1.
  PRYORS_LIGHT_FOLDER   folder with T_<family>_BaseColor, _Normal, _ORM and the light picture
  PRYORS_LIGHT_FAMILY   LiftProps        PRYORS_LIGHT_PICTURE  T_LiftLight        PRYORS_LIGHT_DEST  Environments/Interiors
Written for the lift and the container of 25 December 2026. Not run in Unreal yet: remove this line once it has been."""
import os
from pathlib import Path
import unreal as u
tools, lib, edit = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialEditingLibrary
E = os.environ; HERE, FAMILY, LIGHT = Path(E['PRYORS_LIGHT_FOLDER']), E['PRYORS_LIGHT_FAMILY'], E['PRYORS_LIGHT_PICTURE']
DEST, P, C = '/Game/Pryors/' + E.get('PRYORS_LIGHT_DEST', 'Environments/Interiors'), u.MaterialProperty, u.TextureCompressionSettings


def picture(name, srgb, kind, flip=False):
    task = u.AssetImportTask()
    for k, v in dict(filename=str(HERE/f'{name}.png'), destination_path=DEST, destination_name=name, automated=True, save=False, replace_existing=True, replace_existing_settings=True).items(): task.set_editor_property(k, v)
    tools.import_asset_tasks([task]); t = lib.load_asset(f'{DEST}/{name}'); assert t, name
    for k, v in dict(srgb=srgb, compression_settings=kind, flip_green_channel=flip).items(): t.set_editor_property(k, v)
    if name in (f'T_{FAMILY}_BaseColor', LIGHT): t.set_editor_property('never_stream', True)      # small letters, and light that must not blur into its neighbours
    assert lib.save_loaded_asset(t, False); return t


def node(kind, x, y, **values):
    n = edit.create_material_expression(m, kind, x, y)
    for k, v in values.items(): n.set_editor_property(k, v)
    return n


S = u.MaterialSamplerType; m = lib.load_asset(f'{DEST}/M_{FAMILY}'); assert m; edit.delete_all_material_expressions(m)
base = node(u.MaterialExpressionTextureSample, -700, 0, texture=picture(f'T_{FAMILY}_BaseColor', True, C.TC_DEFAULT), sampler_type=S.SAMPLERTYPE_COLOR)
norm = node(u.MaterialExpressionTextureSample, -700, 300, texture=picture(f'T_{FAMILY}_Normal', False, C.TC_NORMALMAP, True), sampler_type=S.SAMPLERTYPE_NORMAL)
orm = node(u.MaterialExpressionTextureSample, -700, 600, texture=picture(f'T_{FAMILY}_ORM', False, C.TC_MASKS), sampler_type=S.SAMPLERTYPE_MASKS)
light = node(u.MaterialExpressionTextureSample, -700, 900, texture=picture(LIGHT, True, C.TC_BC7), sampler_type=S.SAMPLERTYPE_COLOR)
place = node(u.MaterialExpressionTextureCoordinate, -950, 900, coordinate_index=1); level = node(u.MaterialExpressionScalarParameter, -700, 1150, parameter_name='LampLevel', default_value=1.6)
lit, out = node(u.MaterialExpressionMultiply, -400, 800), node(u.MaterialExpressionMultiply, -200, 900)
for a, pin, b, to in ((place, '', light, 'UVs'), (base, 'RGB', lit, 'A'), (light, 'RGB', lit, 'B'), (lit, '', out, 'A'), (level, '', out, 'B')): assert edit.connect_material_expressions(a, pin, b, to)
for n, pin, to in ((base, 'RGB', P.MP_BASE_COLOR), (norm, 'RGB', P.MP_NORMAL), (orm, 'R', P.MP_AMBIENT_OCCLUSION), (orm, 'G', P.MP_ROUGHNESS), (orm, 'B', P.MP_METALLIC), (out, '', P.MP_EMISSIVE_COLOR)): assert edit.connect_material_property(n, pin, to)
edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES); edit.recompile_material(m); assert lib.save_loaded_asset(m, False); u.log('ROOM_LIGHT_MATERIAL PASS')

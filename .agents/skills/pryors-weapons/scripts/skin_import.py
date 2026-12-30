"""A finish on the level parts, in an isolated project. env SKIN_ID = VX9, SKIN_SRC = <weapon>/Skins/Pryors, SKIN_BODY=1 when the
sheets of the gun changed too. Needs in the project: the weapon folder with M_<Id>_Parts imported, M_PryorsFinish and, once made,
M_PryorsPartsFinish with the VX9 textures it shows by default. Slot 1 of every level wears MI_<Id>_Pryors_Parts."""
import os, unreal as ue
ID, SRC = os.environ['SKIN_ID'], os.environ['SKIN_SRC']; W = '/Game/Pryors/Equipment/Weapons'; F = f'{W}/{ID}'; S = F + '/Skins/Pryors'
LIB, ED = ue.EditorAssetLibrary, ue.MaterialEditingLibrary; TOOLS = ue.AssetToolsHelpers.get_asset_tools(); C, P, T = ue.TextureCompressionSettings, ue.MaterialProperty, ue.MaterialSamplerType
def need(ok, what):
    if not ok: raise RuntimeError('SKIN_PARTS failed: ' + what)
def sheet(file, folder, name, srgb, comp):
    t = ue.AssetImportTask()
    for k, v in dict(filename=f'{SRC}/{file}', destination_path=folder, destination_name=name, automated=True, save=False, replace_existing=True).items(): t.set_editor_property(k, v)
    TOOLS.import_asset_tasks([t]); a = LIB.load_asset(f'{folder}/{name}'); need(isinstance(a, ue.Texture2D), name)
    for k, v in dict(srgb=srgb, compression_settings=comp, flip_green_channel=False, never_stream=False).items(): a.set_editor_property(k, v)
    need(LIB.save_loaded_asset(a, False), name); return a
own = dict(BaseColor=LIB.load_asset(f'{F}/T_{ID}_Parts_BaseColor'), Normal=LIB.load_asset(f'{F}/T_{ID}_Parts_Normal'), RM=LIB.load_asset(f'{F}/T_{ID}_Parts_RM')); need(all(own.values()), 'textures of the parts')
own['Skin'] = sheet(f'T_{ID}_Parts_Skin.png', S, f'T_{ID}_Pryors_Parts', True, C.TC_DEFAULT); own['SkinMask'] = sheet(f'T_{ID}_Parts_SkinMask.png', F, f'T_{ID}_Parts_SkinMask', False, C.TC_MASKS)
if os.environ.get('SKIN_BODY') == '1':
    for a, comp in (('BaseColor', C.TC_DEFAULT), ('ORM', C.TC_MASKS)): sheet(f'T_{ID}_{a}.png', S, f'T_{ID}_Pryors_{a}', a == 'BaseColor', comp)
path = W + '/M_PryorsPartsFinish'; m = LIB.load_asset(path) if LIB.does_asset_exist(path) else None
if not m:
    need(ID == 'VX9', 'M_PryorsPartsFinish is made once, with the VX9'); m = TOOLS.create_asset('M_PryorsPartsFinish', W, ue.Material, ue.MaterialFactoryNew()); N = lambda c, x, y: ED.create_material_expression(m, c, x, y)
    def tex(name, kind, uv, y):
        n = N(ue.MaterialExpressionTextureSampleParameter2D, -900, y); n.set_editor_property('parameter_name', name); n.set_editor_property('texture', own[name]); n.set_editor_property('sampler_type', kind)
        u = N(ue.MaterialExpressionTextureCoordinate, -1150, y); u.set_editor_property('coordinate_index', uv); need(ED.connect_material_expressions(u, '', n, 'UVs'), 'uv ' + name); return n
    base, normal, rm = tex('BaseColor', T.SAMPLERTYPE_COLOR, 0, 0), tex('Normal', T.SAMPLERTYPE_NORMAL, 0, 300), tex('RM', T.SAMPLERTYPE_MASKS, 0, 600)
    skin, mask = tex('Skin', T.SAMPLERTYPE_COLOR, 1, 900), tex('SkinMask', T.SAMPLERTYPE_MASKS, 0, 1200); k = N(ue.MaterialExpressionMultiply, -600, 1000)
    def join(a, out, b, pin): need(ED.connect_material_expressions(a, out, b, pin), f'{out} to {pin}')
    join(skin, 'A', k, 'A'); join(mask, 'R', k, 'B')
    def mix(a, out, b, y, const=None):
        l = N(ue.MaterialExpressionLinearInterpolate, -350, y); join(a, out, l, 'A'); join(k, '', l, 'Alpha')
        if const is None: join(b, 'RGB', l, 'B')
        else: l.set_editor_property('const_b', const)
        return l
    for n, out, p in ((mix(base, 'RGB', skin, 0), '', P.MP_BASE_COLOR), (mix(rm, 'G', None, 500, .6), '', P.MP_ROUGHNESS), (mix(rm, 'B', None, 700, 0.), '', P.MP_METALLIC), (normal, 'RGB', P.MP_NORMAL), (rm, 'R', P.MP_AMBIENT_OCCLUSION)): need(ED.connect_material_property(n, out, p), str(p))
    ED.recompile_material(m); need(LIB.save_loaded_asset(m, False), 'M_PryorsPartsFinish')
name = f'MI_{ID}_Pryors_Parts'
if LIB.does_asset_exist(f'{S}/{name}'): LIB.delete_asset(f'{S}/{name}')
i = TOOLS.create_asset(name, S, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew()); ED.set_material_instance_parent(i, m)
for k, v in own.items(): ED.set_material_instance_texture_parameter_value(i, k, v); need(ED.get_material_instance_texture_parameter_value(i, k) == v, k)
need(LIB.save_loaded_asset(i, False), name); SUB = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
for s in ('_L0', '_L1', '_L2', '_L0_Fixed', '_L1_Fixed', '_L2_Fixed'):
    a = LIB.load_asset(f'{F}/SM_{ID}{s}'); need(a, s); need(all(SUB.get_num_uv_channels(a, l) == 2 for l in range(4)), s + ' has no Skin UV')
ue.log_warning(f'SKIN_PARTS PASS {ID}')

"""Light bar of the gate box: eight lamps in one mesh. Tone, Mode and Gone come from the game. After import_prop.py on box/. Ends with GATE_LIGHTS PASS.
Mode 0 all on, 1 two lamps running left to right, 2 lamps going out from the right as Gone goes from 0 to 1, 3 all a little lower."""
import unreal as u
DEST, lib, edit = '/Game/Pryors/Environments/Neighbourhood', u.EditorAssetLibrary, u.MaterialEditingLibrary
path = f'{DEST}/M_GateLights'
if lib.does_asset_exist(path):
    m = lib.load_asset(path); edit.delete_all_material_expressions(m)
else: m = u.AssetToolsHelpers.get_asset_tools().create_asset('M_GateLights', DEST, u.Material, u.MaterialFactoryNew())
def node(kind, y, **v):
    n = edit.create_material_expression(m, kind, -800, y)
    for k, x in v.items(): n.set_editor_property(k, x)
    return n
pins = {'UV': node(u.MaterialExpressionTextureCoordinate, 0), 'Now': node(u.MaterialExpressionTime, 150),
        'Look': node(u.MaterialExpressionTextureSample, 300, texture=lib.load_asset(f'{DEST}/T_GateProps_BaseColor'), sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR),
        'Tone': node(u.MaterialExpressionVectorParameter, 550, parameter_name='Tone', default_value=u.LinearColor(.016, .745, .127)),
        'Mode': node(u.MaterialExpressionScalarParameter, 750, parameter_name='Mode', default_value=0), 'Gone': node(u.MaterialExpressionScalarParameter, 900, parameter_name='Gone', default_value=0)}
custom = node(u.MaterialExpressionCustom, 0, output_type=u.CustomMaterialOutputType.CMOT_FLOAT3, code='''float I=floor(UV.x*1024/52),L=1;
if(Mode>.5&&Mode<1.5) L=fmod(frac(Now/1.2)*8-I+8,8)<2?1:.16;
else if(Mode>1.5&&Mode<2.5) L=I<ceil(8*(1-saturate(Gone)))?1:.05;
else if(Mode>2.5) L=.8;
return Look*Tone*L*5;''', inputs=[])
wanted = []
for k in pins:
    i = u.CustomInput(); i.set_editor_property('input_name', k); wanted.append(i)
custom.set_editor_property('inputs', wanted)
for k, n in pins.items(): assert edit.connect_material_expressions(n, '', custom, k), k
assert edit.connect_material_property(custom, '', u.MaterialProperty.MP_EMISSIVE_COLOR)
black = node(u.MaterialExpressionConstant, 1100, r=0); assert edit.connect_material_property(black, '', u.MaterialProperty.MP_BASE_COLOR)
rough = node(u.MaterialExpressionConstant, 1200, r=.35); assert edit.connect_material_property(rough, '', u.MaterialProperty.MP_ROUGHNESS)
edit.recompile_material(m); assert lib.save_loaded_asset(m, False)
mesh = lib.load_asset(f'{DEST}/SM_PlotGateBox_Lights'); mesh.set_material(0, m); assert lib.save_loaded_asset(mesh, False)
u.log('GATE_LIGHTS PASS')

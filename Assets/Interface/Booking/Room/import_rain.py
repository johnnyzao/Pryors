"""Update the booking glass only. Run in the editor through RunTest.py."""
from pathlib import Path
import unreal as u
D=Path(__file__).resolve().parent
DEST='/Game/Pryors/Art/Booking/Set'
edit=u.MaterialEditingLibrary
lib=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
def put(obj,**fields):
    for k,v in fields.items():obj.set_editor_property(k,v)
    return obj
task=put(u.AssetImportTask(),filename=str(D/'T_Runoff.png'),destination_path=DEST,destination_name='T_Runoff',
         automated=True,save=False,replace_existing=True,replace_existing_settings=True)
tools.import_asset_tasks([task])
assert task.get_editor_property('imported_object_paths')
mask=lib.load_asset(DEST+'/T_Runoff')
put(mask,srgb=False,compression_settings=u.TextureCompressionSettings.TC_MASKS)
assert lib.save_loaded_asset(mask,False)
view=lib.load_asset(DEST+'/T_Quay')
assert view
m=lib.load_asset(DEST+'/M_Quay') if lib.does_asset_exist(DEST+'/M_Quay') else tools.create_asset('M_Quay',DEST,u.Material,u.MaterialFactoryNew())
edit.delete_all_material_expressions(m)
put(m,shading_model=u.MaterialShadingModel.MSM_UNLIT,two_sided=True)
def node(kind,x,y,**fields):
    return put(edit.create_material_expression(m,kind,x,y),**fields)
sampler=u.MaterialSamplerType
sources={
    'Pane':node(u.MaterialExpressionTextureCoordinate,-1000,0),
    'Clock':node(u.MaterialExpressionTime,-1000,180),
    'Rivulets':node(u.MaterialExpressionTextureObjectParameter,-1000,350,parameter_name='Rivulets',texture=mask,sampler_type=sampler.SAMPLERTYPE_MASKS),
    'River':node(u.MaterialExpressionTextureObjectParameter,-1000,620,parameter_name='River',texture=view,sampler_type=sampler.SAMPLERTYPE_COLOR)}
flow=node(u.MaterialExpressionCustom,-440,180,inputs=[put(u.CustomInput(),input_name=k) for k in sources],
          description='Rain on quay glass',output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,code=(D/'Runoff.hlsl').read_text())
for name,source in sources.items():assert edit.connect_material_expressions(source,'',flow,name)
pin=u.MaterialProperty.MP_EMISSIVE_COLOR
assert edit.connect_material_property(flow,'',pin)
assert edit.get_material_property_input_node(m,pin)==flow
edit.recompile_material(m)
assert lib.save_loaded_asset(m,False)
u.log('BOOKING_RAIN PASS')

import unreal as u
assets=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
path='/Game/Pryors/Movies'
name='M_PipasFilm'
m=assets.load_asset(path+'/'+name) if assets.does_asset_exist(path+'/'+name) else tools.create_asset(name,path,u.Material,u.MaterialFactoryNew())
u.MaterialEditingLibrary.delete_all_material_expressions(m)
m.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED)
m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
lib=u.MaterialEditingLibrary
sample=lib.create_material_expression(m,u.MaterialExpressionTextureSampleParameter2D,-600,0)
# The projector supplies the media texture at runtime. Keep a valid SM5 default when cooking.
default_texture=u.load_asset('/Engine/EngineResources/WhiteSquareTexture')
assert default_texture
sample.set_editor_property('texture',default_texture)
sample.set_editor_property('parameter_name','Film')
sample.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_COLOR)
gain=lib.create_material_expression(m,u.MaterialExpressionVectorParameter,-600,250)
gain.set_editor_property('parameter_name','Light')
gain.set_editor_property('default_value',u.LinearColor(1,1,1,1))
multiply=lib.create_material_expression(m,u.MaterialExpressionMultiply,-300,0)
assert lib.connect_material_expressions(sample,'RGB',multiply,'A')
assert lib.connect_material_expressions(gain,'',multiply,'B')
assert lib.connect_material_property(multiply,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
# Match the open cells in Assets/Environments/Lobby/Matine/shapes.py, MovieScreen.
uv=lib.create_material_expression(m,u.MaterialExpressionTextureCoordinate,-600,500)
mask=lib.create_material_expression(m,u.MaterialExpressionCustom,-300,500)
mask.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT1)
coord=u.CustomInput()
coord.set_editor_property('input_name','UV')
mask.set_editor_property('inputs',[coord])
mask.set_editor_property('code','float2 cell=floor(UV*float2(12,6)); return ((cell.x>=10 && cell.y==0) || (cell.x==0 && cell.y==4)) ? 0.0 : 1.0;')
assert lib.connect_material_expressions(uv,'',mask,'UV')
assert lib.connect_material_property(mask,'',u.MaterialProperty.MP_OPACITY_MASK)
lib.recompile_material(m)
assert assets.save_loaded_asset(m,False)
print('PIPAS_MATERIAL_OK')

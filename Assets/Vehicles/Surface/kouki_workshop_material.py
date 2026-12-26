"""Build only M_KoukiWorkshop. The stock material, shared car shaders and all skins stay untouched."""
from pathlib import Path
import unreal as u

ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
DIR = '/Game/Pryors/Art/Vehicles'
lib = u.EditorAssetLibrary
edit = u.MaterialEditingLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
sampler = u.MaterialSamplerType
name = 'T_Kouki_Workshop'
task = u.AssetImportTask()
for key, value in dict(filename=str(ROOT / f'Assets/Vehicles/Kouki/Atlas/{name}.png'), destination_path=DIR+'/Atlas',
                       destination_name=name, automated=True, replace_existing=True, save=False).items():
    task.set_editor_property(key,value)
tools.import_asset_tasks([task])
zones = lib.load_asset(DIR+'/Atlas/'+name)
zones.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_BC7)
zones.set_editor_property('srgb',False)
zones.set_editor_property('compression_no_alpha',False)
zones.set_editor_property('lod_group',u.TextureGroup.TEXTUREGROUP_VEHICLE)
assert lib.save_loaded_asset(zones,False)
stock = lib.load_asset(DIR+'/MI_Car_kouki')
name = 'M_KoukiWorkshop'
mat = lib.load_asset(DIR+'/'+name) if lib.does_asset_exist(DIR+'/'+name) else tools.create_asset(name,DIR,u.Material,u.MaterialFactoryNew())
edit.delete_all_material_expressions(mat)
mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_CLEAR_COAT)

def node(kind,x,y,**props):
    obj = edit.create_material_expression(mat,kind,x,y)
    for k,v in props.items():
        obj.set_editor_property(k,v)
    return obj

def connect(source,pin,dest,target):
    assert edit.connect_material_expressions(source,pin,dest,target), target

def output(source,pin,target):
    assert edit.connect_material_property(source,pin,getattr(u.MaterialProperty,'MP_'+target)), target

def custom(code,size,x,y,**inputs):
    pins = []
    for pin_name in inputs:
        pin = u.CustomInput()
        pin.set_editor_property('input_name',pin_name)
        pins.append(pin)
    obj = node(u.MaterialExpressionCustom,x,y,inputs=pins,code=code,output_type=getattr(u.CustomMaterialOutputType,'CMOT_FLOAT'+str(size)))
    for k,(source,pin) in inputs.items():
        connect(source,pin,obj,k)
    return obj

base,normal,mask,zone = [node(u.MaterialExpressionTextureSample,-1800,300*i,sampler_type=kind,
    texture=zones if k=='Zones' else edit.get_material_instance_texture_parameter_value(stock,k))
    for i,(k,kind) in enumerate([('Base',sampler.SAMPLERTYPE_COLOR),('Normal',sampler.SAMPLERTYPE_NORMAL),
      ('Mask',sampler.SAMPLERTYPE_LINEAR_COLOR),('Zones',sampler.SAMPLERTYPE_LINEAR_COLOR)])]
lamps,body,secondary,trim,rims,cabin,side = [node(u.MaterialExpressionVectorParameter,-1400,240*i,
   parameter_name=key,default_value=u.LinearColor(0,0,0,0),use_custom_primitive_data=(i==0),primitive_data_index=4 if i==0 else 0)
   for i,key in enumerate(['Lamps','Body','Secondary','Trim','Rims','Cabin','Side'])]
uv = node(u.MaterialExpressionTextureCoordinate,-1400,1750,coordinate_index=0)
edge = node(u.MaterialExpressionFresnel,-1400,1950,exponent=1.,base_reflect_fraction=0.)
vertex = node(u.MaterialExpressionVertexColor,-1400,2250)
common = dict(Paint=(base,'A'), Zones=(zone,'RGB'), Fabric=(zone,'A'), Finish=(body,'A'), Alloy=(rims,'A'))
colour = custom("""
float lit = 0.7+0.3*Shade;
float3 primary = Finish>3.5 ? lerp(Body,Side,smoothstep(0.12,0.72,Edge)) : Body;
float3 panel = lerp(primary,Secondary,Zones.r);
float2 cell = UV*8192.0;
float grain = frac(52.982*frac(dot(floor(cell),float2(0.06711,0.005838))))-0.5;
float falloff = Finish>3.5 ? 0.0 : Finish>2.5 ? 0.15 : Finish>1.5 ? 0.0 : Finish>0.5 ? 0.45 : 0.0;
panel *= 1.0-falloff*smoothstep(0.1,0.95,Edge);
panel *= 1.0+(Finish>0.5 && Finish<1.5 ? 0.825 : 0.0)*grain*(1.0-smoothstep(0.35,1.1,length(fwidth(cell))));
float3 result = lerp(Base,panel*lit,Paint);
result = lerp(result,Trim*lit,Zones.g);
result = lerp(result,Rims*lit,Zones.b);
return lerp(result,Cabin*min(dot(Base,float3(0.3,0.5,0.2))/0.072,1.5),saturate((1.0-Fabric)*255.0/253.0));
""",3,-850,0,Base=(base,'RGB'),Shade=(mask,'R'),Body=(body,''),Secondary=(secondary,''),Side=(side,''),
                Trim=(trim,''),Rims=(rims,''),Cabin=(cabin,''),Edge=(edge,''),UV=(uv,''),**common)
surface = custom("""
float3 panel = Finish>3.5 ? float3(.36,.75,1) : Finish>2.5 ? float3(.5,.25,.35) :
   Finish>1.5 ? float3(.82,0,0) : Finish>.5 ? float3(.4,.7,1) : float3(.38,0,1);
float3 original = float3(Rough,Metal,Lacquer);
float3 result = lerp(original,panel,Paint);
result = lerp(result,float3(.4,0,.6),Zones.g);
result = lerp(result,Alloy>.5 ? float3(.28,1,0) : float3(.4,0,.8),Zones.b);
return lerp(result,original,saturate((1.0-Fabric)*255.0/253.0));
""",3,-850,600,Rough=(mask,'G'),Metal=(mask,'B'),Lacquer=(mask,'A'),**common)
for i,target in enumerate(['ROUGHNESS','METALLIC','CUSTOM_DATA0']):
    channel = node(u.MaterialExpressionComponentMask,-350,600+i*170,r=i==0,g=i==1,b=i==2,a=False)
    connect(surface,'',channel,'')
    output(channel,'',target)
light = custom("""return 9.0*(Group.r*On.r*float3(1,0.93,0.82)+(Group.g*On.g*0.8+Group.b*On.b*1.3)*float3(1,0.015,0.01)+GroupA*OnA*float3(0.8,0.85,0.9)*0.6);""",
               3,-850,1850,Group=(vertex,''),GroupA=(vertex,'A'),On=(lamps,''),OnA=(lamps,'A'))
output(colour,'','BASE_COLOR')
output(normal,'RGB','NORMAL')
output(light,'','EMISSIVE_COLOR')
coat_roughness = custom('return lerp(.06,Finish>2.5 && Finish<3.5 ? .42 : .06,Paint);',
                        1,-350,1200,Finish=(body,'A'),Paint=(base,'A'))
output(coat_roughness,'','CUSTOM_DATA1')
edit.recompile_material(mat)
assert lib.save_loaded_asset(mat,False)
stats = edit.get_statistics(mat)
print('KOUKI_WORKSHOP_MATERIAL PASS',stats.num_pixel_shader_instructions,stats.num_pixel_texture_samples)

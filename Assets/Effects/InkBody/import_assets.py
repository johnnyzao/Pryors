"""Unreal editor script: the materials of the body that turns to ink, its drop, and the preview of the admin editor."""
from pathlib import Path
import unreal as u

here=Path(__file__).resolve().parent
folder='/Game/Pryors/Effects/Ink'
tools=u.AssetToolsHelpers.get_asset_tools()
lib=u.EditorAssetLibrary
ed=u.MaterialEditingLibrary
P=u.MaterialProperty
T=u.CustomMaterialOutputType
INK=u.LinearColor(.0048,.004,.0036,1)
noise=(here/'noise.hlsl').read_text(encoding='utf8')

def prop(obj,**kw):
    for k,v in kw.items(): obj.set_editor_property(k,v)
    return obj
def material(name,**kw):
    global m
    path=folder+'/'+name
    m=lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    ed.delete_all_material_expressions(m)
    prop(m,**kw)
def node(cls,x,y,**kw): return prop(ed.create_material_expression(m,cls,x,y),**kw)
def connect(a,b,key): assert ed.connect_material_expressions(a,'',b,key),key
def output(n,p): assert ed.connect_material_property(n,'',p),str(p)
def save(): ed.recompile_material(m); assert lib.save_loaded_asset(m,False)
def scalar(name,v,y): return node(u.MaterialExpressionScalarParameter,-1200,y,parameter_name=name,default_value=v)
def number(v,y): return node(u.MaterialExpressionConstant,-300,y,r=v)
def custom(file,kind,y,**inputs):
    n=node(u.MaterialExpressionCustom,-600,y,code=noise+(here/file).read_text(encoding='utf8'),output_type=kind,
           description=file.split('.')[0],inputs=[prop(u.CustomInput(),input_name=k) for k in inputs])
    for k,v in inputs.items(): connect(v,n,k)
    return n
def mask(src,y,**kw):
    n=node(u.MaterialExpressionComponentMask,-300,y,**{**dict(r=False,g=False,b=False,a=False),**kw}); connect(src,n,''); return n

def body():
    material('M_BodyInk',blend_mode=u.BlendMode.BLEND_MASKED,two_sided=True,tangent_space_normal=False,
             used_with_skeletal_mesh=True,used_with_morph_targets=True,opacity_mask_clip_value=.5)
    still=node(u.MaterialExpressionWorldPosition,-1500,0,world_position_shader_offset=u.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    now=node(u.MaterialExpressionWorldPosition,-1500,150)
    feet=node(u.MaterialExpressionVectorParameter,-1500,300,parameter_name='Feet')
    at=node(u.MaterialExpressionSubtract,-1200,0); connect(still,at,'A'); connect(feet,at,'B')
    here_now=node(u.MaterialExpressionSubtract,-1200,150); connect(now,here_now,'A'); connect(feet,here_now,'B')
    t,tall=scalar('T',0,450),scalar('Tall',1.78,550)
    out=node(u.MaterialExpressionVertexNormalWS,-1200,700)
    output(node(u.MaterialExpressionConstant3Vector,-300,-250,constant=INK),P.MP_BASE_COLOR)
    output(custom('cover.hlsl',T.CMOT_FLOAT1,0,P=at,T=t,Tall=tall),P.MP_OPACITY_MASK)
    output(custom('melt.hlsl',T.CMOT_FLOAT3,250,P=at,T=t,Tall=tall,Out=out),P.MP_WORLD_POSITION_OFFSET)
    skin=custom('skin.hlsl',T.CMOT_FLOAT4,500,P=at,Now=here_now,Out=out)
    output(mask(skin,500,r=True,g=True,b=True),P.MP_NORMAL)
    output(mask(skin,650,a=True),P.MP_ROUGHNESS)
    output(number(.5,800),P.MP_SPECULAR)
    save()

def puddle():
    material('M_InkPuddle',blend_mode=u.BlendMode.BLEND_MASKED,opacity_mask_clip_value=.5)
    uv=node(u.MaterialExpressionTextureCoordinate,-1200,0)
    shape=custom('puddle.hlsl',T.CMOT_FLOAT1,0,UV=uv,Amount=scalar('Amount',0,150),Dry=scalar('Dry',0,250),Seed=scalar('Seed',1,350))
    output(shape,P.MP_OPACITY_MASK)
    output(node(u.MaterialExpressionConstant3Vector,-300,-250,constant=INK),P.MP_BASE_COLOR)
    output(number(.14,300),P.MP_ROUGHNESS); output(number(.5,400),P.MP_SPECULAR)
    save()

def drop():
    material('M_InkDrop',used_with_instanced_static_meshes=True)
    output(node(u.MaterialExpressionConstant3Vector,-300,-250,constant=INK),P.MP_BASE_COLOR)
    output(number(.16,0),P.MP_ROUGHNESS); output(number(.5,100),P.MP_SPECULAR)
    save()
    look=m
    u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.OBJ 0')
    u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
    options=u.FbxImportUI()
    prop(options,automated_import_should_detect_type=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,
         import_materials=False,import_textures=False,import_as_skeletal=False,import_animations=False)
    prop(options.get_editor_property('static_mesh_import_data'),combine_meshes=True,auto_generate_collision=False,
         normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task=prop(u.AssetImportTask(),filename=str(here/'SM_InkDrop.obj'),destination_path=folder,destination_name='SM_InkDrop',
              automated=True,save=False,replace_existing=True,options=options,factory=u.FbxFactory())
    tools.import_asset_tasks([task])
    mesh=lib.load_asset(folder+'/SM_InkDrop'); assert mesh
    mesh.set_material(0,look)
    assert lib.save_loaded_asset(mesh,False)
    size=mesh.get_bounds().box_extent
    u.log('INK_DROP tris=%d extent=%.3f %.3f %.3f'%(mesh.get_num_triangles(0),size.x,size.y,size.z))

def ghost():
    # Bone, seen through, with a firmer edge.
    material('M_AdminGhost',blend_mode=u.BlendMode.BLEND_TRANSLUCENT,used_with_skeletal_mesh=True)
    output(node(u.MaterialExpressionConstant3Vector,-300,-250,constant=u.LinearColor(.759,.716,.631,1)),P.MP_BASE_COLOR)
    output(number(.7,0),P.MP_ROUGHNESS)
    edge=node(u.MaterialExpressionFresnel,-900,200,exponent=2.2,base_reflect_fraction=.05)
    lerp=node(u.MaterialExpressionLinearInterpolate,-600,200,const_a=.3,const_b=.8); connect(edge,lerp,'Alpha')
    output(lerp,P.MP_OPACITY)
    save()

for make in (body,puddle,drop,ghost): make()
u.log('INK_IMPORT_DONE')
u.SystemLibrary.quit_editor()

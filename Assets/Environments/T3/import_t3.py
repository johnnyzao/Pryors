"""Import the approved T3 hotel only. Runtime placement is owned by the T3 world subsystem."""
from pathlib import Path
import unreal as u
import json

here=Path(__file__).resolve().parent
dest='/Game/Pryors/Environments/Interiors/T3'
env='/Game/Pryors/Environments/'
lib=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')

def put(o,**kw):
    for k,v in kw.items():o.set_editor_property(k,v)
    return o

def load(file,name,options=None):
    assert file.exists(),file
    task=put(u.AssetImportTask(),filename=str(file),destination_path=dest,destination_name=name,
             automated=True,save=False,replace_existing=True,replace_existing_settings=True)
    if options:put(task,options=options)
    tools.import_asset_tasks([task])
    assert task.get_editor_property('imported_object_paths'),file
    return lib.load_asset(dest+'/'+name)

def surface(key):
    if key in ['HomeKitchen','HomeLiving','HomeShell']:
        return lib.load_asset(env+'Homes/MI_'+key)
    if key in ['M_HouseFurniture','M_HouseSoft','M_ShopFurniture','M_SteelProps']:
        return lib.load_asset(env+'Interiors/'+key)
    if key in ['lamp','stone','wall','ochre']:
        return lib.load_asset(env+'Interiors/Watchmaker/M_Watchmaker_'+key)
    name='M_T3_'+key
    if lib.does_asset_exist(dest+'/'+name):return lib.load_asset(dest+'/'+name)
    dock=here.parents[1]/'Shared/Materials/Dock07'/key
    assert dock.is_dir(),key
    m=tools.create_asset(name,dest,u.Material,u.MaterialFactoryNew())
    c,s,p=u.TextureCompressionSettings,u.MaterialSamplerType,u.MaterialProperty
    for i,(tag,comp,sam) in enumerate([('basecolor',c.TC_DEFAULT,s.SAMPLERTYPE_COLOR),('normal',c.TC_NORMALMAP,s.SAMPLERTYPE_NORMAL),('orm',c.TC_MASKS,s.SAMPLERTYPE_MASKS)]):
        tex=put(load(dock/f'{key}_{tag}.png','T_T3_'+key+'_'+tag),compression_settings=comp,srgb=i==0,flip_green_channel=i==1)
        assert lib.save_loaded_asset(tex,False)
        node=put(edit.create_material_expression(m,u.MaterialExpressionTextureSample,-510,i*300),texture=tex,sampler_type=sam)
        if i<2:assert edit.connect_material_property(node,'RGB',p.MP_NORMAL if i else p.MP_BASE_COLOR)
        else:
            for channel,prop in zip('RGB',(p.MP_AMBIENT_OCCLUSION,p.MP_ROUGHNESS,p.MP_METALLIC)):
                assert edit.connect_material_property(node,channel,prop)
    assert lib.save_loaded_asset(m,False)
    return m

options=put(u.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,
    mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,import_as_skeletal=False,
    import_materials=False,import_textures=False,import_animations=False)
put(options.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,
    build_nanite=False,generate_lightmap_u_vs=False,convert_scene=True,force_front_x_axis=False,
    normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
mesh=load(here/'SM_T3.fbx','SM_T3',options)
slots={}
for i,slot in enumerate(mesh.get_editor_property('static_materials')):
    tag=str(slot.get_editor_property('imported_material_slot_name')).split('.')[0]
    if tag not in slots:slots[tag]=surface(tag)
    assert slots[tag],tag
    mesh.set_material(i,slots[tag])
body=mesh.get_editor_property('body_setup')
put(body,collision_trace_flag=u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
bb=mesh.get_bounding_box()
report=dict(min=bb.min.to_tuple(),max=bb.max.to_tuple(),triangles=mesh.get_num_triangles(0),materials=list(slots))
u.log('T3 BOUNDS '+str(report))
assert all(abs(a-e)<2 for a,e in zip(sorted([bb.max.x-bb.min.x,bb.max.y-bb.min.y]),[2700,3000]))
assert report['triangles']>100000 and len(slots)>=9
assert lib.save_loaded_asset(mesh,False)
u.log('T3 IMPORT PASS')

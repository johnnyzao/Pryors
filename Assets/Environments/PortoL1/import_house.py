"""Import L1 only. Leave PortoGaia and every shared package untouched."""
import unreal as u
from pathlib import Path
import json
here=Path(__file__).resolve().parent
dest='/Game/Pryors/Environments/PortoL1'
base='/Game/Pryors/Environments/'
lib=u.EditorAssetLibrary
sm=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
tools=u.AssetToolsHelpers.get_asset_tools()
edit=u.MaterialEditingLibrary
u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
def props(obj,**attrs):
    for k,v in attrs.items():obj.set_editor_property(k,v)
    return obj
def finish(key,rgb,kind=''):
    name='M_L1_'+key
    if lib.does_asset_exist(dest+'/'+name):return lib.load_asset(dest+'/'+name)
    m=tools.create_asset(name,dest,u.Material,u.MaterialFactoryNew())
    p=u.MaterialProperty
    def node(cls,x,y,**attrs):return props(edit.create_material_expression(m,cls,x,y),**attrs)
    tint=node(u.MaterialExpressionVectorParameter,-730,-260,parameter_name='Tint',default_value=u.LinearColor(*rgb,1))
    if kind:
        sampler=u.MaterialSamplerType
        for i,(tag,sam) in enumerate([('basecolor',sampler.SAMPLERTYPE_COLOR),('normal',sampler.SAMPLERTYPE_NORMAL),('orm',sampler.SAMPLERTYPE_MASKS)]):
            path='Homes/First/T_FirstBoards_'+['BaseColor','Normal','ORM'][i] if kind=='boards' else 'Interiors/Watchmaker/T_Watchmaker_wall_'+tag
            tex=lib.load_asset(base+path)
            assert tex,path
            sample=node(u.MaterialExpressionTextureSample,-730,i*300,texture=tex,sampler_type=sam)
            if i==0:
                mul=node(u.MaterialExpressionMultiply,-320,0)
                assert edit.connect_material_expressions(sample,'RGB',mul,'A')
                assert edit.connect_material_expressions(tint,'',mul,'B')
                assert edit.connect_material_property(mul,'',p.MP_BASE_COLOR)
            elif i==1:assert edit.connect_material_property(sample,'RGB',p.MP_NORMAL)
            else:
                for ch,prop in zip('RGB',(p.MP_AMBIENT_OCCLUSION,p.MP_ROUGHNESS,p.MP_METALLIC)):assert edit.connect_material_property(sample,ch,prop)
    else:
        assert edit.connect_material_property(tint,'',p.MP_BASE_COLOR)
        for prop,val in [(p.MP_ROUGHNESS,.38 if key=='Brushed_brass' else .58),(p.MP_METALLIC,.75 if key=='Brushed_brass' else 0.)]:
            assert edit.connect_material_property(node(u.MaterialExpressionConstant,-320,160 if val else 380,r=val),'',prop)
    assert lib.save_loaded_asset(m,False)
    return m
name='SM_PortoL1'
opts=props(u.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,import_materials=False,import_textures=False,import_animations=False)
props(opts.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,one_convex_hull_per_ucx=True,generate_lightmap_u_vs=False,build_nanite=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
task=props(u.AssetImportTask(),filename=str(here/(name+'.fbx')),destination_path=dest,destination_name=name,automated=True,save=False,replace_existing=True,replace_existing_settings=True,options=opts)
tools.import_asset_tasks([task])
mesh=lib.load_asset(dest+'/'+name)
assert mesh and task.get_editor_property('imported_object_paths')
hulls=mesh.get_editor_property('body_setup').get_editor_property('agg_geom').get_editor_property('convex_elems')
bounds=mesh.get_bounding_box()
u.log(f'L1_BOUNDS {bounds.min.to_tuple()} {bounds.max.to_tuple()} hulls={len(hulls)}')
assert abs(bounds.max.x-1200)<1 and abs(bounds.max.y-1000)<1 and len(hulls)==189
refs=dict(Boards='Homes/First/M_FirstBoards',Court='PortoBridge/M_Bridge_Walk',Granite='Interiors/Watchmaker/M_Watchmaker_stone',Carved_stone='Interiors/Watchmaker/M_Watchmaker_wall',Window='Interiors/M_ShopGlass',Iron='Interiors/Watchmaker/M_Watchmaker_lamp',HomeLiving='Homes/MI_HomeLiving',HomeKitchen='Homes/MI_HomeKitchen',M_HouseFurniture='Interiors/M_HouseFurniture',M_HouseSoft='Interiors/M_HouseSoft')
materials={k:lib.load_asset(base+path) for k,path in refs.items()}
materials['Clay']=lib.load_asset('/Game/Pryors/Art/Town/MI_Town_Roof_terracotta')
for key,rgb in dict(Lime=(.98,.85,.67),Shutter=(.065,.16,.115),Smoked_walnut=(.34,.28,.22),Olive_leather=(.10,.145,.114),Cabinet_stain=(.052,.075,.07),Flax=(.63,.51,.34)).items():
    materials[key]=finish(key,rgb,'boards' if key=='Smoked_walnut' else 'wall')
for i,c in enumerate([(.095,.038,.019),(.148,.059,.03),(.04,.071,.061),(.13,.027,.02),(.31,.22,.115),(.055,.058,.063),(.31,.285,.20),(.053,.081,.105)]):
    key='Binding%02d'%i
    materials[key]=finish(key,c)
materials['Brushed_brass']=finish('Brushed_brass',(.46,.26,.084))
materials['Paper_edges']=finish('Paper_edges',(.58,.47,.32))
slots=mesh.get_editor_property('static_materials')
for i,slot in enumerate(slots):
    key=str(slot.get_editor_property('imported_material_slot_name')).split('.')[0]
    for prefix in ['M_HouseFurniture','M_HouseSoft']:
        if key.startswith(prefix):key=prefix
    assert materials.get(key),key
    mesh.set_material(i,materials[key])
assert all(mesh.get_material(i) for i in range(len(slots)))
assert lib.save_loaded_asset(mesh,False)
u.log(f'L1_IMPORT PASS slots={len(slots)} triangles={mesh.get_num_triangles(0)}')

import runpy
runpy.run_path(str(here.parents[2]/'Tests/porto_l1.py'))

"""Unreal 5.9 Editor Python. The Collector House reuses the already compiled environment materials."""
from pathlib import Path
import json
import unreal as u
here=Path(__file__).resolve().parent
models=json.loads((here/'mesh.json').read_text())
dest='/Game/Pryors/Environments/Interiors/CollectorHouse'
lib=u.EditorAssetLibrary
sm=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
tools=u.AssetToolsHelpers.get_asset_tools()
u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
def setprops(obj,**attrs):
    for k,v in attrs.items():obj.set_editor_property(k,v)
    return obj
def tinted(key,maps,tint):
    # Existing maps, coloured in the material. No new textures.
    edit,name=u.MaterialEditingLibrary,'M_Collector_'+key
    if lib.does_asset_exist(dest+'/'+name): return lib.load_asset(dest+'/'+name)
    m=tools.create_asset(name,dest,u.Material,u.MaterialFactoryNew())
    s,p=u.MaterialSamplerType,u.MaterialProperty
    for i,(tag,sam) in enumerate((('basecolor',s.SAMPLERTYPE_COLOR),('normal',s.SAMPLERTYPE_NORMAL),('orm',s.SAMPLERTYPE_MASKS))):
        tex=lib.load_asset(f'/Game/Pryors/Environments/Interiors/Watchmaker/T_Watchmaker_{maps}_{tag}')
        assert tex,(maps,tag)
        node=setprops(edit.create_material_expression(m,u.MaterialExpressionTextureSample,-700,i*300),texture=tex,sampler_type=sam)
        if i==0:
            colour=setprops(edit.create_material_expression(m,u.MaterialExpressionVectorParameter,-700,-250),parameter_name='Tint',default_value=u.LinearColor(*tint,1))
            mul=edit.create_material_expression(m,u.MaterialExpressionMultiply,-300,0)
            assert edit.connect_material_expressions(node,'RGB',mul,'A') and edit.connect_material_expressions(colour,'',mul,'B')
            assert edit.connect_material_property(mul,'',p.MP_BASE_COLOR)
        elif i==1: assert edit.connect_material_property(node,'RGB',p.MP_NORMAL)
        else:
            for channel,prop in zip('RGB',(p.MP_AMBIENT_OCCLUSION,p.MP_ROUGHNESS,p.MP_METALLIC)): assert edit.connect_material_property(node,channel,prop)
    if '-nullrhi' not in u.SystemLibrary.get_command_line().lower(): edit.recompile_material(m)
    assert lib.save_loaded_asset(m,False)
    return m
mats={}
for k in sorted({s for record in models.values() for s in record['slots']}):
    if k in ('render','felt'):
        mats[k]=tinted(k,*{'render':('wall',(1.,.85,.55)),'felt':('ochre',(.055,.33,.62))}[k])
        continue
    if k=='RoofTile':
        mats[k]=lib.load_asset('/Game/Pryors/Art/Town/MI_Town_Roof_terracotta')
        assert mats[k],k
        continue
    if k in ('stone','wall','lamp'): suffix='Interiors/Watchmaker/M_Watchmaker_'+k
    else:suffix={'SteelProps':'Interiors/M_SteelProps','HomeKitchen':'Homes/MI_HomeKitchen'}.get(k,'Homes/First/M_First'+k)
    mats[k]=lib.load_asset('/Game/Pryors/Environments/'+suffix)
    assert mats[k],k
for part in ('Exterior','Gallery'):
    name='SM_Collector'+part
    # Open games lock the first meshes, so this version has its own asset names.
    asset='SM_Collector'+{'Exterior':'Facade','Gallery':'Hall'}[part]
    options=setprops(u.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,import_materials=False,import_textures=False,import_animations=False)
    setprops(options.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,build_nanite=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,vertex_color_import_option=u.VertexColorImportOption.REPLACE)
    task=setprops(u.AssetImportTask(),filename=str(here/'fbx'/(name+'_LOD0.fbx')),destination_path=dest,destination_name=asset,automated=True,save=False,replace_existing=True,replace_existing_settings=True,options=options)
    tools.import_asset_tasks([task])
    mesh=lib.load_asset(dest+'/'+asset)
    assert mesh and task.get_editor_property('imported_object_paths')
    for i in [1,2]: assert sm.import_lod(mesh,i,str(here/'fbx'/(name+f'_LOD{i}.fbx')))==i
    slots=mesh.get_editor_property('static_materials')
    for index,slot in enumerate(slots):
        tag=str(slot.get_editor_property('imported_material_slot_name')).split('.')[0]
        # A reimport keeps slots of earlier versions. No section uses them.
        if tag not in models[name+'_LOD0']['slots']: u.log(f'COLLECTOR_OLD_SLOT {name} {tag}')
        mesh.set_material(index,mats.get(tag,mats['stone']))
    present={str(q.get_editor_property('imported_material_slot_name')).split('.')[0] for q in slots}
    assert set(models[name+'_LOD0']['slots'])<=present,present
    assert sm.set_lod_screen_sizes(mesh,[1.,.51,.18])
    assert sm.get_lod_count(mesh)==3
    assert lib.save_loaded_asset(mesh,False)
    b=mesh.get_bounding_box()
    counts=[mesh.get_num_triangles(i) for i in range(3)]
    u.log(f'COLLECTOR_IMPORTED {name} {counts} min={b.min.to_tuple()} max={b.max.to_tuple()} slots={len(slots)}')
    assert abs(b.min.x)<2600 and abs(b.max.x)>2200 and 850<b.max.z<1350
    for i,n in enumerate(counts):
        expected=models[f'{name}_LOD{i}']['triangles']
        assert abs(n-expected)<max(12,.01*expected),(name,n,expected)
u.log('COLLECTOR_IMPORT PASS')
u.SystemLibrary.quit_editor()

"""Run via RunTest and UnrealEditor-Cmd -ExecutePythonScript. Only writes the Watchmaker collection."""
from pathlib import Path
import json
import unreal as u

here=Path(__file__).resolve().parent
dock=here.parents[1]/'Shared/Materials/Dock07'
dest='/Game/Pryors/Environments/Interiors/Watchmaker'
lib,edit,tools=u.EditorAssetLibrary,u.MaterialEditingLibrary,u.AssetToolsHelpers.get_asset_tools()
sm=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
def setprops(obj,**attrs):
    for k,v in attrs.items():obj.set_editor_property(k,v)
    return obj

def load(file,name,options=None):
    task=setprops(u.AssetImportTask(),filename=str(file),destination_path=dest,destination_name=name,automated=True,save=False,replace_existing=True,replace_existing_settings=True)
    if options:setprops(task,options=options)
    tools.import_asset_tasks([task])
    obj=lib.load_asset(dest+'/'+name)
    assert obj and task.get_editor_property('imported_object_paths'),(file,name)
    return obj

def surface(key):
    name='M_Watchmaker_'+key
    if lib.does_asset_exist(dest+'/'+name):
        return lib.load_asset(dest+'/'+name)
    m=tools.create_asset(name,dest,u.Material,u.MaterialFactoryNew())
    c,s,p=u.TextureCompressionSettings,u.MaterialSamplerType,u.MaterialProperty
    for i,(tag,comp,sam) in enumerate((('basecolor',c.TC_DEFAULT,s.SAMPLERTYPE_COLOR),('normal',c.TC_NORMALMAP,s.SAMPLERTYPE_NORMAL),('orm',c.TC_MASKS,s.SAMPLERTYPE_MASKS))):
        file=here/'tex'/(tag+'.png') if key=='Tile' else dock/key/f'{key}_{tag}.png'
        tex=setprops(load(file,'T_Watchmaker_'+key+'_'+tag),compression_settings=comp,srgb=i==0,flip_green_channel=i==1)
        assert lib.save_loaded_asset(tex,False)
        node=setprops(edit.create_material_expression(m,u.MaterialExpressionTextureSample,-510,i*300),texture=tex,sampler_type=sam)
        if i<2:assert edit.connect_material_property(node,'RGB',p.MP_NORMAL if i else p.MP_BASE_COLOR)
        else:
            for channel,prop in zip('RGB',(p.MP_AMBIENT_OCCLUSION,p.MP_ROUGHNESS,p.MP_METALLIC)):
                assert edit.connect_material_property(node,channel,prop)
    edit.set_material_usage(m,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    # A headless import only needs the material graph. The renderer compiles it on first load.
    if '-nullrhi' not in u.SystemLibrary.get_command_line().lower():
        edit.recompile_material(m)
    assert lib.save_loaded_asset(m,False)
    return m

manifest=json.loads((here/'mesh.json').read_text())
mats={}
for k in sorted({s for record in manifest.values() for s in record['slots']}):
    if k in ('stone','Tile','wall','glass','lamp','ochre','gate'): mats[k]=surface(k)
    else:
        suffix={'SteelProps':'Interiors/M_SteelProps','HomeKitchen':'Homes/MI_HomeKitchen'}.get(k,'Homes/First/M_First'+k)
        mats[k]=lib.load_asset('/Game/Pryors/Environments/'+suffix)
    assert mats[k],k

for part in (['Rooms'] if '-watchmakerroomsonly' in u.SystemLibrary.get_command_line().lower() else ['House','Rooms']):
    name='SM_Watchmaker'+part
    options=setprops(u.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,import_materials=False,import_textures=False,import_animations=False)
    setprops(options.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,build_nanite=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,vertex_color_import_option=u.VertexColorImportOption.REPLACE)
    # Keep the previous villa available to games already running in the shared project.
    mesh=load(here/'fbx'/(name+'_LOD0.fbx'),name+'Estate',options)
    for i in [1,2]:
        assert sm.import_lod(mesh,i,str(here/'fbx'/f'{name}_LOD{i}.fbx'))==i
    slots=mesh.get_editor_property('static_materials')
    for index,slot in enumerate(slots):
        tag=str(slot.get_editor_property('imported_material_slot_name')).split('.')[0]
        mesh.set_material(index,mats[tag])
    assert sm.set_lod_screen_sizes(mesh,[1.,.32,.11])
    assert sm.get_lod_count(mesh)==3
    assert lib.save_loaded_asset(mesh,False)
    b=mesh.get_bounding_box()
    counts=[mesh.get_num_triangles(i) for i in range(3)]
    u.log(f'WATCHMAKER_IMPORTED {name} {counts} min={b.min.to_tuple()} max={b.max.to_tuple()} slots={len(slots)}')
    expected_box=(-1504,-1152,0,1504,1252,1212) if part=='House' else (-1499.5,-1099.5,0,1499.5,1099.5,839)
    assert all(abs(a-e)<12 for a,e in zip(b.min.to_tuple()+b.max.to_tuple(),expected_box)),name
    for i,n in enumerate(counts):
        expected=manifest[f'{name}_LOD{i}']['triangles']
        assert abs(n-expected)<max(10,.01*expected),(name,n,expected)
u.log('WATCHMAKER_IMPORT PASS')
u.SystemLibrary.quit_editor()

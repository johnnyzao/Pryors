"""Run with -ExecutePythonScript through RunTest after the Blender clearance check."""
import unreal as u
from pathlib import Path
D=Path(__file__).resolve().parent
DEST='/Game/Pryors/Art/Booking/Set'
tools=u.AssetToolsHelpers.get_asset_tools()
lib=u.EditorAssetLibrary
sm=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
def put(obj,**fields):
    for k,v in fields.items():obj.set_editor_property(k,v)
    return obj
def load(file,name,opts=None):
    task=put(u.AssetImportTask(),filename=str(D/file),destination_path=DEST,destination_name=name,
             automated=True,save=False,replace_existing=True,replace_existing_settings=True)
    if opts:task.set_editor_property('options',opts)
    tools.import_asset_tasks([task])
    assert task.get_editor_property('imported_object_paths'),file
    result=lib.load_asset(DEST+'/'+name)
    assert result,name
    return result
def floor():
    name='M_CustodyFloor'
    edit=u.MaterialEditingLibrary
    m=lib.load_asset(DEST+'/'+name) if lib.does_asset_exist(DEST+'/'+name) else tools.create_asset(name,DEST,u.Material,u.MaterialFactoryNew())
    edit.delete_all_material_expressions(m)
    C,T,P=u.TextureCompressionSettings,u.MaterialSamplerType,u.MaterialProperty
    for i,(tag,comp,sampler,pins) in enumerate([
        ('BaseColor',C.TC_DEFAULT,T.SAMPLERTYPE_COLOR,[('RGB',P.MP_BASE_COLOR)]),
        ('Normal',C.TC_NORMALMAP,T.SAMPLERTYPE_NORMAL,[('RGB',P.MP_NORMAL)]),
        ('ORM',C.TC_MASKS,T.SAMPLERTYPE_MASKS,[('R',P.MP_AMBIENT_OCCLUSION),('G',P.MP_ROUGHNESS),('B',P.MP_METALLIC)])]):
        n='T_CustodyFloor_'+tag
        t=load(n+'.png',n)
        put(t,srgb=i==0,compression_settings=comp,flip_green_channel=i==1)
        assert lib.save_loaded_asset(t,False)
        sample=put(edit.create_material_expression(m,u.MaterialExpressionTextureSample,-510,i*250),texture=t,sampler_type=sampler)
        for channel,pin in pins:assert edit.connect_material_property(sample,channel,pin)
    edit.recompile_material(m)
    assert lib.save_loaded_asset(m,False)
def apparatus():
    opts=put(u.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,
             mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,import_materials=False,import_textures=False,import_animations=False)
    put(opts.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,
        build_nanite=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    mesh=load('SM_CustodyKit_L0.fbx','SM_CustodyKit',opts)
    for i in (1,2):assert sm.import_lod(mesh,i,str(D/f'SM_CustodyKit_L{i}.fbx'))==i
    sheet=lib.load_asset('/Game/Pryors/Environments/Interiors/M_SteelProps')
    assert sheet
    mesh.set_material(0,sheet)
    assert sm.set_lod_screen_sizes(mesh,[1.,.24,.08]) and sm.get_lod_count(mesh)==3
    box=mesh.get_bounding_box()
    sizes=[b-a for a,b in zip(box.min.to_tuple(),box.max.to_tuple())]
    tris=[mesh.get_num_triangles(i) for i in range(3)]
    u.log(f'BOOKING_SET bounds {box.min.to_tuple()} {box.max.to_tuple()} tris {tris}')
    assert abs(max(sizes)-455)<2 and abs(sizes[2]-281)<1 and tris[0]>tris[1]>tris[2]>0
    assert lib.save_loaded_asset(mesh,False)
apparatus()
wall=load('T_LineupPlaster.png','T_LineupPlaster')
put(wall,srgb=True,never_stream=True)
assert lib.save_loaded_asset(wall,False)
floor()
view=load('T_Quay.png','T_Quay')
assert lib.save_loaded_asset(view,False)
import runpy
runpy.run_path(str(D/'import_rain.py'))
u.log('BOOKING_SET PASS')

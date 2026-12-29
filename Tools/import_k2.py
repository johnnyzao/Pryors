import unreal as u,json
from pathlib import Path
D=Path(__file__).resolve().parent
root=D.parent
folder='/Game/Pryors/Environments/Interiors/CornerMarket'
name='SM_K2Hall'
lib=u.EditorAssetLibrary
assert not lib.does_asset_exist(folder+'/'+name),'Existing package requires review'
def props(obj,**fields):
 for k,v in fields.items():obj.set_editor_property(k,v)
 return obj
u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
opts=props(u.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,import_as_skeletal=False,import_materials=False,import_textures=False,import_animations=False)
props(opts.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,build_nanite=False,generate_lightmap_u_vs=False,convert_scene=True,force_front_x_axis=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
task=props(u.AssetImportTask(),filename=str(root/'Assets/Environments/CornerMarket/K2/SM_K2Hall.fbx'),destination_path=folder,destination_name=name,automated=True,save=False,replace_existing=False,options=opts)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
obj=lib.load_asset(folder+'/'+name)
assert obj
materials=json.loads((root/'Assets/Environments/CornerMarket/Hall/manifest.json').read_text(encoding='utf-8-sig'))['materials']
slots=obj.get_editor_property('static_materials')
assert len(slots)==16
for i,m in enumerate(slots):
 k=str(m.get_editor_property('material_slot_name')).split('.')[0]
 mat=lib.load_asset(materials[k].get('unreal',folder+'/M_CM_Architecture_'+k))
 assert mat,k
 obj.set_material(i,mat)
hulls=obj.get_editor_property('body_setup').get_editor_property('agg_geom').get_editor_property('convex_elems')
b=obj.get_bounding_box()
u.log(f'K2_CHECK bounds={b.min} {b.max} hulls={len(hulls)}')
assert len(hulls)==23 and 1309<b.max.y<1311 and -1195<b.min.y<-1150 and 1280<b.max.x<1350
assert lib.save_loaded_asset(obj,False)
u.log('K2_IMPORT_PASS')


"""Import the dedicated Porto mansion without saving the shared level."""
from pathlib import Path
import json
import runpy
import unreal as u

root=Path(__file__).resolve().parents[1]
src=root/'Assets/Environments/M1'
base='/Game/Pryors/Environments/'
dest=base+'M1'
def set_fields(obj,**fields):
    for k,v in fields.items():
        obj.set_editor_property(k,v)
    return obj

u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
ui=set_fields(u.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,
    mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,import_as_skeletal=False,
    import_materials=False,import_textures=False,import_animations=False)
set_fields(ui.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,build_nanite=False,
    generate_lightmap_u_vs=False,convert_scene=True,force_front_x_axis=False,
    normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
task=set_fields(u.AssetImportTask(),filename=str(src/'SM_M1.fbx'),destination_path=dest,destination_name='SM_M1',
    automated=True,save=False,replace_existing=True,replace_existing_settings=True,options=ui)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
assert task.get_editor_property('imported_object_paths')
mesh=u.EditorAssetLibrary.load_asset(dest+'/SM_M1')
materials={k:'Interiors/'+k for k in ('M_HouseFurniture','M_HouseSoft','M_SteelProps')}
materials.update(HomeLiving='Homes/MI_HomeLiving',HomeKitchen='Homes/MI_HomeKitchen')
for key,suffix in dict(stone='Granite',wall='Render',steel='Iron',glass='Glass',navy='GreenCanvas',ivory='Enamel',ochre='Clay').items():
    materials[key]='Interiors/CornerMarket/M_CM_Architecture_Market'+suffix
slots=mesh.get_editor_property('static_materials')
assert len(slots)==12,len(slots)
for i,slot in enumerate(slots):
    key=str(slot.get_editor_property('material_slot_name')).removeprefix('M1_')
    mat=u.EditorAssetLibrary.load_asset(base+materials[key])
    assert mat,key
    mesh.set_material(i,mat)
boxes=[]
for x,y,z,w,d,h,roll,pitch in json.loads((src/'collision.json').read_text()):
    boxes.append(set_fields(u.KBoxElem(),center=u.Vector(x*100,y*100,z*100),x=w*100,y=d*100,z=h*100,
        rotation=u.Rotator(roll=roll,pitch=pitch,yaw=0)))
body=mesh.get_editor_property('body_setup')
set_fields(body,agg_geom=set_fields(body.get_editor_property('agg_geom'),box_elems=boxes,convex_elems=[]))
bounds=mesh.get_bounding_box()
u.log(f'M1 bounds {bounds} boxes={len(boxes)} triangles={mesh.get_num_triangles(0)}')
assert abs(bounds.max.x-1850)<1 and abs(bounds.max.y-900)<2 and abs(bounds.min.z+18)<1
assert u.EditorAssetLibrary.save_loaded_asset(mesh,False)
u.log('M1 IMPORT PASS')
runpy.run_path(str(root/'Tests/porto_m1.py'))

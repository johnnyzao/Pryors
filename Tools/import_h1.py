"""Import the Porto H1 shell and simple collision in Unreal Development."""
import json, math
from pathlib import Path
import unreal as ue

root=Path(__file__).resolve().parents[1]
src=root/'Assets/Environments/H1'
base='/Game/Pryors/Environments/'
dest=base+'H1'
lib=ue.EditorAssetLibrary
def put(obj,**values):
    for k,v in values.items():
        obj.set_editor_property(k,v)
    return obj

ue.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
opts=put(ue.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,
    mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH,import_as_skeletal=False,
    import_materials=False,import_textures=False,import_animations=False)
put(opts.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,build_nanite=False,
    generate_lightmap_u_vs=False,convert_scene=True,force_front_x_axis=False,
    normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
task=put(ue.AssetImportTask(),filename=str(src/'SM_H1.fbx'),destination_path=dest,destination_name='SM_H1',
    automated=True,save=False,replace_existing=True,replace_existing_settings=True,options=opts)
ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
assert task.get_editor_property('imported_object_paths')
mesh=lib.load_asset(dest+'/SM_H1')
market='Interiors/CornerMarket/M_CM_Architecture_Market'
materials={k:'Interiors/'+k for k in ('M_HouseFurniture','M_HouseSoft','M_SteelProps')}
materials.update(H1_HomeLiving='Homes/MI_HomeLiving',H1_HomeKitchen='Homes/MI_HomeKitchen',
                 H1_oak='Homes/Third/M_ThirdOldBoards',H1_sidewalk='Homes/Fourth/M_FourthFourthPaving')
for k,v in dict(stone='Granite',plaster='Render',wall='Render',wood='Plinth',lamp='Iron',
                green='GreenCanvas',ivory='Enamel',roof='Clay').items():
    materials['H1_'+k]=market+v
for key in ('wood','green','roof','plaster','sidewalk'):
    path=next((root/'Content/Pryors/Environments/Pharmacy').glob('MI_*_'+key+'.uasset'),None)
    if path:
        materials['H1_'+key]='Pharmacy/'+path.stem
for i,item in enumerate(mesh.get_editor_property('static_materials')):
    key=str(item.get_editor_property('material_slot_name')).split('.')[0]
    ue.log('H1 slot '+key)
    if key not in materials and key.rsplit('_',1)[-1].isdigit():
        key=key.rsplit('_',1)[0]
    path=base+materials[key]
    mat=lib.load_asset(path)
    assert mat,path
    mesh.set_material(i,mat)
boxes=[]
def block(x,y,z,w,d,h,angle=0):
    boxes.append(put(ue.KBoxElem(),center=ue.Vector(x*100,y*100,z*100),
                     x=w*100,y=d*100,z=h*100,rotation=ue.Rotator(roll=angle,pitch=0,yaw=0)))
a=json.loads((src/'assembly.json').read_text())
for name,center,size in a['boxes']:
    if name.startswith(('Threshold','Approach','DrawerChest','Wardrobe','SmallSafe')):continue
    block(*center,*size)
for side,row in zip((-1,1),json.loads((src/'fit.json').read_text())['ends']):
    for i,(l,r) in enumerate(zip(row,row[1:])):
        z=(l+r)/2
        # UE positive roll lowers +Y. Offset the centre down the face normal.
        angle=math.atan2(-side*z,2)
        block(-2.1+.2*i,side*4.5-.06*math.sin(angle),z/2-.06*math.cos(angle),
              .2,math.hypot(2,z),.12,math.degrees(angle))
body=mesh.get_editor_property('body_setup')
put(body,agg_geom=put(body.get_editor_property('agg_geom'),box_elems=boxes,convex_elems=[]))
bounds=mesh.get_bounding_box()
assert abs(bounds.max.x-913)<1 and abs(bounds.max.y-550)<1 and abs(bounds.min.z+48)<1,str(bounds)
assert lib.save_loaded_asset(mesh,False)
ue.log(f'H1 IMPORT PASS {bounds} boxes={len(boxes)} triangles={mesh.get_num_triangles(0)}')



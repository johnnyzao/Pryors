"""Run with UnrealEditor-Cmd -ExecutePythonScript in the coordinated copy."""
from pathlib import Path
import json
import unreal as u

D = Path(__file__).parent
base = '/Game/Pryors/Environments/'
dest = base+'Clerigos'
name = 'SM_Clerigos'
lib = u.EditorAssetLibrary
sm = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')

def set_props(o, **props):
    for k,v in props.items():
        o.set_editor_property(k,v)
    return o

materials = {key:lib.load_asset(value[0] if value[0].startswith('/') else base+value[0]) for key,value in
             json.loads((D/'materials.json').read_text()).items()}
assert all(materials.values())
opt = set_props(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True,
                import_as_skeletal=False, mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,
                import_materials=False, import_textures=False, import_animations=False)
set_props(opt.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,
          generate_lightmap_u_vs=False,build_nanite=False,
          normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
task=set_props(u.AssetImportTask(),filename=str(D/f'{name}_L0.fbx'),destination_path=dest,
               destination_name=name, automated=True, save=False,replace_existing=True,
               replace_existing_settings=True,options=opt)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
assert task.get_editor_property('imported_object_paths')
mesh=lib.load_asset(dest+'/'+name)
for lod in (1,2):
    assert sm.import_lod(mesh,lod,str(D/f'{name}_L{lod}.fbx'))==lod
slots=mesh.get_editor_property('static_materials')
assert len(slots)==len(materials)
for i,s in enumerate(slots):
    key=str(s.get_editor_property('imported_material_slot_name')).split('.')[0]
    mesh.set_material(i,materials[key])
assert sm.set_lod_screen_sizes(mesh,[1.,.51,.19])
def box(x,y,z,w,d,h):
    return set_props(u.KBoxElem(),center=u.Vector(x,y,z+h/2),x=w,y=d,z=h)
boxes=[box(-1190,0,0,676,676,850),box(-1190,0,850,590,590,1164),
       box(-1190,0,2518,465,465,408),box(-1190,0,3306,240,240,300),
       box(-298,0,0,1150,920,950),box(-298,0,950,1150,440,130),
       box(1175,0,0,162,972,1350),box(1262,0,0,46,812,128)]
for z,w,h in [(2014,516,504),(2926,389,380)]:
    for i in (-1,1):
        for j in (-1,1):
            boxes.append(box(-1190+i*(w-134)/2,j*(w-134)/2,z,134,134,h))
    boxes.append(box(-1190,0,z+h-75,w,w,75))
    boxes.append(box(-1190,0,z+h-300,115,115,130))
for w,d in [(380,1376),(680,1190),(900,916),(1040,620)]:
    boxes.append(box(672,0,0,w,d,1325))
boxes.append(box(672,0,1325,630,730,175))
for i in range(8):
    boxes.append(box(1301+32*i,0,0,32,812,128-16*i))
    for sign in (-1,1):
        boxes.append(box(1301+32*i,sign*386,128-16*i,32,25,76))
body=mesh.get_editor_property('body_setup')
agg=body.get_editor_property('agg_geom')
set_props(agg,box_elems=boxes,convex_elems=[])
set_props(body,agg_geom=agg)
bounds=mesh.get_bounding_box()
lo,hi=bounds.min.to_tuple(),bounds.max.to_tuple()
counts=[mesh.get_num_triangles(i) for i in range(3)]
u.log(f'CLERIGOS bounds={lo}..{hi} tris={counts} boxes={len(boxes)}')
assert -1600<lo[0]<-1500 and 1500<hi[0]<1600
assert -750<lo[1]<-690 and 690<hi[1]<750 and abs(hi[2]-3900)<1 and abs(lo[2])<.1
assert counts[0]>counts[1]>counts[2]>1000
assert lib.save_loaded_asset(mesh,False)
u.log('CLERIGOS IMPORT PASS')

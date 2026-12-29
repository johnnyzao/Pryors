"""Run with UnrealEditor-Cmd -ExecutePythonScript in the coordinated copy."""
from pathlib import Path
import json
import unreal as u

D = Path(__file__).parent
base = '/Game/Pryors/Environments/'
dest = base+'SaoBento'
name = 'SM_SaoBento'
lib = u.EditorAssetLibrary
sm = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')

def set_props(o, **props):
    for k,v in props.items():
        o.set_editor_property(k,v)
    return o

materials = {key:lib.load_asset(base+value[0]) for key,value in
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
boxes=[box(0,-150,0,1960,1590,930),box(0,-160,930,1900,910,215),
       box(0,-160,1145,1810,394,125)]
for sign in (-1,1):
    boxes.extend([box(sign*1340,-90,0,740,1740,1167),
                  box(sign*1340,-90,1167,580,1560,315)])
body=mesh.get_editor_property('body_setup')
agg=body.get_editor_property('agg_geom')
set_props(agg,box_elems=boxes,convex_elems=[])
set_props(body,agg_geom=agg)
bounds=mesh.get_bounding_box()
lo,hi=bounds.min.to_tuple(),bounds.max.to_tuple()
counts=[mesh.get_num_triangles(i) for i in range(3)]
u.log(f'SAOBENTO bounds={lo}..{hi} tris={counts} boxes={len(boxes)}')
assert -1745<=lo[0]<-1700 and 1700<hi[0]<=1745
assert -995<=lo[1]<-930 and 760<hi[1]<=995 and abs(lo[2])<.1
assert counts[0]>counts[1]>counts[2]>1000
assert lib.save_loaded_asset(mesh,False)
u.log('SAOBENTO IMPORT PASS')

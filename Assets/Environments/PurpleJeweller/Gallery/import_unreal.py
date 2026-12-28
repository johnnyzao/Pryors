"""Unreal 5.9, via Tools/RunTest.py and -ExecutePythonScript."""
import json
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = '/Game/Pryors/Environments/PurpleJeweller/Building'
DEST = '/Game/Pryors/Environments/PurpleJeweller/Gallery'
INTERIORS = '/Game/Pryors/Environments/Interiors'
tools, lib = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary
sm = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
assert sm, 'Use -ExecutePythonScript'
u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
report = json.loads((HERE/'report.json').read_text())
boxes = json.loads((HERE/'boxes.json').read_text())


def put(obj, **properties):
    for k,v in properties.items():
        obj.set_editor_property(k,v)
    return obj


def load(file, name, opt=None):
    task = put(u.AssetImportTask(), filename=str(file), destination_path=DEST,
               destination_name=name, automated=True, save=False, replace_existing=True,
               replace_existing_settings=True)
    if opt:
        put(task, options=opt)
    tools.import_asset_tasks([task])
    obj = lib.load_asset(f'{DEST}/{name}')
    assert obj and task.get_editor_property('imported_object_paths'), (name,file)
    return obj


def material(key):
    if key in ['SteelProps','ShopGlass']:
        return lib.load_asset(f'{INTERIORS}/M_{key}')
    return lib.load_asset(f'{BASE}/M_PJ_{key}')


def create_box(b):
    lo,hi = b[:3],b[3:]
    center = [(x+y)/2 for x,y in zip(lo,hi)]
    size = [y-x for x,y in zip(lo,hi)]
    assert min(size)>0
    return put(u.KBoxElem(), center=u.Vector(*center), x=size[0], y=size[1], z=size[2])


def mesh(stem, volumes):
    opt = put(u.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,
              import_as_skeletal=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,
              import_materials=False,import_textures=False,import_animations=False)
    put(opt.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,
        build_nanite=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    obj = load(HERE/f'fbx/{stem}_L0.fbx',stem,opt)
    for i in (1,2):
        assert sm.import_lod(obj,i,str(HERE/f'fbx/{stem}_L{i}.fbx'))==i
    slots = obj.get_editor_property('static_materials')
    seen = []
    for i,slot in enumerate(slots):
        tags = [str(slot.get_editor_property(k)).split('.')[0] for k in
                ('imported_material_slot_name','material_slot_name')]
        u.log(f'PJ_GALLERY_SLOT {stem} {i} {tags}')
        key = next((t.removeprefix('PJ_') for t in tags if t.removeprefix('PJ_') in mats),None)
        assert key in mats, (stem,i,tags)
        obj.set_material(i,mats[key])
        seen.append(key)
    assert sorted(seen)==sorted(report[stem+'_L0']['slots']), seen
    assert sm.set_lod_screen_sizes(obj,[1.,.54,.18]) and sm.get_lod_count(obj)==3
    body = obj.get_editor_property('body_setup')
    agg = body.get_editor_property('agg_geom')
    put(agg,box_elems=[create_box(b) for b in volumes],convex_elems=[])
    put(body, agg_geom=agg)
    assert lib.save_loaded_asset(obj,False)
    bounds = obj.get_bounding_box()
    counts = [obj.get_num_triangles(i) for i in range(3)]
    expected = [report[f'{stem}_L{i}']['triangles'] for i in range(3)]
    lo, hi = bounds.min.to_tuple(), bounds.max.to_tuple()
    u.log(f'PJ_GALLERY_MESH {stem} triangles={counts} expected={expected} bounds={lo}..{hi} boxes={len(volumes)}')
    assert all(0<=a-b<=4 for a,b in zip(expected,counts)), (expected,counts)
    assert len(body.get_editor_property('agg_geom').get_editor_property('box_elems')) == len(volumes)
    assert abs(lo[1]+1490)<.1 and abs(hi[1]-1436)<4 and abs(lo[2]+5)<.2, (lo,hi)
    assert abs(hi[0]-1520)<7 and abs(lo[0]+1520)<7, (lo,hi)


mats = {key:material(key) for key in report['SM_PJ_Gallery_L0']['slots']}
assert len(mats)==8 and all(mats.values())
mesh('SM_PJ_Gallery',boxes)
u.log('PJ_GALLERY_IMPORT PASS')

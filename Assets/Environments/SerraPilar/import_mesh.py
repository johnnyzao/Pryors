"""Unreal 5.9, via Tools/RunTest.py and -ExecutePythonScript."""
import json
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DEST = '/Game/Pryors/Environments/SerraPilar'
TOWN = '/Game/Pryors/Art/Town'
INTERIORS = '/Game/Pryors/Environments/Interiors'
tools, lib, edit = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialEditingLibrary
sm = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
assert sm, 'Use -ExecutePythonScript'
u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
report = json.loads((HERE/'report.json').read_text())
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
    obj = load(HERE/f'{stem}_L0.fbx',stem,opt)
    for i in (1,2):
        assert sm.import_lod(obj,i,str(HERE/f'{stem}_L{i}.fbx'))==i
    slots = obj.get_editor_property('static_materials')
    seen = []
    for i,slot in enumerate(slots):
        tags = [str(slot.get_editor_property(k)).split('.')[0] for k in
                ('imported_material_slot_name','material_slot_name')]
        u.log(f'SP_SLOT {stem} {i} {tags}')
        key = next((t.removeprefix('SP_') for t in tags if t.removeprefix('SP_') in mats),None)
        assert key in mats, (stem,i,tags)
        obj.set_material(i,mats[key])
        seen.append(key)
    assert sm.set_lod_screen_sizes(obj,[1.,.32,.11]) and sm.get_lod_count(obj)==3
    body = obj.get_editor_property('body_setup')
    agg = body.get_editor_property('agg_geom')
    put(agg,box_elems=[create_box(b) for b in volumes],convex_elems=[])
    put(body, agg_geom=agg)
    assert lib.save_loaded_asset(obj,False)
    bounds = obj.get_bounding_box()
    counts = [obj.get_num_triangles(i) for i in range(3)]
    expected = [report[i] for i in range(3)]
    lo, hi = bounds.min.to_tuple(), bounds.max.to_tuple()
    u.log(f'PORTO02_MESH {stem} triangles={counts} expected={expected} bounds={lo}..{hi} boxes={len(volumes)}')
    assert all(0<=a-b<=24 for a,b in zip(expected,counts)), (expected,counts)
    assert len(body.get_editor_property('agg_geom').get_editor_property('box_elems')) == len(volumes)

    assert set(seen)==set(mats)
    assert abs(hi[1]-1339)<1 and abs(hi[0]-2071)<1 and abs(lo[1]+1070)<1 and abs(hi[2]-2070)<1,(lo,hi)

mats={k:lib.load_asset('/Game/Pryors/Environments/PurpleJeweller/Building/M_PJ_'+k)
      for k in ('Granite','Plaster','Clay')}
# The shared limestone is a chequered floor. Keep the facade rendered.
mats['Limestone']=mats['Plaster']
mats['SteelProps']=lib.load_asset(INTERIORS+'/M_SteelProps')
assert all(mats.values())
boxes=[[-1330,-1042,-12,-270,-670,1145],[-995,-1070,-12,-605,-1000,395],
       [-70,-1019,-12,1890,1031,680],[-95,-795,0,315,-385,1595]]
for dx in range(-800,801,100):
    dy=(835**2-dx**2)**.5
    boxes.append([-850+dx,-40-dy,-12,-750+dx,-40+dy,1195])
for r,z,h in [(738,1195,1400),(590,1400,1570),(392,1570,1710),(145,1710,1910)]:
    boxes.append([-800-r,-40-r,z,-800+r,-40+r,h])
boxes.extend([[-2071,1297,-6,2071,1339,95],
              [-2071,-1030,-6,-2029,1297,95],[2029,-1030,-6,2071,1297,95]])
mesh('SM_SerraPilar',boxes)
u.log('PORTO02 IMPORT PASS')

"""Import only the fitted K3 shell and verify its saved material and collision layout."""
import json
from pathlib import Path
import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'Assets/Environments/CornerMarket/K3'
DATA = json.loads((FOLDER / 'manifest.json').read_text(encoding='utf8'))
NAME = 'SM_K3Hall'
DEST = '/Game/Pryors/Environments/Interiors/CornerMarket'
LIB = ue.EditorAssetLibrary
PATH = DEST + '/' + NAME


def put(obj, **fields):
    for key, value in fields.items():
        obj.set_editor_property(key, value)
    return obj


def check(mesh, imported):
    slots = mesh.get_editor_property('static_materials')
    assert len(slots) == 16
    for i, slot in enumerate(slots):
        key = str(slot.get_editor_property('material_slot_name')).split('.')[0]
        material = LIB.load_asset(DATA['materials'][key].get('unreal', DEST + '/M_CM_Architecture_' + key))
        assert material, key
        if imported:
            mesh.set_material(i, material)
        assert mesh.get_material(i) == material, key
    body = mesh.get_editor_property('body_setup')
    hulls = body.get_editor_property('agg_geom').get_editor_property('convex_elems')
    b = mesh.get_bounding_box()
    ue.log(f'K3 bounds {b.min} {b.max} hulls={len(hulls)} triangles={mesh.get_num_triangles(0)}')
    assert len(hulls) == len(DATA['collision']) == 21
    assert 831 < b.max.y < 833 and -582 < b.min.y < -579 and 819 < b.max.x < 821
    assert -466 < b.min.z < -464 and 962 < b.max.z < 964


fresh = not LIB.does_asset_exist(PATH)
if fresh:
    ue.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
    options = put(ue.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True,
                  mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH, import_as_skeletal=False,
                  import_materials=False, import_textures=False, import_animations=False)
    put(options.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, build_nanite=False,
        generate_lightmap_u_vs=False, convert_scene=True, force_front_x_axis=False,
        normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task = put(ue.AssetImportTask(), filename=str(FOLDER / (NAME + '.fbx')), destination_path=DEST,
               destination_name=NAME, automated=True, save=False, replace_existing=False, options=options)
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert task.get_editor_property('imported_object_paths')
shell = LIB.load_asset(PATH)
assert shell
check(shell, fresh)
if fresh:
    assert LIB.save_loaded_asset(shell, False)
ue.log('K3_IMPORT_PASS')

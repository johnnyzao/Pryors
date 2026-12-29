"""Import the approved Porto station in the Development editor."""
import json
from pathlib import Path
import unreal as ue

root = Path(__file__).resolve().parents[1]
src = root / 'Assets/Environments/G1'
dest = '/Game/Pryors/Environments/G1'
market = '/Game/Pryors/Environments/Interiors/CornerMarket/M_CM_'
slots = dict(grout='Plinth', stone='Granite', lamp='Iron', steel='Fittings',
             cream='Enamel', ivory='Render', green='GreenCanvas', light='Diffuser',
             screen='Iron', rubber='Iron', Floor='Floor', wall='Render', Ceramic='Ceramic',
             glass='Glass', clay='Clay', wood='Plinth', red='Clay')
lib = ue.EditorAssetLibrary
ue.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')

def put(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj

options = put(ue.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True,
              mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH, import_as_skeletal=False,
              import_materials=False, import_textures=False, import_animations=False)
put(options.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False,
    build_nanite=False, generate_lightmap_u_vs=False, convert_scene=True, force_front_x_axis=False,
    normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
task = put(ue.AssetImportTask(), filename=str(src/'SM_G1.fbx'), destination_path=dest,
           destination_name='SM_G1', automated=True, save=False, replace_existing=True,
           replace_existing_settings=True, options=options)
ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
assert task.get_editor_property('imported_object_paths')
mesh = lib.load_asset(dest+'/SM_G1')
for index, item in enumerate(mesh.get_editor_property('static_materials')):
    name = str(item.get_editor_property('material_slot_name')).split('.')[0]
    key = 'Stock_CornerStock' if name.startswith('CornerStock') else 'Architecture_Market'+slots[name]
    material = lib.load_asset(market+key)
    assert material, key
    mesh.set_material(index, material)
boxes = []
for row in json.loads((src/'collision.json').read_text()):
    x,y,z,w,d,h = [100*v for v in row]
    boxes.append(put(ue.KBoxElem(), center=ue.Vector(x,y,z), x=w,y=d,z=h))
# Match the bevels down to the existing paving without raising the public street.
for side in (-1, 1):
    for x, y, w, d, pitch, roll in [(1275*side, 0, 50.2, 2600, -2.29061*side, 0),
                                     (0, 1325*side, 2600, 50.2, 0, 2.29061*side)]:
        boxes.append(put(ue.KBoxElem(), center=ue.Vector(x,y,-2), x=w,y=d,z=6,
                         rotation=ue.Rotator(roll=roll, pitch=pitch, yaw=0)))
body = mesh.get_editor_property('body_setup')
put(body, agg_geom=put(body.get_editor_property('agg_geom'), box_elems=boxes, convex_elems=[]))
bounds = mesh.get_bounding_box()
assert abs(bounds.max.x-1300)<1 and abs(bounds.max.y-1350)<1 and 475<bounds.max.z<490, bounds
assert lib.save_loaded_asset(mesh, False)
ue.log(f'G1 IMPORT PASS {bounds} boxes={len(boxes)} triangles={mesh.get_num_triangles(0)}')

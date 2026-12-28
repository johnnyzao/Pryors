"""Only import independent pick-ups. Keep the Goods and Cash assets read-only."""
from pathlib import Path
import json
import os
import runpy
import unreal as u

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[3]
OUT = PROJECT / 'output/PurpleJewellerXL/Stock'
OUT.mkdir(parents=True, exist_ok=True)
ROOT = '/Game/Pryors/Environments/PurpleJeweller'
DEST = ROOT + '/Stock'
os.environ['PRYORS_PROP'] = ''
helper = runpy.run_path(str(PROJECT / '.agents/skills/pryors-decor/scripts/import_prop.py'))
put, load, lib, sm = [helper[k] for k in ('put', 'load', 'lib', 'sm')]
expected = json.loads((HERE / 'fbx/geometry.json').read_text())
shared = lib.load_asset(ROOT + '/Goods/M_JewellerGoods')
assert shared and shared.get_editor_property('used_with_instanced_static_meshes'), 'Check the original Goods material'
results = {}
for suffix in ('GoldBar', 'PearlNecklace', 'Ring', 'RingStand', 'SteelWatch'):
    name = 'SM_PJ_' + suffix
    opt = put(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=False,
              mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_materials=False,
              import_textures=False, import_animations=False)
    put(opt.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False,
        build_nanite=False, normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    mesh = load(DEST, HERE / f'fbx/{name}_L0.fbx', name, opt)
    for i in [1, 2]:
        assert sm.import_lod(mesh, i, str(HERE / f'fbx/{name}_L{i}.fbx')) == i
    assert len(mesh.get_editor_property('static_materials')) == 1
    mesh.set_material(0, shared)
    assert mesh.get_material(0) == shared
    assert sm.set_lod_screen_sizes(mesh, [1., .04, .018]) and sm.get_lod_count(mesh) == 3
    body = mesh.get_editor_property('body_setup')
    agg = body.get_editor_property('agg_geom')
    put(agg, box_elems=[], convex_elems=[])
    put(body, agg_geom=agg)
    assert not mesh.get_editor_property('nanite_settings').enabled
    box = mesh.get_bounding_box()
    counts = [mesh.get_num_triangles(i) for i in range(3)]
    result = dict(tris=counts, lo=box.min.to_tuple(), hi=box.max.to_tuple())
    u.log(f'STOCK_IMPORT {name} {result}')
    bounds = expected[name + '_L0']
    assert all(abs(a-b) < .04 for key in ('lo','hi') for a, b in zip(result[key], bounds[key])), (name, bounds, result)
    assert counts == [expected[f'{name}_L{i}']['tris'] for i in range(3)], (name, counts)
    assert lib.save_loaded_asset(mesh, False)
    results[name] = result

# Existing stock is shared across locations. Check its support for batching without writing it.
for name in ('SM_CashStack', 'SM_CashBrick'):
    item = lib.load_asset('/Game/Pryors/Equipment/Cash/' + name)
    assert item
    box = item.get_bounding_box()
    info = dict(lo=box.min.to_tuple(), hi=box.max.to_tuple(), tris=[item.get_num_triangles(0)],
                supports_instances=bool(item.get_material(0).get_editor_property('used_with_instanced_static_meshes')))
    u.log(f'STOCK_SHARED {name} {info}')
    results[name] = info
(OUT / 'Imported.json').write_text(json.dumps(results, indent=2))
u.log('STOCK_IMPORT PASS 5')

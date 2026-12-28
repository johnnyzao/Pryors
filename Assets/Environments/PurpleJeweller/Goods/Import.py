"""Run with UnrealEditor-Cmd -ExecutePythonScript through Tools/RunTest.py."""
import json
import os
from pathlib import Path
import runpy
import unreal as u

D=Path(__file__).resolve().parent
R=D.parents[3]
DEST='/Game/Pryors/Environments/PurpleJeweller/Goods'
FAMILY='JewellerGoods'
os.environ['PRYORS_PROP']=''
decor=runpy.run_path(str(R/'.agents/skills/pryors-decor/scripts/import_prop.py'))
put,load,lib,sm=[decor[k] for k in ('put','load','lib','sm')]
manifest=json.loads((D/'fbx/geometry.json').read_text())
mat='M_'+FAMILY
if lib.does_asset_exist(DEST+'/'+mat):
    for tag in ('BaseColor','Normal','ORM'):
        key=f'T_{FAMILY}_{tag}'
        tex=load(DEST,D/(key+'.png'),key)
        put(tex,srgb=tag=='BaseColor',flip_green_channel=tag=='Normal',compression_settings={
            'Normal':u.TextureCompressionSettings.TC_NORMALMAP,
            'ORM':u.TextureCompressionSettings.TC_MASKS,
            'BaseColor':u.TextureCompressionSettings.TC_DEFAULT}[tag])
        assert lib.save_loaded_asset(tex,False)
shared=decor['material'](DEST,FAMILY,D)
results={}
for key,entry in manifest.items():
    if not key.endswith('_L0'): continue
    name=key[:-3]
    opt=put(u.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,
            mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,import_materials=False,import_textures=False,import_animations=False)
    put(opt.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,
        build_nanite=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    mesh=load(DEST,D/'fbx'/(key+'.fbx'),name,opt)
    for i in [1,2]:
        assert sm.import_lod(mesh,i,str(D/'fbx'/f'{name}_L{i}.fbx'))==i
    assert len(mesh.get_editor_property('static_materials'))==1
    mesh.set_material(0,shared)
    levels=[1.,.04,.018]
    if name.endswith('Tray'): levels=[1.,.11,.05]
    if name.endswith('Dressing'): levels=[1.,.8,.31]
    assert sm.set_lod_screen_sizes(mesh,levels) and sm.get_lod_count(mesh)==3
    # Surrounding cases and the game cache handle collisions and interactions.
    body=mesh.get_editor_property('body_setup')
    agg=body.get_editor_property('agg_geom')
    put(agg,box_elems=[],convex_elems=[])
    put(body,agg_geom=agg)
    assert lib.save_loaded_asset(mesh,False)
    box=mesh.get_bounding_box()
    counts=[mesh.get_num_triangles(i) for i in range(3)]
    result=dict(tris=counts,lo=box.min.to_tuple(),hi=box.max.to_tuple())
    u.log(f'GOODS_IMPORT {name} {result}')
    assert all(abs(a-b)<.04 for k in ('lo','hi') for a,b in zip(result[k],entry[k])),(name,entry,result)
    assert counts==[manifest[f'{name}_L{i}']['tris'] for i in range(3)],(name,counts)
    results[name]=result
assert len(results)==9
(R/'output/PurpleJeweller/Goods/Imported.json').write_text(json.dumps(results,indent=2))
u.log('GOODS_IMPORT PASS 9')

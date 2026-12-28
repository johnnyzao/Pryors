"""Unreal 5.9, via Tools/RunTest.py and -ExecutePythonScript."""
import json
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DEST = '/Game/Pryors/Environments/PurpleJeweller/Building'
TOWN = '/Game/Pryors/Art/Town'
INTERIORS = '/Game/Pryors/Environments/Interiors'
tools, lib, edit = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialEditingLibrary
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


def node(m, kind, x, y, **values):
    return put(edit.create_material_expression(m, kind, x, y), **values)


def material(key):
    if key in ['SteelProps', 'ShopGlass']:
        return lib.load_asset(f'{INTERIORS}/M_{key}')
    name = f'M_PJ_{key}'
    if lib.does_asset_exist(f'{DEST}/{name}'):
        m = lib.load_asset(f'{DEST}/{name}')
        edit.delete_all_material_expressions(m)
    else:
        m = tools.create_asset(name, DEST, u.Material, u.MaterialFactoryNew())
    C, T, P = u.TextureCompressionSettings, u.MaterialSamplerType, u.MaterialProperty
    if key == 'MilkGlass':
        put(m, shading_model=u.MaterialShadingModel.MSM_UNLIT)
        tint = node(m,u.MaterialExpressionConstant3Vector,-360,0,constant=u.LinearColor(3.,2.16,1.38,1.))
        assert edit.connect_material_property(tint,'',P.MP_EMISSIVE_COLOR)
    else:
        for i,(tag, comp, kind, pins) in enumerate([
            ('BaseColor', C.TC_DEFAULT, T.SAMPLERTYPE_COLOR, [('RGB', P.MP_BASE_COLOR)]),
            ('Normal', C.TC_NORMALMAP, T.SAMPLERTYPE_NORMAL, [('RGB', P.MP_NORMAL)]),
            ('ORM', C.TC_MASKS, T.SAMPLERTYPE_MASKS, [('R', P.MP_AMBIENT_OCCLUSION),
                                                    ('G', P.MP_ROUGHNESS),('B', P.MP_METALLIC)])]):
            if key in ['Plaster','Clay']:
                town = 'RoofTile' if key == 'Clay' else 'Plaster'
                tex = lib.load_asset(f'{TOWN}/T_Town_{town}_{tag}')
            else:
                if key == 'Granite':
                    file = ROOT/f'Assets/Shared/Materials/Dock07/stone/stone_{tag.lower()}.png'
                else:
                    file = HERE/f'maps/{key}_{tag.lower()}.png'
                tex = load(file, f'T_PJ_{key}_{tag}')
                put(tex, srgb=tag=='BaseColor', compression_settings=comp, flip_green_channel=tag=='Normal')
                assert lib.save_loaded_asset(tex, False)
            assert tex, (key,tag)
            src = node(m,u.MaterialExpressionTextureSample,-840,i*300,texture=tex,sampler_type=kind)
            if tag=='BaseColor' and key in ['Plaster','Clay']:
                rgb = (208,195,173) if key=='Plaster' else (166,94,67)
                tint = node(m,u.MaterialExpressionConstant3Vector,-840,-190,
                            constant=u.LinearColor(*[(v/255*1.375)**2.2 for v in rgb],1.))
                mul = node(m,u.MaterialExpressionMultiply,-400,0)
                assert edit.connect_material_expressions(src,'RGB',mul,'A')
                assert edit.connect_material_expressions(tint,'',mul,'B')
                assert edit.connect_material_property(mul,'',P.MP_BASE_COLOR)
            else:
                for out,prop in pins:
                    assert edit.connect_material_property(src, out, prop)
    edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    # NullRHI has no renderer. Save the graph for compilation on first load in that case.
    if '-nullrhi' not in u.SystemLibrary.get_command_line().lower():
        edit.recompile_material(m)
    assert lib.save_loaded_asset(m,False)
    return m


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
        u.log(f'PJ_SLOT {stem} {i} {tags}')
        key = next((t.removeprefix('PJ_') for t in tags if t.removeprefix('PJ_') in mats),None)
        assert key in mats, (stem,i,tags)
        obj.set_material(i,mats[key])
        seen.append(key)
    assert sorted(seen)==sorted(report[stem+'_L0']['slots']), seen
    assert sm.set_lod_screen_sizes(obj,[1.,.32,.11]) and sm.get_lod_count(obj)==3
    body = obj.get_editor_property('body_setup')
    agg = body.get_editor_property('agg_geom')
    put(agg,box_elems=[create_box(b) for b in volumes],convex_elems=[])
    put(body, agg_geom=agg)
    assert lib.save_loaded_asset(obj,False)
    bounds = obj.get_bounding_box()
    counts = [obj.get_num_triangles(i) for i in range(3)]
    expected = [report[f'{stem}_L{i}']['triangles'] for i in range(3)]
    lo, hi = bounds.min.to_tuple(), bounds.max.to_tuple()
    u.log(f'PJ_MESH {stem} triangles={counts} expected={expected} bounds={lo}..{hi} boxes={len(volumes)}')
    assert all(0<=a-b<=4 for a,b in zip(expected,counts)), (expected,counts)
    assert len(body.get_editor_property('agg_geom').get_editor_property('box_elems')) == len(volumes)
    if stem.endswith('_Door'):
        assert abs(lo[0]+68)<.1 and abs(lo[2])<.1 and abs(hi[2]-240)<.1
    else:
        assert abs(lo[1]+550)<.1 and abs(hi[1]-489)<10 and abs(lo[2]+5)<.1


mats = {key:material(key) for key in report['SM_PurpleJeweller_L0']['slots']}
assert all(mats.values())
mesh('SM_PurpleJeweller',boxes)
mesh('SM_PurpleJeweller_Door',[[-68,-3,0,68,3,240]])
u.log('PJ_BUILDING_IMPORT PASS')

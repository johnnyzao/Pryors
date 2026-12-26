"""Brings the plants into Unreal. Run through the test queue with -ExecutePythonScript, as import_prop.py of the
decoration skill. Safe to repeat: it replaces what it made. Ends with PLANTS_IMPORT PASS.
"""
from pathlib import Path
import json
import unreal as u

HERE, DEST = Path(__file__).resolve().parent, '/Game/Pryors/Environments/Plants'
tools, lib, edit = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialEditingLibrary
sm = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
assert sm, 'Use -ExecutePythonScript, so the static mesh subsystem exists'
u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')


def put(obj, **values):
    for key, value in values.items(): obj.set_editor_property(key, value)
    return obj


def load(file, name, options=None):
    task = put(u.AssetImportTask(), filename=str(file), destination_path=DEST, destination_name=name, automated=True,
               save=False, replace_existing=True, replace_existing_settings=True)
    if options: put(task, options=options)
    tools.import_asset_tasks([task])
    asset = lib.load_asset(f'{DEST}/{name}')
    assert asset, file
    return asset


def material(kind):
    """Painted colour, a little lighter or darker from plant to plant."""
    tex = put(load(HERE/f'T_Plant_{kind}.png', f'T_Plant_{kind}'), srgb=True)
    assert lib.save_loaded_asset(tex, False)
    path = f'{DEST}/M_Plant_{kind}'
    if lib.does_asset_exist(path):
        m = lib.load_asset(path)
        edit.delete_all_material_expressions(m)
    else: m = tools.create_asset(f'M_Plant_{kind}', DEST, u.Material, u.MaterialFactoryNew())
    P, node = u.MaterialProperty, lambda k, x, y: edit.create_material_expression(m, k, x, y)
    colour = put(node(u.MaterialExpressionTextureSample, -700, 0), texture=tex, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR)
    chance = node(u.MaterialExpressionPerInstanceRandom, -900, 260)
    tone = put(node(u.MaterialExpressionLinearInterpolate, -700, 260), const_a=.86, const_b=1.1)
    times = node(u.MaterialExpressionMultiply, -400, 0)
    assert edit.connect_material_expressions(chance, '', tone, 'Alpha')
    assert edit.connect_material_expressions(colour, 'RGB', times, 'A') and edit.connect_material_expressions(tone, '', times, 'B')
    assert edit.connect_material_property(times, '', P.MP_BASE_COLOR)
    for value, prop, y in ((.9, P.MP_ROUGHNESS, 420), (.2, P.MP_SPECULAR, 520)):
        assert edit.connect_material_property(put(node(u.MaterialExpressionConstant, -400, y), r=value), '', prop)
    edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(m)
    assert lib.save_loaded_asset(m, False)
    return m


looks = {k: material(k) for k in ('Leaf', 'Pine', 'Bark')}
tris = json.loads((HERE/'fbx/triangles.json').read_text())
# Crowns let people, shots and the camera through. Only the trunk and the hedge stop them. Centre and size in cm.
for name, parts, centre, size in (('Tree', ('Bark', 'Leaf'), (0, 0, 110), (30, 30, 220)),
                                  ('Cypress', ('Bark', 'Pine'), (0, 0, 110), (30, 30, 220)),
                                  ('Hedge', ('Leaf',), (0, 0, 105), (800, 80, 210))):
    opt = put(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=False,
              mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_materials=False, import_textures=False, import_animations=False)
    put(opt.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False,
        build_nanite=False, normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    mesh = load(HERE/f'fbx/SM_{name}_L0.fbx', f'SM_{name}', opt)
    for i in (1, 2): assert sm.import_lod(mesh, i, str(HERE/f'fbx/SM_{name}_L{i}.fbx')) == i
    slots = [str(s.get_editor_property('material_slot_name')) for s in mesh.get_editor_property('static_materials')]
    assert slots == ['M_Plant_'+p for p in parts], slots
    for i, p in enumerate(parts): mesh.set_material(i, looks[p])
    assert sm.set_lod_screen_sizes(mesh, [1., .22, .07]) and sm.get_lod_count(mesh) == 3
    box = put(u.KBoxElem(), center=u.Vector(*centre), x=size[0], y=size[1], z=size[2])
    body = mesh.get_editor_property('body_setup')
    put(body, agg_geom=put(body.get_editor_property('agg_geom'), box_elems=[box], convex_elems=[]))
    assert lib.save_loaded_asset(mesh, False)
    got, want = [mesh.get_num_triangles(i) for i in range(3)], [tris[f'SM_{name}_L{i}'] for i in range(3)]
    b = mesh.get_bounding_box()
    u.log(f'PLANT SM_{name} tris={got} slots={slots} box={b.min.to_tuple()} {b.max.to_tuple()}')
    assert got == want, (got, want)
u.log('PLANTS_IMPORT PASS')

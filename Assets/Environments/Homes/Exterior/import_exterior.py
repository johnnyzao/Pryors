"""Outside of the four homes and their door leaves into /Game/Pryors/Environments/Homes/Exterior. Run through the test queue with
-ExecutePythonScript, as import_home.py. Safe to repeat. Ends with HOME_EXTERIOR_IMPORT PASS.
"""
from pathlib import Path
import json
import unreal as u

HERE, DEST = Path(__file__).resolve().parent, '/Game/Pryors/Environments/Homes/Exterior'
tools, lib, edit = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialEditingLibrary
sm = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
assert sm, 'Use -ExecutePythonScript, so the static mesh subsystem exists'
u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
C, T, P = u.TextureCompressionSettings, u.MaterialSamplerType, u.MaterialProperty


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


def material(name, painted):
    """Base colour x vertex colour x tint. On the trim the blue of the masks says where the tint goes; it is never metal."""
    path = f'{DEST}/M_Home{name}'
    if lib.does_asset_exist(path):
        m = lib.load_asset(path)
        edit.delete_all_material_expressions(m)
    else: m = tools.create_asset(f'M_Home{name}', DEST, u.Material, u.MaterialFactoryNew())
    node = lambda k, x, y, **v: put(edit.create_material_expression(m, k, x, y), **v)
    def join(a, pin, b, to): assert edit.connect_material_expressions(a, pin, b, to), (name, pin, to)
    def out(a, pin, prop): assert edit.connect_material_property(a, pin, prop), (name, pin, prop)
    maps = {}
    for i, (tag, comp, kind) in enumerate((('BaseColor', C.TC_DEFAULT, T.SAMPLERTYPE_COLOR), ('Normal', C.TC_NORMALMAP, T.SAMPLERTYPE_NORMAL), ('ORM', C.TC_MASKS, T.SAMPLERTYPE_MASKS))):
        tex = put(load(HERE/f'tex/T_Home{name}_{tag}.png', f'T_Home{name}_{tag}'), srgb=tag == 'BaseColor', compression_settings=comp, flip_green_channel=tag == 'Normal')
        assert lib.save_loaded_asset(tex, False)
        maps[tag] = node(u.MaterialExpressionTextureSample, -900, i*300, texture=tex, sampler_type=kind)
    tint = node(u.MaterialExpressionVectorParameter, -900, -300, parameter_name='Tint', default_value=u.LinearColor(1, 1, 1, 1))
    if painted:
        paint = node(u.MaterialExpressionLinearInterpolate, -650, -200, const_a=1)
        join(tint, '', paint, 'B'); join(maps['ORM'], 'B', paint, 'Alpha')
    else: paint = tint
    colour, shade = node(u.MaterialExpressionMultiply, -500, 0), node(u.MaterialExpressionMultiply, -300, 0)
    join(maps['BaseColor'], 'RGB', colour, 'A'); join(paint, '', colour, 'B')
    join(colour, '', shade, 'A'); join(node(u.MaterialExpressionVertexColor, -500, 200), '', shade, 'B')
    out(shade, '', P.MP_BASE_COLOR); out(maps['Normal'], 'RGB', P.MP_NORMAL)
    out(maps['ORM'], 'R', P.MP_AMBIENT_OCCLUSION); out(maps['ORM'], 'G', P.MP_ROUGHNESS)
    edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(m)
    assert lib.save_loaded_asset(m, False)
    return m


LOOKS = {n: material(n, n == 'Parts') for n in ('Raw', 'Smooth', 'Old', 'Clean', 'Parts')}
COUNT = {}
for f in (HERE/'plan').glob('*.json'): COUNT.update(json.loads(f.read_text()))
SET = [(f'SM_Home{h}_{p}', LOOKS[{'Walls': 'Raw' if h == 'One' else 'Smooth', 'Roof': 'Old' if h == 'One' else 'Clean', 'Trim': 'Parts'}[p]], (1, .55, .2))
       for h in ('One', 'Two', 'Three', 'Owner') for p in ('Walls', 'Roof', 'Trim')]
SET += [(f'SM_HomeDoor_{k}', LOOKS['Parts'], (1, .3, .12)) for k in ('Boards', 'Panels')]
for name, look, screens in SET:
    opt = put(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=False,
              mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_materials=False, import_textures=False, import_animations=False)
    put(opt.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False, build_nanite=False,
        normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, vertex_color_import_option=u.VertexColorImportOption.REPLACE)
    mesh = load(HERE/f'fbx/{name}_LOD0.fbx', name, opt)
    for i in range(1, 3): assert sm.import_lod(mesh, i, str(HERE/f'fbx/{name}_LOD{i}.fbx')) == i
    assert len(mesh.get_editor_property('static_materials')) == 1, name
    mesh.set_material(0, look)
    assert sm.set_lod_screen_sizes(mesh, [float(s) for s in screens]) and sm.get_lod_count(mesh) == 3
    assert sm.has_vertex_colors(mesh), name
    body = mesh.get_editor_property('body_setup')
    put(body, agg_geom=put(body.get_editor_property('agg_geom'), box_elems=[], convex_elems=[]))
    assert lib.save_loaded_asset(mesh, False)
    got, b = [mesh.get_num_triangles(i) for i in range(3)], mesh.get_bounding_box()
    u.log(f'HOME_EXTERIOR {name} tris={got} box={b.min.to_tuple()} {b.max.to_tuple()}')
    want = [COUNT.get(f'{name}_LOD{i}') for i in range(3)]
    assert want[0] is None or got == want, (name, got, want)
u.log('HOME_EXTERIOR_IMPORT PASS')
u.SystemLibrary.quit_editor()

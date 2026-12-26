"""The ranch of the street owner into /Game/Pryors/Environments/Homes/Ranch. Run through the test queue with
-ExecutePythonScript, as import_exterior.py. Safe to repeat. Ends with HOME_RANCH_IMPORT PASS.
Concrete and plaster are the Town sheets the game already has.
"""
from pathlib import Path
import json
import unreal as u

HERE, DEST = Path(__file__).resolve().parent, '/Game/Pryors/Environments/Homes/Ranch'
TOWN = '/Game/Pryors/Art/Town'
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


def fresh(name):
    path = f'{DEST}/M_Ranch{name}'
    if lib.does_asset_exist(path):
        m = lib.load_asset(path)
        edit.delete_all_material_expressions(m)
        return m
    return tools.create_asset(f'M_Ranch{name}', DEST, u.Material, u.MaterialFactoryNew())


def done(m):
    edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(m)
    assert lib.save_loaded_asset(m, False)
    return m


def sheet(name, tag):
    """Own sheets come in OpenGL, so their green is flipped once. Town sheets are ready."""
    if name in ('Concrete', 'Plaster'):
        tex = lib.load_asset(f'{TOWN}/T_Town_{name}_{tag}')
        assert tex, (name, tag)
        return tex
    comp = {'BaseColor': C.TC_DEFAULT, 'Normal': C.TC_NORMALMAP, 'ORM': C.TC_MASKS}[tag]
    tex = put(load(HERE/f'tex/T_Ranch{name}_{tag}.png', f'T_Ranch{name}_{tag}'), srgb=tag == 'BaseColor',
              compression_settings=comp, flip_green_channel=tag == 'Normal')
    assert lib.save_loaded_asset(tex, False)
    return tex


def material(name, source):
    """Base colour x vertex colour (linear). ORM: occlusion, roughness, metal."""
    m = fresh(name)
    node = lambda k, x, y, **v: put(edit.create_material_expression(m, k, x, y), **v)
    def join(a, pin, b, to): assert edit.connect_material_expressions(a, pin, b, to), (name, pin, to)
    def out(a, pin, prop): assert edit.connect_material_property(a, pin, prop), (name, pin, prop)
    maps = {tag: node(u.MaterialExpressionTextureSample, -900, i*300, texture=sheet(source, tag), sampler_type=kind)
            for i, (tag, kind) in enumerate((('BaseColor', T.SAMPLERTYPE_COLOR), ('Normal', T.SAMPLERTYPE_NORMAL), ('ORM', T.SAMPLERTYPE_MASKS)))}
    shade = node(u.MaterialExpressionMultiply, -400, 0)
    join(maps['BaseColor'], 'RGB', shade, 'A'); join(node(u.MaterialExpressionVertexColor, -600, 200), '', shade, 'B')
    out(shade, '', P.MP_BASE_COLOR); out(maps['Normal'], 'RGB', P.MP_NORMAL)
    out(maps['ORM'], 'R', P.MP_AMBIENT_OCCLUSION); out(maps['ORM'], 'G', P.MP_ROUGHNESS); out(maps['ORM'], 'B', P.MP_METALLIC)
    return done(m)


def glass():
    m = put(fresh('Glass'), blend_mode=u.BlendMode.BLEND_TRANSLUCENT,
            translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE)
    for k, x, y, prop, values in ((u.MaterialExpressionConstant3Vector, -400, 0, P.MP_BASE_COLOR, {'constant': u.LinearColor(.402, .456, .381, 1)}),
                                  (u.MaterialExpressionConstant, -400, 200, P.MP_ROUGHNESS, {'r': .12}),
                                  (u.MaterialExpressionConstant, -400, 320, P.MP_OPACITY, {'r': .24})):
        assert edit.connect_material_property(put(edit.create_material_expression(m, k, x, y), **values), '', prop)
    return done(m)


# The material of a mesh is named by its slot: M_Ranch<name>.
LOOKS = {f'M_Ranch{n}': material(n, s) for n, s in (('Brick', 'Brick'), ('Roof', 'Roof'), ('Wall', 'Wall'), ('Boards', 'Boards'),
         ('Lino', 'Lino'), ('Concrete', 'Concrete'), ('Ceiling', 'Plaster'), ('Parts', 'Parts'), ('Props', 'Props'))}
LOOKS['M_RanchTrim'], LOOKS['M_RanchGlass'] = LOOKS['M_RanchParts'], glass()

COUNT = dict(json.loads((HERE/'plan/props.json').read_text(encoding='utf-8')))
COUNT.update(json.loads((HERE/'plan/house0.json').read_text(encoding='utf-8'))['tris'])
NAMES = sorted({f.stem.rsplit('_LOD', 1)[0] for f in (HERE/'fbx').glob('SM_Ranch*_LOD0.fbx')})
assert len(NAMES) == 31, NAMES
for name in NAMES:
    opt = put(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=False,
              mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_materials=False, import_textures=False, import_animations=False)
    put(opt.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False, build_nanite=False,
        normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, vertex_color_import_option=u.VertexColorImportOption.REPLACE)
    mesh = load(HERE/f'fbx/{name}_LOD0.fbx', name, opt)
    levels = len(list((HERE/'fbx').glob(f'{name}_LOD?.fbx')))
    for i in range(1, levels): assert sm.import_lod(mesh, i, str(HERE/f'fbx/{name}_LOD{i}.fbx')) == i
    slots = mesh.get_editor_property('static_materials')
    assert len(slots) == 1, name
    slot = str(slots[0].get_editor_property('imported_material_slot_name'))
    mesh.set_material(0, LOOKS[slot])
    screens = (1, .3, .12) if name == 'SM_RanchDoor' else (1, .55, .2)
    assert sm.set_lod_screen_sizes(mesh, [float(s) for s in screens[:levels]]) and sm.get_lod_count(mesh) == levels
    # A mesh painted all white keeps no colours: the texture alone then.
    if not sm.has_vertex_colors(mesh): u.log(f'HOME_RANCH plain {name}')
    body = mesh.get_editor_property('body_setup')
    put(body, agg_geom=put(body.get_editor_property('agg_geom'), box_elems=[], convex_elems=[]))
    assert lib.save_loaded_asset(mesh, False)
    got, b = [mesh.get_num_triangles(i) for i in range(levels)], mesh.get_bounding_box()
    u.log(f'HOME_RANCH {name} {slot} tris={got} box={b.min.to_tuple()} {b.max.to_tuple()}')
    want = [COUNT.get(f'{name}_LOD{i}') for i in range(levels)]
    assert all(w is None or g == w for g, w in zip(got, want)), (name, got, want)
u.log('HOME_RANCH_IMPORT PASS')
u.SystemLibrary.quit_editor()

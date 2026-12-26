"""The first house of a player into /Game/Pryors/Environments/Homes/First. Run through the test queue with
-ExecutePythonScript, as import_exterior.py. Safe to repeat. Ends with HOME_FIRST_IMPORT PASS.
"""
from pathlib import Path
import json, os
import unreal as u

HERE, DEST = Path(__file__).resolve().parent, '/Game/Pryors/Environments/Homes/First'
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
    path = f'{DEST}/M_First{name}'
    if lib.does_asset_exist(path):
        m = lib.load_asset(path)
        edit.delete_all_material_expressions(m)
        return m
    return tools.create_asset(f'M_First{name}', DEST, u.Material, u.MaterialFactoryNew())


def done(m):
    edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(m)
    assert lib.save_loaded_asset(m, False)
    return m


def sheet(name, tag):
    """The sheets come in OpenGL, so their green is flipped once."""
    comp = {'BaseColor': C.TC_DEFAULT, 'Normal': C.TC_NORMALMAP, 'ORM': C.TC_MASKS}[tag]
    tex = put(load(HERE/f'tex/T_Old{name}_{tag}.png', f'T_First{name}_{tag}'), srgb=tag == 'BaseColor',
              compression_settings=comp, flip_green_channel=tag == 'Normal')
    assert lib.save_loaded_asset(tex, False)
    return tex


def material(name):
    """ORM: occlusion, roughness, metal. Half of the occlusion also darkens the colour, as in the approved pictures.
    Marks are lit and see-through. In Room the vertex colour is the light of the laptop screen."""
    m = fresh(name)
    marks = name == 'Marks'
    put(m, two_sided=False)
    if marks: put(m, blend_mode=u.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE)
    node = lambda k, x, y, **v: put(edit.create_material_expression(m, k, x, y), **v)
    def join(a, pin, b, to): assert edit.connect_material_expressions(a, pin, b, to), (name, pin, to)
    def out(a, pin, prop): assert edit.connect_material_property(a, pin, prop), (name, pin, prop)
    maps = {tag: node(u.MaterialExpressionTextureSample, -900, i*300, texture=sheet(name, tag), sampler_type=kind)
            for i, (tag, kind) in enumerate((('BaseColor', T.SAMPLERTYPE_COLOR), ('Normal', T.SAMPLERTYPE_NORMAL), ('ORM', T.SAMPLERTYPE_MASKS)))}
    half = node(u.MaterialExpressionLinearInterpolate, -600, 150, const_a=1., const_alpha=.5); join(maps['ORM'], 'R', half, 'B')
    shade = node(u.MaterialExpressionMultiply, -400, 0); join(maps['BaseColor'], 'RGB', shade, 'A'); join(half, '', shade, 'B')
    out(shade, '', P.MP_BASE_COLOR); out(maps['Normal'], 'RGB', P.MP_NORMAL)
    out(maps['ORM'], 'G', P.MP_ROUGHNESS); out(maps['ORM'], 'B', P.MP_METALLIC)
    if marks: out(maps['BaseColor'], 'A', P.MP_OPACITY)
    else: out(maps['ORM'], 'R', P.MP_AMBIENT_OCCLUSION)
    if name == 'Room':
        lit = node(u.MaterialExpressionMultiply, -500, 500); glow = node(u.MaterialExpressionMultiply, -300, 500, const_b=1.5)
        join(maps['BaseColor'], 'RGB', lit, 'A'); join(node(u.MaterialExpressionVertexColor, -700, 550), 'R', lit, 'B'); join(lit, '', glow, 'A')
        out(glow, '', P.MP_EMISSIVE_COLOR)
    return done(m)


BUILD = json.loads((HERE/'plan/build.json').read_text(encoding='utf-8'))['meshes']
REPAIR = os.environ.get('FIRST_FIXTURES') == '1'
LOOKS = {f'M_Old{n}': lib.load_asset(f'{DEST}/M_First{n}') for n in ('Room', 'Litter', 'Siding', 'House')} if REPAIR else {f'M_Old{n}': material(n) for n in sorted({v['sheet'][3:] for v in BUILD.values()})}
COUNT = {n: v['tris'] for n, v in BUILD.items()}
NAMES = sorted({f.stem.rsplit('_LOD', 1)[0] for f in (HERE/'fbx').glob('SM_First*_LOD0.fbx')})
assert len(NAMES) == 13, NAMES
for name in NAMES:
    repaired = name in {'SM_FirstRooms_Room', 'SM_FirstRooms_Litter', 'SM_FirstShell_Siding','SM_FirstShell_House'}
    if REPAIR and not repaired: continue
    if REPAIR and os.environ.get('FIRST_ROOM_ONLY') == '1' and name != 'SM_FirstRooms_Room': continue
    opt = put(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=False,
              mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_materials=False, import_textures=False, import_animations=False)
    put(opt.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False, build_nanite=False,
        normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, vertex_color_import_option=u.VertexColorImportOption.REPLACE)
    mesh = load(HERE/f'fbx/{name}_LOD0.fbx', name + ('_Worn' if repaired else ''), opt)
    levels = len(list((HERE/'fbx').glob(f'{name}_LOD?.fbx')))
    for i in range(1, levels): assert sm.import_lod(mesh, i, str(HERE/f'fbx/{name}_LOD{i}.fbx')) == i
    slots = mesh.get_editor_property('static_materials')
    assert len(slots) == 1, name
    slot = str(slots[0].get_editor_property('imported_material_slot_name'))
    mesh.set_material(0, LOOKS[slot])
    screens = (1, .3, .12) if name.startswith('SM_FirstDoor') else (1, .55, .2)
    assert sm.set_lod_screen_sizes(mesh, [float(s) for s in screens[:levels]]) and sm.get_lod_count(mesh) == levels
    assert sm.has_vertex_colors(mesh), name
    body = mesh.get_editor_property('body_setup')
    put(body, agg_geom=put(body.get_editor_property('agg_geom'), box_elems=[], convex_elems=[]))
    assert lib.save_loaded_asset(mesh, False)
    got, b = [mesh.get_num_triangles(i) for i in range(levels)], mesh.get_bounding_box()
    u.log(f'HOME_FIRST {name} {slot} tris={got} box={b.min.to_tuple()} {b.max.to_tuple()}')
    want = [COUNT.get(f'{name}_LOD{i}') for i in range(levels)]
    assert all(w is None or g == w for g, w in zip(got, want)), (name, got, want)
u.log('HOME_FIRST_IMPORT PASS')
u.SystemLibrary.quit_editor()

"""Import grouped FBX levels and the corresponding PBR sheets for a residence."""
from pathlib import Path
import json
import re
import unreal as u

HERE, DEST = FOLDER, '/Game/Pryors/Environments/Homes/' + FOLDER.name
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
    path = f'{DEST}/M_{HERE.name}{name}'
    if lib.does_asset_exist(path):
        m = lib.load_asset(path)
        edit.delete_all_material_expressions(m)
        return m
    return tools.create_asset(f'M_{HERE.name}{name}', DEST, u.Material, u.MaterialFactoryNew())


def done(m):
    edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(m)
    assert lib.save_loaded_asset(m, False)
    return m


def sheet(name, tag):
    """The sheets come in OpenGL, so their green is flipped once."""
    comp = {'BaseColor': C.TC_DEFAULT, 'Normal': C.TC_NORMALMAP, 'ORM': C.TC_MASKS}[tag]
    tex = put(load(HERE/f'textures/T_{name}_{tag}.png', f'T_{HERE.name}{name}_{tag}'), srgb=tag == 'BaseColor',
              compression_settings=comp, flip_green_channel=tag == 'Normal')
    assert lib.save_loaded_asset(tex, False)
    return tex


def glass():
    m = put(fresh('Glass'), two_sided=True, blend_mode=u.BlendMode.BLEND_TRANSLUCENT,
            translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE)
    for k, x, y, prop, values in ((u.MaterialExpressionConstant3Vector, -400, 0, P.MP_BASE_COLOR, {'constant': u.LinearColor(.323, .386, .347, 1)}),
                                  (u.MaterialExpressionConstant, -400, 200, P.MP_ROUGHNESS, {'r': .14}),
                                  (u.MaterialExpressionConstant, -400, 320, P.MP_OPACITY, {'r': .24})):
        assert edit.connect_material_property(put(edit.create_material_expression(m, k, x, y), **values), '', prop)
    return done(m)


def material(name):
    """ORM: occlusion, roughness, metal. Half of the occlusion also darkens the colour, as in the approved pictures.
    Marks are lit and see-through. In Room the vertex colour is the light of the laptop screen."""
    if name.endswith('Glass') and not (HERE/f'textures/T_{name}_BaseColor.png').exists():
        return glass()
    m = fresh(name)
    marks = name.endswith(('Marks','Peel'))
    put(m, two_sided=False)
    if marks: put(m, blend_mode=u.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE)
    node = lambda k, x, y, **v: put(edit.create_material_expression(m, k, x, y), **v)
    def join(a, pin, b, to): assert edit.connect_material_expressions(a, pin, b, to), (name, pin, to)
    def out(a, pin, prop): assert edit.connect_material_property(a, pin, prop), (name, pin, prop)
    maps = {tag: node(u.MaterialExpressionTextureSample, -900, i*300, texture=sheet(name, tag), sampler_type=kind)
            for i, (tag, kind) in enumerate((('BaseColor', T.SAMPLERTYPE_COLOR), ('Normal', T.SAMPLERTYPE_NORMAL), ('ORM', T.SAMPLERTYPE_MASKS)))}
    half = node(u.MaterialExpressionLinearInterpolate, -600, 150, const_a=1., const_alpha=.5); join(maps['ORM'], 'R', half, 'B')
    shade = node(u.MaterialExpressionMultiply, -400, 0); join(maps['BaseColor'], 'RGB', shade, 'A'); join(half, '', shade, 'B')
    if (HERE.name == 'Third' and name in ('BanditRender','OldPlaster','Town_Concrete','OldShingle')) or name.startswith('Fourth') or (HERE.name == 'Second' and name.startswith(('Ranch','Town','Second'))):
        tinted = node(u.MaterialExpressionMultiply, -220, -60)
        join(shade, '', tinted, 'A')
        join(node(u.MaterialExpressionVertexColor, -460, -200), 'RGB', tinted, 'B')
        shade = tinted
    out(shade, '', P.MP_BASE_COLOR); out(maps['Normal'], 'RGB', P.MP_NORMAL)
    out(maps['ORM'], 'G', P.MP_ROUGHNESS); out(maps['ORM'], 'B', P.MP_METALLIC)
    if marks: out(maps['BaseColor'], 'A', P.MP_OPACITY)
    else: out(maps['ORM'], 'R', P.MP_AMBIENT_OCCLUSION)
    if name == 'OldRoom' and HERE.name == 'Third':
        lit = node(u.MaterialExpressionMultiply, -500, 500); glow = node(u.MaterialExpressionMultiply, -300, 500, const_b=1.5)
        join(maps['BaseColor'], 'RGB', lit, 'A'); join(node(u.MaterialExpressionVertexColor, -700, 550), 'A', lit, 'B'); join(lit, '', glow, 'A')
        out(glow, '', P.MP_EMISSIVE_COLOR)
    return done(m)


BUILD = json.loads((HERE/'plan/build.json').read_text(encoding='utf-8'))['meshes']
LOOKS = {f'M_{n}': material(n) for n in sorted({v['sheet'] for v in BUILD.values()})}
COUNT = {n: v['tris'] for n, v in BUILD.items()}
NAMES = sorted(n[:-5] for n in BUILD if n.endswith('_LOD0'))
assert NAMES and all(n.startswith('SM_' + HERE.name) for n in NAMES)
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
    expected = 'M_' + BUILD[name+'_LOD0']['sheet']
    # Blender adds a numeric suffix to duplicate material names within a file.
    assert slot == expected or re.fullmatch(re.escape(expected)+r'[._]\d{3}', slot), (name, slot, expected)
    mesh.set_material(0, LOOKS[expected])
    screens = (1, .3, .12) if name.startswith('SM_{HERE.name}Door') else (1, .55, .2)
    assert sm.set_lod_screen_sizes(mesh, [float(s) for s in screens[:levels]]) and sm.get_lod_count(mesh) == levels
    if slot == "M_OldRoom" and BUILD[name+"_LOD0"].get("glow"): assert sm.has_vertex_colors(mesh), name
    body = mesh.get_editor_property('body_setup')
    put(body, agg_geom=put(body.get_editor_property('agg_geom'), box_elems=[], convex_elems=[]))
    assert lib.save_loaded_asset(mesh, False)
    got, b = [mesh.get_num_triangles(i) for i in range(levels)], mesh.get_bounding_box()
    u.log(f'HOME_{HERE.name} {name} {slot} tris={got} box={b.min.to_tuple()} {b.max.to_tuple()}')
    want = [COUNT.get(f'{name}_LOD{i}') for i in range(levels)]
    assert all(w is None or g == w for g, w in zip(got, want)), (name, got, want)
u.log(f'HOME_{HERE.name}_IMPORT PASS')
u.SystemLibrary.quit_editor()


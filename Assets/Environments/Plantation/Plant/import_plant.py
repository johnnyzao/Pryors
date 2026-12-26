"""Brings the plantation plant into Unreal. Run through the test queue with -ExecutePythonScript, as import_prop.py of the
decoration skill. Safe to repeat: it replaces what it made. Ends with PLANTATION_PLANT_IMPORT PASS.
"""
from pathlib import Path
import json
import unreal as u

HERE, DEST = Path(__file__).resolve().parent, '/Game/Pryors/Environments/Plantation'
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


def sheet():
    C, maps = u.TextureCompressionSettings, {}
    for tag, comp in (('BaseColor', C.TC_DEFAULT), ('Normal', C.TC_NORMALMAP), ('ORM', C.TC_MASKS)):
        name = f'T_PlantationPlant_{tag}'
        tex = load(HERE/f'{name}.png', name)
        # OpenGL source: green is inverted here, once.
        put(tex, srgb=tag == 'BaseColor', compression_settings=comp, flip_green_channel=tag == 'Normal')
        # The alpha cuts the leaves out: the small levels keep the same coverage.
        if tag == 'BaseColor': put(tex, alpha_coverage_thresholds=u.Vector4(0, 0, 0, .4), do_scale_mips_for_alpha_coverage=True)
        assert lib.save_loaded_asset(tex, False)
        maps[tag] = tex
    return maps


def material(name, maps, leaf):
    path = f'{DEST}/{name}'
    if lib.does_asset_exist(path):
        m = lib.load_asset(path)
        edit.delete_all_material_expressions(m)
    else: m = tools.create_asset(name, DEST, u.Material, u.MaterialFactoryNew())
    P, T = u.MaterialProperty, u.MaterialSamplerType

    def node(kind, x, y, **values):
        return put(edit.create_material_expression(m, kind, x, y), **values)

    def link(a, pin, b, to): assert edit.connect_material_expressions(a, pin, b, to), (a, pin, b, to)
    def out(n, pin, prop): assert edit.connect_material_property(n, pin, prop), (n, pin, prop)

    base = node(u.MaterialExpressionTextureSample, -900, 0, texture=maps['BaseColor'], sampler_type=T.SAMPLERTYPE_COLOR)
    norm = node(u.MaterialExpressionTextureSample, -900, 300, texture=maps['Normal'], sampler_type=T.SAMPLERTYPE_NORMAL)
    orm = node(u.MaterialExpressionTextureSample, -900, 600, texture=maps['ORM'], sampler_type=T.SAMPLERTYPE_MASKS)
    out(base, 'RGB', P.MP_BASE_COLOR)
    out(orm, 'R', P.MP_AMBIENT_OCCLUSION)
    out(orm, 'G', P.MP_ROUGHNESS)
    out(orm, 'B', P.MP_METALLIC)
    if leaf:
        put(m, blend_mode=u.BlendMode.BLEND_MASKED, shading_model=u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE,
            two_sided=True, opacity_mask_clip_value=.4)
        out(base, 'A', P.MP_OPACITY_MASK)
        # Unreal turns the normal on back faces; the sign undoes it, or leaves seen from below turn black.
        sign = node(u.MaterialExpressionTwoSidedSign, -700, 420)
        kept = node(u.MaterialExpressionMultiply, -450, 300)
        link(norm, 'RGB', kept, 'A'); link(sign, '', kept, 'B'); out(kept, '', P.MP_NORMAL)
        through = node(u.MaterialExpressionMultiply, -450, 100, const_b=.25)
        link(base, 'RGB', through, 'A'); out(through, '', P.MP_SUBSURFACE_COLOR)
    else: out(norm, 'RGB', P.MP_NORMAL)

    # Sway of the ventilation: sine of 2.7 s x vertex colour R x Ventilation x (3.2, .8, .9) cm.
    time = node(u.MaterialExpressionTime, -1300, 900)
    wave = node(u.MaterialExpressionSine, -1100, 900, period=2.7)
    weight = node(u.MaterialExpressionVertexColor, -1100, 1050)
    air = node(u.MaterialExpressionScalarParameter, -1100, 1250, parameter_name='Ventilation', default_value=0.)
    reach = node(u.MaterialExpressionConstant3Vector, -700, 1250, constant=u.LinearColor(3.2, .8, .9, 0))
    a, b, c = (node(u.MaterialExpressionMultiply, x, 950) for x in (-850, -650, -450))
    link(time, '', wave, '')
    link(wave, '', a, 'A'); link(weight, 'R', a, 'B')
    link(a, '', b, 'A'); link(air, '', b, 'B')
    link(b, '', c, 'A'); link(reach, '', c, 'B')
    out(c, '', P.MP_WORLD_POSITION_OFFSET)
    edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(m)
    assert lib.save_loaded_asset(m, False)
    return m


maps = sheet()
looks = {name: material(name, maps, name.endswith('Leaf')) for name in ('M_PlantationPlant', 'M_PlantationPlantLeaf')}
want = json.loads((HERE/'report.json').read_text())
for stage in ('Empty', 'Cutting', 'Young', 'Ready', 'Harvested', 'Dry'):
    name = f'SM_PlantationPlant_{stage}'
    opt = put(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=False,
              mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_materials=False, import_textures=False, import_animations=False)
    put(opt.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False,
        build_nanite=False, normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,
        vertex_color_import_option=u.VertexColorImportOption.REPLACE)
    mesh = load(HERE/f'fbx/{name}_LOD0.fbx', name, opt)
    for i in (1, 2): assert sm.import_lod(mesh, i, str(HERE/f'fbx/{name}_LOD{i}.fbx')) == i
    slots = [str(s.get_editor_property('material_slot_name')) for s in mesh.get_editor_property('static_materials')]
    assert slots == list(looks)[:len(slots)], slots
    for i, slot in enumerate(slots): mesh.set_material(i, looks[slot])
    assert sm.set_lod_screen_sizes(mesh, [1., .22, .08]) and sm.get_lod_count(mesh) == 3
    sm.remove_collisions(mesh)
    assert sm.add_simple_collisions(mesh, u.ScriptCollisionShapeType.BOX) >= 0
    assert lib.save_loaded_asset(mesh, False)
    got, need = [mesh.get_num_triangles(i) for i in range(3)], [want[f'{name}_LOD{i}']['triangles'] for i in range(3)]
    b = mesh.get_bounding_box()
    u.log(f'PLANT {name} tris={got} slots={slots} colours={sm.has_vertex_colors(mesh)} box={b.min.to_tuple()} {b.max.to_tuple()}')
    assert got == need, (got, need)
    assert abs(b.min.z) < .1 and abs(b.max.z - want[f'{name}_LOD0']['high_cm']) < .5 and sm.has_vertex_colors(mesh), (stage, b.min.z, b.max.z)
u.log('PLANTATION_PLANT_IMPORT PASS')

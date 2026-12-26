"""Brings the furniture and fixed pieces of the plantation into Unreal. Run through the test queue with
-ExecutePythonScript, as import_prop.py of the decoration skill. Safe to repeat: it replaces what it made.
Ends with PLANTATION_KIT_IMPORT PASS.
"""
from pathlib import Path
import json
import unreal as u

HERE, DEST = Path(__file__).resolve().parent, '/Game/Pryors/Environments/Plantation'
# Own light of the pieces: the room keeps its light in a picture and gives none to them. Tuned on game pictures.
FILL = dict(Objects=.07, Fixtures=.25)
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


def sheet(folder, family):
    C, maps = u.TextureCompressionSettings, {}
    for tag, comp in (('BaseColor', C.TC_DEFAULT), ('Normal', C.TC_NORMALMAP), ('ORM', C.TC_MASKS)):
        name = f'T_{family}_{tag}'
        tex = load(HERE/folder/f'{name}.png', name)
        # OpenGL source: green is inverted here, once.
        put(tex, srgb=tag == 'BaseColor', compression_settings=comp, flip_green_channel=tag == 'Normal')
        assert lib.save_loaded_asset(tex, False)
        maps[tag] = tex
    return maps


def material(name, maps, fill):
    """fill None: the parts that shine, without light of the room."""
    path = f'{DEST}/{name}'
    if lib.does_asset_exist(path):
        m = lib.load_asset(path)
        edit.delete_all_material_expressions(m)
    else: m = tools.create_asset(name, DEST, u.Material, u.MaterialFactoryNew())
    P, T = u.MaterialProperty, u.MaterialSamplerType

    def node(kind, x, y, **values): return put(edit.create_material_expression(m, kind, x, y), **values)
    def out(n, pin, prop): assert edit.connect_material_property(n, pin, prop), (n, pin, prop)

    base = node(u.MaterialExpressionTextureSample, -900, 0, texture=maps['BaseColor'], sampler_type=T.SAMPLERTYPE_COLOR)
    if fill is None:
        put(m, shading_model=u.MaterialShadingModel.MSM_UNLIT)
        level = node(u.MaterialExpressionConstant, -700, 200, r=2.2)
    else:
        norm = node(u.MaterialExpressionTextureSample, -900, 300, texture=maps['Normal'], sampler_type=T.SAMPLERTYPE_NORMAL)
        orm = node(u.MaterialExpressionTextureSample, -900, 600, texture=maps['ORM'], sampler_type=T.SAMPLERTYPE_MASKS)
        out(base, 'RGB', P.MP_BASE_COLOR); out(norm, 'RGB', P.MP_NORMAL)
        out(orm, 'R', P.MP_AMBIENT_OCCLUSION); out(orm, 'G', P.MP_ROUGHNESS); out(orm, 'B', P.MP_METALLIC)
        level = node(u.MaterialExpressionScalarParameter, -700, 200, parameter_name='Fill', default_value=fill)
    shine = node(u.MaterialExpressionMultiply, -450, 150)
    assert edit.connect_material_expressions(base, 'RGB', shine, 'A') and edit.connect_material_expressions(level, '', shine, 'B')
    out(shine, '', P.MP_EMISSIVE_COLOR)
    edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(m)
    assert lib.save_loaded_asset(m, False)
    return m


def mesh(folder, name, want, looks):
    opt = put(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=False,
              mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_materials=False, import_textures=False, import_animations=False)
    put(opt.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False,
        build_nanite=False, normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    m = load(HERE/folder/f'fbx/{name}_LOD0.fbx', name, opt)
    for i in (1, 2): assert sm.import_lod(m, i, str(HERE/folder/f'fbx/{name}_LOD{i}.fbx')) == i
    slots = [str(s.get_editor_property('material_slot_name')) for s in m.get_editor_property('static_materials')]
    for i, slot in enumerate(slots): m.set_material(i, looks[slot.endswith('Lamp')])
    assert sm.set_lod_screen_sizes(m, [1., .30, .10]) and sm.get_lod_count(m) == 3
    sm.remove_collisions(m)     # the floor keeps its own boxes
    assert lib.save_loaded_asset(m, False)
    got, need = [m.get_num_triangles(i) for i in range(3)], [want[f'{name}_LOD{i}']['triangles'] for i in range(3)]
    b, r = m.get_bounding_box(), want[f'{name}_LOD0']
    u.log(f'KIT {name} tris={got} slots={slots} box={b.min.to_tuple()} {b.max.to_tuple()}')
    assert got == need, (got, need)
    size = sorted(b.max.to_tuple()[i] - b.min.to_tuple()[i] for i in range(2))
    assert abs(b.min.z - r['low'][2]) < .5 and abs(b.max.z - b.min.z - r['cm'][2]) < .5, (name, b.min.z, b.max.z)
    assert all(abs(a - c) < .5 for a, c in zip(size, sorted(r['cm'][:2]))), (name, size)


def copper():
    """The water pipes made in code: plain copper that meets the watering."""
    name, P = 'M_PlantationCopper', u.MaterialProperty
    path = f'{DEST}/{name}'
    if lib.does_asset_exist(path):
        m = lib.load_asset(path)
        edit.delete_all_material_expressions(m)
    else: m = tools.create_asset(name, DEST, u.Material, u.MaterialFactoryNew())
    base = put(edit.create_material_expression(m, u.MaterialExpressionConstant3Vector, -700, 0), constant=u.LinearColor(.319, .081, .033, 1))
    assert edit.connect_material_property(base, '', P.MP_BASE_COLOR)
    for value, prop, y in ((.35, P.MP_METALLIC, 150), (.38, P.MP_ROUGHNESS, 250)):
        assert edit.connect_material_property(put(edit.create_material_expression(m, u.MaterialExpressionConstant, -700, y), r=value), '', prop)
    shine = put(edit.create_material_expression(m, u.MaterialExpressionMultiply, -450, 350), const_b=FILL['Objects'])
    assert edit.connect_material_expressions(base, '', shine, 'A') and edit.connect_material_property(shine, '', P.MP_EMISSIVE_COLOR)
    edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(m)
    assert lib.save_loaded_asset(m, False)


copper()
for folder, family, pieces in (('Objects', 'PlantationProps', 'Table Light LightPlus Tripod Irrigation Process Guns Shelf ShelfPlus Locker'),
                               ('Fixtures', 'PlantationFixtures', 'Panel Tank Vent Rotor Ladder Grate')):
    maps, want = sheet(folder, family), json.loads((HERE/folder/'report.json').read_text())
    looks = {False: material(f'M_{family}', maps, FILL[folder]), True: material(f'M_{family}Lamp', maps, None)}
    for piece in pieces.split(): mesh(folder, f'SM_Plantation{piece}', want, looks)

# The grate is under the open sky: no own light.
path = f'{DEST}/MI_PlantationGrate'
mi = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('MI_PlantationGrate', DEST, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
edit.set_material_instance_parent(mi, lib.load_asset(f'{DEST}/M_PlantationFixtures'))
edit.set_material_instance_scalar_parameter_value(mi, 'Fill', 0.)
assert lib.save_loaded_asset(mi, False)
grate = lib.load_asset(f'{DEST}/SM_PlantationGrate')
for i, s in enumerate(grate.get_editor_property('static_materials')):
    if not str(s.get_editor_property('material_slot_name')).endswith('Lamp'): grate.set_material(i, mi)
assert lib.save_loaded_asset(grate, False)
u.log('PLANTATION_KIT_IMPORT PASS')

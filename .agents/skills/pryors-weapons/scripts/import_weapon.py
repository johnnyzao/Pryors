"""Clean base into the assets of one weapon, same names. Isolated project only, called by weapon.py import.
env WEAPON = name, WEAPON_SRC = folder with uv.json, export/ and textures/.
The old SM_*.uasset must be out of that project first: Unreal crashes when it reimports over a Nanite mesh.
T_<W>_RM keeps its name because the store finish looks for it: R = corner shade, G = roughness, B = metallic."""
import json, os
from pathlib import Path
import unreal as ue

W, SRC = os.environ['WEAPON'], Path(os.environ['WEAPON_SRC'])
FOLDER = f'/Game/Pryors/Equipment/Weapons/{W}'
ASSETS = json.loads((SRC / 'uv.json').read_text())['assets']
# Share of the screen where levels 1 to 3 start for the MK4-A (radius 42.95 cm): about 6, 15 and 40 m at 94 degrees.
# Every mesh gets it in proportion to its own radius, so weapon and magazine change level at the same distance.
SCREENS, RADIUS = [.125, .05, .019], 42.95
LIB, ED = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
SUB = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
assert SUB, 'Use -ExecutePythonScript, so the static mesh subsystem exists'
ue.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
C, P = ue.TextureCompressionSettings, ue.MaterialProperty


def need(ok, what):
    if not ok: raise RuntimeError('WEAPON_BASE failed: ' + what)


def ingest(file, name, options=None):
    need(file.is_file(), str(file))
    task = ue.AssetImportTask()
    for k, v in dict(filename=str(file), destination_path=FOLDER, destination_name=name, automated=True, save=False,
                     replace_existing=True, replace_existing_settings=True).items():
        task.set_editor_property(k, v)
    if options: task.set_editor_property('options', options)
    TOOLS.import_asset_tasks([task])
    need(task.get_editor_property('imported_object_paths'), 'import of ' + file.name)
    return LIB.load_asset(f'{FOLDER}/{name}')


def texture(sheet, name, srgb, compression, flip=False):
    t = ingest(SRC / f'textures/T_{W}_{sheet}.png', name)
    for k, v in dict(srgb=srgb, compression_settings=compression, flip_green_channel=flip).items(): t.set_editor_property(k, v)
    need(t.blueprint_get_size_x() == 2048, name + ' size')
    need(LIB.save_loaded_asset(t, False), name)
    return t


def mesh(suffix, mat):
    stem = f'SM_{W}{suffix}'
    need(not LIB.does_asset_exist(f'{FOLDER}/{stem}'), stem + ' still there, take the old file out first')
    s = ue.FbxImportUI()
    s.set_editor_property('automated_import_should_detect_type', False)
    s.set_editor_property('mesh_type_to_import', ue.FBXImportType.FBXIT_STATIC_MESH)
    for k in ('import_materials', 'import_textures', 'import_as_skeletal', 'import_animations'): s.set_editor_property(k, False)
    d = s.get_editor_property('static_mesh_import_data')
    for k, v in dict(combine_meshes=True, auto_generate_collision=False, build_nanite=False, generate_lightmap_u_vs=False,
                     normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items(): d.set_editor_property(k, v)
    m = ingest(SRC / f'export/{stem}_LOD0.fbx', stem, s)
    n = m.get_editor_property('nanite_settings')
    n.set_editor_property('enabled', False)
    m.set_editor_property('nanite_settings', n)
    for level in (1, 2, 3):
        need(SUB.import_lod(m, level, str(SRC / f'export/{stem}_LOD{level}.fbx')) == level, f'{stem} level {level}')
    need(m.get_num_lods() == 4, stem + ' levels')
    k = m.get_bounds().sphere_radius / RADIUS
    need(SUB.set_lod_screen_sizes(m, [1.] + [x * k for x in SCREENS]), stem + ' screen sizes')
    need(len(m.static_materials) == 1, f'{stem} has {len(m.static_materials)} slots')
    m.set_material(0, mat)
    m.set_editor_property('light_map_coordinate_index', 0)
    need(LIB.save_loaded_asset(m, False), stem)


mat = LIB.load_asset(f'{FOLDER}/M_{W}')
WANT = dict(RoughnessMin=0., RoughnessMax=1., MetallicMin=0., MetallicMax=1.)


def ranges(node):  # the sheets carry the final values; a range set for the HD sheets (GR12) would change them
    if isinstance(node, ue.MaterialExpressionScalarParameter):
        k = str(node.get_editor_property('parameter_name'))
        if k in WANT and node.get_editor_property('default_value') != WANT[k]:
            ue.log_warning(f'WEAPON_BASE {k} {node.get_editor_property("default_value")} -> {WANT[k]}')
            node.set_editor_property('default_value', WANT[k])
    for i in ED.get_inputs_for_material_expression(mat, node):
        if i: ranges(i)


for prop in (P.MP_ROUGHNESS, P.MP_METALLIC):
    root = ED.get_material_property_input_node(mat, prop)
    if root: ranges(root)
ED.recompile_material(mat)
for k in ED.get_scalar_parameter_names(mat):
    v = ED.get_material_default_scalar_parameter_value(mat, k)
    need(str(k) not in WANT or v == WANT[str(k)], f'{k} is {v} in M_{W}')
texture('BaseColor', f'T_{W}_BaseColor', True, C.TC_DEFAULT)
texture('Normal', f'T_{W}_Normal', False, C.TC_NORMALMAP, True)  # OpenGL sheet, green flipped here as before
masks = texture('ORM', f'T_{W}_RM', False, C.TC_MASKS)
if not ED.get_material_property_input_node(mat, P.MP_AMBIENT_OCCLUSION):  # the rest of the graph stays
    node = ED.create_material_expression(mat, ue.MaterialExpressionTextureSample, -600, 700)
    node.set_editor_property('texture', masks)
    node.set_editor_property('sampler_type', ue.MaterialSamplerType.SAMPLERTYPE_MASKS)
    need(ED.connect_material_property(node, 'R', P.MP_AMBIENT_OCCLUSION), 'corner shade')
need(LIB.save_loaded_asset(mat, False), 'M_' + W)
for suffix in ASSETS: mesh(suffix, mat)
ue.log_warning('WEAPON_BASE PASS')

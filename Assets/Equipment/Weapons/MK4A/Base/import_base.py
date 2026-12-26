"""MK4-A clean base: puts the four-level meshes, the 2048 sheets and the material over the existing assets, same names.

    UnrealEditor-Cmd.exe <project> -ExecutePythonScript=<this file> -RenderOffscreen -unattended -nosplash -nop4 -NoSound

Run it in a separate project that holds copies of the assets under the same /Game path, then copy the seven files, so
the main project never sees a half-done weapon. The lens and the sounds are not touched.
Take the three old SM_MK4A*.uasset out of that copy first: Unreal crashes when it reimports over the old Nanite mesh.
They had no collision, no sockets and one material slot, so nothing else has to be carried over.
T_MK4A_RM keeps its name because the store finish looks for it: R = corner shade, G = roughness, B = metallic.
"""
from pathlib import Path
import unreal as ue

SRC = Path(__file__).resolve().parent / 'MK4A'
FOLDER = '/Game/Pryors/Equipment/Weapons/MK4A'
# Size on screen (sphere of 45 cm) where each level starts: about 6, 15 and 40 m from a 94 degree camera.
SCREENS = [1., .125, .05, .019]
MAGAZINE = .1956  # its sphere is 8.4 cm: smaller numbers, so in a reload it changes level together with the weapon
LIB, ED = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
SUB = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
assert SUB, 'Use -ExecutePythonScript, so the static mesh subsystem exists'
ue.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
C, P = ue.TextureCompressionSettings, ue.MaterialProperty


def need(ok, what):
    if not ok: raise RuntimeError('MK4A_BASE failed: ' + what)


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
    t = ingest(SRC / f'textures/T_MK4A_{sheet}.png', name)
    for k, v in dict(srgb=srgb, compression_settings=compression, flip_green_channel=flip).items(): t.set_editor_property(k, v)
    need(t.blueprint_get_size_x() == 2048, name + ' size')
    need(LIB.save_loaded_asset(t, False), name)
    return t


def mesh(stem, mat):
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
    need(SUB.set_lod_screen_sizes(m, [1.] + [x * (MAGAZINE if stem.endswith('_Piece') else 1.) for x in SCREENS[1:]]), stem + ' screen sizes')
    need(len(m.static_materials) == 1, f'{stem} has {len(m.static_materials)} slots')
    m.set_material(0, mat)
    m.set_editor_property('light_map_coordinate_index', 0)
    need(LIB.save_loaded_asset(m, False), stem)


color = texture('BaseColor', 'T_MK4A_BaseColor', True, C.TC_DEFAULT)
normal = texture('Normal', 'T_MK4A_Normal', False, C.TC_NORMALMAP, True)  # OpenGL sheet, green flipped here as before
masks = texture('ORM', 'T_MK4A_RM', False, C.TC_MASKS)
mat = LIB.load_asset(FOLDER + '/M_MK4A')
node = ED.get_material_property_input_node(mat, P.MP_AMBIENT_OCCLUSION)
if not node:  # the rest of the graph stays; only the corner shade is new
    node = ED.create_material_expression(mat, ue.MaterialExpressionTextureSample, -600, 700)
    node.set_editor_property('texture', masks)
    node.set_editor_property('sampler_type', ue.MaterialSamplerType.SAMPLERTYPE_MASKS)
    need(ED.connect_material_property(node, 'R', P.MP_AMBIENT_OCCLUSION), 'corner shade')
need(LIB.save_loaded_asset(mat, False), 'M_MK4A')
for stem in ('SM_MK4A', 'SM_MK4A_Fixed', 'SM_MK4A_Piece'): mesh(stem, mat)
ue.log_warning('MK4A_BASE PASS')

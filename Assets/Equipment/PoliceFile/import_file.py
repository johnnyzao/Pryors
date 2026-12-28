"""Import the police file: -run=pythonscript -script=<this file>. Folder /Game/Pryors/Equipment/PoliceFile, and its
inventory picture, without touching the other icons."""
from pathlib import Path
import unreal as ue

SRC = Path(__file__).resolve().parent
FOLDER = '/Game/Pryors/Equipment/PoliceFile'
ICONS = '/Game/Pryors/Art/Clay/HUD/Inventory'
TOOLS, LIB, EDIT = ue.AssetToolsHelpers.get_asset_tools(), ue.EditorAssetLibrary, ue.MaterialEditingLibrary
C, M, G = ue.TextureCompressionSettings, ue.TextureMipGenSettings, ue.TextureGroup


def ingest(file, folder, options=None):
    task = ue.AssetImportTask()
    for k, v in dict(filename=str(file), destination_path=folder, destination_name=file.stem, automated=True,
                     save=False, replace_existing=True, replace_existing_settings=True).items():
        task.set_editor_property(k, v)
    if options:
        task.set_editor_property('options', options)
    TOOLS.import_asset_tasks([task])
    asset = LIB.load_asset(f'{folder}/{file.stem}')
    assert asset, file
    return asset


def save(asset):
    assert LIB.save_loaded_asset(asset, only_if_is_dirty=False), asset.get_path_name()


def picture(file, folder, size, canvas):
    tex = ingest(file, folder)
    assert (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == size, file
    kind = dict(compression_settings=C.TC_EDITOR_ICON, lod_group=G.TEXTUREGROUP_UI, mip_gen_settings=M.TMGS_NO_MIPMAPS) if canvas else \
        dict(compression_settings=C.TC_DEFAULT)
    for k, v in dict(kind, srgb=True, never_stream=True).items():
        tex.set_editor_property(k, v)
        assert tex.get_editor_property(k) == v, (file, k)
    save(tex)
    return tex


def ready(name, kind, factory):
    path = f'{FOLDER}/{name}'
    return LIB.load_asset(path) if LIB.does_asset_exist(path) else TOOLS.create_asset(name, FOLDER, kind, factory)


icon = SRC.parents[1] / 'Interface/Inventory/V3/Textures/T_Field_138.png'
picture(icon, ICONS, (256, 256), True)
picture(SRC / 'T_PoliceFile_Top.png', FOLDER, (256, 256), True)
picture(SRC / 'T_PoliceFile_Plate.png', FOLDER, (256, 320), True)
rest = picture(SRC / 'T_PoliceFile.png', FOLDER, (512, 512), False)
cover = picture(SRC / 'T_PoliceFile_Cover.png', FOLDER, (512, 1024), False)

mat = ready('M_PoliceFile', ue.Material, ue.MaterialFactoryNew())
EDIT.delete_all_material_expressions(mat)
sheet = EDIT.create_material_expression(mat, ue.MaterialExpressionTextureSampleParameter2D, -500, 0)
sheet.set_editor_property('parameter_name', 'Sheet')
sheet.set_editor_property('texture', rest)
sheet.set_editor_property('sampler_type', ue.MaterialSamplerType.SAMPLERTYPE_COLOR)
assert EDIT.connect_material_property(sheet, 'RGB', ue.MaterialProperty.MP_BASE_COLOR)
for value, target, row in ((.82, ue.MaterialProperty.MP_ROUGHNESS, 300), (.35, ue.MaterialProperty.MP_SPECULAR, 400)):
    node = EDIT.create_material_expression(mat, ue.MaterialExpressionConstant, -500, row)
    node.set_editor_property('r', value)
    assert EDIT.connect_material_property(node, '', target)
EDIT.recompile_material(mat)
save(mat)
front = ready('MI_PoliceFile_Cover', ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
EDIT.set_material_instance_parent(front, mat)
EDIT.set_material_instance_texture_parameter_value(front, 'Sheet', cover)
assert EDIT.get_material_instance_texture_parameter_value(front, 'Sheet') == cover
save(front)


# The PRYORS letters on the stamp of the file in the records cabinet. T_InkLogoDark comes from Tools/import_ink.py.
name = ready('M_PoliceStampName', ue.Material, ue.MaterialFactoryNew())
EDIT.delete_all_material_expressions(name)
name.set_editor_property('blend_mode', ue.BlendMode.BLEND_MASKED)
letters = EDIT.create_material_expression(name, ue.MaterialExpressionTextureSample, -500, 0)
letters.set_editor_property('texture', LIB.load_asset('/Game/Pryors/Art/Menu/Ink/T_InkLogoDark'))
assert EDIT.connect_material_property(letters, 'RGB', ue.MaterialProperty.MP_BASE_COLOR)
assert EDIT.connect_material_property(letters, 'A', ue.MaterialProperty.MP_OPACITY_MASK)
dry = EDIT.create_material_expression(name, ue.MaterialExpressionConstant, -500, 300)
dry.set_editor_property('r', .9)
assert EDIT.connect_material_property(dry, '', ue.MaterialProperty.MP_ROUGHNESS)
EDIT.recompile_material(name)
save(name)

ui = ue.FbxImportUI()
for k, v in dict(automated_import_should_detect_type=False, mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH, import_materials=False,
                 import_textures=False, import_as_skeletal=False, import_animations=False).items():
    ui.set_editor_property(k, v)
data = ui.get_editor_property('static_mesh_import_data')
for k, v in dict(combine_meshes=True, auto_generate_collision=False, build_nanite=False,
                 normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():
    data.set_editor_property(k, v)
mesh = ingest(SRC / 'SM_PoliceFile.fbx', FOLDER, ui)
for name, finish in (('File', mat), ('Cover', front)):
    slot = mesh.get_material_index(name)
    assert slot >= 0, (name, [str(s.material_slot_name) for s in mesh.static_materials])
    mesh.set_material(slot, finish)
save(mesh)
box = mesh.get_bounding_box()
size = [box.max.x - box.min.x, box.max.y - box.min.y, box.max.z - box.min.z]
assert all(abs(a - b) < .1 for a, b in zip(size, (26.22, 36.1, 2.83))), size
# The tab is at the top of the page: Blender +Y is Unreal -Y.
ue.log(f'POLICE_FILE PASS {size} min {box.min} triangles {mesh.get_num_triangles(0)}')

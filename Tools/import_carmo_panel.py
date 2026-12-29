"""Import the removable Porto 30 assembly. This commandlet never saves a level."""
from pathlib import Path
import unreal as u

src = Path(__file__).resolve().parents[1] / 'Assets/Maps/PortoGaia/CarmoPanel'
dest = '/Game/Pryors/Art/PortoGaia/CarmoPanel'
lib = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
mel = u.MaterialEditingLibrary


def set_props(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def load_source(filename, **kwargs):
    task = set_props(u.AssetImportTask(), filename=str(src / filename), destination_path=dest,
                     automated=True, save=False, replace_existing=True,
                     replace_existing_settings=True, **kwargs)
    tools.import_asset_tasks([task])
    assert task.imported_object_paths, filename
    return lib.load_asset(task.imported_object_paths[0])


name = 'M_CarmoPanel'
if lib.does_asset_exist(dest + '/' + name):
    material = lib.load_asset(dest + '/' + name)
    mel.delete_all_material_expressions(material)
else:
    material = tools.create_asset(name, dest, u.Material, u.MaterialFactoryNew())
samples = {}
for row, (suffix, sampler, links) in enumerate([
    ('BC', 'COLOR', {}),
    ('N', 'NORMAL', {'RGB': 'NORMAL'}),
    ('ORM', 'MASKS', {'R': 'AMBIENT_OCCLUSION', 'G': 'ROUGHNESS', 'B': 'METALLIC'}),
]):
    if suffix == 'BC':
        tex = load_source('T_Carmo_BC.png')
        set_props(tex, compression_settings=u.TextureCompressionSettings.TC_DEFAULT,
                  srgb=True, never_stream=False)
        assert lib.save_loaded_asset(tex, False)
    else:
        kind = 'normal' if suffix == 'N' else 'orm'
        tex = lib.load_asset('/Game/Pryors/Environments/Pharmacy/azulejo_' + kind)
        assert tex and not tex.get_editor_property('srgb')
    node = mel.create_material_expression(material, u.MaterialExpressionTextureSample, -480, row * 290)
    samples[suffix] = node
    set_props(node, texture=tex, sampler_type=getattr(u.MaterialSamplerType, 'SAMPLERTYPE_' + sampler))
    if suffix == 'N':
        uv = mel.create_material_expression(material, u.MaterialExpressionTextureCoordinate, -850, 420)
        set_props(uv, coordinate_index=1)
    if suffix != 'BC':
        assert mel.connect_material_expressions(uv, '', node, 'UVs')
    for channel, prop in links.items():
        assert mel.connect_material_property(node, channel, getattr(u.MaterialProperty, 'MP_' + prop))
# Derive joints from the rough mortar in the metric atlas, independent of the painting resolution.
def expression(kind, x, y, **props):
    return set_props(mel.create_material_expression(material, kind, x, y), **props)


threshold = expression(u.MaterialExpressionSubtract, -220, 520, const_b=.45)
gain = expression(u.MaterialExpressionMultiply, -40, 520, const_b=2.5)
mask = expression(u.MaterialExpressionSaturate, 140, 520)
grout = expression(u.MaterialExpressionConstant3Vector, 100, 260,
                   constant=u.LinearColor(.19, .165, .14, 1))
blend = expression(u.MaterialExpressionLinearInterpolate, 350, 120)
for source, output, target, pin in [
    (samples['ORM'], 'G', threshold, 'A'), (threshold, '', gain, 'A'),
    (gain, '', mask, ''), (mask, '', blend, 'Alpha'),
    (samples['BC'], 'RGB', blend, 'A'), (grout, '', blend, 'B'),
]:
    assert mel.connect_material_expressions(source, output, target, pin), pin
assert mel.connect_material_property(blend, '', u.MaterialProperty.MP_BASE_COLOR)
mel.recompile_material(material)
assert lib.save_loaded_asset(material, False)

u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
opts = set_props(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True,
                 mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_as_skeletal=False,
                 import_materials=False, import_textures=False, import_animations=False)
set_props(opts.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False,
          build_nanite=False, generate_lightmap_u_vs=False, convert_scene=True,
          force_front_x_axis=False, normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
mesh = load_source('SM_CarmoPanel.fbx', options=opts)
slots = mesh.get_editor_property('static_materials')
materials = {'CarmoCeramic': material,
             'CarmoGranite': lib.load_asset('/Game/Pryors/Art/Town/PortoV3/M_PortoGranite')}
assert len(slots) == 2 and all(materials.values())
for index, slot in enumerate(slots):
    mesh.set_material(index, materials[str(slot.get_editor_property('material_slot_name'))])
bounds = mesh.get_bounding_box()
assert bounds.min.y > -1 and bounds.max.y < 100 and abs(bounds.min.z) < 1, bounds
assert lib.save_loaded_asset(mesh, False)
u.log(f'PORTO30 IMPORT PASS bounds={bounds} triangles={mesh.get_num_triangles(0)}')

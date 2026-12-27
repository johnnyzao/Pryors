"""Import the approved reactive finish and its accessory using Unreal 5.9."""
from pathlib import Path
import json
import unreal as ue

SOURCE = Path(__file__).parent
BASE = "/Game/Pryors/Equipment/Weapons/VX9"
FOLDER = BASE + "/Zingut"
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
LIB = ue.EditorAssetLibrary
EDIT = ue.MaterialEditingLibrary
P = ue.MaterialProperty


def ingest(name, suffix, options=None):
    task = ue.AssetImportTask()
    for key, value in dict(filename=str(SOURCE / (name + suffix)), destination_path=FOLDER,
                           destination_name=name, automated=True, save=False, replace_existing=True,
                           replace_existing_settings=True).items():
        task.set_editor_property(key, value)
    if options:
        task.set_editor_property("options", options)
    TOOLS.import_asset_tasks([task])
    asset = LIB.load_asset(FOLDER + "/" + name)
    assert asset and task.get_editor_property("imported_object_paths"), name
    return asset


def texture(name, srgb, compression):
    asset = ingest(name, ".png")
    asset.set_editor_property("srgb", srgb)
    asset.set_editor_property("compression_settings", compression)
    assert asset.blueprint_get_size_x() == asset.blueprint_get_size_y() == 2048
    assert LIB.save_loaded_asset(asset, False)
    return asset


def material(name):
    asset = LIB.load_asset(FOLDER + "/" + name) if LIB.does_asset_exist(FOLDER + "/" + name) else (
        TOOLS.create_asset(name, FOLDER, ue.Material, ue.MaterialFactoryNew()))
    EDIT.delete_all_material_expressions(asset)
    return asset


def node(asset, kind, x, y, **properties):
    expression = EDIT.create_material_expression(asset, getattr(ue, "MaterialExpression" + kind), x, y)
    for key, value in properties.items():
        expression.set_editor_property(key, value)
    return expression


def connect(source, channel, target, pin):
    assert EDIT.connect_material_expressions(source, channel, target, pin), pin


def output(source, channel, pin):
    assert EDIT.connect_material_property(source, channel, pin), str(pin)


def save(asset):
    EDIT.recompile_material(asset)
    assert LIB.save_loaded_asset(asset, False)
    ue.log("ZINGUT saved " + asset.get_path_name())


def paint():
    asset = material("M_Zingut")
    color = texture("T_Zingut", True, ue.TextureCompressionSettings.TC_BC7)
    orm = texture("T_ZingutORM", False, ue.TextureCompressionSettings.TC_MASKS)
    normal = LIB.load_asset(BASE + "/T_VX9_Normal")
    for row, (sheet, sampler, links) in enumerate([
        (color, "COLOR", [("RGB", P.MP_BASE_COLOR)]),
        (normal, "NORMAL", [("RGB", P.MP_NORMAL)]),
        (orm, "MASKS", [("R", P.MP_AMBIENT_OCCLUSION), ("G", P.MP_ROUGHNESS), ("B", P.MP_METALLIC)])
    ]):
        sample = node(asset, "TextureSample", -550, row * 300, texture=sheet,
                      sampler_type=getattr(ue.MaterialSamplerType, "SAMPLERTYPE_" + sampler))
        for channel, pin in links:
            output(sample, channel, pin)
    save(asset)


def glass():
    asset = material("M_ZingutGlass")
    asset.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    asset.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    asset.set_editor_property("two_sided", False)
    inputs = {}
    position = node(asset, "WorldPosition", -1250, 0)
    space = ue.MaterialPositionTransformSource
    inputs["Position"] = node(asset, "TransformPosition", -900, 0,
                              transform_source_type=space.TRANSFORMPOSSOURCE_WORLD,
                              transform_type=space.TRANSFORMPOSSOURCE_LOCAL)
    connect(position, "", inputs["Position"], "")
    eye = node(asset, "CameraVectorWS", -1250, 200)
    normal = node(asset, "PixelNormalWS", -1250, 500)
    for row, (key, source, target) in enumerate([
        ("LocalEye", eye, "LOCAL"), ("Eye", eye, "VIEW"), ("Wall", normal, "VIEW")
    ]):
        inputs[key] = node(asset, "Transform", -900, 180 + row * 155,
                           transform_source_type=ue.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
                           transform_type=getattr(ue.MaterialVectorCoordTransform, "TRANSFORM_" + target))
        connect(source, "", inputs[key], "")
    inputs["ReloadPhase"] = node(asset, "ScalarParameter", -900, 660,
                                 parameter_name="ReloadPhase", default_value=1.)
    slices = json.loads((SOURCE / "slices.json").read_text())
    parameters = [(f"Slice{i}", (x, y, 7.9 if z > 0 else -7.9, radius))
                  for i, (x, y, z, radius, *_) in enumerate(slices)]
    parameters.extend((f"Spin{i}", (0., 0., 0., 0.)) for i in range(4))
    for row, (name, value) in enumerate(parameters):
        y = 800 + row * 300
        param = node(asset, "VectorParameter", -1250, y, parameter_name=name,
                     default_value=ue.LinearColor(*value))
        inputs[name] = node(asset, "AppendVector", -900, y)
        connect(param, "RGB", inputs[name], "A")
        connect(param, "A", inputs[name], "B")
    pins = []
    for name in inputs:
        pin = ue.CustomInput()
        pin.set_editor_property("input_name", name)
        pins.append(pin)
    shader = node(asset, "Custom", -550, 0, inputs=pins, code=(SOURCE / "Glass.hlsl").read_text(),
                  output_type=ue.CustomMaterialOutputType.CMOT_FLOAT4, description="Citrus chamber")
    for name, source in inputs.items():
        connect(source, "", shader, name)
    for y, pin, channels in [(0, P.MP_EMISSIVE_COLOR, "rgb"), (240, P.MP_OPACITY, "a")]:
        mask = node(asset, "ComponentMask", -220, y, **{c: c in channels for c in "rgba"})
        connect(shader, "", mask, "")
        output(mask, "", pin)
    save(asset)
    assert {str(name) for name in EDIT.get_vector_parameter_names(asset)} == {name for name, _ in parameters}
    assert [str(name) for name in EDIT.get_scalar_parameter_names(asset)] == ["ReloadPhase"]
    ue.log("ZINGUT parameters verified")



def charm():
    subsystem = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    assert subsystem, "Use -ExecutePythonScript to load the Static Mesh Editor subsystem"
    asset = material("M_ZingutCharm")
    color = node(asset, "VertexColor", -650, 0)
    output(color, "RGB", P.MP_BASE_COLOR)
    output(color, "A", P.MP_METALLIC)
    roughness = node(asset, "LinearInterpolate", -300, 240, const_a=.28, const_b=.24)
    connect(color, "A", roughness, "Alpha")
    output(roughness, "", P.MP_ROUGHNESS)
    save(asset)

    ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    options = ue.FbxImportUI()
    options.set_editor_property("automated_import_should_detect_type", False)
    options.set_editor_property("mesh_type_to_import", ue.FBXImportType.FBXIT_STATIC_MESH)
    for key in ("import_materials", "import_textures", "import_as_skeletal", "import_animations"):
        options.set_editor_property(key, False)
    data = options.get_editor_property("static_mesh_import_data")
    for key, value in dict(combine_meshes=True, auto_generate_collision=False, build_nanite=False,
                           generate_lightmap_u_vs=False, vertex_color_import_option=ue.VertexColorImportOption.REPLACE,
                           normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():
        data.set_editor_property(key, value)
    name = "SM_ZingutCharm"
    mesh = ingest(name, "_LOD0.fbx", options)
    assert mesh and len(mesh.static_materials) == 1
    mesh.set_material(0, asset)
    for level in range(1, 4):
        path = str(SOURCE / f"{name}_LOD{level}.fbx")
        assert subsystem.import_lod(mesh, level, path) == level
    assert mesh.get_num_lods() == 4
    assert subsystem.set_lod_screen_sizes(mesh, [1., .055, .025, .01])
    bounds = mesh.get_bounds()
    ue.log(f"ZINGUT charm {bounds}")
    assert abs(bounds.origin.z + 2.45) < .25 and abs(bounds.box_extent.z - 3.05) < .25
    assert LIB.save_loaded_asset(mesh, False)
    assert mesh.static_materials[0].material_interface == asset
    ue.log(f"ZINGUT LOD count {mesh.get_num_lods()}")


if "-zingutcharm" not in ue.SystemLibrary.get_command_line().lower():
    paint()
    glass()
    ue.log("ZINGUT materials PASS")
charm()
ue.log("ZINGUT charm PASS")

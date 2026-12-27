"""Import the approved reactive finish and its accessory using Unreal 5.9."""
from pathlib import Path
import unreal as ue

SOURCE = Path(__file__).parent
BASE = "/Game/Pryors/Equipment/Weapons/KA47"
FOLDER = BASE + "/Getaway"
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
    # Avoid reading the async compiler's temporary placeholder after changing compression.
    ue.SystemLibrary.execute_console_command(None, "Editor.AsyncTextureCompilationFinishAll")
    assert LIB.save_loaded_asset(asset, False)
    size = asset.blueprint_get_size_x(), asset.blueprint_get_size_y()
    ue.log(f"GETAWAY {name} {size}")
    assert size == (2048, 4096 if name == "T_GetawayFilm" else 2048), (name, size)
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
    ue.log("GETAWAY saved " + asset.get_path_name())


def paint():
    asset = material("M_Getaway")
    color = texture("T_Getaway", True, ue.TextureCompressionSettings.TC_BC7)
    orm = texture("T_GetawayORM", False, ue.TextureCompressionSettings.TC_MASKS)
    normal = LIB.load_asset(BASE + "/T_KA47_Normal")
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



def film():
    asset = material("M_GetawayFilm")
    asset.set_editor_property("blend_mode", ue.BlendMode.BLEND_OPAQUE)
    asset.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    asset.set_editor_property("two_sided", False)
    position = node(asset, "WorldPosition", -1250, 0)
    space = ue.MaterialPositionTransformSource
    inputs = {}
    inputs["Position"] = node(asset, "TransformPosition", -900, 0,
                              transform_source_type=space.TRANSFORMPOSSOURCE_WORLD,
                              transform_type=space.TRANSFORMPOSSOURCE_LOCAL)
    connect(position, "", inputs["Position"], "")
    inputs["LocalNormal"] = node(asset, "Transform", -900, 180,
                                 transform_source_type=ue.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
                                 transform_type=ue.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    connect(node(asset, "PixelNormalWS", -1250, 180), "", inputs["LocalNormal"], "")
    atlas = texture("T_GetawayFilm", True, ue.TextureCompressionSettings.TC_BC7)
    inputs["Atlas"] = node(asset, "TextureObject", -900, 350, texture=atlas,
                            sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_COLOR)
    inputs["BaseColor"] = node(asset, "TextureSample", -900, 640, texture=LIB.load_asset(BASE + "/T_KA47_BaseColor"),
                                sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_COLOR)
    params = {"Exposure": "Frame", "Phase": "ReloadPhase", "Impulse": "Strike", "Reflection": "Glint"}
    for index, (pin, name) in enumerate(params.items()):
        inputs[pin] = node(asset, "ScalarParameter", -900, 945 + index * 165,
                           parameter_name=name, default_value=1. if name=="ReloadPhase" else 0.)
    pins = []
    for name in inputs:
        pin = ue.CustomInput()
        pin.set_editor_property("input_name", name)
        pins.append(pin)
    shader = node(asset, "Custom", -420, 0, inputs=pins, code=(SOURCE / "Film.hlsl").read_text(),
                  output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3, description="GETAWAY negative")
    for name, source in inputs.items():
        connect(source, "RGB" if name=="BaseColor" else "", shader, name)
    output(shader, "", P.MP_EMISSIVE_COLOR)
    save(asset)
    assert {str(name) for name in EDIT.get_scalar_parameter_names(asset)} == set(params.values())
    ue.log("GETAWAY parameters verified")


def reel():
    subsystem = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    assert subsystem, "Use -ExecutePythonScript to load the Static Mesh Editor subsystem"
    asset = material("M_GetawayReel")
    color = node(asset, "VertexColor", -650, 0)
    output(color, "RGB", P.MP_BASE_COLOR)
    output(color, "A", P.MP_METALLIC)
    roughness = node(asset, "LinearInterpolate", -300, 240, const_a=.55, const_b=.31)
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
    name = "SM_GetawayReel"
    mesh = ingest(name, "_LOD0.fbx", options)
    assert mesh and len(mesh.static_materials) == 1
    mesh.set_material(0, asset)
    for level in range(1, 4):
        path = str(SOURCE / f"{name}_LOD{level}.fbx")
        assert subsystem.import_lod(mesh, level, path) == level
    assert mesh.get_num_lods() == 4
    assert subsystem.set_lod_screen_sizes(mesh, [1., .055, .025, .01])
    bounds = mesh.get_bounds()
    ue.log(f"GETAWAY reel {bounds}")
    assert abs(bounds.origin.z + 3.20) < .25 and abs(bounds.box_extent.z - 3.40) < .25
    assert LIB.save_loaded_asset(mesh, False)
    assert mesh.static_materials[0].material_interface == asset
    ue.log(f"GETAWAY LOD count {mesh.get_num_lods()}")



paint()
film()
reel()
for name in ("M_Getaway", "M_GetawayFilm", "M_GetawayReel", "SM_GetawayReel",
             "T_Getaway", "T_GetawayORM", "T_GetawayFilm"):
    assert LIB.load_asset(FOLDER + "/" + name), name
ue.log("GETAWAY import PASS")

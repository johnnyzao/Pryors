"""Build the water material without loading or saving a level."""
from pathlib import Path
import time
import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
FOLDER = "/Game/Pryors/Environments/Water"
assets = ue.EditorAssetLibrary
edit = ue.MaterialEditingLibrary
tools = ue.AssetToolsHelpers.get_asset_tools()

FIELD = """
float3 waterXYZ = WSDemote(GetWorldPosition(Parameters)) * .01;
float marinaMask = step(waterXYZ.z, -.9);
float2 atlasUV = (waterXYZ.xy - marinaMask * float2(-200,1200)) / 2048.0 + .5;
float3 proximity = Texture2DSample(Coast, CoastSampler, saturate(atlasUV)).rgb;
float quay = lerp(proximity.r,proximity.b,Beach);
float riverX = waterXYZ.x;
float openSea = max(marinaMask, smoothstep(480.,730.,abs(riverX)));
openSea = max(openSea,smoothstep(180.,360.,abs(waterXYZ.y)));
// Fit of the south quay tangent against x/600. The north bank mirrors it.
float bx = clamp(riverX/600., -1., 1.);
float tangent = (((( -.35343*bx+.59641)*bx+.32974)*bx-.54622)*bx+.12353)*bx+.05175;
float bankSide = clamp(waterXYZ.y/145.,-1.,1.);
float2 current = normalize(float2(-1., -tangent*bankSide*(1.-openSea)));
float4 Shore = float4(lerp(quay,proximity.g,marinaMask), openSea, current*.5+.5);
"""


def save(asset):
    for delay in (0, 2, 5, 10, 20):
        time.sleep(delay)
        if assets.save_loaded_asset(asset, False):
            return
    raise RuntimeError(f"Unable to save {asset.get_path_name()}")


def build(rim=False):
    if "-nullrhi" in ue.SystemLibrary.get_command_line().lower():
        raise RuntimeError("Water needs -AllowCommandletRendering -RenderOffscreen")
    folder = "/Game/Pryors/Art/PortoGaia/CoastRim" if rim else FOLDER
    source = ROOT/("Assets/Maps/PortoGaia/Districts/Shore/T_ShoreRim.png" if rim else
                   "Assets/Maps/PortoGaia/River/T_Shore.png")
    task = ue.AssetImportTask()
    for key, value in dict(filename=str(source),
                           destination_path=folder, automated=True, save=False, replace_existing=True).items():
        task.set_editor_property(key, value)
    tools.import_asset_tasks([task])
    if not task.get_editor_property("imported_object_paths"):
        raise RuntimeError("Shore import returned no assets")
    coast = assets.load_asset(folder+"/"+source.stem)
    if not coast or (coast.blueprint_get_size_x(), coast.blueprint_get_size_y()) != (4096, 4096):
        raise RuntimeError("Expected the 4096 px shore atlas")
    coast.set_editor_property("srgb", False)
    coast.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_MASKS)
    save(coast)
    if rim:
        return
    noise = assets.load_asset("/Game/Pryors/Environments/Ground/T_GroundNoise")
    if not noise:
        raise RuntimeError("Missing T_GroundNoise")
    path = FOLDER+"/M_Water"
    if assets.does_asset_exist(path):
        mat = assets.load_asset(path)
        edit.delete_all_material_expressions(mat)
    else:
        mat = tools.create_asset("M_Water", FOLDER, ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property("tangent_space_normal", False)

    def node(cls, x, y, **properties):
        result = edit.create_material_expression(mat, cls, x, y)
        for key, value in properties.items():
            result.set_editor_property(key, value)
        return result

    sources = {}
    for i, (name, tex) in enumerate((("Coast", coast), ("Variation", noise))):
        sources[name] = node(ue.MaterialExpressionTextureObjectParameter, -900, i*240,
                             parameter_name=name, texture=tex, sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_MASKS), ""
    sources["Clock"] = node(ue.MaterialExpressionTime, -900, 480), ""
    sources["Beach"] = node(ue.MaterialExpressionScalarParameter, -650, 400,
                            parameter_name="Beach", default_value=0.), ""
    for i in range(4):
        name = f"Wake{i}"
        param = node(ue.MaterialExpressionVectorParameter, -1100, 620+i*250,
                     parameter_name=name, default_value=ue.LinearColor(0,0,0,0))
        sources[name] = param, "RGBA"
    inputs = []
    for name in sources:
        pin = ue.CustomInput()
        pin.set_editor_property("input_name", name)
        inputs.append(pin)
    kind = ue.CustomMaterialOutputType
    outputs = []
    for name, fmt in (("WorldNormal", kind.CMOT_FLOAT3), ("Roughness", kind.CMOT_FLOAT1)):
        pin = ue.CustomOutput()
        pin.set_editor_property("output_name", name)
        pin.set_editor_property("output_type", fmt)
        outputs.append(pin)
    shader = FIELD + (ROOT/"Tools/porto_water.ush").read_text(encoding="utf-8-sig")
    expr = node(ue.MaterialExpressionCustom, -400, 0, inputs=inputs, additional_outputs=outputs,
                output_type=kind.CMOT_FLOAT3, code=shader)
    for name, (source, output) in sources.items():
        if not edit.connect_material_expressions(source, output, expr, name):
            raise RuntimeError(f"Missing water input {name}")
    prop = ue.MaterialProperty
    for name, target in (("return", prop.MP_BASE_COLOR), ("Roughness", prop.MP_ROUGHNESS),
                         ("WorldNormal", prop.MP_NORMAL)):
        if not edit.connect_material_property(expr, name, target):
            raise RuntimeError(f"Missing water output {name}")
    usage = ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES
    edit.set_base_material_usage(mat, usage, True)
    if not edit.has_material_usage(mat, usage):
        raise RuntimeError("Water material must support instanced static meshes")
    edit.recompile_material(mat)
    ue.log(f"PRYORS_WATER_ASSET compile {edit.get_statistics(mat)}")
    save(mat)
    ue.log("PRYORS_WATER_ASSET saved " + path)


if __name__ == "__main__":
    build()

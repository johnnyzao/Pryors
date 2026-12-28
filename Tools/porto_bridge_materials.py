"""Build metric Dock 07 surfaces in a rendering editor with -ExecutePythonScript."""
from pathlib import Path

import unreal as ue

SOURCE = Path(__file__).resolve().parents[1] / "Assets/Shared/Materials/Dock07"
TARGET = "/Game/Pryors/Environments/PortoBridge"
SURFACES = {
    "Road": ("road", 300),
    "Walk": ("sidewalk", 200),
    "Granite": ("stone", 80),
    "Iron": ("lamp", 100),
    "White": ("white", 100),
}
CHANNELS = {
    "basecolor": (ue.TextureCompressionSettings.TC_DEFAULT, ue.MaterialSamplerType.SAMPLERTYPE_COLOR),
    "dx": (ue.TextureCompressionSettings.TC_NORMALMAP, ue.MaterialSamplerType.SAMPLERTYPE_NORMAL),
    "orm": (ue.TextureCompressionSettings.TC_MASKS, ue.MaterialSamplerType.SAMPLERTYPE_MASKS),
}
assets = ue.EditorAssetLibrary
edit = ue.MaterialEditingLibrary
tools = ue.AssetToolsHelpers.get_asset_tools()

# Same face frame as import_town_surfaces. The shared normal is already DirectX.
FRAME = """
float3 N=normalize(Face);
float2 Side=float2(-N.y,N.x);
float3 T=dot(Side,Side)<.0001 ? float3(1,0,0) : float3(normalize(Side),0);
float3 B=cross(N,T);
"""


def texture(surface, channel):
    task = ue.AssetImportTask()
    task.filename = str(SOURCE / surface / f"{surface}_{channel}.png")
    task.destination_path = TARGET + "/Textures"
    task.automated = True
    task.replace_existing = True
    task.save = False
    tools.import_asset_tasks([task])
    if not task.imported_object_paths:
        raise RuntimeError(f"Failed to import {task.filename}")
    tex = assets.load_asset(task.imported_object_paths[0])
    tex.set_editor_property("compression_settings", CHANNELS[channel][0])
    tex.set_editor_property("srgb", channel == "basecolor")
    tex.set_editor_property("flip_green_channel", False)
    if not assets.save_loaded_asset(tex, only_if_is_dirty=False):
        raise RuntimeError(f"Failed to save {tex.get_path_name()}")
    return tex


def build(use, surface, size_cm):
    maps = {channel: texture(surface, channel) for channel in CHANNELS}
    name = "M_Bridge_" + use
    path = f"{TARGET}/{name}"
    if assets.does_asset_exist(path):
        mat = assets.load_asset(path)
        edit.delete_all_material_expressions(mat)
    else:
        mat = tools.create_asset(name, TARGET, ue.Material, ue.MaterialFactoryNew())

    def node(kind, x, y):
        return edit.create_material_expression(mat, kind, x, y)

    def link(source, pin, target, label):
        if not edit.connect_material_expressions(source, pin, target, label):
            raise RuntimeError(f"{name}: cannot connect {pin} to {label}")

    def custom(x, y, code, output, **inputs):
        expr = node(ue.MaterialExpressionCustom, x, y)
        pins = []
        for label in inputs:
            pin = ue.CustomInput()
            pin.set_editor_property("input_name", label)
            pins.append(pin)
        expr.set_editor_property("inputs", pins)
        expr.set_editor_property("output_type", output)
        expr.set_editor_property("code", code)
        for label, (source, pin) in inputs.items():
            link(source, pin, expr, label)
        return expr

    def sample(channel, coord, y):
        expr = node(ue.MaterialExpressionTextureSample, -800, y)
        expr.set_editor_property("texture", maps[channel])
        expr.set_editor_property("sampler_type", CHANNELS[channel][1])
        link(coord, "", expr, "UVs")
        return expr

    pos = (node(ue.MaterialExpressionWorldPosition, -1550, 0), "")
    face = (node(ue.MaterialExpressionVertexNormalWS, -1550, 180), "")
    two = ue.CustomMaterialOutputType.CMOT_FLOAT2
    three = ue.CustomMaterialOutputType.CMOT_FLOAT3
    uv = custom(-1200, 0, FRAME + f"return float2(dot(P,T),-dot(P,B))/{size_cm}.0;",
                two, P=pos, Face=face)
    colour = (sample("basecolor", uv, 0), "RGB")
    normal = sample("dx", uv, 260)
    orm = sample("orm", uv, 520)
    rough = (orm, "G")
    if use == "Iron":
        # Neutralise the blue-green lamp paint while keeping luminance detail.
        colour = (custom(-400, 0, """
float joint=abs(frac(P.y/600.0+.5)-.5)*600.0;
float wear=(1-smoothstep(0,14,joint))*smoothstep(.025,.075,C.g);
float grey=dot(C,float3(.2126,.7152,.0722));
return (min(.28,.025+grey*2.15)*(1+.22*wear)).xxx;
""", three, C=colour, P=pos), "")
        rough = (custom(-400, 610, "return clamp(.36+.68*R,.58,.88);",
                        ue.CustomMaterialOutputType.CMOT_FLOAT1, R=rough), "")
    elif use == "Walk":
        colour = (custom(-400, 0, "return lerp(C,dot(C,float3(.2126,.7152,.0722)).xxx,.68)*1.15;",
                         three, C=colour), "")
    elif use == "Road":
        # Break up the repeated asphalt crack across both long decks.
        second = custom(-1100, -300, "return UV.yx*0.737+float2(.37,.13);", two, UV=(uv, ""))
        detail = sample("basecolor", second, -300)
        tracks = custom(-750, -550, """
float lane=P.z>2000 ? 560.0 : 400.0;
float drift=9*sin(P.y*.0011)+6*sin(P.y*.0031);
float track=abs(abs(abs(P.x+drift)-lane)-78.0);
return (1-smoothstep(5,32,track))*saturate(Face.z);
""", ue.CustomMaterialOutputType.CMOT_FLOAT1, P=pos, Face=face)
        colour = (custom(-400, 0, "return min(.38,lerp(C,D,.36)*1.65+.018)*(1-.13*Wear);",
                         three, C=colour, D=(detail, "RGB"), Wear=(tracks, "")), "")
        rough = (custom(-400, 610, "return max(.62,R-.055*Wear);",
                        ue.CustomMaterialOutputType.CMOT_FLOAT1, R=rough, Wear=(tracks, "")), "")
    elif use == "Granite":
        # Splash zone above the river, below the first deck and its kerbs.
        damp = custom(-750, 840, "return 1.0-smoothstep(8.0,95.0,P.z+32.0*(C.g-.35));",
                      ue.CustomMaterialOutputType.CMOT_FLOAT1, P=pos, C=colour)
        colour = (custom(-400, 0, """
float2 stone=float2(P.x+P.y,P.z)/80.0;
float row=floor(stone.y);
float seam=abs(frac(stone.x+row*.5+.5)-.5);
float drip=(1-smoothstep(.008,.08,seam))*frac(stone.y)*saturate(1-abs(Face.z));
return C*(1.0-.33*Wet-.16*drip);
""", three, C=colour, Wet=(damp, ""), P=pos, Face=face), "")
        rough = (custom(-400, 610, "return R*(1.0-.24*Wet);", ue.CustomMaterialOutputType.CMOT_FLOAT1,
                        R=rough, Wet=(damp, "")), "")
    bent = custom(-400, 260, FRAME + "return normalize(T*D.x-B*D.y+N*D.z);",
                  three, Face=face, D=(normal, "RGB"))
    mat.set_editor_property("tangent_space_normal", False)
    prop = ue.MaterialProperty
    for target, (source, pin) in {
        prop.MP_BASE_COLOR: colour, prop.MP_NORMAL: (bent, ""),
        prop.MP_AMBIENT_OCCLUSION: (orm, "R"), prop.MP_ROUGHNESS: rough,
        prop.MP_METALLIC: (orm, "B"),
    }.items():
        if not edit.connect_material_property(source, pin, target):
            raise RuntimeError(f"{name}: cannot connect {target}")
    edit.set_material_usage(mat, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(mat)
    if not assets.save_loaded_asset(mat, only_if_is_dirty=False):
        raise RuntimeError(f"Failed to save {path}")
    ue.log(f"PORTO_BRIDGE {name} {surface} {size_cm} cm")


def main():
    for use, (surface, size) in SURFACES.items():
        build(use, surface, size)
    ue.log("PORTO_BRIDGE materials ready")


if __name__ == "__main__":
    main()

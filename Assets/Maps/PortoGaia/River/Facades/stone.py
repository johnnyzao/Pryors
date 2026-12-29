"""Metric stonework using the shared Dock 07 textures already in Content."""
import unreal as ue
from porto_bridge_materials import FRAME, CHANNELS

assets=ue.EditorAssetLibrary
edit=ue.MaterialEditingLibrary
tools=ue.AssetToolsHelpers.get_asset_tools()
TARGET='/Game/Pryors/Art/Town/PortoV3'
TEXTURES='/Game/Pryors/Environments/PortoBridge/Textures/stone_'

def build(save):
    size_cm=80
    name="M_PortoGranite"
    path=f"{TARGET}/{name}"
    if assets.does_asset_exist(path):
        return assets.load_asset(path)
    maps={key:assets.load_asset(TEXTURES+key) for key in CHANNELS}
    assert all(maps.values())
    mat=tools.create_asset(name,TARGET,ue.Material,ue.MaterialFactoryNew())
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

    colour=(custom(-400,0,FRAME+"""
float2 p=float2(dot(P,T),dot(P,B));
float row=floor(p.y/36.0);
float2 cell=float2(p.x/78.0+row*0.5,p.y/36.0);
float2 edge=abs(frac(cell+0.5)-0.5)*float2(78,36);
float width=max(fwidth(p.x),fwidth(p.y));
float joint=(1-smoothstep(0.18,0.65+width,min(edge.x,edge.y)))*saturate(1-width/3.5);
float variation=frac(dot(floor(cell),float2(0.38197,0.72361)));
float3 stone=lerp(float3(0.29,0.278,0.255),C,0.42);
return stone*(0.91+0.15*variation-0.31*joint);
""",three,C=colour,P=pos,Face=face),"")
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

    if save:
        assert assets.save_loaded_asset(mat,only_if_is_dirty=False)
    return mat

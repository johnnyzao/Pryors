"""Rebuild Porto's intertidal sand and granite without importing textures or saving the level."""
import unreal as ue


GROUND = "/Game/Pryors/Environments/Ground"
SAMPLES = {
    "Grain": ("GroundEarth_BaseColor", ue.MaterialSamplerType.SAMPLERTYPE_COLOR),
    "Relief": ("GroundEarth_Normal", ue.MaterialSamplerType.SAMPLERTYPE_NORMAL),
    "Variation": ("GroundNoise", ue.MaterialSamplerType.SAMPLERTYPE_MASKS),
    "Grass": ("GroundTurf_BaseColor", ue.MaterialSamplerType.SAMPLERTYPE_COLOR),
    "Straw": ("GroundDry_BaseColor", ue.MaterialSamplerType.SAMPLERTYPE_COLOR),
    "Tufts": ("GroundTurf_Normal", ue.MaterialSamplerType.SAMPLERTYPE_NORMAL),
}
ROCK = {
    "Stone": ("Kerb_BaseColor", ue.MaterialSamplerType.SAMPLERTYPE_COLOR),
    "Relief": ("Kerb_Normal", ue.MaterialSamplerType.SAMPLERTYPE_NORMAL),
    "Packed": ("Kerb_ORM", ue.MaterialSamplerType.SAMPLERTYPE_MASKS),
    "Variation": SAMPLES["Variation"],
}

# Metres. The water cube in porto_river has its upper face at -5 cm.
SHADER = """
float3 metres = WSDemote(GetWorldPosition(Parameters)) * .01;
float2 uv = metres.xy / 1.15;
float2 broad = Texture2DSample(Variation, VariationSampler, metres.xy / 117.0).rg - .5;
float2 fine = Texture2DSample(Variation, VariationSampler, metres.xy / 19.7).rg - .5;
float level = metres.z + .05 + broad.x * .58 + fine.y * .12;
float wet = 1.0 - smoothstep(.45, .85, level);
float grains = Texture2DSample(Grain, GrainSampler, uv).g;
float fleck = Texture2DSample(Grain, GrainSampler, float2(-uv.y,uv.x) * .537).g;
float pigment = clamp(.74 + grains * .68 + fleck * .32, .76, 1.28);
float3 mineral = float3(.46,.376,.267) * (1.0 + .23*broad.y + .10*fine.x);
float3 n = UnpackNormalMap(Texture2DSample(Relief, ReliefSampler, uv));
float3 up = normalize(Parameters.TangentToWorld[2]);
float3 detail = float3(n.xy,0) * lerp(.46,.18,wet);
WorldNormal = normalize(up + detail - up * dot(detail,up));
Roughness = saturate(lerp(.91,.42,wet) + .09*fine.x - .10*(1-smoothstep(.03,.29,level)));
float3 sand = mineral * pigment * lerp(float3(1,1,1),float3(.43,.425,.405),wet);
// The windward bank and both paths use the same material as the beach.
float s = 700.0 * atan2(-metres.y, metres.x);
float2 centres = (s - float2(403,754)) / float2(66,148);
float2 lobes = exp(-centres*centres);
float dune = 6.0 + dot(lobes,float2(6.5,15.0)) + 3.2*sin(s*.048) + 11*broad.y + 3*fine.x;
float trail = min(abs(s-470),abs(s-657)) + 2.4*fine.y + 1.2*sin(level*.34);
float blades = Texture2DSample(Grass,GrassSampler,metres.xy/2.3).g;
float clumps = 2.4*(blades-.35) + .62*(grains-.38);
float cover = smoothstep(-3.2,4.2,level-dune+clumps) * smoothstep(2.6,6.6,trail+clumps);
cover *= smoothstep(2,5,level);
float3 turf = Texture2DSample(Grass,GrassSampler,metres.xy/2.3).rgb;
float3 straw = Texture2DSample(Straw,StrawSampler,metres.xy/2.7).rgb;
float3 slope = lerp(turf,straw,saturate(.58 + .55*broad.x + .26*fine.y + .2*grains));
float3 tn = UnpackNormalMap(Texture2DSample(Tufts,TuftsSampler,metres.xy/2.3));
WorldNormal = normalize(WorldNormal + cover*.48*float3(tn.xy,0));
Roughness = lerp(Roughness,.94,cover);
return lerp(sand,slope*(.92 + .28*broad.y + .12*fine.x),cover);
"""


REEF = """
float3 metres = WSDemote(GetWorldPosition(Parameters)) * .01;
float3 up = normalize(Parameters.TangentToWorld[2]);
float3 w = up * up;
w *= w;
w /= max(w.x + w.y + w.z, .0001);
float3 p = metres / 1.65;
float3 stone = Texture2DSample(Stone, StoneSampler, p.yz).rgb * w.x
             + Texture2DSample(Stone, StoneSampler, p.zx).rgb * w.y
             + Texture2DSample(Stone, StoneSampler, p.xy).rgb * w.z;
float2 orm = Texture2DSample(Packed, PackedSampler, p.yz).rg * w.x
           + Texture2DSample(Packed, PackedSampler, p.zx).rg * w.y
           + Texture2DSample(Packed, PackedSampler, p.xy).rg * w.z;
float2 a = UnpackNormalMap(Texture2DSample(Relief, ReliefSampler, p.yz)).xy;
float2 b = UnpackNormalMap(Texture2DSample(Relief, ReliefSampler, p.zx)).xy;
float2 c = UnpackNormalMap(Texture2DSample(Relief, ReliefSampler, p.xy)).xy;
float3 detail = float3(0,a.x,a.y)*w.x + float3(b.y,0,b.x)*w.y + float3(c.x,c.y,0)*w.z;
WorldNormal = normalize(up + detail - up * dot(detail,up));
float2 mottling = Texture2DSample(Variation, VariationSampler, (metres.xy + metres.z*.47) / 85.0).rg - .5;
float wet = 1.0 - smoothstep(.45,1.08,metres.z+.05 + mottling.x*.52);
Roughness = clamp(orm.g - .38*wet + .12*mottling.y,.27,.94);
float granite = dot(stone,float3(.21,.72,.07)) * (.44 + .24*mottling.y);
return float3(.97,.99,1) * granite * lerp(.62,1,orm.r) * (1-.50*wet);
"""


def build(material_name, samples, shader):
    assets = ue.EditorAssetLibrary
    edit = ue.MaterialEditingLibrary
    textures = {}
    for label, (suffix, sampler) in samples.items():
        texture = assets.load_asset(f"{GROUND}/T_{suffix}")
        if not texture:
            raise RuntimeError(f"Missing ground texture {suffix}")
        textures[label] = (texture, sampler)
    path = f"{GROUND}/{material_name}"
    if assets.does_asset_exist(path):
        mat = assets.load_asset(path)
        edit.delete_all_material_expressions(mat)
    else:
        mat = ue.AssetToolsHelpers.get_asset_tools().create_asset(
            material_name, GROUND, ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property("tangent_space_normal", False)
    expr = edit.create_material_expression(mat, ue.MaterialExpressionCustom, -400, 0)
    inputs = []
    for label in textures:
        pin = ue.CustomInput()
        pin.set_editor_property("input_name", label)
        inputs.append(pin)
    formats = ue.CustomMaterialOutputType
    outputs = []
    for name, kind in (("WorldNormal", formats.CMOT_FLOAT3), ("Roughness", formats.CMOT_FLOAT1)):
        pin = ue.CustomOutput()
        pin.set_editor_property("output_name", name)
        pin.set_editor_property("output_type", kind)
        outputs.append(pin)
    expr.set_editor_property("inputs", inputs)
    expr.set_editor_property("additional_outputs", outputs)
    expr.set_editor_property("output_type", formats.CMOT_FLOAT3)
    expr.set_editor_property("code", shader)
    for index, (label, (texture, sampler)) in enumerate(textures.items()):
        node = edit.create_material_expression(mat, ue.MaterialExpressionTextureObjectParameter, -850, index * 240)
        node.set_editor_property("parameter_name", label)
        node.set_editor_property("texture", texture)
        node.set_editor_property("sampler_type", sampler)
        if not edit.connect_material_expressions(node, "", expr, label):
            raise RuntimeError(f"Cannot bind sand texture {label}")
    prop = ue.MaterialProperty
    for pin, target in (("return", prop.MP_BASE_COLOR), ("Roughness", prop.MP_ROUGHNESS),
                        ("WorldNormal", prop.MP_NORMAL)):
        if not edit.connect_material_property(expr, pin, target):
            raise RuntimeError(f"Cannot bind sand output {pin}")
    edit.set_material_usage(mat, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    if "-nullrhi" not in ue.SystemLibrary.get_command_line().lower():
        edit.recompile_material(mat)
    import time
    deadline = time.monotonic()+600
    while not assets.save_loaded_asset(mat, False):
        if time.monotonic() >= deadline:
            raise RuntimeError(f"Cannot save {path}")
        time.sleep(10)
    ue.log(f"PORTO_SAND saved {path}")


if __name__ == "__main__":
    rebuild = "-rebuildportosand" in ue.SystemLibrary.get_command_line().lower()
    for surface, maps, code in (("M_Ground_Sand", SAMPLES, SHADER),
                                ("M_Ground_Reef", ROCK, REEF)):
        if surface == "M_Ground_Reef" and "-sandonly" in ue.SystemLibrary.get_command_line().lower():
            continue
        if not rebuild and ue.EditorAssetLibrary.does_asset_exist(f"{GROUND}/{surface}"):
            ue.log(f"PORTO_SAND kept {surface}")
        else:
            build(surface, maps, code)

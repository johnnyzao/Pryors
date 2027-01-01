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


def build(material_name, samples, shader, destination=GROUND, coast=False):
    assets = ue.EditorAssetLibrary
    edit = ue.MaterialEditingLibrary
    textures = {}
    for label, (suffix, sampler) in samples.items():
        texture = assets.load_asset(suffix if suffix.startswith("/") else f"{GROUND}/T_{suffix}")
        if not texture:
            raise RuntimeError(f"Missing ground texture {suffix}")
        textures[label] = (texture, sampler)
    path = f"{destination}/{material_name}"
    if assets.does_asset_exist(path):
        mat = assets.load_asset(path)
        edit.delete_all_material_expressions(mat)
    else:
        mat = ue.AssetToolsHelpers.get_asset_tools().create_asset(
            material_name, destination, ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property("tangent_space_normal", False)
    expr = edit.create_material_expression(mat, ue.MaterialExpressionCustom, -400, 0)
    inputs = []
    for label in list(textures)+(["Bank"] if coast else []):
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
    if coast:
        coord = edit.create_material_expression(mat, ue.MaterialExpressionTextureCoordinate, -750, -300)
        if not edit.connect_material_expressions(coord, "", expr, "Bank"):
            raise RuntimeError("Missing coast coordinates")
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


def weathered(destination):
    root='/Game/Pryors/Environments/Pharmacy/granite_'
    maps=dict(Stone=(root+'basecolor',SAMPLES['Grain'][1]), Relief=(root+'normal',SAMPLES['Relief'][1]),
              Variation=SAMPLES['Variation'],Grain=SAMPLES['Grain'])
    shader=REEF.split('float2 orm')[0].replace('1.65','1.23')+'float2 a ='+REEF.split('float2 a =')[1].split('WorldNormal =')[0]+"""
float2 uv = metres.xy + float2(.63,-.83)*metres.z;
float2 wash = Texture2DSample(Variation,VariationSampler,uv/14.3).rg-.5;
float2 chip = Texture2DSample(Variation,VariationSampler,uv/2.63).rg-.5;
float wet = 1-smoothstep(.18,.92,metres.z+.43*wash.g+.14*chip.g);
float gap = Bank.x+.34*wash.r+.13*chip.g;
float apron = 1-smoothstep(-.05,.17,gap);
float3 sand = Texture2DSample(Grain,GrainSampler,uv/2.2).rgb;
float value = dot(stone,float3(.26,.64,.10));
float3 granite = float3(1.09,1,.89)*(.047+.37*value)*Bank.y;
granite *= clamp(.95+.62*wash.g+.52*chip.r+.26*wash.r,.54,1.34);
WorldNormal = normalize(up + (1.3-.76*apron)*(detail-up*dot(detail,up)));
Roughness = clamp(.84+.15*chip.r-.43*wet,.32,.94);
return lerp(granite, float3(.51,.39,.24)*(.52+1.6*sand.r),apron)*(1-.49*wet);
"""
    build('M_WeatheredStone',maps,shader,destination,True)



# The unjoined survey has no encoded windward apron.
BASE_DUNE = r"""float2 stoneUV = metres.xy / float2(1.667,1.386);
float3 cobble = Texture2DSample(Paving,PavingSampler,stoneUV).rgb;
float3 packed = Texture2DSample(Joint,JointSampler,stoneUV).rgb;
float3 stoneN = UnpackNormalMap(Texture2DSample(PavingN,PavingNSampler,stoneUV));
float3 turf = Texture2DSample(Grass,GrassSampler,metres.xy/2.3).rgb;
float3 straw = Texture2DSample(Straw,StrawSampler,metres.xy/2.7).rgb;
float3 tn = UnpackNormalMap(Texture2DSample(Tufts,TuftsSampler,metres.xy/2.3));
float2 patch = Texture2DSample(Variation,VariationSampler,(metres.xy+4*broad)/51.7).rg-.5;
float2 tuft = Texture2DSample(Variation,VariationSampler,(metres.yx+fine)/7.6).rg-.5;
float3 dry = lerp(turf,straw,.79+.13*broad.x)*(.95+.11*broad.y+.1*fine.x);
float scatter = 15*patch.r+9*fine.y+5*tuft.g+2.7*(turf.g-.32);
float cover = smoothstep(-3.6,4.6,Bank.y+scatter)*smoothstep(1.7,5.1,level);
float grit = .85*(grains-.38)+2*tuft.r;
float drift = smoothstep(-3.2,3.8,Bank.x+6*broad.x+5*patch.g+3*fine.y+grit+1.6*(1-packed.r));
float edge = smoothstep(-6,-1,Bank.x)*(1-smoothstep(1.5,6,Bank.x));
float seam = saturate((1-packed.r)*2.4+.9*length(stoneN.xy)-.25);
float chip = smoothstep(.16,.33,tuft.x+.54*fine.y+grit*.12);
float wear = edge*saturate(chip+.68*seam);
drift = max(drift,wear);
cover=max(cover,edge*seam*smoothstep(-.12,.22,tuft.y+patch.x+.32*fine.x));
WorldNormal=normalize(lerp(normalize(up+float3(stoneN.xy,0)),normalize(WorldNormal+cover*.54*float3(tn.xy,0)),drift));
Roughness=lerp(packed.g,lerp(Roughness,.94,cover),drift);
return lerp(cobble*(.96+.12*broad.y),lerp(sand,dry,cover),drift);
"""


def dunes(destination, refresh=False):
    from pathlib import Path
    if refresh or not ue.EditorAssetLibrary.does_asset_exist(destination+'/M_WeatheredStone'):
        weathered(destination)
    if not refresh and ue.EditorAssetLibrary.does_asset_exist(destination+'/M_Dune'):
        return
    maps=dict(SAMPLES, Paving=('GroundSetts_BaseColor',SAMPLES['Grain'][1]),
              Joint=('GroundSetts_ORM',SAMPLES['Variation'][1]), PavingN=('GroundSetts_Normal',SAMPLES['Relief'][1]))
    if destination == "/Game/Pryors/Art/PortoEdge/joined08":
        shader=Path(__file__).with_name('porto_outer.ush').read_text(encoding='utf-8')
    else:
        shader=SHADER.split('// The windward')[0].replace('float wet = 1.0 - smoothstep(.45, .85, level);','''float tide = saturate(.47+1.6*broad.x+.8*broad.y+.42*sin(metres.x*.041+metres.y*.026)+.33*fine.y);
    float wet = 1.0-smoothstep(.04+.29*tide,.38+1.13*tide,level+.23*fine.x);''')+BASE_DUNE
    build('M_Dune',maps,shader,destination,True)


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

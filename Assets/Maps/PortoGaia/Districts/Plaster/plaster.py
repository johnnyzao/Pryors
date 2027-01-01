"""Private finishes for Porto's closed scenery shells, after Districts/Blocks.

The city installer owns the level. The shader keeps one draw section per batch.
Only the seven new material packages are saved here, never a shared map or mesh.
"""
from collections import Counter


ROOT = "/Game/Pryors/Art/Town/PortoV3/Plaster"
TOWN = "/Game/Pryors/Art/Town/"
WATCH = "/Game/Pryors/Environments/Interiors/Watchmaker/T_Watchmaker_wall_"
MASTER = ROOT + "/M_PortoLime01"
WALLS = ("ivory", "sand", "salmon", "oat", "pearl")
ROOF = "terracotta"
ORIGINAL = {k: TOWN + "MI_Town_Wall_" + k for k in WALLS}
ORIGINAL[ROOF] = TOWN + "MI_Town_Roof_terracotta"
FINISH = {k: ROOT + "/MI_PortoLime01_" + k for k in ORIGINAL}
CHANNELS = ("BaseColor", "Normal", "ORM")
# The Watchmaker importer already flips the Dock 07 OpenGL normal on import.
# The Town tile map is authored directly in DirectX. Both sample identically.
WALL_MAPS = (WATCH+"basecolor", WATCH+"normal", WATCH+"orm")
ROOF_MAPS = tuple(TOWN + "T_Town_RoofTile_" + c for c in CHANNELS)
WASH = TOWN + "T_Town_Plaster_BaseColor"

# Same face frame and down-slope positive V as the original Town renderer.
# Absolute coordinates in centimetres keep map density independent of the
# non-uniform width, height and roof pitch of every instanced cube.
FRAME = """
float3 N=normalize(Face);
float2 side=float2(-N.y,N.x);
float3 T=dot(side,side)<.0001 ? float3(1,0,0) : float3(normalize(side),0);
float3 B=cross(N,T);
"""
COLOUR = """
float light=dot(Pigment,float3(.2126,.7152,.0722));
float tide=clamp(2.55*(Wash-.50),-.13,.12);
float grain=light-.395;
float pores=smoothstep(.038,.093,-grain);
float lime=clamp(.967+3.55*grain+tide-.085*pores,.53,1.19);
float fired=clamp(.963+2.18*(light-.5)+.72*tide-.11*(1.-Cavity),.31,1.43);
float rise = Grade.x - 4.*Grade.y*(1.-Grade.y)*Grade.z;
float damp = 1.-smoothstep(.015,.84,rise-1.6*tide-.43*grain);
return saturate(Tint*lerp(lime*(1.-.29*damp),fired,Clay));
"""
NORMAL = FRAME + """
float power=lerp(1.47,1.,Clay);
return normalize(N*Detail.z+power*(T*Detail.x-B*Detail.y));
"""
ROUGH = """
float lime=.837+.58*(R-.91)-.55*(Pigment.g-.39)-.42*(Wash-.5);
return clamp(lerp(lime,R,Clay),.60,.97);
"""


def _path(asset):
    return asset.get_path_name().split(".")[0] if asset else ""


def _load(ue, path):
    item = ue.EditorAssetLibrary.load_asset(path)
    if _path(item) != path:
        raise RuntimeError(f"Missing Porto surface input {path}")
    return item


def _grade_shader():
    """Interpolate heights along each cellar face. All other shells return dry."""
    import json
    from math import cos, sin, atan2
    from pathlib import Path
    river = Path(__file__).resolve().parents[2] / "River"
    lots = json.loads((river / "layout.json").read_bytes())["buildings"]
    data = json.loads((river / "Facades/cellar-grade.json").read_bytes())
    lines = ["float2 xy = Center.xy * .01;", "float3 p = Point.xyz * .01;"]
    for index, row in data.items():
        a, b, c = lots[int(index)]["p"][:3]
        x, y = [(l+r)/2 for l, r in zip(a, c)]
        theta = atan2(b[1]-a[1], b[0]-a[0])
        z0, z1, z2, z3 = row["corners"]
        d0, d1, d2, d3 = row["curve"]
        lines.append(f"""
if (all(abs(xy - float2({x:.4f},{y:.4f})) < .03)) {{
    float2 axis = float2({cos(theta):.8f},{sin(theta):.8f});
    float2 delta = p.xy - xy;
    float2 across = float2(-axis.y,axis.x);
    float2 uv = step(0.,float2(dot(delta,axis), dot(delta,across)));
    float ground = lerp(lerp({z0},{z1},uv.x),lerp({z3},{z2},uv.x),uv.y);
    bool front = abs(dot(Face.xy,across)) > .5;
    float bow = front ? lerp({d0},{d2},uv.y) : lerp({d3},{d1},uv.x);
    return float3(p.z-ground,front ? uv.x : uv.y,bow);
}}""")
    return "\n".join(lines + ["return float3(10.,0.,0.);"])



def _master(ue, textures, existing=None):
    edit = ue.MaterialEditingLibrary
    tools = ue.AssetToolsHelpers.get_asset_tools()
    if existing:
        assert _path(existing) == MASTER
        mat = existing
        edit.delete_all_material_expressions(mat)
    else:
        mat = tools.create_asset(MASTER.split("/")[-1], ROOT, ue.Material, ue.MaterialFactoryNew())
    assert mat, MASTER

    def node(kind, x, y, **settings):
        n = edit.create_material_expression(mat, kind, x, y)
        for key, value in settings.items():
            n.set_editor_property(key, value)
        return n

    def connect(source, to, target):
        if not edit.connect_material_expressions(*source, to, target):
            raise RuntimeError(f"Porto material input {target}")

    def code(x, y, dims, shader, **inputs):
        pins = []
        for name in inputs:
            p = ue.CustomInput()
            p.set_editor_property("input_name", name)
            pins.append(p)
        n = node(ue.MaterialExpressionCustom, x, y, inputs=pins, output_type=dims, code=shader)
        for name, source in inputs.items():
            connect(source, n, name)
        return n, ""

    dim = ue.CustomMaterialOutputType
    pos = node(ue.MaterialExpressionWorldPosition, -1760, 0), ""
    face = node(ue.MaterialExpressionVertexNormalWS, -1760, 180), ""
    # Resolve the shell at the vertices only. Interpolate height and curvature
    # across each side and reuse the two existing samples for an uneven edge.
    space = ue.MaterialPositionTransformSource
    origin = node(ue.MaterialExpressionTransformPosition, -1720, -480,
                  transform_source_type=space.TRANSFORMPOSSOURCE_INSTANCE,
                  transform_type=space.TRANSFORMPOSSOURCE_WORLD)
    zero = node(ue.MaterialExpressionConstant3Vector, -2000, -480, constant=ue.LinearColor(0,0,0,0))
    connect((zero, ""), origin, "")
    grade = code(-1420, -480, dim.CMOT_FLOAT3, _grade_shader(), Center=(origin, ""), Point=pos, Face=face)
    interpolator = node(ue.MaterialExpressionVertexInterpolator, -1160, -480)
    connect(grade, interpolator, "")
    size = node(ue.MaterialExpressionScalarParameter, -1760, 340,
                parameter_name="Size", default_value=300.), ""
    clay = node(ue.MaterialExpressionScalarParameter, -900, -380,
                parameter_name="Clay", default_value=0.), ""
    tint = node(ue.MaterialExpressionVectorParameter, -900, -560,
                parameter_name="Tint", default_value=ue.LinearColor(.7,.57,.45,1.)), ""
    metric = code(-1480, 0, dim.CMOT_FLOAT2,
                  FRAME + "return float2(dot(P,T),-dot(P,B));", P=pos, Face=face)
    uv = code(-1190, 0, dim.CMOT_FLOAT2, "return Span/Size;", Span=metric, Size=size)
    # One low frequency, vertically stretched wash, independent of the grain.
    # No world-height threshold. Hillside elevations must never acquire a band.
    wash_uv = code(-1190, 860, dim.CMOT_FLOAT2,
                   "return Span/float2(571.,913.)+float2(.21,.57);", Span=metric)
    sampler = ue.MaterialSamplerType
    types = (sampler.SAMPLERTYPE_COLOR, sampler.SAMPLERTYPE_NORMAL, sampler.SAMPLERTYPE_MASKS)
    samples = []
    for i, key in enumerate(CHANNELS):
        n = node(ue.MaterialExpressionTextureSampleParameter2D, -900, 260*i,
                 parameter_name=key, texture=textures[WALL_MAPS[i]], sampler_type=types[i])
        connect(uv, n, "UVs")
        samples.append(n)
    base, normal, mask = samples
    # The wash contains fine vertical drip marks that repeat on long walls.
    # Filter those out while retaining the original grain and roof sampling.
    source = node(ue.MaterialExpressionTextureObject, -1160, 1100,
                  texture=textures[WASH], sampler_type=types[0])
    wash = code(-900, 860, dim.CMOT_FLOAT1,
                "return Texture2DSampleBias(Lime,LimeSampler,Coord,3.25*(1.-Clay)).r;",
                Lime=(source, ""), Coord=wash_uv, Clay=clay)
    prop = ue.MaterialProperty
    common = dict(Pigment=(base, "RGB"), Wash=wash, Clay=clay)
    outputs = {
        prop.MP_BASE_COLOR: code(-410, 0, dim.CMOT_FLOAT3, COLOUR,
                                 Tint=tint, Grade=(interpolator, ""), Cavity=(mask, "R"), **common),
        prop.MP_NORMAL: code(-410, 270, dim.CMOT_FLOAT3, NORMAL,
                             Face=face, Detail=(normal, "RGB"), Clay=clay),
        prop.MP_ROUGHNESS: code(-410, 540, dim.CMOT_FLOAT1, ROUGH, R=(mask, "G"), **common),
        prop.MP_AMBIENT_OCCLUSION: (mask, "R"),
        prop.MP_METALLIC: (mask, "B"),
    }
    mat.set_editor_property("tangent_space_normal", False)
    for channel, source in outputs.items():
        if not edit.connect_material_property(*source, channel):
            raise RuntimeError(f"Porto material output {channel}")
    edit.set_material_usage(mat, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    if "-nullrhi" not in ue.SystemLibrary.get_command_line().lower():
        edit.recompile_material(mat)
    assert ue.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def build(ue):
    """Create one private master and six instances without importing textures."""
    assets, edit = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
    textures = {p: _load(ue, p) for p in (*WALL_MAPS, *ROOF_MAPS, WASH)}
    original = {k: _load(ue, v) for k, v in ORIGINAL.items()}
    made = []
    if assets.does_asset_exist(MASTER):
        master = _load(ue, MASTER)
    else:
        master = _master(ue, textures)
        made.append(MASTER)
    for key, path in FINISH.items():
        if assets.does_asset_exist(path):
            assert _load(ue, path).get_editor_property("parent") == master, path
            continue
        roof = key == ROOF
        item = ue.AssetToolsHelpers.get_asset_tools().create_asset(
            path.split("/")[-1], ROOT, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
        assert item, path
        edit.set_material_instance_parent(item, master)
        for channel, tex in zip(CHANNELS, ROOF_MAPS if roof else WALL_MAPS):
            edit.set_material_instance_texture_parameter_value(item, channel, textures[tex])
        edit.set_material_instance_scalar_parameter_value(item, "Size", 200. if roof else 300.)
        edit.set_material_instance_scalar_parameter_value(item, "Clay", float(roof))
        value = edit.get_material_instance_vector_parameter_value(original[key], "Tint")
        edit.set_material_instance_vector_parameter_value(item, "Tint", value)
        edit.update_material_instance(item)
        assert assets.save_loaded_asset(item, only_if_is_dirty=False), path
        made.append(path)
    return dict(created=made, materials=list(FINISH.values()), shared_textures=len(textures))


def _groups(ue):
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    for actor in actors.get_all_level_actors():
        if not isinstance(actor, ue.PryorsScenery) or not actor.actor_has_tag("FozWorld"):
            continue
        fields = actor.get_actor_label().split()
        if len(fields) != 4 or fields[0] != "Porto" or fields[1] not in FINISH:
            continue
        key = fields[1]
        c = actor.get_editor_property("pieces")
        if (not c.is_query_collision_enabled() or not c.get_instance_count()
                or _path(c.get_editor_property("static_mesh")) != "/Engine/BasicShapes/Cube"):
            continue
        # Access kerbs also use the pearl label. Only replace exact Town
        # materials, leaving custom fronts, trim, stone and road batches alone.
        current = _path(c.get_material(0))
        if current in (ORIGINAL[key], FINISH[key]):
            yield actor, c, key, current


def place(ue):
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name() == "PortoGaia"
    if not all(ue.EditorAssetLibrary.does_asset_exist(p) for p in FINISH.values()):
        build(ue)
    materials = {k: _load(ue, p) for k,p in FINISH.items()}
    changed = 0
    for actor, c, key, current in _groups(ue):
        if current == ORIGINAL[key]:
            actor.modify()
            c.modify()
            c.set_material(0, materials[key])
            assert c.get_material(0) == materials[key]
            changed += 1
    return dict(changed=changed, **verify(world))


def verify(world):
    """Read back existing batches, including the long, low frontage of lot 401."""
    import unreal as ue
    assert world.get_name() == "PortoGaia"
    counts, banks = Counter(), Counter()
    groups = lot401 = 0
    for actor, c, key, current in _groups(ue):
        assert current == FINISH[key], actor.get_actor_label()
        assert _path(c.get_material(0).get_editor_property("parent")) == MASTER
        groups += 1
        counts[key] += c.get_instance_count()
        for j in range(c.get_instance_count()):
            pose = c.get_instance_transform(j, world_space=True)
            p = pose.translation
            if key == ROOF:
                assert abs(pose.scale3d.z-.24) < .02
            else:
                assert pose.scale3d.z > 1., actor.get_actor_label()
                banks["Porto" if p.y < 0 else "Gaia"] += 1
                if abs(p.x-4643.7) < 2 and abs(p.y-30785.75) < 2:
                    assert key == "sand"
                    lot401 += 1
    houses = sum(banks.values())
    assert len(banks) == 2 and set(counts) == set(FINISH) and lot401 == 1, (banks, counts, lot401)
    assert counts[ROOF] == 2*houses, counts
    return dict(groups=groups, houses=houses, by_bank=dict(banks), materials=dict(counts),
                lot401=lot401, wall_cm=300, roof_cm=200, texture_reads=4)

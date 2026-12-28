"""Rebuild only the Pipas yard surface with Unreal's Python commandlet."""
import unreal as u

assets, edit = u.EditorAssetLibrary, u.MaterialEditingLibrary
ground = '/Game/Pryors/Environments/Ground/'
target = '/Game/Pryors/Environments/Pipas/M_Pipas_Apron'
base = assets.load_asset(ground + 'M_Ground_Pad')
material = assets.load_asset(target) if assets.does_asset_exist(target) else assets.duplicate_asset(
    ground + 'M_Ground_Pad', target)


def surface(asset):
    node = edit.get_material_property_input_node(asset, u.MaterialProperty.MP_BASE_COLOR)
    assert isinstance(node, u.MaterialExpressionCustom)
    return node


# Use the very same world projection, turf variation and normals on either
# side of the join. Keep the centre at the original road grain scale.
body = surface(material)
field, end, _ = surface(base).get_editor_property('code').partition('return Own;')
assert end
inputs = list(body.get_editor_property('inputs'))
for name, kind in [('Normal', u.MaterialSamplerType.SAMPLERTYPE_NORMAL),
                   ('ORM', u.MaterialSamplerType.SAMPLERTYPE_MASKS)]:
    key = 'Earth' + name
    if any(str(i.get_editor_property('input_name')) == key for i in inputs):
        continue
    pin = u.CustomInput()
    pin.set_editor_property('input_name', key)
    inputs.append(pin)
    body.set_editor_property('inputs', inputs)
    tex = edit.create_material_expression(material, u.MaterialExpressionTextureObjectParameter, -900, len(inputs)*200)
    tex.set_editor_property('parameter_name', key)
    tex.set_editor_property('texture', assets.load_asset(ground + 'T_GroundEarth_' + name))
    tex.set_editor_property('sampler_type', kind)
    assert edit.connect_material_expressions(tex, '', body, key)
    inputs = list(body.get_editor_property('inputs'))

# Project both Miradouro centre lines in plan metres. The minimum distance
# to adjacent segments is continuous even at the turns and across mesh edges.
roads = [
    [(1.5, 1), (1.5, -32), (-1, -46), (-8, -62), (-19, -80), (-32, -98)],
    [(31.5, 56), (32, 66), (35, 76), (39, 87), (45, 99), (55, 113),
     (70, 128), (88, 140), (108, 150), (130, 160), (152, 174), (168, 194)],
]
route = 'float roadSq = 1e6; float2 delta, axis;\n'
for line in roads:
    for (x, y), (a, b) in zip(line, line[1:]):
        route += f"""
        delta = World.yx - float2({x},{y});
        axis = float2({a-x},{b-y});
        delta -= axis * saturate(dot(delta,axis)/dot(axis,axis));
        roadSq = min(roadSq,dot(delta,delta));
        """

body.set_editor_property('code', field + route + '''
// Plan metres. The inside of the rounded verge is positive.
float2 p = World.yx - float2(8,28);
float2 margin = float2(27,31) - abs(p);
float radius = p.x < 0 ? (p.y < 0 ? 10 : 13) : (p.y < 0 ? 14 : 6);
float2 d = radius - margin;
float inside = radius - length(max(d,0)) - min(max(d.x,d.y),0);
float wear = 1.8*(F(World*.19)-.5) + 1.1*(N1(World*.48)-.5);
float fringe = .66*(F(World*1.6)-.5) + .32*(N1(World*12)-.5);
float inset = 1.85 + wear + .65*sin(p.x*.31+p.y*.23);
float edge = smoothstep(-.46,.46,inside-max(.84,inset)+fringe);
edge *= smoothstep(0,.42,min(margin.x,margin.y));
float flare = smoothstep(0,4,margin.y);
float width = 3.15 + .85*flare + fringe + .14*wear;
edge = max(edge,1-smoothstep(width-.44,width+.44,sqrt(roadSq)));
float2 uv = World/float2(4.37,4.385);
float3 earth = Texture2DSample(Soil,SoilSampler,uv).rgb*(.80+.40*(.6*F(World*.13)+.4*F(World*.031+9)));
float3 soilN = UnpackNormalMap(Texture2DSample(EarthNormal,EarthNormalSampler,uv));
float3 maps = Texture2DSample(EarthORM,EarthORMSampler,uv).rgb;
WorldN = normalize(lerp(WorldN,FG::Turn(Parameters,uv,soilN),edge));
Rough = lerp(Rough,maps.g,edge);
Shade = lerp(Shade,maps.r,edge);
return lerp(Own,earth,edge);
''')
edit.recompile_material(material)
assert assets.save_loaded_asset(material, False)
u.log('PIPAS_APRON PASS')

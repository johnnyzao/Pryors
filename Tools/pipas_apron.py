"""Rebuild the Pipas hill ground and the viewing-angle mask of its distant cards."""
import unreal as u

assets, edit = u.EditorAssetLibrary, u.MaterialEditingLibrary
ground = '/Game/Pryors/Environments/Ground/'
original = '/Game/Pryors/Environments/Pipas/M_Pipas_Apron'
target = '/Game/Pryors/Environments/Pipas/Hill/M_Pipas_Hill'
base = assets.load_asset(ground + 'M_Ground_Pad')
material = assets.load_asset(target) if assets.does_asset_exist(target) else assets.duplicate_asset(
    original, target)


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
route = '''
// Outside all road and yard bounds the field already supplies all outputs.
[branch] if (World.x < -105 || World.x > 201 || World.y < -39 || World.y > 175)
    return Own;
float roadSq = 1e6;
float2 delta, axis;
'''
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
[branch] if (World.y > 12 && World.y < 72 && World.x > -23 && World.x < 9)
{
// The approved south-east apron has a 3.8 m corner and meets the first flight.
float2 corner = abs(p)-float2(23.2,27.2);
float apron = 3.8-length(max(corner,0))-min(max(corner.x,corner.y),0);
float joinWeight = smoothstep(12,21,World.y)*(1-smoothstep(3,9,World.x));
float hillEdge = lerp(-2.,apron-.53*sin(World.y*.35+World.x*.28)-.28*cos(World.x*.63-World.y*.49),joinWeight);
delta = World.yx - float2(26.0000000,-3.8000000);
axis = float2(23.9000000,0.0000000);
delta -= axis * saturate(dot(delta,axis)/dot(axis,axis));
hillEdge = max(hillEdge,1.8000000-length(delta));
delta = World.yx - float2(36.0000000,-9.1500000);
axis = float2(22.5000000,0.0000000);
delta -= axis * saturate(dot(delta,axis)/dot(axis,axis));
hillEdge = max(hillEdge,1.2000000-length(delta));
delta = World.yx - float2(59.3000000,-17.1000000);
axis = float2(-1.1000000,0.0000000);
delta -= axis * saturate(dot(delta,axis)/dot(axis,axis));
hillEdge = max(hillEdge,1.2000000-length(delta));
delta = World.yx - float2(58.2000000,-17.1000000);
axis = float2(0.0000000,-3.2500000);
delta -= axis * saturate(dot(delta,axis)/dot(axis,axis));
hillEdge = max(hillEdge,1.2000000-length(delta));
delta = World.yx - float2(58.2000000,-20.3500000);
axis = float2(-15.2000000,0.0000000);
delta -= axis * saturate(dot(delta,axis)/dot(axis,axis));
hillEdge = max(hillEdge,1.2000000-length(delta));
delta = World.yx - float2(43.0000000,-20.3500000);
axis = float2(-11.0000000,11.3500000);
delta -= axis * saturate(dot(delta,axis)/dot(axis,axis));
hillEdge = max(hillEdge,1.2000000-length(delta));
delta = abs(World.yx-float2(61.0,-9.15)) - float2(6.3,6.75);
hillEdge = max(hillEdge,2.7-length(max(delta,0))-min(max(delta.x,delta.y),0));
edge = max(edge,smoothstep(-.65,.65,hillEdge + fringe*.7));
}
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

# Reuse the atlas and all colour settings. Only the hill variant fades at
# grazing angles where the paper-thin profile of a tree becomes visible.
cards = '/Game/Pryors/Environments/Pipas/M_Pipas_Miradouro_Cards'
variant = '/Game/Pryors/Environments/Pipas/Hill/M_Pipas_HillCards'
mat = assets.load_asset(variant) if assets.does_asset_exist(variant) else assets.duplicate_asset(cards, variant)
mask = u.MaterialProperty.MP_OPACITY_MASK
fade = edit.get_material_property_input_node(mat, mask)
if not isinstance(fade, u.MaterialExpressionCustom):
    atlas = fade
    ray = edit.create_material_expression(mat, u.MaterialExpressionCameraVectorWS, -650, 310)
    fade = edit.create_material_expression(mat, u.MaterialExpressionCustom, -300, 240)
    pins = []
    for label in ('Cutout', 'Sight'):
        pin = u.CustomInput()
        pin.set_editor_property('input_name', label)
        pins.append(pin)
    fade.set_editor_property('inputs', pins)
    fade.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT1)
    assert edit.connect_material_expressions(atlas, 'A', fade, 'Cutout')
    assert edit.connect_material_expressions(ray, '', fade, 'Sight')
    assert edit.connect_material_property(fade, '', mask)
fade.set_editor_property('code', '''
float facing = abs(dot(Parameters.TangentToWorld[2],Sight));
return Cutout * smoothstep(.20,.36,facing) * (1.-smoothstep(.42,.64,abs(Sight.z)));
''')
edit.recompile_material(mat)
assert assets.save_loaded_asset(mat, False)
u.log('HILL_MATERIALS PASS')

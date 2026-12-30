"""Rebuilds M_FightRingFloor after import_prop.py: the sand takes the tone of the yard and its rim breaks up into the ground.
Run it the same way as import_prop.py. Ends with RING_FLOOR PASS."""
import unreal as u

lib, edit, P = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.MaterialProperty
D = '/Game/Pryors/Environments/Pipas/Ring/'
m = lib.load_asset(D + 'M_FightRingFloor')
edit.delete_all_material_expressions(m)
m.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED)
m.set_editor_property('opacity_mask_clip_value', .3333)


def node(kind, x, y, **v):
    n = edit.create_material_expression(m, getattr(u, 'MaterialExpression' + kind), x, y)
    for k, a in v.items(): n.set_editor_property(k, a)
    return n


def pin(name):
    p = u.CustomInput(); p.set_editor_property('input_name', name); return p


def end(n, out, prop): assert edit.connect_material_property(n, out, prop), prop
def join(a, out, b, pin): assert edit.connect_material_expressions(a, out, b, pin), pin


S = u.MaterialSamplerType
tex = {t: node('TextureSample', -900, i*300, texture=lib.load_asset(f'{D}T_FightRingFloor_{t}'), sampler_type=s)
       for i, (t, s) in enumerate((('BaseColor', S.SAMPLERTYPE_COLOR), ('Normal', S.SAMPLERTYPE_NORMAL), ('ORM', S.SAMPLERTYPE_MASKS)))}
tone = node('Constant3Vector', -900, -250, constant=u.LinearColor(.54, .51, .465, 1))
mix = node('Multiply', -500, -100); join(tex['BaseColor'], 'RGB', mix, 'A'); join(tone, '', mix, 'B'); end(mix, '', P.MP_BASE_COLOR)
end(tex['Normal'], 'RGB', P.MP_NORMAL); end(tex['ORM'], 'R', P.MP_AMBIENT_OCCLUSION); end(tex['ORM'], 'G', P.MP_ROUGHNESS)
# One quarter of the floor per sheet: the middle of the ring is the lower left corner. The rim starts to break at 4.0 m.
rim = node('Custom', -500, 900, output_type=u.CustomMaterialOutputType.CMOT_FLOAT1, inputs=[pin(n) for n in ('Coord', 'Tone')], code='''
struct FN { static float H(float2 p) { return frac(sin(dot(p,float2(127.1,311.7)))*43758.5453); }
static float N(float2 p) { float2 i=floor(p),f=frac(p); f=f*f*(3-2*f); return lerp(lerp(H(i),H(i+float2(1,0)),f.x),lerp(H(i+float2(0,1)),H(i+1),f.x),f.y); } };
float r=length(float2(Coord.x,1-Coord.y))*470;
float2 w=WSDemote(GetWorldPosition(Parameters)).xy;
r+=26*(FN::N(w/46)-.5)+14*(FN::N(w/13)-.5)+40*(.45-Tone.g);
return 1-smoothstep(412,448,r);''')
uv = node('TextureCoordinate', -900, 1000)
join(uv, '', rim, 'Coord'); join(tex['BaseColor'], 'RGB', rim, 'Tone')
soft = node('MaterialFunctionCall', -200, 900)
soft.set_material_function(u.load_asset('/Engine/Functions/Engine_MaterialFunctions02/Utility/DitherTemporalAA'))
join(rim, '', soft, 'Alpha Threshold'); end(soft, 'Result', P.MP_OPACITY_MASK)
edit.recompile_material(m)
assert lib.save_loaded_asset(m, False)
# The lamps are a warm yellow, as approved.
g = lib.load_asset(D + 'M_FightRingLens')
P1 = edit.get_material_property_input_node(g, P.MP_EMISSIVE_COLOR)
if not isinstance(P1, u.MaterialExpressionMultiply) or P1.get_editor_property('desc') != 'warm':
    warm = edit.create_material_expression(g, u.MaterialExpressionConstant3Vector, -300, 300); warm.set_editor_property('constant', u.LinearColor(1, .62, .28, 1))
    both = edit.create_material_expression(g, u.MaterialExpressionMultiply, -100, 100); both.set_editor_property('desc', 'warm')
    join(P1, '', both, 'A'); join(warm, '', both, 'B'); end(both, '', P.MP_EMISSIVE_COLOR)
    edit.recompile_material(g); assert lib.save_loaded_asset(g, False)
u.log('RING_FLOOR PASS')

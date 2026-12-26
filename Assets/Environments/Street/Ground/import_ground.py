"""Outdoor grounds of the neighbourhood and the granite kerb. Run through the test queue with -ExecutePythonScript, as import_prop.py of
the decoration skill. Safe to repeat. Ends with GROUND_IMPORT PASS.

Pieces drawn with the engine cube say where they are with custom data, in metres: 0, 1 the centre, 2, 3 the size, 4 to 7 how far the ground
beside creeps in at low x, low y, high x and high y (0 is a closed side), 8 is 1 when the piece joins another at its closed side.
"""
from pathlib import Path
import json
import unreal as u

HERE, DEST = Path(__file__).resolve().parent, '/Game/Pryors/Environments/Ground'
tools, lib, edit = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialEditingLibrary
sm = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
assert sm, 'Use -ExecutePythonScript, so the static mesh subsystem exists'
u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
C, T, P = u.TextureCompressionSettings, u.MaterialSamplerType, u.MaterialProperty


def put(obj, **values):
    for key, value in values.items(): obj.set_editor_property(key, value)
    return obj


def load(file, name, options=None):
    task = put(u.AssetImportTask(), filename=str(file), destination_path=DEST, destination_name=name, automated=True,
               save=False, replace_existing=True, replace_existing_settings=True)
    if options: put(task, options=options)
    tools.import_asset_tasks([task])
    asset = lib.load_asset(f'{DEST}/{name}')
    assert asset, file
    return asset


def picture(file, name, kind, clamp=False, small=0):
    """kind: colour, normal (OpenGL, so green is turned here) or mask."""
    t = put(load(file, name), srgb=kind == 'colour', flip_green_channel=kind == 'normal',
            compression_settings={'colour': C.TC_DEFAULT, 'normal': C.TC_NORMALMAP, 'mask': C.TC_MASKS}[kind])
    if clamp: put(t, address_x=u.TextureAddress.TA_CLAMP, address_y=u.TextureAddress.TA_CLAMP)
    if small: put(t, max_texture_size=small)
    assert lib.save_loaded_asset(t, False)
    return t


TEX = {}
for g in ('road', 'verge', 'lane', 'earth', 'concrete', 'setts'):
    N = g.capitalize()
    TEX[g] = [picture(HERE/f'tex/{g}_{s}.png', f'T_Ground{N}_{tag}', kind, small=small)
              for s, tag, kind, small in (('c', 'BaseColor', 'colour', 0), ('n', 'Normal', 'normal', 0), ('o', 'ORM', 'mask', 512))]
for g in ('Turf', 'Dry'):
    TEX[g] = [picture(HERE/f'tex/T_Ground{g}_{tag}.png', f'T_Ground{g}_{tag}', kind) for tag, kind in (('BaseColor', 'colour'), ('Normal', 'normal'))]
MIX, NOISE = picture(HERE/'tex/T_GroundMix.png', 'T_GroundMix', 'mask'), picture(HERE/'tex/T_GroundNoise.png', 'T_GroundNoise', 'mask')
LAND = picture(HERE/'tex/T_LandMix.png', 'T_LandMix', 'mask', True)
WEAR = {k: picture(HERE/f'tex/T_LotWear_{k}.png', f'T_LotWear_{k}', 'mask', True) for k in ('f1', 'f2', 'f3', 'dono')}
SIZE = json.loads((HERE/'tex/sizes.json').read_text())

F1, F2, F3, F4 = (getattr(u.CustomMaterialOutputType, f'CMOT_FLOAT{i}') for i in (1, 2, 3, 4))
# Shared start of every pixel program. World is in metres. The normal is built from the way the picture lies on the ground, so the
# axes of the mesh do not matter. The pictures repeat in noise of 32 cells.
HEAD = '''struct FG {
 static float2 World(FMaterialPixelParameters Q) { return WSDemote(GetWorldPosition(Q)).xy/100; }
 static float3 Turn(FMaterialPixelParameters Q,float2 UV,float3 N) {
  float3 Up=Q.TangentToWorld[2],A=DDX(Q.WorldPosition_CamRelative),B=DDY(Q.WorldPosition_CamRelative); float2 a=DDX(UV),b=DDY(UV);
  float3 X=cross(B,Up),Y=cross(Up,A); float S=dot(cross(A,B),Up)<0?-1:1; float3 U=(X*a.x+Y*b.x)*S,V=(X*a.y+Y*b.y)*S;
  float K=rsqrt(max(max(dot(U,U),dot(V,V)),1e-20)); return normalize(U*K*N.x+V*K*N.y+Up*max(N.z,.05)); } };
#define F(p) Texture2DSample(Noise,NoiseSampler,(p)/32).r
#define N1(p) Texture2DSample(Noise,NoiseSampler,(p)/32).g
float2 World=FG::World(Parameters);
'''


def material(name, code, textures, vertex=False, floats=None, masked=False):
    path = f'{DEST}/{name}'
    if lib.does_asset_exist(path):
        m = lib.load_asset(path)
        edit.delete_all_material_expressions(m)
    else: m = tools.create_asset(name, DEST, u.Material, u.MaterialFactoryNew())
    put(m, tangent_space_normal=False, blend_mode=u.BlendMode.BLEND_MASKED if masked else u.BlendMode.BLEND_OPAQUE, opacity_mask_clip_value=.5)
    node = lambda k, x, y, **v: put(edit.create_material_expression(m, k, x, y), **v)
    links = [('Noise', node(u.MaterialExpressionTextureObjectParameter, -900, -200, parameter_name='Noise', texture=NOISE, sampler_type=T.SAMPLERTYPE_MASKS))]
    for i, (key, tex) in enumerate(textures.items()):
        kind = tex.get_editor_property('compression_settings')
        links.append((key, node(u.MaterialExpressionTextureObjectParameter, -900, i*200, parameter_name=key, texture=tex,
                      sampler_type=T.SAMPLERTYPE_NORMAL if kind == C.TC_NORMALMAP else T.SAMPLERTYPE_MASKS if kind == C.TC_MASKS else T.SAMPLERTYPE_COLOR)))
    for i, (key, value) in enumerate((floats or {}).items()):
        if isinstance(value, tuple): links.append((key, node(u.MaterialExpressionVectorParameter, -900, -500 - i*200, parameter_name=key, default_value=u.LinearColor(*value))))
        else: links.append((key, node(u.MaterialExpressionScalarParameter, -900, -500 - i*200, parameter_name=key, default_value=value)))
    if vertex == 'uv': links.append(('Place', node(u.MaterialExpressionTextureCoordinate, -900, 1800)))
    elif vertex:
        # Worked out at the corners: the place in the plot, and how far each side is.
        data = [node(u.MaterialExpressionPerInstanceCustomData, -2200, i*120, data_index=i, const_default_value=[0, 0, 1, 1, 0, 0, 0, 0, 0][i]) for i in range(9)]
        local = node(u.MaterialExpressionLocalPosition, -2200, 1200)
        for key, out, body in (('Place', F2, 'return float2(A,B)+L.xy/100*float2(C,D);'),
                ('Near', F4, 'float4 W=float4(E,G,H,I),S=float4(L.xy/100+.5,.5-L.xy/100)*float4(C,D,C,D); return lerp(9,S/max(W,.001),step(.001,W));'),
                ('Shut', F4, 'float4 W=float4(E,G,H,I),S=float4(L.xy/100+.5,.5-L.xy/100)*float4(C,D,C,D); return lerp(9,S,step(W,.001));'),
                ('Joined', F1, 'return J;')):
            names = 'ABCDEGHIJ'
            c = node(u.MaterialExpressionCustom, -1700, len(links)*200, code=body, output_type=out,
                     inputs=[put(u.CustomInput(), input_name=x) for x in [*names, 'L']])
            for x, d in zip(names, data): assert edit.connect_material_expressions(d, '', c, x)
            assert edit.connect_material_expressions(local, '', c, 'L')
            pass_on = node(u.MaterialExpressionVertexInterpolator, -1300, len(links)*200)
            assert edit.connect_material_expressions(c, '', pass_on, '')
            links.append((key, pass_on))
    body = node(u.MaterialExpressionCustom, -300, 0, code=HEAD + code, output_type=F3, inputs=[put(u.CustomInput(), input_name=k) for k, _ in links],
                additional_outputs=[put(u.CustomOutput(), output_name='WorldN', output_type=F3), put(u.CustomOutput(), output_name='Rough', output_type=F1),
                                    put(u.CustomOutput(), output_name='Shade', output_type=F1), put(u.CustomOutput(), output_name='Mask', output_type=F1)])
    for key, n in links: assert edit.connect_material_expressions(n, '', body, key), key
    for out, prop in (('return', P.MP_BASE_COLOR), ('WorldN', P.MP_NORMAL), ('Rough', P.MP_ROUGHNESS), ('Shade', P.MP_AMBIENT_OCCLUSION)):
        assert edit.connect_material_property(body, out, prop), out
    if masked: assert edit.connect_material_property(body, 'Mask', P.MP_OPACITY_MASK)
    assert edit.connect_material_property(node(u.MaterialExpressionConstant, -300, 500, r=.25), '', P.MP_SPECULAR)
    edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(m)
    assert lib.save_loaded_asset(m, False)
    u.log(f'GROUND {name}')
    return m


# Grass of the open land, seen from near as from far. Three grounds mixed by the same answer the plants use.
FIELD = '''struct FL { static float3 Two(Texture2D Tex,SamplerState TexSampler,float2 At,float M) {
 float2 R=float2(At.x*.83-At.y*.56,At.x*.56+At.y*.83); float3 A=Texture2DSample(Tex,TexSampler,At/M).rgb,B=Texture2DSample(Tex,TexSampler,R/(M*5.3)).rgb,C=Texture2DSampleLevel(Tex,TexSampler,.5,9).rgb;
 float W=smoothstep(.05,.9,max(fwidth(At.x),fwidth(At.y))); return lerp(A,C,W)*lerp(1,B/max(C,.02),.5*(1-W)); }
 static float3 Land(float3 Tu,float3 Dr,float3 So,float3 K,float Grain) {
 float3 C=lerp(Tu*.92,Dr*1.08,smoothstep(.12,.88,K.r+Grain*.9)); C=lerp(C,So,smoothstep(.35,.65,K.g+Grain*1.1)); C=lerp(C,C*float3(.86,.74,.62)+float3(.02,.012,.004),K.b*.6);
 return max(0,lerp(dot(C,float3(.3,.55,.15)),C,1.12))*float3(1.02,1.12,.88); } };
'''
LANDS = {'Turf': TEX['Turf'][0], 'Dry': TEX['Dry'][0], 'Soil': TEX['earth'][0]}
LANDCODE = '''float Grain=Texture2DSample(Soil,SoilSampler,At/6.1).g-.4;
float3 Own=FL::Land(FL::Two(Turf,TurfSampler,At,2.3),FL::Two(Dry,DrySampler,At,2.7),FL::Two(Soil,SoilSampler,At,3.1),K,Grain);
float Close=1-smoothstep(.02,.2,max(fwidth(At.x),fwidth(At.y)));
float3 N=UnpackNormalMap(Texture2DSample(TurfN,TurfNSampler,At/2.3)); N.xy*=Close; N.z=sqrt(saturate(1-dot(N.xy,N.xy)));
WorldN=FG::Turn(Parameters,At,N); Rough=.94; Shade=1; Mask=1; return Own;'''
frame = json.loads((HERE/'frame.json').read_text())
material('M_Ground_Land', FIELD + 'float2 At=Place; float3 K=Texture2DSample(Mixed,MixedSampler,(At-float2(%g,%g))/float2(%g,%g)).rgb;\n' % (frame[0], frame[1], frame[2] - frame[0], frame[3] - frame[1]) + LANDCODE,
         {**LANDS, 'TurfN': TEX['Turf'][1], 'Mixed': LAND}, 'uv')
# The two flat pieces of grass, at the entrance and in the circle.
material('M_Ground_Pad', FIELD + 'float2 At=World; float3 K=float3(.42+(F(World*.13)-.5)*1.2,0,0);\n' + LANDCODE, {**LANDS, 'TurfN': TEX['Turf'][1]})

# Yard of a plot: worked turf, dry turf and bare earth. The drive and the phase 1 paths are drawn in it.
material('M_Ground_Lot', '''float2 UV=Place/2.5,EV=Place/float2(%g,%g); float3 M=Texture2DSample(Mixed,MixedSampler,Place/40).rgb;
float3 D=Texture2DSample(Dry,DrySampler,UV).rgb,U=Texture2DSample(Turf,TurfSampler,UV).rgb;
float So=max(M.g,Texture2DSample(Wear,WearSampler,(Place-Corner.xy)/Corner.z).r),K=saturate((So+.9*(.2-dot(D,float3(.3,.6,.1)))-.28)/.44);
float3 Own=lerp(lerp(U,D,M.r)*(.65+.7*M.b),Texture2DSample(Soil,SoilSampler,EV).rgb,K)*(.80+.40*(.6*F(World*.13)+.4*F(World*.031+9)));
float3 NG=lerp(UnpackNormalMap(Texture2DSample(TurfN,TurfNSampler,UV)),UnpackNormalMap(Texture2DSample(DryN,DryNSampler,UV)),M.r),NS=UnpackNormalMap(Texture2DSample(SoilN,SoilNSampler,EV));
WorldN=FG::Turn(Parameters,Place,lerp(NG,NS,K)); Rough=.92; Shade=1; Mask=1; return Own;''' % tuple(SIZE['earth']),
         {'Turf': TEX['Turf'][0], 'Dry': TEX['Dry'][0], 'Soil': TEX['earth'][0], 'TurfN': TEX['Turf'][1], 'DryN': TEX['Dry'][1], 'SoilN': TEX['earth'][1],
          'Mixed': MIX, 'Wear': WEAR['f1']}, True, {'Corner': (-56, -28, 80, 0)})
lot = lib.load_asset(f'{DEST}/M_Ground_Lot')
for i, (key, corner) in enumerate((('f1', (-56, -28, 80)), ('f2', (-56, -28, 80)), ('f3', (-56, -28, 80)), ('dono', (-62, -32, 96)))):
    path = f'{DEST}/MI_Ground_Lot{i}'
    one = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(f'MI_Ground_Lot{i}', DEST, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(one, lot)
    edit.set_material_instance_texture_parameter_value(one, 'Wear', WEAR[key])
    edit.set_material_instance_vector_parameter_value(one, 'Corner', u.LinearColor(*corner, 0))
    edit.update_material_instance(one)
    assert lib.save_loaded_asset(one, False)

BROAD = 'float3 Own=Texture2DSample(Colour,ColourSampler,UV).rgb*(.80+.40*(.6*F(World*.13)+.4*F(World*.031+9)));\n'
MAPS = 'float3 N=UnpackNormalMap(Texture2DSample(Normals,NormalsSampler,UV)),O=Texture2DSample(ORM,ORMSampler,UV).rgb;\n'
RUTS = 'float W=abs(abs(Place.x+.25*(N1(World*.12)-.5))-.82); Own*=1-.2*(1-smoothstep(.12,.42,W))*(.55+.45*F(World*.5));\n'
END = 'WorldN=FG::Turn(Parameters,UV,N); Rough=O.g; Shade=O.r; Mask=1; return Own;'
# The ground beside creeps over the border: joints first, stone tops last.
CREEP = '''float K=1-smoothstep(.15,.75,min(min(Near.x,Near.y),min(Near.z,Near.w))+1.3*(F(World*1.3)-.5)+.35*(N1(World*23)-.5)-.9*(1-O.r));
K*=lerp(1,smoothstep(.3,.8,min(min(Shut.x,Shut.y),min(Shut.z,Shut.w))),Joined);
%s
Own=lerp(Own,Next,K); N=normalize(lerp(N,float3(0,0,1),.8*K)); O.g=lerp(O.g,.94,K);
'''
GRASS = 'float3 Next=FL::Land(FL::Two(Turf,TurfSampler,World,2.3),FL::Two(Dry,DrySampler,World,2.7),0,float3(.42,0,0),0);'
SOIL = 'float3 Next=Texture2DSample(Soil,SoilSampler,World/3.7).rgb;'
own = lambda g: {'Colour': TEX[g][0], 'Normals': TEX[g][1], 'ORM': TEX[g][2]}
green = {'Turf': TEX['Turf'][0], 'Dry': TEX['Dry'][0]}
uv = lambda g, at: f'float2 UV={at}/float2({SIZE[g][0]},{SIZE[g][1]});\n'
material('M_Ground_Road', uv('road', 'World') + BROAD + MAPS + END, own('road'))
material('M_Ground_Verge', FIELD + uv('verge', 'Place') + BROAD + MAPS + CREEP % GRASS + END, {**own('verge'), **green}, True)
material('M_Ground_Lane', FIELD + uv('lane', 'Place') + BROAD + RUTS + MAPS + CREEP % GRASS + END, {**own('lane'), **green}, True)
material('M_Ground_Concrete', uv('concrete', 'Place') + BROAD + MAPS + CREEP % SOIL + END, {**own('concrete'), 'Soil': TEX['earth'][0]}, True)
material('M_Ground_Setts', uv('setts', 'Place') + BROAD + MAPS + CREEP % SOIL + END, {**own('setts'), 'Soil': TEX['earth'][0]}, True)
# Loose stones over the asphalt and over the paths. Shut.w is not used here: the lane is at the low y side.
material('M_Ground_Spill', uv('lane', 'Place') + 'float3 Raw=Texture2DSample(Colour,ColourSampler,UV).rgb;\n' + BROAD + MAPS +
         '''float Far=saturate(Place.y),Aside=1-smoothstep(2.1,3,abs(Place.x)+.8*N1(World*1.1));
WorldN=FG::Turn(Parameters,UV,N); Rough=O.g; Shade=O.r; Mask=dot(Raw,float3(.3,.6,.1))*1.9+1.1*(F(World*1.4)-.5)>.30+.75*Far+1.2*(1-Aside)?1:0; return Own;'''.replace('Place.y)', 'Place.y/Long)'),
         own('lane'), True, {'Long': 1.4}, True)

# Kerb: two stones a piece, front face to the asphalt.
looks = [picture(HERE/f'kerb/T_Kerb_{tag}.png', f'T_Kerb_{tag}', kind) for tag, kind in (('BaseColor', 'colour'), ('Normal', 'normal'), ('ORM', 'mask'))]
path = f'{DEST}/M_Kerb'
if lib.does_asset_exist(path):
    m = lib.load_asset(path)
    edit.delete_all_material_expressions(m)
else: m = tools.create_asset('M_Kerb', DEST, u.Material, u.MaterialFactoryNew())
for i, (tex, kind, pins) in enumerate(zip(looks, (T.SAMPLERTYPE_COLOR, T.SAMPLERTYPE_NORMAL, T.SAMPLERTYPE_MASKS),
        ([('RGB', P.MP_BASE_COLOR)], [('RGB', P.MP_NORMAL)], [('R', P.MP_AMBIENT_OCCLUSION), ('G', P.MP_ROUGHNESS)]))):
    n = put(edit.create_material_expression(m, u.MaterialExpressionTextureSample, -600, i*300), texture=tex, sampler_type=kind)
    for out, prop in pins: assert edit.connect_material_property(n, out, prop)
edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
edit.recompile_material(m)
assert lib.save_loaded_asset(m, False)
for piece in 'ABCD':
    opt = put(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=False,
              mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_materials=False, import_textures=False, import_animations=False)
    put(opt.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False,
        build_nanite=False, normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    mesh = load(HERE/f'kerb/SM_Kerb_{piece}_L0.fbx', f'SM_Kerb_{piece}', opt)
    assert sm.import_lod(mesh, 1, str(HERE/f'kerb/SM_Kerb_{piece}_L1.fbx')) == 1
    mesh.set_material(0, m)
    assert sm.set_lod_screen_sizes(mesh, [1., .1])
    assert lib.save_loaded_asset(mesh, False)
    b = mesh.get_bounding_box()
    u.log(f'KERB {piece} {[mesh.get_num_triangles(i) for i in range(2)]} {b.min.to_tuple()} {b.max.to_tuple()}')
u.log('GROUND_IMPORT PASS')

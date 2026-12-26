"""Import the kitchen and living room of the raidable house into /Game/Pryors/Environments/Homes. Run after collect.py:

python Tools/RunTest.py -n 1 -- <UnrealEditor-Cmd.exe> <Pryors.uproject> "-ExecutePythonScript=<this file>"
    -RenderOffscreen -unattended -nosplash -nop4 -NoSound -NoLiveCoding -NoAnalytics -abslog=<log>

One master material reproduces the approved page: paint taken from the blue of ORM, light of the lamps calculated
beforehand and read in room space, emissive 1.6 x light x colour, scalar Lamps (0 is a raid without power).
Each piece ends with HOME_IMPORT PASS and the run with HOME_IMPORT DONE.
"""
import json
import struct
from pathlib import Path
import unreal as u

HERE = Path(u.Paths.convert_relative_path_to_full(__file__)).parent
DEST = '/Game/Pryors/Environments/Homes'
tools, lib, edit = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialEditingLibrary
sm = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
assert sm, 'Use -ExecutePythonScript, so the static mesh subsystem exists'
u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
P, S = u.MaterialProperty, u.MaterialSamplerType

# Room space: cm from the corner of least x and y, z up. Pos, axes and normals come from the graph.
CODE = """
struct FHome
{
    float3 At(Texture2D T,SamplerState S_,float k,float h,float2 g) { return T.SampleLevel(S_,float2((k*46+g.x)/276,(h*32+g.y)/96),0).rgb; }
    float3 Side(Texture2D T,SamplerState S_,float k,float2 g,float z)
    {
        return z<125 ? lerp(At(T,S_,k,0,g),At(T,S_,k,1,g),saturate((z-40)/85)) : lerp(At(T,S_,k,1,g),At(T,S_,k,2,g),saturate((z-125)/105));
    }
    float3 Around(Texture2D T,SamplerState S_,float3 n,float3 p)
    {
        const float2 g=clamp(p.xy/30,.5,float2(45.5,31.5));
        const float3 q=n*n;
        return 1.6*(q.x*Side(T,S_,n.x>0 ? 0 : 1,g,p.z)+q.y*Side(T,S_,n.y>0 ? 2 : 3,g,p.z)+q.z*Side(T,S_,n.z>0 ? 4 : 5,g,p.z));
    }
    float3 Flat(Texture2D T,SamplerState S_,float3 n,float3 p,float2 room)
    {
        const float3 a=abs(n);
        const float z=1-p.z/360;
        float4 r;
        float2 q;
        if (a.z>a.x && a.z>a.y) { r=n.z>0 ? float4(0,0,184,128) : float4(188,0,184,128); q=p.xy/room; }
        else if (a.x>a.y) { r=n.x>0 ? float4(376,0,128,48) : float4(376,52,128,48); q=float2(p.y/room.y,z); }
        else { r=n.y>0 ? float4(0,132,184,48) : float4(188,132,184,48); q=float2(p.x/room.x,z); }
        return 1.6*T.SampleLevel(S_,(r.xy+clamp(q*r.zw,.5,r.zw-.5))/float2(512,256),0).rgb;
    }
};
FHome H;
const float3 p=float3(dot(Pos,AX),dot(Pos,AY),dot(Pos,AZ));
const float3 g=normalize(float3(dot(Geom,AX),dot(Geom,AY),dot(Geom,AZ)));
const float3 n=normalize(float3(dot(Pix,AX),dot(Pix,AY),dot(Pix,AZ)));
const float3 v=normalize(float3(dot(View,AX),dot(View,AY),dot(View,AZ)));
float3 c=Base;
const bool paint=UV.y<Edge;
if (paint) c=lerp(c,c*Tint*Gain,ORM.b);
const float3 off=p+g*6;
const float3 light=Shell>.5 ? H.Flat(Walls,WallsSampler,g,p,Size.xy) : H.Around(Air,AirSampler,g,off);
float3 E=light*clamp((H.Around(Air,AirSampler,n,off)+.02)/(H.Around(Air,AirSampler,g,off)+.02),.35,1.9);
E=E*Lamps*float3(.95,1,1.10)+float3(.016,.022,.032)*(1.1+.5*n.z);
E*=ORM.r;
const float metal=paint ? 0 : ORM.b, rough=clamp(ORM.g,.12,1), a2=pow(rough,4);
const float3 F0=lerp(.04,c,metal);
float3 sp=0;
const float3 lamp[3]={Lamp0,Lamp1,Lamp2};
for (int i=0;i<3;++i)
{
    float3 L=lamp[i]-p;
    const float d=length(L);
    L/=d;
    const float nl=max(dot(n,L),0);
    if (nl<=0 || p.z>LampTop) continue;
    const float3 h=normalize(L+v);
    const float nh=max(dot(n,h),0), k=nh*nh*(a2-1)+1;
    sp+=(F0+(1-F0)*pow(1-max(dot(v,h),0),5))*min(a2/(3.14*k*k),9)*nl*float3(1,.82,.6)*15000/(d*d+4000)*.10;
}
const float seen=saturate(dot(light,.33)*2.2);
const float3 f=F0+(max(1-rough,F0)-F0)*pow(1-max(dot(n,v),0),5);
sp=sp*seen*Lamps+H.Around(Air,AirSampler,normalize(reflect(-v,n)),off)*Lamps*f*(1-.5*rough);
float3 C=c*(1-.75*metal)*E+sp*ORM.r;
bool shines=false;
if (Shell<.5 && Edge>0)
{
    if (all(UV>Lit0.xy) && all(UV<Lit0.zw)) { C=float3(1,.80,.52)*(3.2*Lamps+.02); shines=true; }
    if (all(UV>Lit1.xy) && all(UV<Lit1.zw)) { C=float3(.86,.93,1)*.9; shines=true; }
}
if (Shell<.5 && all(UV>Cloth.xy) && all(UV<Cloth.zw)) C+=c*float3(1,.74,.44)*1.5*Lamps;
OutColor=shines ? 0 : c*Direct;
OutMetal=metal;
OutRough=rough;
return C*Glow;
"""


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


def texture(file, name, **values):
    tex = put(load(file, name), **values)
    assert lib.save_loaded_asset(tex, False)
    return tex


def textures():
    C = u.TextureCompressionSettings
    for family in ('HomeShell', 'HomeKitchen', 'HomeLiving'):
        for tag, comp in (('BaseColor', C.TC_DEFAULT), ('Normal', C.TC_NORMALMAP), ('ORM', C.TC_MASKS)):
            name = f'T_{family}_{tag}'
            # OpenGL source: green is inverted here, once.
            texture(HERE / 'sheets' / f'{name}.png', name, srgb=tag == 'BaseColor', compression_settings=comp, flip_green_channel=tag == 'Normal')
    # Pictures of light: exact texels, no mips, no streaming, clamped.
    for file in sorted((HERE / 'light').glob('*.png')):
        texture(file, file.stem, srgb=True, compression_settings=C.TC_EDITOR_ICON, mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS,
                never_stream=True, address_x=u.TextureAddress.TA_CLAMP, address_y=u.TextureAddress.TA_CLAMP)


def master():
    path = f'{DEST}/M_HomeRoom'
    m = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('M_HomeRoom', DEST, u.Material, u.MaterialFactoryNew())
    edit.delete_all_material_expressions(m)
    node = lambda kind, x, y, **values: put(edit.create_material_expression(m, getattr(u, 'MaterialExpression' + kind), x, y), **values)
    wire = lambda a, out, b, pin: check(edit.connect_material_expressions(a, out, b, pin), (out, pin))
    def check(ok, what): assert ok, what
    uv = node('TextureCoordinate', -1500, 0)
    maps = {}
    for i, (tag, kind) in enumerate((('BaseColor', S.SAMPLERTYPE_COLOR), ('Normal', S.SAMPLERTYPE_NORMAL), ('ORM', S.SAMPLERTYPE_MASKS))):
        maps[tag] = node('TextureSampleParameter2D', -900, i*260, parameter_name=tag, texture=lib.load_asset(f'{DEST}/T_HomeKitchen_{tag}'), sampler_type=kind)
    inputs = [('Base', maps['BaseColor'], 'RGB'), ('ORM', maps['ORM'], 'RGB'), ('UV', uv, '')]
    vector = lambda name, value, y: node('VectorParameter', -1500, y, parameter_name=name, default_value=u.LinearColor(*value))
    where = node('WorldPosition', -1500, 800)
    pos = node('Subtract', -900, 800)
    wire(where, '', pos, 'A')
    wire(vector('Origin', (0, 0, 0, 0), 900), '', pos, 'B')
    inputs.append(('Pos', pos, ''))
    for i, (name, value) in enumerate((('AxisX', (1, 0, 0, 0)), ('AxisY', (0, 1, 0, 0)), ('AxisZ', (0, 0, 1, 0)))):
        inputs.append(('A' + name[-1], vector(name, value, 1000 + i*200), ''))
    inputs += [('Geom', node('VertexNormalWS', -900, 1000), ''), ('Pix', node('PixelNormalWS', -900, 1100), ''), ('View', node('CameraVectorWS', -900, 1200), '')]
    for i, (name, asset) in enumerate((('Walls', 'T_Home_kitchen_walls_1'), ('Air', 'T_Home_kitchen_air_1'))):
        inputs.append((name, node('TextureObjectParameter', -900, 1400 + i*200, parameter_name=name, texture=lib.load_asset(f'{DEST}/{asset}'), sampler_type=S.SAMPLERTYPE_COLOR), ''))
    inputs.append(('Tint', vector('Tint', (1, 1, 1, 1), 1700), ''))
    for i, (name, value) in enumerate((('Gain', 1.65), ('Edge', 0), ('Shell', 0), ('Lamps', 1), ('Glow', 2), ('LampTop', 238), ('Direct', .15))):
        inputs.append((name, node('ScalarParameter', -1200, 1800 + i*100, parameter_name=name, default_value=float(value)), ''))
    for i, name in enumerate(('Lit0', 'Lit1', 'Cloth')):
        v = vector(name, (2, 2, 2, 2), 2600 + i*200)
        both = node('AppendVector', -1100, 2600 + i*200)
        wire(v, '', both, 'A')
        wire(v, 'A', both, 'B')
        inputs.append((name, both, ''))
    for i, name in enumerate(('Lamp0', 'Lamp1', 'Lamp2', 'Size')):
        inputs.append((name, vector(name, (0, 0, -1000, 0) if name != 'Size' else (1380, 960, 360, 0), 3200 + i*200), ''))
    out = lambda name, kind: put(u.CustomOutput(), output_name=name, output_type=kind)
    custom = node('Custom', -300, 0, code=CODE, output_type=u.CustomMaterialOutputType.CMOT_FLOAT3, description='HomeRoom',
                  inputs=[put(u.CustomInput(), input_name=name) for name, _, _ in inputs],
                  additional_outputs=[out('OutColor', u.CustomMaterialOutputType.CMOT_FLOAT3), out('OutMetal', u.CustomMaterialOutputType.CMOT_FLOAT1), out('OutRough', u.CustomMaterialOutputType.CMOT_FLOAT1)])
    for name, source, pin in inputs: wire(source, pin, custom, name)
    for source, pin, prop in ((custom, 'return', P.MP_EMISSIVE_COLOR), (custom, 'OutColor', P.MP_BASE_COLOR), (custom, 'OutMetal', P.MP_METALLIC), (custom, 'OutRough', P.MP_ROUGHNESS),
                              (maps['Normal'], 'RGB', P.MP_NORMAL), (maps['ORM'], 'R', P.MP_AMBIENT_OCCLUSION)):
        if not edit.connect_material_property(source, pin, prop): assert pin == 'return' and edit.connect_material_property(source, '', prop), (pin, prop)
    # Low shine from the lamps of the engine; the shine of the page is in the code above.
    weak = node('Constant', -300, 500, r=.2)
    assert edit.connect_material_property(weak, '', P.MP_SPECULAR)
    edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(m)
    assert lib.save_loaded_asset(m, False)
    return m


# Boxes of the sheet that shine by themselves, in texels of 1024 x 2048, with the margin of the page.
def box(x, y, w, h): return ((x + 2)/1024, (y + 2)/2048, (x + w - 2)/1024, (y + h - 2)/2048)


KITCHEN_LIT = dict(Lit0=box(980, 1773, 32, 32), Lit1=box(492, 1801, 60, 40))
LOOKS = {'MI_HomeShell': ('HomeShell', dict(Gain=2.9, Edge=1.1, Shell=1), {}),
         'MI_HomeFrame': ('HomeShell', dict(Gain=2.9, Edge=1.1), {}),
         'MI_HomeKitchen': ('HomeKitchen', dict(Gain=1.65, Edge=755/2048), KITCHEN_LIT),
         'MI_HomeLiving': ('HomeLiving', dict(Gain=1.65, Edge=324/2048), dict(Lit0=box(978, 446, 38, 32), Cloth=box(820, 328, 196, 110))),
         'MI_HomeFloor': ('HomeLiving', dict(Gain=1.65, Edge=324/2048, Shell=1), {})}


def looks(parent):
    for name, (family, scalars, vectors) in LOOKS.items():
        path = f'{DEST}/{name}'
        mi = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(name, DEST, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
        edit.set_material_instance_parent(mi, parent)
        for tag in ('BaseColor', 'Normal', 'ORM'): edit.set_material_instance_texture_parameter_value(mi, tag, lib.load_asset(f'{DEST}/T_{family}_{tag}'))
        for key, value in scalars.items(): edit.set_material_instance_scalar_parameter_value(mi, key, float(value))
        for key, value in vectors.items(): edit.set_material_instance_vector_parameter_value(mi, key, u.LinearColor(*value))
        edit.update_material_instance(mi)
        assert lib.save_loaded_asset(mi, False)


def look_of(name, family):
    return {'KitchenRoom': 'MI_HomeShell', 'LivingWalls': 'MI_HomeShell', 'LivingFloor': 'MI_HomeFloor', 'DoorFrame': 'MI_HomeFrame'}.get(name, 'MI_' + family)


def bounds_of_page(glb):
    """Bounds of the approved model in Unreal axes: glTF (x, y up, z) becomes (-x, -z, y) in cm."""
    data = glb.read_bytes()
    head = json.loads(data[20:20 + struct.unpack('<I', data[12:16])[0]])
    lows, highs = [], []
    for mesh in head['meshes']:
        for part in mesh['primitives']:
            a = head['accessors'][part['attributes']['POSITION']]
            lows.append(a['min'])
            highs.append(a['max'])
    lo, hi = [min(v[i] for v in lows) for i in range(3)], [max(v[i] for v in highs) for i in range(3)]
    return (-hi[0]*100, -hi[2]*100, lo[1]*100), (-lo[0]*100, -lo[2]*100, hi[1]*100)


def piece(here):
    spec = json.loads((here / 'prop.json').read_text(encoding='utf-8'))
    ID, tris = spec['id'], json.loads((here / 'fbx/triangles.json').read_text())
    name = f'SM_{ID}'
    opt = put(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=False,
              mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_materials=False, import_textures=False, import_animations=False)
    put(opt.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False,
        build_nanite=False, normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    mesh = load(here / f'fbx/{name}_L0.fbx', name, opt)
    for i in (1, 2): assert sm.import_lod(mesh, i, str(here / f'fbx/{name}_L{i}.fbx')) == i
    assert len(mesh.get_editor_property('static_materials')) == 1
    mesh.set_material(0, lib.load_asset(f"{DEST}/{look_of(ID, spec['family'])}"))
    assert sm.set_lod_screen_sizes(mesh, spec['lod_screen']) and sm.get_lod_count(mesh) == 3
    bounds = mesh.get_bounding_box()
    lo, hi = bounds.min.to_tuple(), bounds.max.to_tuple()
    want = bounds_of_page(here / f'SM_{ID}_LOD0.glb')
    assert all(abs(a - b) < .2 for a, b in zip(lo + hi, want[0] + want[1])), (ID, lo, hi, want)
    # One box of the approved size. Which pieces block is decided in the game.
    solid = put(u.KBoxElem(), center=u.Vector(*[(a + b)/2 for a, b in zip(lo, hi)]), x=hi[0] - lo[0], y=hi[1] - lo[1], z=hi[2] - lo[2])
    body = mesh.get_editor_property('body_setup')
    agg = body.get_editor_property('agg_geom')
    put(agg, box_elems=[solid], convex_elems=[])
    put(body, agg_geom=agg)
    assert lib.save_loaded_asset(mesh, False)
    got, expected = [mesh.get_num_triangles(i) for i in range(3)], [tris[f'{name}_L{i}'] for i in range(3)]
    assert got == expected, (ID, got, expected)
    u.log(f'HOME_IMPORT PASS {ID} tris={got}')


textures()
looks(master())
folders = sorted(p for p in (HERE / 'pieces').iterdir() if (p / 'prop.json').is_file())
for folder in folders: piece(folder)
u.log(f'HOME_IMPORT DONE {len(folders)}')

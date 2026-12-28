"""Import the approved basement into /Game/Pryors/Environments/Cave. Run after export.py:

python Tools/RunTest.py -n 1 -- <UnrealEditor-Cmd.exe> <Pryors.uproject> "-ExecutePythonScript=<this file>"
    -RenderOffscreen -unattended -nosplash -nop4 -NoSound -NoLiveCoding -NoAnalytics -abslog=<log>

M_CaveRoom shines with its colour x the light worked out beforehand x Glow, which the game sets from the lamp over the money.
Feet and Shade draw the shadow under the player, since no lamp reaches the room on foot. The other three materials are plain,
with half of the painted shade in the colour; in M_CaveHome the bulbs shine with Glow too.
The inside of the lamp shades shines a little as well. CAVE_ONLY in the environment, with asset names between commas, brings only those.
Each mesh ends with CAVE_IMPORT PASS and the run with CAVE_IMPORT DONE. Nothing outside this folder is written.
"""
import json
import os
from pathlib import Path
import unreal as u

HERE = Path(u.Paths.convert_relative_path_to_full(__file__)).parent
ONLY = set(filter(None, os.environ.get('CAVE_ONLY', '').split(',')))
wanted = lambda name: not ONLY or name in ONLY
DEST = '/Game/Pryors/Environments/Cave'
tools, lib, edit = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialEditingLibrary
sm = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
assert sm, 'Use -ExecutePythonScript, so the static mesh subsystem exists'
u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
P, S, C = u.MaterialProperty, u.MaterialSamplerType, u.TextureCompressionSettings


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


def textures():
    for family in ('CaveRoom', 'CaveDoor', 'CaveHome', 'CaveWork'):
        for tag, comp in (('BaseColor', C.TC_DEFAULT), ('Normal', C.TC_NORMALMAP), ('ORM', C.TC_MASKS)):
            name = f'T_{family}_{tag}'
            if not wanted(name): continue
            # OpenGL source: green is inverted here, once.
            tex = put(load(HERE / 'sheets' / f'{name}.png', name), srgb=tag == 'BaseColor', compression_settings=comp, flip_green_channel=tag == 'Normal')
            assert lib.save_loaded_asset(tex, False)
    if not wanted('T_CaveRoomLight'): return
    # A picture of light: exact texels, no mips, no streaming, clamped.
    tex = put(load(HERE / 'sheets/T_CaveRoomLight.png', 'T_CaveRoomLight'), srgb=True, compression_settings=C.TC_EDITOR_ICON,
              mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS, never_stream=True, address_x=u.TextureAddress.TA_CLAMP, address_y=u.TextureAddress.TA_CLAMP)
    assert lib.save_loaded_asset(tex, False)


def material(family):
    path = f'{DEST}/M_{family}'
    m = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(f'M_{family}', DEST, u.Material, u.MaterialFactoryNew())
    edit.delete_all_material_expressions(m)
    node = lambda kind, x, y, **values: put(edit.create_material_expression(m, getattr(u, 'MaterialExpression' + kind), x, y), **values)
    def wire(a, out, b, pin): assert edit.connect_material_expressions(a, out, b, pin), (family, out, pin)
    def end(a, out, prop): assert edit.connect_material_property(a, out, prop), (family, out, prop)
    maps = {tag: node('TextureSample', -900, i*280, texture=lib.load_asset(f'{DEST}/T_{family}_{tag}'), sampler_type=kind)
            for i, (tag, kind) in enumerate((('BaseColor', S.SAMPLERTYPE_COLOR), ('Normal', S.SAMPLERTYPE_NORMAL), ('ORM', S.SAMPLERTYPE_MASKS)))}
    for pin, prop in (('R', P.MP_AMBIENT_OCCLUSION), ('G', P.MP_ROUGHNESS), ('B', P.MP_METALLIC)): end(maps['ORM'], pin, prop)
    end(maps['Normal'], 'RGB', P.MP_NORMAL)
    code, inputs = None, [('Base', maps['BaseColor'], 'RGB')]
    if family == 'CaveRoom':
        end(maps['BaseColor'], 'RGB', P.MP_BASE_COLOR)
        second = node('TextureCoordinate', -1300, 900, coordinate_index=1)
        light = node('TextureSample', -900, 900, texture=lib.load_asset(f'{DEST}/T_CaveRoomLight'), sampler_type=S.SAMPLERTYPE_COLOR)
        wire(second, '', light, 'UVs')
        inputs += [('Light', light, 'RGB'), ('Pos', node('WorldPosition', -900, 1200), ''), ('N', node('VertexNormalWS', -900, 1300), ''),
                   ('Feet', node('VectorParameter', -900, 1400, parameter_name='Feet', default_value=u.LinearColor(0, 0, -10000, 0)), ''),
                   ('Shade', node('ScalarParameter', -900, 1600, parameter_name='Shade', default_value=0.), '')]
        code = ('const float3 d=Pos-Feet;\n'
                'const float under=saturate(N.z)*saturate(1-abs(d.z)/30)*exp(-dot(d.xy,d.xy)/1100);\n'
                'return Base*Light*1.6*Glow*(1-Shade*under);')
    else:
        # Painted shade: 30 % stays out, as in the approved pictures.
        shade = node('LinearInterpolate', -500, -100, const_a=1., const_b=0., const_alpha=.7)
        wire(node('Constant', -700, -200, r=1.), '', shade, 'A')
        wire(maps['ORM'], 'R', shade, 'B')
        both = node('Multiply', -300, 0)
        wire(maps['BaseColor'], 'RGB', both, 'A')
        wire(shade, '', both, 'B')
        end(both, '', P.MP_BASE_COLOR)
        if family == 'CaveHome':
            places = json.loads((HERE / 'source/viver/regions.json').read_text())
            inputs.append(('UV', node('TextureCoordinate', -900, 900), ''))
            on = lambda x, y, w, h: f'(all(UV>float2({x - 2},{y - 2})/2048) && all(UV<float2({x + w + 2},{y + h + 2})/2048))'
            code = f"return float3(1,.62,.32)*Glow*({on(*places['glow'])} ? 4 : {on(*places['inside'])} ? .55 : 0);"
    if code:
        inputs.append(('Glow', node('ScalarParameter', -900, 1700, parameter_name='Glow', default_value=1.), ''))
        custom = node('Custom', -300, 900, code=code, output_type=u.CustomMaterialOutputType.CMOT_FLOAT3, description=family,
                      inputs=[put(u.CustomInput(), input_name=name) for name, _, _ in inputs])
        for name, source, pin in inputs: wire(source, pin, custom, name)
        end(custom, '', P.MP_EMISSIVE_COLOR)
    edit.recompile_material(m)
    assert lib.save_loaded_asset(m, False)


def piece(name, spec):
    opt = put(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=False,
              mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_materials=False, import_textures=False, import_animations=False)
    put(opt.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False,
        build_nanite=False, normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    mesh = load(HERE / f'models/{name}_L0.fbx', name, opt)
    for i in (1, 2): assert sm.import_lod(mesh, i, str(HERE / f'models/{name}_L{i}.fbx')) == i
    assert len(mesh.get_editor_property('static_materials')) == 1
    mesh.set_material(0, lib.load_asset(f"{DEST}/M_{spec['family']}"))
    # The player never leaves the room, so its far levels only serve small windows.
    assert sm.set_lod_screen_sizes(mesh, [1., .3, .12]) and sm.get_lod_count(mesh) == 3
    if spec['family'] == 'CaveRoom':
        for i in range(3):
            build = put(sm.get_lod_build_settings(mesh, i), use_full_precision_u_vs=True)
            sm.set_lod_build_settings(mesh, i, build)
        assert all(sm.get_num_uv_channels(mesh, i) == 2 for i in range(3))
    box = mesh.get_bounding_box()
    got = box.min.to_tuple() + box.max.to_tuple()
    assert all(abs(a - b) < .2 for a, b in zip(got, spec['low'] + spec['high'])), (name, got, spec)
    tris = [mesh.get_num_triangles(i) for i in range(3)]
    assert tris == spec['tris'], (name, tris, spec['tris'])
    assert lib.save_loaded_asset(mesh, False)
    u.log(f'CAVE_IMPORT PASS {name} tris={tris} wanted={spec["tris"]}')


textures()
for family in ('CaveRoom', 'CaveDoor', 'CaveHome', 'CaveWork'):
    if wanted(f'M_{family}'): material(family)
models = json.loads((HERE / 'models/models.json').read_text(encoding='utf-8'))
chosen = [name for name in models if wanted(name)]
for name in chosen: piece(name, models[name])
u.log(f'CAVE_IMPORT DONE {len(chosen)}')

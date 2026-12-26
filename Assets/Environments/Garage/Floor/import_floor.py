"""The concrete slab floor of the garage into /Game/Pryors/Environments/Neighbourhood/SM_GarageFloor. Run through the test queue
with -ExecutePythonScript and -RenderOffscreen. Safe to repeat. UV0 is the slab, UV1 the whole floor. Ends with GARAGE_FLOOR_IMPORT PASS.
"""
from pathlib import Path
import unreal as u

HERE, DEST = Path(__file__).resolve().parent, '/Game/Pryors/Environments/Neighbourhood'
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


path = f'{DEST}/M_GarageFloor'
if lib.does_asset_exist(path):
    m = lib.load_asset(path)
    edit.delete_all_material_expressions(m)
else: m = tools.create_asset('M_GarageFloor', DEST, u.Material, u.MaterialFactoryNew())
node = lambda k, x, y, **v: put(edit.create_material_expression(m, k, x, y), **v)


def join(a, pin, b, to): assert edit.connect_material_expressions(a, pin, b, to), (pin, to)


def out(a, pin, prop): assert edit.connect_material_property(a, pin, prop), (pin, prop)


coords = [node(u.MaterialExpressionTextureCoordinate, -1300, i*600, coordinate_index=i) for i in (0, 1)]
maps = {}
for i, (tag, name, comp, kind) in enumerate((
        ('BaseColor', 'T_GarageFloor_BaseColor', C.TC_DEFAULT, T.SAMPLERTYPE_COLOR),
        ('Normal', 'T_GarageFloor_Normal', C.TC_NORMALMAP, T.SAMPLERTYPE_NORMAL),
        ('ORM', 'T_GarageFloor_ORM', C.TC_MASKS, T.SAMPLERTYPE_MASKS),
        ('Marks', 'T_GarageFloorMarks', C.TC_MASKS, T.SAMPLERTYPE_MASKS))):
    tex = put(load(HERE/f'{name}.png', name), srgb=tag == 'BaseColor', compression_settings=comp, flip_green_channel=tag == 'Normal')
    # One picture for the whole floor: its borders must not wrap round.
    if tag == 'Marks': put(tex, address_x=u.TextureAddress.TA_CLAMP, address_y=u.TextureAddress.TA_CLAMP)
    assert lib.save_loaded_asset(tex, False)
    maps[tag] = node(u.MaterialExpressionTextureSample, -900, i*300, texture=tex, sampler_type=kind)
    join(coords[tag == 'Marks'], '', maps[tag], 'UVs')


def custom(y, kind, code, **pins):
    names = [put(u.CustomInput(), input_name=n) for n in pins]
    c = node(u.MaterialExpressionCustom, -450, y, inputs=names, code=code, output_type=kind)
    for n, (source, output) in pins.items(): join(source, output, c, n)
    return c


# The sums of the approved comparison page. Colours are linear.
LINE = 'float Line=M.g*smoothstep(.20,.62,AO)*(1-smoothstep(.62,.80,Rough));\n'
colour = custom(0, u.CustomMaterialOutputType.CMOT_FLOAT3,
                'float3 C=Base*lerp(.66,1.34,M.b);\n' + LINE +
                'C=lerp(C,float3(.565,.337,.050),Line*.88);\nC*=lerp(1,float3(.16,.145,.13),M.r*.92);\nreturn C;',
                Base=(maps['BaseColor'], 'RGB'), M=(maps['Marks'], 'RGB'), AO=(maps['ORM'], 'R'), Rough=(maps['ORM'], 'G'))
rough = custom(350, u.CustomMaterialOutputType.CMOT_FLOAT1,
               LINE + 'return lerp(Rough,.52,Line*.8)-.20*smoothstep(.35,.75,M.r);',
               M=(maps['Marks'], 'RGB'), AO=(maps['ORM'], 'R'), Rough=(maps['ORM'], 'G'))
out(colour, '', P.MP_BASE_COLOR); out(rough, '', P.MP_ROUGHNESS); out(maps['Normal'], 'RGB', P.MP_NORMAL)
out(maps['ORM'], 'R', P.MP_AMBIENT_OCCLUSION); out(maps['ORM'], 'B', P.MP_METALLIC)
edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
edit.recompile_material(m)
assert lib.save_loaded_asset(m, False)

opt = put(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=False,
          mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_materials=False, import_textures=False, import_animations=False)
put(opt.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False,
    build_nanite=False, normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,
    # build.py writes the FBX half a turn round; this puts +X inwards from the drive, as UV1 is checked below.
    import_rotation=u.Rotator(roll=0, pitch=0, yaw=180))
# A reimport keeps the settings of the old mesh, so it is made again.
if lib.does_asset_exist(f'{DEST}/SM_GarageFloor'): assert lib.delete_asset(f'{DEST}/SM_GarageFloor')
mesh = load(HERE/'fbx/SM_GarageFloor.fbx', 'SM_GarageFloor', opt)
assert len(mesh.get_editor_property('static_materials')) == 1
mesh.set_material(0, m)
# One flat box under the top. The game draws the floor without collision: the ground of the plot already blocks.
body = mesh.get_editor_property('body_setup')
agg = body.get_editor_property('agg_geom')
put(agg, box_elems=[put(u.KBoxElem(), center=u.Vector(0, 0, -5), x=1400, y=2000, z=10)], convex_elems=[])
put(body, agg_geom=agg)
assert lib.save_loaded_asset(mesh, False)
box, uvs, tris = mesh.get_bounding_box(), sm.get_num_uv_channels(mesh, 0), mesh.get_num_triangles(0)
u.log(f'GARAGE_FLOOR tris={tris} uvs={uvs} box={box.min.to_tuple()} {box.max.to_tuple()}')
assert tris == 80 and uvs == 2, (tris, uvs)
size = [b - a for a, b in zip(box.min.to_tuple(), box.max.to_tuple())]
assert all(abs(a - b) < .1 for a, b in zip(size, (1400, 2000, 10))) and abs(box.max.z) < .1, size
# UV1 must follow the plan: u along +X, v along +Y, over the whole floor.
d = mesh.get_static_mesh_description(0)
worst = 0.
# Inner corners only: the edge strip has its own UV.
for i in range(d.get_vertex_instance_count()):
    v = u.VertexInstanceID(i)
    at, uv = d.get_vertex_position(d.get_vertex_instance_vertex(v)), d.get_vertex_instance_uv(v, 1)
    if at.z > -.1 and abs(at.x) < 699 and abs(at.y) < 999: worst = max(worst, abs(uv.x - (at.x + 700)/1400), abs(uv.y - (at.y + 1000)/2000))
u.log(f'GARAGE_FLOOR uv1 worst={worst:.5f}')
assert worst < .002, worst
u.log('GARAGE_FLOOR_IMPORT PASS')

"""Import the Terminal, its plug and its cable into /Game/Pryors/Equipment/Terminal. Run through the test queue:

python Tools/RunTest.py -n 1 -- <UnrealEditor-Cmd.exe> <Pryors.uproject> "-ExecutePythonScript=<this file>"
    -RenderOffscreen -unattended -nosplash -nop4 -NoSound -NoLiveCoding -NoAnalytics -abslog=<log>

Ends with TERMINAL_IMPORT PASS.
"""
from pathlib import Path
import unreal as u

HERE, DEST = Path(__file__).resolve().parent, '/Game/Pryors/Equipment/Terminal'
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


def blank(name):
    path = f'{DEST}/{name}'
    m = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(name, DEST, u.Material, u.MaterialFactoryNew())
    edit.delete_all_material_expressions(m)
    return m


body = blank('M_Terminal')
for i, (tag, comp, kind, pins) in enumerate([
        ('BaseColor', C.TC_DEFAULT, T.SAMPLERTYPE_COLOR, [('RGB', P.MP_BASE_COLOR)]),
        ('Normal', C.TC_NORMALMAP, T.SAMPLERTYPE_NORMAL, [('RGB', P.MP_NORMAL)]),
        ('ORM', C.TC_MASKS, T.SAMPLERTYPE_MASKS, [('R', P.MP_AMBIENT_OCCLUSION), ('G', P.MP_ROUGHNESS), ('B', P.MP_METALLIC)]),
        ('Glow', C.TC_DEFAULT, T.SAMPLERTYPE_COLOR, [])]):
    tex = load(HERE / f'T_Terminal_{tag}.png', f'T_Terminal_{tag}')
    # OpenGL source: green is inverted here, once.
    put(tex, srgb=tag in ('BaseColor', 'Glow'), compression_settings=comp, flip_green_channel=tag == 'Normal')
    assert lib.save_loaded_asset(tex, False)
    node = put(edit.create_material_expression(body, u.MaterialExpressionTextureSample, -600, i*300), texture=tex, sampler_type=kind)
    for out, prop in pins: assert edit.connect_material_property(node, out, prop)
level = put(edit.create_material_expression(body, u.MaterialExpressionScalarParameter, -600, 1200), parameter_name='Level', default_value=1.5)
both = edit.create_material_expression(body, u.MaterialExpressionMultiply, -300, 1000)
assert edit.connect_material_expressions(node, 'RGB', both, 'A') and edit.connect_material_expressions(level, '', both, 'B')
assert edit.connect_material_property(both, '', P.MP_EMISSIVE_COLOR)
edit.recompile_material(body)
assert lib.save_loaded_asset(body, False)

# The blue of the cable in the approved study, #2d63b4.
wire = blank('M_Terminal_Cable')
linear = [((v/255 + .055)/1.055)**2.4 for v in (0x2d, 0x63, 0xb4)]
tint = put(edit.create_material_expression(wire, u.MaterialExpressionConstant3Vector, -400, 0), constant=u.LinearColor(*linear, 1))
rough = put(edit.create_material_expression(wire, u.MaterialExpressionConstant, -400, 200), r=.55)
assert edit.connect_material_property(tint, '', P.MP_BASE_COLOR) and edit.connect_material_property(rough, '', P.MP_ROUGHNESS)
edit.set_material_usage(wire, u.MaterialUsage.MATUSAGE_SPLINE_MESH)
edit.recompile_material(wire)
assert lib.save_loaded_asset(wire, False)

for name, tris, size, shade in (('SM_Terminal', (368, 184, 88), None, body), ('SM_Terminal_Plug', (56, 28, 12), None, body),
                                ('SM_Terminal_Cable', (336, 120, 48), (10, .68, .68), wire)):
    opt = put(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=False,
              mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_materials=False, import_textures=False, import_animations=False)
    put(opt.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False,
        build_nanite=False, normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    mesh = load(HERE / f'fbx/{name}_L0.fbx', name, opt)
    for i in (1, 2): assert sm.import_lod(mesh, i, str(HERE / f'fbx/{name}_L{i}.fbx')) == i
    assert len(mesh.get_editor_property('static_materials')) == 1
    mesh.set_material(0, shade)
    assert sm.set_lod_screen_sizes(mesh, [1., .3, .12]) and sm.get_lod_count(mesh) == 3
    agg = mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    assert not any(len(agg.get_editor_property(k)) for k in ('box_elems', 'convex_elems', 'sphere_elems', 'sphyl_elems')), 'No collision'
    assert not mesh.get_editor_property('nanite_settings').get_editor_property('enabled')
    assert lib.save_loaded_asset(mesh, False)
    box = mesh.get_bounding_box()
    got = tuple(mesh.get_num_triangles(i) for i in range(3))
    u.log(f'TERMINAL {name} tris={got} box={box.min.to_tuple()} {box.max.to_tuple()}')
    assert got == tris, (got, tris)
    if size: assert all(abs(b - a - s) < .06 for a, b, s in zip(box.min.to_tuple(), box.max.to_tuple(), size))
u.log('TERMINAL_IMPORT PASS')

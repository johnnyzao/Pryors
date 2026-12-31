"""Import the roof light bar. Run through the test queue:
python Tools/RunTest.py -n 1 -- <UnrealEditor-Cmd.exe> <Pryors.uproject> "-ExecutePythonScript=<this file>"
    -RenderOffscreen -unattended -nosplash -nop4 -NoSound -NoLiveCoding -NoAnalytics "-abslog=<log>"
"""
from pathlib import Path
import json
import unreal as u

root = Path(__file__).resolve().parent
helpers = root.parents[3] / '.agents/skills/pryors-decor/scripts/import_prop.py'
exec(helpers.read_text(encoding='utf-8').split('folders = [Path')[0])
DEST, NAME = '/Game/Pryors/Art/Vehicles/PoliceFleet', 'SM_PoliceLightBar'
FLASH = '''float side = Spot.y > 0 ? .5 : 0;
float u = frac(Clock + side);
float beat = (u < .11 || (u > .2 && u < .31)) ? 1 : 0;
float m = frac(Clock * 2 + .32);
if (abs(Spot.y) < 3.9) beat = m < .2 ? 1 : 0;
float lens = saturate((C.b - C.r * 1.5 - .06) * 8);
float light = saturate((C.g - .03) * 3);
float lamp = saturate((C.r - .15) * 4);
return On * beat * lens * (float3(.01, .06, .9) * (1.5 + 14 * light) + float3(4, 9, 16) * lamp);'''
tris = json.loads((root / 'fbx/triangles.json').read_text())
opt = put(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=False,
          mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_materials=False, import_textures=False, import_animations=False)
put(opt.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False,
    build_nanite=False, normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
mesh = load(DEST, root / f'fbx/{NAME}_L0.fbx', NAME, opt)
for i in (1, 2):
    assert sm.import_lod(mesh, i, str(root / f'fbx/{NAME}_L{i}.fbx')) == i
assert len(mesh.get_editor_property('static_materials')) == 1
surface = material(DEST, 'PoliceLightBar', root)
# The bar flashes by itself: each half twice in its half of a second, and the middle between them. The car only says that it is on.
P = u.MaterialProperty
if edit.get_material_property_input_node(surface, P.MP_EMISSIVE_COLOR) is None:
    node = lambda kind, x, y, **v: put(edit.create_material_expression(surface, kind, x, y), **v)
    flash = node(u.MaterialExpressionCustom, -300, 900, description='Flash', output_type=u.CustomMaterialOutputType.CMOT_FLOAT3, code=FLASH,
                 inputs=[put(u.CustomInput(), input_name=n) for n in ('C', 'Spot', 'Clock', 'On')])
    sheet = edit.get_material_property_input_node(surface, P.MP_BASE_COLOR)
    spot, clock = node(u.MaterialExpressionLocalPosition, -900, 900), node(u.MaterialExpressionTime, -900, 1050)
    on = node(u.MaterialExpressionScalarParameter, -900, 1200, parameter_name='On', default_value=0., use_custom_primitive_data=True, primitive_data_index=0)
    for source, out, pin in ((sheet, 'RGB', 'C'), (spot, '', 'Spot'), (clock, '', 'Clock'), (on, '', 'On')):
        assert edit.connect_material_expressions(source, out, flash, pin), pin
    assert edit.connect_material_property(flash, '', P.MP_EMISSIVE_COLOR)
    edit.recompile_material(surface)
    assert lib.save_loaded_asset(surface, False)
mesh.set_material(0, surface)
assert sm.set_lod_screen_sizes(mesh, [1., .12, .04]) and sm.get_lod_count(mesh) == 3
assert lib.save_loaded_asset(mesh, False)
box = mesh.get_bounding_box()
size = [b - a for a, b in zip(box.min.to_tuple(), box.max.to_tuple())]
got = [mesh.get_num_triangles(i) for i in range(3)]
u.log(f'LIGHT BAR tris={got} box={box.min.to_tuple()} {box.max.to_tuple()}')
assert got == [tris[f'{NAME}_L{i}'] for i in range(3)], got
assert all(abs(a - b) < .1 for a, b in zip(size, (25, 88, 14.98))), size
u.log('LIGHT BAR PASS')
u.SystemLibrary.quit_editor()

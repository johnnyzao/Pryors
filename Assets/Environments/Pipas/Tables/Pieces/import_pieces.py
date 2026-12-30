"""Papers, chips, cards and plate numbers of the betting tables into Unreal. Run through the test queue like import_prop.py.
Ends with BET_PIECES PASS."""
from pathlib import Path
import json
import unreal as u

HERE, DEST = Path(__file__).resolve().parent, '/Game/Pryors/Environments/Pipas/Tables'
tools, lib, edit = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialEditingLibrary
sm = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
assert sm
u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
P, S, C = u.MaterialProperty, u.MaterialSamplerType, u.TextureCompressionSettings


def put(o, **v):
    for k, x in v.items(): o.set_editor_property(k, x)
    return o


def load(file, name, options=None):
    t = put(u.AssetImportTask(), filename=str(file), destination_path=DEST, destination_name=name, automated=True, save=False, replace_existing=True, replace_existing_settings=True)
    if options: put(t, options=options)
    tools.import_asset_tasks([t]); a = lib.load_asset(f'{DEST}/{name}'); assert a, file
    return a


def texture(name, **v):
    t = put(load(HERE/f'{name}.png', name), **v); assert lib.save_loaded_asset(t, False); return t


papers = {n: texture(f'T_BetPaper{n}', srgb=True, compression_settings=C.TC_BC7) for n in ('Roulette', 'Blackjack', 'Fight')}
relief = texture('T_BetPaper_Normal', srgb=False, compression_settings=C.TC_NORMALMAP, flip_green_channel=True)
# The interface shows the chips too, so the sheet stays whole in memory.
cells = texture('T_BetPieces', srgb=True, compression_settings=C.TC_BC7, never_stream=True)
white = u.load_asset('/Engine/EngineResources/WhiteSquareTexture')


def fresh(name):
    path = f'{DEST}/{name}'
    if lib.does_asset_exist(path):
        m = lib.load_asset(path); edit.delete_all_material_expressions(m); return m
    return tools.create_asset(name, DEST, u.Material, u.MaterialFactoryNew())


def node(m, kind, x, y, **v): return put(edit.create_material_expression(m, getattr(u, 'MaterialExpression' + kind), x, y), **v)
def join(a, out, b, pin): assert edit.connect_material_expressions(a, out, b, pin), (a, out, b, pin)
def end(a, out, p): assert edit.connect_material_property(a, out, p), p


def done(m, instanced):
    if instanced: edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(m); assert lib.save_loaded_asset(m, False); return m


# Paper: the drawing, darkened by the ink that the game writes during play.
m = fresh('M_BetPaper')
page = node(m, 'TextureSampleParameter2D', -900, 0, parameter_name='Page', texture=papers['Roulette'], sampler_type=S.SAMPLERTYPE_COLOR)
place = node(m, 'TextureCoordinate', -1300, 300, u_tiling=2048/1952, v_tiling=1024/944)
ink = node(m, 'TextureSampleParameter2D', -900, 300, parameter_name='Ink', texture=white, sampler_type=S.SAMPLERTYPE_COLOR); join(place, '', ink, 'UVs')
mix = node(m, 'Multiply', -500, 0); join(page, 'RGB', mix, 'A'); join(ink, 'RGB', mix, 'B'); end(mix, '', P.MP_BASE_COLOR)
rough = node(m, 'LinearInterpolate', -500, 250, const_a=.93, const_b=.4); join(page, 'A', rough, 'Alpha'); end(rough, '', P.MP_ROUGHNESS)
metal = node(m, 'Multiply', -500, 400, const_b=.5); join(page, 'A', metal, 'A'); end(metal, '', P.MP_METALLIC)
bump = node(m, 'TextureSample', -900, 600, texture=relief, sampler_type=S.SAMPLERTYPE_NORMAL); end(bump, 'RGB', P.MP_NORMAL)
done(m, False)
for n, t in papers.items():
    path = f'{DEST}/MI_BetPaper{n}'
    i = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(f'MI_BetPaper{n}', DEST, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(i, m); edit.set_material_instance_texture_parameter_value(i, 'Page', t); assert lib.save_loaded_asset(i, False)

# Chips, cards and numbers: one sheet of cells. Each instance says how far its cell is from the first one.
m = put(fresh('M_BetPieces'), blend_mode=u.BlendMode.BLEND_MASKED, opacity_mask_clip_value=.45)
uv = node(m, 'TextureCoordinate', -1500, 0)
a, b = (node(m, 'PerInstanceCustomData', -1500, 150 + i*120, data_index=i) for i in range(2))
both = node(m, 'AppendVector', -1250, 180); join(a, '', both, 'A'); join(b, '', both, 'B')
pick = node(m, 'Custom', -1000, 60, code='return Coord.x>1.5 ? Coord-float2(2,0) : Coord+Shift;', output_type=u.CustomMaterialOutputType.CMOT_FLOAT2,
            inputs=[put(u.CustomInput(), input_name='Coord'), put(u.CustomInput(), input_name='Shift')])
join(uv, '', pick, 'Coord'); join(both, '', pick, 'Shift')
tex = node(m, 'TextureSample', -700, 0, texture=cells, sampler_type=S.SAMPLERTYPE_COLOR); join(pick, '', tex, 'UVs')
end(tex, 'RGB', P.MP_BASE_COLOR); end(tex, 'A', P.MP_OPACITY_MASK)
end(node(m, 'Constant', -700, 350, r=.62), '', P.MP_ROUGHNESS)
pieces = done(m, True)

tris = json.loads((HERE/'fbx/triangles.json').read_text())
for name in [f'SM_BetPaper{n}' for n in papers] + ['SM_BetChip', 'SM_BetCard', 'SM_BetNumber']:
    opt = put(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=False, mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,
              import_materials=False, import_textures=False, import_animations=False)
    put(opt.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False, build_nanite=False, normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    mesh = load(HERE/f'fbx/{name}_L0.fbx', name, opt)
    for i in (1, 2): assert sm.import_lod(mesh, i, str(HERE/f'fbx/{name}_L{i}.fbx')) == i
    mesh.set_material(0, lib.load_asset(f'{DEST}/MI_{name[3:]}') if 'Paper' in name else pieces)
    assert sm.set_lod_screen_sizes(mesh, [1., .3, .1] if 'Paper' in name else [1., .02, .006])
    assert lib.save_loaded_asset(mesh, False)
    got, want = [mesh.get_num_triangles(i) for i in range(3)], [tris[f'{name}_L{i}'] for i in range(3)]
    box = mesh.get_bounding_box(); u.log(f'BET_PIECE {name} tris={got} want={want} box={box.min.to_tuple()} {box.max.to_tuple()}')
    assert got == want, name
u.log('BET_PIECES PASS')

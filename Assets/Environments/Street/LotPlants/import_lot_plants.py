"""Plants of the plots and of the open land into /Game/Pryors/Environments/Plants. Run through the test queue with -ExecutePythonScript,
as import_prop.py of the decoration skill. Safe to repeat; it never touches the plants of the street. Ends with LOT_PLANTS_IMPORT PASS.
"""
from pathlib import Path
import json
import unreal as u

LOT, DEST = Path(__file__).resolve().parent, '/Game/Pryors/Environments/Plants'
FIELD = LOT.parent/'LandPlants'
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


def material(folder, name):
    """Leaves are cut out of the sheet. Their normals bend round the crown on purpose, so the back of a leaf keeps the one of its front."""
    leaf = not name.endswith('Solid')
    path = f'{DEST}/M_{name}'
    if lib.does_asset_exist(path):
        m = lib.load_asset(path)
        edit.delete_all_material_expressions(m)
    else: m = tools.create_asset(f'M_{name}', DEST, u.Material, u.MaterialFactoryNew())
    node = lambda k, x, y, **v: put(edit.create_material_expression(m, k, x, y), **v)
    join = lambda a, pin, b, to: edit.connect_material_expressions(a, pin, b, to) or (_ for _ in ()).throw(AssertionError((name, pin, to)))
    out = lambda a, pin, prop: edit.connect_material_property(a, pin, prop) or (_ for _ in ()).throw(AssertionError((name, pin, prop)))
    if leaf: put(m, blend_mode=u.BlendMode.BLEND_MASKED, opacity_mask_clip_value=.4, two_sided=True, shading_model=u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    maps = {}
    for i, (tag, comp, kind) in enumerate((('BaseColor', C.TC_DEFAULT, T.SAMPLERTYPE_COLOR), ('Normal', C.TC_NORMALMAP, T.SAMPLERTYPE_NORMAL), ('ORM', C.TC_MASKS, T.SAMPLERTYPE_MASKS))):
        tex = put(load(folder/f'tex/T_{name}_{tag}.png', f'T_{name}_{tag}'), srgb=tag == 'BaseColor', compression_settings=comp, flip_green_channel=tag == 'Normal')
        if tag != 'BaseColor': put(tex, max_texture_size=2048 if name == 'FoliageSolid' else 1024)
        elif leaf: put(tex, do_scale_mips_for_alpha_coverage=True, alpha_coverage_thresholds=u.Vector4(0, 0, 0, .4))
        assert lib.save_loaded_asset(tex, False)
        maps[tag] = node(u.MaterialExpressionTextureSample, -900, i*300, texture=tex, sampler_type=kind)
    chance = node(u.MaterialExpressionPerInstanceRandom, -1100, -250)
    tone = node(u.MaterialExpressionLinearInterpolate, -800, -250)
    # A quarter of the light goes through a leaf, as in the approved pictures: what stays on it is the rest.
    stays = .75 if leaf else 1
    join(node(u.MaterialExpressionConstant3Vector, -1100, -500, constant=u.LinearColor(.87*stays, .88*stays, .85*stays)), '', tone, 'A')
    join(node(u.MaterialExpressionConstant3Vector, -1100, -380, constant=u.LinearColor(1.11*stays, 1.08*stays, 1.05*stays)), '', tone, 'B')
    join(chance, '', tone, 'Alpha')
    colour = node(u.MaterialExpressionMultiply, -500, 0)
    join(maps['BaseColor'], 'RGB', colour, 'A'); join(tone, '', colour, 'B'); out(colour, '', P.MP_BASE_COLOR)
    if leaf:
        out(maps['BaseColor'], 'A', P.MP_OPACITY_MASK)
        glow = node(u.MaterialExpressionMultiply, -300, 700, const_b=.25/stays)
        join(colour, '', glow, 'A'); out(glow, '', P.MP_SUBSURFACE_COLOR)
        same = node(u.MaterialExpressionMultiply, -500, 300)
        join(maps['Normal'], 'RGB', same, 'A'); join(node(u.MaterialExpressionTwoSidedSign, -700, 450), '', same, 'B'); out(same, '', P.MP_NORMAL)
    else: out(maps['Normal'], 'RGB', P.MP_NORMAL)
    out(maps['ORM'], 'R', P.MP_AMBIENT_OCCLUSION); out(maps['ORM'], 'G', P.MP_ROUGHNESS)
    out(node(u.MaterialExpressionConstant, -300, 900, r=.2), '', P.MP_SPECULAR)
    edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(m)
    assert lib.save_loaded_asset(m, False)
    return m


LOOKS = {f'M_{n}': material(f, n) for f, n in ((LOT, 'Foliage'), (LOT, 'FoliageSolid'), (FIELD, 'FoliageLand'), (FIELD, 'FoliageLandSolid'))}
REPORT = {**json.loads((LOT/'report.json').read_text()), **json.loads((FIELD/'report.json').read_text())}
# Folder, piece, screen sizes, and the box that stops things: size in cm, standing on the ground, and its middle along X.
L, W = LOT, FIELD
SET = [(L, 'SM_LotOrange', (1, .3, .09), (30, 30, 210)), (L, 'SM_LotOlive', (1, .3, .09), (44, 44, 185)), (L, 'SM_LotCypress', (1, .35, .1), (30, 30, 220)),
       (L, 'SM_LotHedgeBox', (1, .35, .12), (800, 80, 210)), (L, 'SM_LotHedgeCamellia', (1, .35, .12), (800, 80, 210)),
       (L, 'SM_LotHydrangea', (1, .12, .04), None), (L, 'SM_LotShrub', (1, .12, .04), None),
       (L, 'SM_PlanterLongLavender', (1, .25, .08), (400, 80, 110)), (L, 'SM_PlanterLongBox', (1, .25, .08), (400, 80, 110)),
       (L, 'SM_PlanterLavender', (1, .18, .06), (200, 100, 110)), (L, 'SM_PlanterHydrangea', (1, .18, .06), (200, 100, 110)),
       (L, 'SM_PotHydrangea', (1, .15, .05), (120, 120, 110)), (L, 'SM_VegetableBed', (1, .3, .1), (500, 250, 110)),
       (L, 'SM_TuftDry', (1, .05), None), (L, 'SM_TuftGreen', (1, .05), None), (L, 'SM_TuftFlowers', (1, .05), None),
       (W, 'SM_LandPine', (1, .3, .09, .04), (52, 48, 380, 7)), (W, 'SM_LandCork', (1, .3, .09, .035), (72, 72, 190)), (W, 'SM_LandRound', (1, .3, .09, .035), (40, 40, 170)),
       (W, 'SM_LandHeath', (1, .1, .035), None), (W, 'SM_LandBroom', (1, .1, .035), None), (W, 'SM_LandRush', (1, .05, .02), None)]
for folder, name, screens, box in SET:
    opt = put(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=False,
              mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_materials=False, import_textures=False, import_animations=False)
    put(opt.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False,
        build_nanite=False, normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    mesh = load(folder/f'fbx/{name}_L0.fbx', name, opt)
    for i in range(1, len(screens)): assert sm.import_lod(mesh, i, str(folder/f'fbx/{name}_L{i}.fbx')) == i
    slots = [str(s.get_editor_property('material_slot_name')).split('.')[0] for s in mesh.get_editor_property('static_materials')]
    for i, slot in enumerate(slots): mesh.set_material(i, LOOKS[slot])
    assert sm.set_lod_screen_sizes(mesh, [float(s) for s in screens]) and sm.get_lod_count(mesh) == len(screens)
    boxes = [put(u.KBoxElem(), center=u.Vector(box[3] if len(box) > 3 else 0, 0, box[2]/2), x=box[0], y=box[1], z=box[2])] if box else []
    body = mesh.get_editor_property('body_setup')
    put(body, agg_geom=put(body.get_editor_property('agg_geom'), box_elems=boxes, convex_elems=[]))
    assert lib.save_loaded_asset(mesh, False)
    got, want = [mesh.get_num_triangles(i) for i in range(len(screens))], [r['tris'] for r in REPORT[name]][:len(screens)]
    b = mesh.get_bounding_box()
    used = [[sm.get_lod_material_slot(mesh, i, k) for k in range(mesh.get_num_sections(i))] for i in range(len(screens))]
    u.log(f'LOT_PLANT {name} tris={got} slots={slots} used={used} box={b.min.to_tuple()} {b.max.to_tuple()}')
    assert got == want, (name, got, want)
u.log('LOT_PLANTS_IMPORT PASS')

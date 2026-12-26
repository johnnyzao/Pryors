"""Imports the stationary trade truck with its service hatch facing -Y. Run with UnrealEditor-Cmd -ExecutePythonScript for the static mesh editor subsystem."""
from pathlib import Path
import unreal as ue

HERE = Path(__file__).resolve().parent
FOLDER = '/Game/Pryors/Equipment/TradeTruck'
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
LIB = ue.EditorAssetLibrary
EDIT = ue.MaterialEditingLibrary
C = ue.TextureCompressionSettings


def ingest(file, name, options=None):
    task = ue.AssetImportTask()
    for k, v in dict(filename=str(file), destination_path=FOLDER, destination_name=name, automated=True,
                     save=False, replace_existing=True, replace_existing_settings=True).items():
        task.set_editor_property(k, v)
    if options: task.set_editor_property('options', options)
    TOOLS.import_asset_tasks([task])
    obj = LIB.load_asset(f'{FOLDER}/{name}')
    if not obj: raise RuntimeError(f'Import failed: {file}')
    return obj


def save(asset):
    if not LIB.save_loaded_asset(asset, only_if_is_dirty=False): raise RuntimeError('Save failed: ' + asset.get_path_name())


def texture(name, compression):
    tex = ingest(HERE / f'{name}.png', name)
    tex.set_editor_property('srgb', compression == C.TC_DEFAULT)
    tex.set_editor_property('compression_settings', compression)
    if compression == C.TC_NORMALMAP: tex.set_editor_property('flip_green_channel', False)  # Input is already DirectX.
    save(tex)
    return tex


def material(name, stem, orm):
    path = f'{FOLDER}/{name}'
    mat = LIB.load_asset(path) if LIB.does_asset_exist(path) else TOOLS.create_asset(name, FOLDER, ue.Material, ue.MaterialFactoryNew())
    EDIT.delete_all_material_expressions(mat)
    T, P = ue.MaterialSamplerType, ue.MaterialProperty
    maps = [('BaseColor', C.TC_DEFAULT, T.SAMPLERTYPE_COLOR, [('RGB', P.MP_BASE_COLOR)]),
            ('NormalDX', C.TC_NORMALMAP, T.SAMPLERTYPE_NORMAL, [('RGB', P.MP_NORMAL)]),
            ('ORM', C.TC_MASKS, T.SAMPLERTYPE_MASKS, [('R', P.MP_AMBIENT_OCCLUSION), ('G', P.MP_ROUGHNESS), ('B', P.MP_METALLIC)]) if orm
            else ('Roughness', C.TC_MASKS, T.SAMPLERTYPE_MASKS, [('G', P.MP_ROUGHNESS)])]
    for i, (suffix, comp, kind, pins) in enumerate(maps):
        n = EDIT.create_material_expression(mat, ue.MaterialExpressionTextureSample, -600, i*300)
        n.set_editor_property('texture', texture(f'{stem}_{suffix}', comp))
        n.set_editor_property('sampler_type', kind)
        for out, prop in pins: assert EDIT.connect_material_property(n, out, prop), (name, out)
    luminous = EDIT.create_material_expression(mat, ue.MaterialExpressionTextureSample, -600, 960)
    luminous.set_editor_property('texture', texture(f'{stem}_Emission', C.TC_DEFAULT))
    luminous.set_editor_property('sampler_type', T.SAMPLERTYPE_COLOR)
    gain = EDIT.create_material_expression(mat, ue.MaterialExpressionMultiply, -250, 960)
    gain.set_editor_property('const_b', 3.5)
    assert EDIT.connect_material_expressions(luminous, 'RGB', gain, 'A')
    assert EDIT.connect_material_property(gain, '', P.MP_EMISSIVE_COLOR)
    mat.set_editor_property('used_with_instanced_static_meshes', True)
    save(mat)
    return mat


def mesh(stem, slots, box, nanite, solid=()):
    s = ue.FbxImportUI()
    s.set_editor_property('automated_import_should_detect_type', False)
    s.set_editor_property('mesh_type_to_import', ue.FBXImportType.FBXIT_STATIC_MESH)
    for k in ('import_materials', 'import_textures', 'import_as_skeletal', 'import_animations'): s.set_editor_property(k, False)
    d = s.get_editor_property('static_mesh_import_data')
    d.set_editor_property('combine_meshes', True)
    d.set_editor_property('auto_generate_collision', False)
    d.set_editor_property('normal_import_method', ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    d.set_editor_property('build_nanite', nanite)
    sm = ingest(HERE / f'{stem}.fbx', stem, s)
    n = sm.get_editor_property('nanite_settings'); n.set_editor_property('enabled', nanite); sm.set_editor_property('nanite_settings', n)
    names = [str(m.material_slot_name) for m in sm.get_editor_property('static_materials')]
    for i, slot in enumerate(names): sm.set_material(i, next(m for k, m in slots.items() if k in slot))
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    settings = ue.StaticMeshReductionOptions()
    levels = []
    for fraction, screen in [(1.0, 1.0), (.55, .42), (.22, .20), (.08, .08)]:
        level = ue.StaticMeshReductionSettings()
        level.set_editor_property('percent_triangles', fraction)
        level.set_editor_property('screen_size', screen)
        levels.append(level)
    settings.set_editor_property('auto_compute_lod_screen_size', False)
    settings.set_editor_property('reduction_settings', levels)
    assert editor.set_lods(sm, settings) == len(levels)
    elems = []
    for centre, size in solid:
        e = ue.KBoxElem()
        for k, v in dict(center=ue.Vector(*centre), x=size[0], y=size[1], z=size[2]).items(): e.set_editor_property(k, v)
        elems.append(e)
    body = sm.get_editor_property('body_setup')
    agg = body.get_editor_property('agg_geom'); agg.set_editor_property('box_elems', elems); body.set_editor_property('agg_geom', agg)
    b = sm.get_bounding_box()
    got = (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)
    hulls = len(LIB.load_asset(f'{FOLDER}/{stem}').get_editor_property('body_setup').get_editor_property('agg_geom').get_editor_property('box_elems'))
    ue.log(f'TRADE_TRUCK {stem} slots={names} tris={sm.get_num_triangles(0)} hulls={hulls} box={[round(v, 2) for v in got]}')
    assert all(abs(a-t)<limit for a,t,limit in zip(got, box, (15, 26, 4, 18, 30, 14))), (got, box)
    assert len(names)==1 and hulls==len(solid)
    ue.log(f'TRADE_TRUCK LODs={[sm.get_num_triangles(i) for i in range(4)]}')
    save(sm)
    return hulls



# Keep the booth opening clear above the counter and under the shutter.
hulls = [
    ((-15,133,81), (630,226,92)),
    ((-231,133,201), (198,226,148)),
    ((211,133,201), (158,226,148)),
    ((0,239,188), (265,12,123)),
    ((0,26,123), (266,52,8)),
    ((0,133,266), (266,226,40)),
    ((-25.5,133,280.5), (610,226,11)),
    ((299,133,46), (22,233,24)),
    ((-331,133,45), (16,231,20)),
    ((0,-33,248), (266,103,7)),
]
for axle in (-184,213):
    for track in (39,227):
        hulls.append(((axle,track,39), (73,35,78)))
paint = material('M_TradeTruck', 'T_TradeTruck', True)
mesh('SM_TradeTruck', {'':paint}, (-339,-82,0,310,266,288), False, hulls)
ue.log('TRADE_TRUCK import ready')

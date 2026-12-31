"""The T-45 level assets, in an isolated project that holds a copy of the T45 folder. env T45_LEVELS = this folder.
Nothing approved is written: M_T45 is only read and copied into M_T45_Parts."""
import os, unreal as ue
SRC = os.environ['T45_LEVELS']; F = '/Game/Pryors/Equipment/Weapons/T45'
LIB, ED = ue.EditorAssetLibrary, ue.MaterialEditingLibrary; TOOLS = ue.AssetToolsHelpers.get_asset_tools(); SUB = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
ue.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0'); C, P = ue.TextureCompressionSettings, ue.MaterialProperty
def need(ok, what):
    if not ok: raise RuntimeError('T45_LEVELS failed: ' + what)
def ingest(file, name, options=None):
    need(os.path.isfile(file), file); t = ue.AssetImportTask()
    for k, v in dict(filename=file, destination_path=F, destination_name=name, automated=True, save=False, replace_existing=True, replace_existing_settings=True).items(): t.set_editor_property(k, v)
    if options: t.set_editor_property('options', options)
    TOOLS.import_asset_tasks([t]); need(t.get_editor_property('imported_object_paths'), 'import ' + name); return LIB.load_asset(f'{F}/{name}')
sheets = {}
for sheet, name, srgb, comp, flip in (('BaseColor', 'BaseColor', True, C.TC_DEFAULT, False), ('Normal', 'Normal', False, C.TC_NORMALMAP, True), ('ORM', 'RM', False, C.TC_MASKS, False)):
    t = ingest(f'{SRC}/textures/T_T45_Parts_{sheet}.png', 'T_T45_Parts_' + name)
    for k, v in dict(srgb=srgb, compression_settings=comp, flip_green_channel=flip).items(): t.set_editor_property(k, v)
    need(LIB.save_loaded_asset(t, False), name); sheets['T_T45_' + name] = t
gun = LIB.load_asset(F + '/M_T45'); need(gun, 'M_T45')
if LIB.does_asset_exist(F + '/M_T45_Parts'): LIB.delete_asset(F + '/M_T45_Parts')
new = LIB.duplicate_asset(F + '/M_T45', F + '/M_T45_Parts'); need(new, 'material copy'); seen, swapped = set(), set()
def walk(n):
    if not n or n.get_name() in seen: return
    seen.add(n.get_name())
    if isinstance(n, ue.MaterialExpressionTextureBase):
        t = n.get_editor_property('texture'); k = t.get_name() if t else ''; ue.log_warning(f'T45_LEVELS node {type(n).__name__} {k}')
        if k in sheets: n.set_editor_property('texture', sheets[k]); swapped.add(k)
    for i in ED.get_inputs_for_material_expression(new, n): walk(i)
for p in (P.MP_BASE_COLOR, P.MP_NORMAL, P.MP_ROUGHNESS, P.MP_METALLIC, P.MP_AMBIENT_OCCLUSION, P.MP_SPECULAR, P.MP_EMISSIVE_COLOR): walk(ED.get_material_property_input_node(new, p))
need(swapped == set(sheets), f'textures swapped {swapped}'); ED.recompile_material(new); need(LIB.save_loaded_asset(new, False), 'M_T45_Parts')
for s in ('_L0', '_L1', '_L2', '_L0_Fixed', '_L1_Fixed', '_L2_Fixed', '_L2_Piece'):
    o = ue.FbxImportUI(); o.set_editor_property('automated_import_should_detect_type', False); o.set_editor_property('mesh_type_to_import', ue.FBXImportType.FBXIT_STATIC_MESH)
    for k in ('import_materials', 'import_textures', 'import_as_skeletal', 'import_animations'): o.set_editor_property(k, False)
    d = o.get_editor_property('static_mesh_import_data')
    for k, v in dict(combine_meshes=True, auto_generate_collision=False, build_nanite=False, generate_lightmap_u_vs=False, normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items(): d.set_editor_property(k, v)
    stem = 'SM_T45' + s; need(not LIB.does_asset_exist(f'{F}/{stem}'), stem + ' still there, take the old file out first')
    m = ingest(f'{SRC}/export/{stem}_LOD0.fbx', stem, o); n = m.get_editor_property('nanite_settings'); n.set_editor_property('enabled', False); m.set_editor_property('nanite_settings', n)
    for l in (1, 2, 3): need(SUB.import_lod(m, l, f'{SRC}/export/{stem}_LOD{l}.fbx') == l, f'{stem} level {l}')
    k = m.get_bounds().sphere_radius / 42.95; need(SUB.set_lod_screen_sizes(m, [1., .125 * k, .05 * k, .019 * k]), 'screens')
    if s == '_L2_Piece':   # the new drum has no approved piece, but the game copies the finish by slot number: keep 0 for the gun and 1 for the parts
        keep = ue.StaticMaterial(); keep.set_editor_property('material_slot_name', 'M_T45'); keep.set_editor_property('material_interface', gun); m.set_editor_property('static_materials', [keep] + list(m.static_materials))
        for l in range(4):
            for x in range(m.get_num_sections(l)): SUB.set_lod_material_slot(m, 1, l, x)
        need(all(SUB.get_lod_material_slot(m, l, x) == 1 for l in range(4) for x in range(m.get_num_sections(l))), 'drum sections')
    slots = [str(x.material_slot_name) for x in m.static_materials]; need(slots == ['M_T45', 'M_T45_Parts'], f'{stem} slots {slots}')
    m.set_material(0, gun); m.set_material(1, new); m.set_editor_property('light_map_coordinate_index', 0); need(LIB.save_loaded_asset(m, False), stem)
    b = m.get_bounding_box(); r = [(SUB.get_number_verts(m, l), [SUB.get_lod_material_slot(m, l, x) for x in range(m.get_num_sections(l))]) for l in range(4)]
    ue.log_warning(f'T45_LEVELS {stem} lods={m.get_num_lods()} tris={[m.get_num_triangles(l) for l in range(4)]} slots={r} box=({b.min.x:.2f},{b.min.y:.2f},{b.min.z:.2f})..({b.max.x:.2f},{b.max.y:.2f},{b.max.z:.2f})')
m = LIB.load_asset(F + '/SM_T45'); b = m.get_bounding_box(); ue.log_warning(f'T45_LEVELS approved box=({b.min.x:.2f},{b.min.y:.2f},{b.min.z:.2f})..({b.max.x:.2f},{b.max.y:.2f},{b.max.z:.2f})'); ue.log_warning('T45_LEVELS PASS')

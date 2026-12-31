"""Puts the thin GR-12 over the assets of the game: twelve meshes with the same names, materials, slots and level changes, and the sheets of the
PRYORS finish. Run with -ExecutePythonScript in a copy, through Tools/RunTest.py."""
import os
import unreal as ue
GUN=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/');B='/Game/Pryors/Equipment/Weapons/GR12'
LIB=ue.EditorAssetLibrary;SUB=ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem);T=ue.AssetToolsHelpers.get_asset_tools()
ue.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
def need(ok,w):
    if not ok:raise RuntimeError('SLIM failed: '+w)
paint={'M_GR12':LIB.load_asset(B+'/M_GR12'),'M_GR12_Parts':LIB.load_asset(B+'/M_GR12_Parts')};need(all(paint.values()),'materials')
for s in ('','_Fixed','_Piece','_Handle','_L0','_L0_Fixed','_L0_Piece','_L1','_L1_Fixed','_L1_Piece','_L2','_L2_Fixed'):
    n='SM_GR12'+s;ref=LIB.load_asset(f'{B}/{n}');need(ref,'approved '+n);SRC=GUN+('/Levels/export' if '_L' in n else '/Base/export')
    screens=[float(x) for x in SUB.get_lod_screen_sizes(ref)][:4];count=len(ref.static_materials);r=[ref.get_num_triangles(l) for l in range(min(4,ref.get_num_lods()))]
    slots=[str(x.material_slot_name) for x in ref.static_materials]
    materials=[ref.get_material(i) for i in range(count)]
    ref=None;need(LIB.delete_asset(f'{B}/{n}'),'take out '+n)
    u=ue.FbxImportUI();u.set_editor_property('automated_import_should_detect_type',False);u.set_editor_property('mesh_type_to_import',ue.FBXImportType.FBXIT_STATIC_MESH)
    for k in('import_materials','import_textures','import_as_skeletal','import_animations'):u.set_editor_property(k,False)
    d=u.get_editor_property('static_mesh_import_data')
    for k,v in dict(combine_meshes=True,auto_generate_collision=False,build_nanite=False,generate_lightmap_u_vs=False,normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():d.set_editor_property(k,v)
    t=ue.AssetImportTask()
    for k,v in dict(filename=f'{SRC}/{n}_LOD0.fbx',destination_path=B,destination_name=n,automated=True,save=False,replace_existing=True,replace_existing_settings=True,options=u).items():t.set_editor_property(k,v)
    T.import_asset_tasks([t]);m=LIB.load_asset(f'{B}/{n}');need(m,n)
    q=m.get_editor_property('nanite_settings');q.set_editor_property('enabled',False);m.set_editor_property('nanite_settings',q)
    for l in(1,2,3):need(SUB.import_lod(m,l,f'{SRC}/{n}_LOD{l}.fbx')==l,f'{n} level {l}')
    sl=[str(x.material_slot_name) for x in m.static_materials];need(set(sl)<=set(paint),f'{n} slots {sl}');need(len(sl)==count,f'{n} slot count {sl}')
    need(sl==slots,f'{n} slots {sl} expected {slots}')
    for i,x in enumerate(sl):m.set_material(i,materials[i])
    m.set_editor_property('light_map_coordinate_index',0)
    a=[m.get_num_triangles(l) for l in range(4)]
    need(SUB.set_lod_screen_sizes(m,screens),'screens')
    actual=[float(v) for v in SUB.get_lod_screen_sizes(m)][:4]
    ue.log_warning(f'SLIM {n} tris={a} vs {r}, thresholds={actual} vs {screens}')
    need(a==r and len(a)==len(screens)==4,n+' LODs')
    need(LIB.save_loaded_asset(m,False),'save '+n);b=m.get_bounding_box();ue.log_warning(f'SLIM {n} tris={a} approved={r} box=({b.min.x:.2f},{b.min.y:.2f},{b.min.z:.2f})..({b.max.x:.2f},{b.max.y:.2f},{b.max.z:.2f})')
for sheet in('BaseColor','ORM'):
    n=f'T_GR12_Pryors_{sheet}';F=B+'/Skins/Pryors';keep=('srgb','compression_settings','flip_green_channel','never_stream','lod_group');ref=LIB.load_asset(f'{F}/{n}');was={k:ref.get_editor_property(k) for k in keep}
    t=ue.AssetImportTask()
    for k,v in dict(filename=f'{GUN}/Skins/Pryors/T_GR12_{sheet}.png',destination_path=F,destination_name=n,automated=True,save=False,replace_existing=True).items():t.set_editor_property(k,v)
    T.import_asset_tasks([t]);m=LIB.load_asset(f'{F}/{n}')
    for k,v in was.items():m.set_editor_property(k,v)
    ue.SystemLibrary.execute_console_command(None,'Editor.AsyncTextureCompilationFinishAll');need(LIB.save_loaded_asset(m,False),n);ue.log_warning(f'SLIM {n} {was}')
ue.log_warning('SLIM PASS')

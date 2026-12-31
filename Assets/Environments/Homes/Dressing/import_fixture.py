"""Run via RunTest and -ExecutePythonScript. Preserve original slot assignments by imported name."""
from pathlib import Path
import unreal as u, json
root=Path(__file__).resolve().parent
helpers=root.parents[3]/'.agents/skills/pryors-decor/scripts/import_prop.py'
exec(helpers.read_text(encoding='utf-8').split('folders = [Path')[0])
base='/Game/Pryors/Environments/Homes'
for name,(family,key,partial) in json.loads((root/'Fixture/targets.json').read_text()).items():
    if not partial:continue
    source=lib.load_asset(f'{base}/{family}/SM_{key}')
    assert source,key
    def slots(mesh):
        return [str(slot.get_editor_property('imported_material_slot_name')) for slot in mesh.get_editor_property('static_materials')]
    original=slots(source)

    opt=put(u.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,import_materials=False,import_textures=False,import_animations=False)
    put(opt.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,build_nanite=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,vertex_color_import_option=u.VertexColorImportOption.REPLACE)
    mesh=load(base+'/Dressing',root/'Fixture'/f'{name}_LOD0.fbx',name,opt)
    for i in (1,2):assert sm.import_lod(mesh,i,str(root/'Fixture'/f'{name}_LOD{i}.fbx'))==i
    assert set(slots(mesh))<=set(original) or len(original)==1,(slots(mesh),original)
    for i,k in enumerate(slots(mesh)):
        material=source.get_material(original.index(k) if k in original else 0)
        assert material
        mesh.set_material(i,material)
    assert sm.set_lod_screen_sizes(mesh,[1.,.55,.2])
    assert lib.save_loaded_asset(mesh,False)
    u.log(f'RESIDENCE CLEAR PASS {name} slots={slots(mesh)}')
u.SystemLibrary.quit_editor()



"""Run in the editor test queue with -ExecutePythonScript and -PipasReliefOnly."""
import os
from pathlib import Path
import runpy
import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
stand = root / 'Assets/Environments/Pipas/Hill/stand/model'
dest = '/Game/Pryors/Environments/Pipas/Tables'
assert '-PipasReliefOnly' in u.SystemLibrary.get_command_line()
assert u.EditorAssetLibrary.does_asset_exist(dest + '/M_BettingTable')
os.environ['PRYORS_PROP'] = str(stand)
props = runpy.run_path(str(root / '.agents/skills/pryors-decor/scripts/import_prop.py'))
sm, lib, put = (props[k] for k in ('sm', 'lib', 'put'))
visible = lib.load_asset(dest + '/SM_FightHillStand')
assert sm.get_simple_collision_count(visible) == 85
name = 'SM_FightHillSteps'
options = put(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True,
              import_as_skeletal=False, mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,
              import_materials=False, import_textures=False, import_animations=False)
put(options.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False,
    build_nanite=False, generate_lightmap_u_vs=False)
steps = props['load'](dest, stand / 'fbx' / (name + '.fbx'), name, options)
assert steps.get_num_triangles(0) == 528
sm.remove_collisions(steps)
assert sm.get_simple_collision_count(steps) == 0
sm.enable_section_collision(steps, True, 0, 0)
assert sm.is_section_collision_enabled(steps, 0, 0)
steps.set_editor_property('lod_for_collision', 0)
put(steps.get_editor_property('body_setup'), double_sided_geometry=True,
    collision_trace_flag=u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
assert lib.save_loaded_asset(steps, False)
u.log('HILL_STAND PASS 85 boxes + 528 stair triangles')
runpy.run_path(str(root / 'Tools/import_pipas_miradouro.py'))
runpy.run_path(str(root / 'Tools/pipas_apron.py'))
u.log('HILL_IMPORT PASS')

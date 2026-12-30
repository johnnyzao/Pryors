"""Imports SM_<ID>_Open and SM_<ID>_Handle from output/weapon-pull/<ID>, written by split.py, with the material of the weapon.
With -PullLevels it imports the parts of the levels instead, written by split_levels.py, with the materials of each level.

    UnrealEditor-Cmd.exe Pryors.uproject -ExecutePythonScript=<this file> -PullParts=MK4A -RenderOffscreen -unattended -nosplash -nop4 -NoSound

The approved meshes of the weapon are only read.
"""
from pathlib import Path
import re
import time
import unreal as ue

ROOT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
NAMES = re.search(r'-PullParts=([\w,]+)', ue.SystemLibrary.get_command_line())[1].split(',')
LEVELS = '-pulllevels' in ue.SystemLibrary.get_command_line().lower()
LIB = ue.EditorAssetLibrary
SUB = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
ue.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')


def need(ok, what):
    if not ok: raise RuntimeError('PULL_PARTS failed: ' + what)


for name in NAMES:
    folder = f'/Game/Pryors/Equipment/Weapons/{name}'
    whole = LIB.load_asset(f'{folder}/SM_{name}')
    screens = [float(x) for x in SUB.get_lod_screen_sizes(whole)]
    size = whole.get_bounds().sphere_radius
    parts = [f'L{i}_{p}' for i in range(3) for p in ('Open', 'Handle')] if LEVELS else ['Open', 'Handle']
    for part in parts:
        if LEVELS and not (ROOT / f'output/weapon-pull/{name}/SM_{name}_{part}_LOD0.fbx').exists(): continue
        stem = f'SM_{name}_{part}'
        source = lambda level: ROOT / f'output/weapon-pull/{name}/{stem}_LOD{level}.fbx'
        s = ue.FbxImportUI()
        s.set_editor_property('automated_import_should_detect_type', False)
        s.set_editor_property('mesh_type_to_import', ue.FBXImportType.FBXIT_STATIC_MESH)
        for k in ('import_materials', 'import_textures', 'import_as_skeletal', 'import_animations'): s.set_editor_property(k, False)
        d = s.get_editor_property('static_mesh_import_data')
        for k, v in dict(combine_meshes=True, auto_generate_collision=False, build_nanite=False, generate_lightmap_u_vs=False,
                         normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items(): d.set_editor_property(k, v)
        task = ue.AssetImportTask()
        for k, v in dict(filename=str(source(0)), destination_path=folder, destination_name=stem, automated=True, save=False,
                         replace_existing=True, replace_existing_settings=True, options=s).items(): task.set_editor_property(k, v)
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        m = LIB.load_asset(f'{folder}/{stem}')
        need(m, stem)
        nanite = m.get_editor_property('nanite_settings')
        nanite.set_editor_property('enabled', False)
        m.set_editor_property('nanite_settings', nanite)
        for level in (1, 2, 3): need(SUB.import_lod(m, level, str(source(level))) == level, f'{stem} level {level}')
        # A small part has a small sphere: smaller numbers, so it changes level together with the weapon.
        share = m.get_bounds().sphere_radius / size
        need(SUB.set_lod_screen_sizes(m, [1.] + [x * share for x in screens[1:4]]), stem + ' screen sizes')
        paint = {f'M_{name}': whole.get_material(0)}
        if LEVELS: paint[f'M_{name}_Parts'] = LIB.load_asset(f'{folder}/M_{name}_Parts')
        slots = [str(x.material_slot_name) for x in m.static_materials]
        need(len(slots) == 1 or slots == list(paint), f'{stem} slots {slots}')
        for i, slot in enumerate(slots): m.set_material(i, paint[slot] if LEVELS else whole.get_material(0))
        m.set_editor_property('light_map_coordinate_index', 0)
        for attempt in range(60):
            if LIB.save_loaded_asset(m, False): break
            time.sleep(2)
        else: need(False, 'saving ' + stem)
        box = m.get_bounding_box()
        ue.log(f'PULL_PART {stem} triangles={m.get_num_triangles(0)} box={box.min} {box.max}')
ue.log(f'PULL_PARTS PASS {len(NAMES)}')

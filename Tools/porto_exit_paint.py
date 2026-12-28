"""Apply the exit paint layer with -AllowCommandletRendering -RenderOffscreen."""
import json
import math
from pathlib import Path

import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'Assets/Maps/PortoGaia/River'
TARGET = '/Game/Pryors/Art/PortoGaia/River'
LEVEL = '/Game/Pryors/Maps/PortoGaia'
TAG = 'PortoExitPaint'
assets = ue.EditorAssetLibrary
tools = ue.AssetToolsHelpers.get_asset_tools()
edit = ue.MaterialEditingLibrary


def paint():
    task = ue.AssetImportTask()
    for key, value in dict(filename=str(SOURCE / 'T_ExitPaint.png'), destination_path=TARGET,
                           automated=True, save=True, replace_existing=True).items():
        task.set_editor_property(key, value)
    tools.import_asset_tasks([task])
    texture = assets.load_asset(TARGET + '/T_ExitPaint')
    assert texture and texture.blueprint_get_size_x() == 1024
    name = 'M_ExitPaint'
    path = TARGET + '/' + name
    if assets.does_asset_exist(path):
        material = assets.load_asset(path)
        edit.delete_all_material_expressions(material)
    else:
        material = tools.create_asset(name, TARGET, ue.Material, ue.MaterialFactoryNew())
    material.set_editor_property('blend_mode', ue.BlendMode.BLEND_MASKED)
    sample = edit.create_material_expression(material, ue.MaterialExpressionTextureSample, -480, 0)
    sample.set_editor_property('texture', texture)
    rough = edit.create_material_expression(material, ue.MaterialExpressionConstant, -260, 340)
    rough.set_editor_property('r', .89)
    prop = ue.MaterialProperty
    assert edit.connect_material_property(sample, 'RGB', prop.MP_BASE_COLOR)
    assert edit.connect_material_property(sample, 'A', prop.MP_OPACITY_MASK)
    assert edit.connect_material_property(rough, '', prop.MP_ROUGHNESS)
    edit.recompile_material(material)
    assert assets.save_loaded_asset(material, False)
    return material


def apply():
    levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    file = ROOT / 'Content/Pryors/Maps/PortoGaia.umap'
    stamp = file.stat().st_mtime_ns
    assert levels.load_level(LEVEL)
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name().startswith(LEVEL + '.')
    entries = json.loads((SOURCE / 'arrivals.json').read_text())
    gates = [e['gate'] for e in entries if e.get('gate')]
    assert len(gates) == 6
    plane = assets.load_asset('/Engine/BasicShapes/Plane')
    material = paint()
    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    if old:
        assert actors.destroy_actors(old)
    for index, (x, y, z, yaw) in enumerate(gates, 1):
        angle = math.radians(yaw)
        centre = ue.Vector(x*100 + 650*math.cos(angle), y*100 + 650*math.sin(angle), z*100 + 1.2)
        # The engine plane's +Y is increasing V, from the exit towards town.
        actor = actors.spawn_actor_from_class(ue.StaticMeshActor, centre, ue.Rotator(yaw=yaw-90))
        actor.set_actor_label(f'Porto exit paint {index:02}')
        actor.set_editor_property('tags', ['FozWorld', TAG])
        comp = actor.static_mesh_component
        comp.set_static_mesh(plane)
        comp.set_material(0, material)
        comp.set_collision_profile_name('NoCollision')
        comp.set_cast_shadow(False)
        actor.set_actor_scale3d(ue.Vector(18, 13, 1))
        assert comp.get_collision_enabled() == ue.CollisionEnabled.NO_COLLISION
        assert comp.get_material(0) == material
        ue.log(f'EXIT_PAINT {index} {centre} {yaw}')
    actors.select_nothing()
    assert stamp == file.stat().st_mtime_ns, 'Level changed during paint application'
    assert levels.save_current_level()
    ue.log('EXIT_PAINT_SAVED')


apply()

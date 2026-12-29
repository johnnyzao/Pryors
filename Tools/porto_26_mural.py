"""Build the isolated painted stone study. The central installer only calls install()."""
from pathlib import Path
import json
import math
import unreal as u

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'Assets/Maps/PortoGaia/River/Mural26'
DEST = '/Game/Pryors/Art/PortoGaia/Mural26/'
TRIAL = '/Game/Pryors/Maps/PortoGaia_Mural26'
TAG = 'Porto26'
ASSETS = u.EditorAssetLibrary
ACTORS = u.get_editor_subsystem(u.EditorActorSubsystem)
EDIT = u.MaterialEditingLibrary
PROP = u.MaterialProperty
MESH = DEST + 'SM_Mural26'
YAW = 118.32189861289463
ALONG = u.Vector(math.cos(math.radians(YAW)), math.sin(math.radians(YAW)), 0)
OUT = u.Vector(-ALONG.y, ALONG.x, 0)
# The V3 base projects 45 mm. Pigment is 3 mm beyond it for depth precision.
PIVOT = u.Vector(-16062.6, -30139.2, 2678) + ALONG * 2278.5 + OUT * 4.8


def save(asset):
    assert ASSETS.save_loaded_asset(asset, only_if_is_dirty=False)


def build():
    task = u.AssetImportTask()
    task.filename = str(SOURCE / 'T_Mural26.png')
    task.destination_path = DEST.rstrip('/')
    task.automated = True
    task.replace_existing = True
    task.save = False
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex = ASSETS.load_asset(task.imported_object_paths[0])
    tex.set_editor_property('srgb', True)
    save(tex)
    target = DEST + 'M_Mural26'
    mat = ASSETS.load_asset(target) if ASSETS.does_asset_exist(target) else None
    if not mat:
        mat = ASSETS.duplicate_asset('/Game/Pryors/Art/Town/PortoV3/M_PortoGranite', target)
        assert mat
        mat.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED)
        stone = EDIT.get_material_property_input_node(mat, PROP.MP_BASE_COLOR)
        assert stone
        sample = EDIT.create_material_expression(mat, u.MaterialExpressionTextureSample, -480, -350)
        sample.set_editor_property('texture', tex)
        tint = EDIT.create_material_expression(mat, u.MaterialExpressionCustom, -160, -200)
        inputs = []
        for label in ('Pigment', 'Granite'):
            pin = u.CustomInput()
            pin.set_editor_property('input_name', label)
            inputs.append(pin)
        tint.set_editor_property('inputs', inputs)
        tint.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT3)
        tint.set_editor_property('code', 'return Pigment * clamp(Granite * 3.65, 0.46, 1.28) + Granite * 0.023;')
        assert EDIT.connect_material_expressions(sample, 'RGB', tint, 'Pigment')
        assert EDIT.connect_material_expressions(stone, '', tint, 'Granite')
        assert EDIT.connect_material_property(tint, '', PROP.MP_BASE_COLOR)
        assert EDIT.connect_material_property(sample, 'A', PROP.MP_OPACITY_MASK)
        EDIT.recompile_material(mat)
        save(mat)
    if ASSETS.does_asset_exist(MESH):
        asset = ASSETS.load_asset(MESH)
    else:
        data = json.loads((SOURCE / 'mesh.json').read_text())
        dynamic = u.DynamicMesh()
        buf = u.GeometryScriptSimpleMeshBuffers()
        buf.vertices = [u.Vector(x*100, y*100, z*100) for x,y,z in data['vertices']]
        buf.uv0 = [u.Vector2D(*p) for p in data['uv']]
        buf.triangles = [u.IntVector(*t) for t in data['faces']]
        dynamic.append_buffers_to_mesh(buf, 0)
        dynamic.set_per_face_normals()
        opt = u.GeometryScriptCreateNewStaticMeshAssetOptions()
        opt.enable_collision = False
        asset, status = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dynamic, MESH, opt)
        assert asset and status == u.GeometryScriptOutcomePins.SUCCESS
    assert asset.get_num_triangles(0) == 6
    asset.set_material(0, mat)
    save(asset)


def support(existing):
    batches = [a for a in existing if a.actor_has_tag('PortoStreetV3')]
    for kind, targets in [('Stone_granite', [u.Vector(-16134.3,-28530.7,2706.25)]),
                          ('Vent', [u.Vector(-16951.45,-28500.48,2902),u.Vector(-17344.53,-27771.11,2902)])]:
        for actor in batches:
            if not actor.get_actor_label().startswith('Street ' + kind + ' '):
                continue
            c = actor.get_editor_property('pieces')
            for j in range(c.get_instance_count()):
                pos = c.get_instance_transform(j, world_space=True).translation
                targets = [t for t in targets if (t-pos).length() > 2]
                if not targets:
                    break
            if not targets:
                break
        assert not targets, f'Missing lot 464 V3 {kind}: {targets}'


def install():
    existing = ACTORS.get_all_level_actors()
    support(existing)
    mesh = ASSETS.load_asset(MESH)
    assert mesh and mesh.get_material(0)
    for old in existing:
        if old.actor_has_tag(TAG):
            assert ACTORS.destroy_actor(old)
    actor = ACTORS.spawn_actor_from_class(u.StaticMeshActor, PIVOT, u.Rotator(yaw=YAW))
    actor.set_actor_label('Porto26_Mural')
    actor.set_editor_property('tags', [u.Name(TAG), u.Name('FozWorld')])
    c = actor.static_mesh_component
    c.set_static_mesh(mesh)
    c.set_collision_profile_name('NoCollision')
    c.set_cast_shadow(False)
    c.set_editor_property('ld_max_draw_distance', 12000.0)
    assert c.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
    u.log(f'PORTO26 Installed {actor.get_actor_bounds(False)}')
    return actor


def survey(world):
    points = []
    for i in range(-6,7):
        line = PIVOT + ALONG * (i*50) + OUT * 80
        hit = u.SystemLibrary.line_trace_single(world, line + u.Vector(0,0,180), line - u.Vector(0,0,270),
            u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], u.DrawDebugTrace.NONE, True)
        assert hit, f'No ground at {i}'
        points.append(round(hit.to_tuple()[4].z, 2))
    u.log('PORTO26 Ground cm ' + str(points))
    clear = []
    for offset in (85, 165, 245):
        hits = []
        for i in range(12):
            start = PIVOT + ALONG * (i*50-300) + OUT * offset
            start.z = points[i] + 124
            end = start + ALONG * 50
            end.z = points[i+1] + 124
            hit = u.SystemLibrary.capsule_trace_single(world, start, end, 40, 90,
                u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], u.DrawDebugTrace.NONE, True)
            hits.append(bool(hit))
        clear.append(sum(hits))
    u.log('PORTO26 Blocked segments per lane ' + str(clear))
    return points, clear


if __name__ == '__main__':
    build()
    editor = u.EditorLoadingAndSavingUtils
    original = editor.load_map('/Game/Pryors/Maps/PortoGaia')
    assert original and editor.save_map(original, TRIAL)
    world = editor.load_map(TRIAL)
    assert world.get_name() == 'PortoGaia_Mural26'
    before = survey(world)
    install()
    assert editor.save_map(world, TRIAL)
    world = editor.load_map(TRIAL)
    group = [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)]
    assert len(group) == 1 and group[0].static_mesh_component.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
    assert survey(world) == before
    u.log('PORTO26 TRIAL PASS')

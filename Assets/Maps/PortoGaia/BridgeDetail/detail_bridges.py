"""Porto bridge fittings for the central editor installer. No level load or save."""
import gzip
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAG = 'PortoBridgeDetail'
DEST = '/Game/Pryors/Art/PortoGaia/BridgeDetail/'
PREFIX = 'SM_BridgeDetail_'
MATERIALS = {
    'Iron': '/Game/Pryors/Environments/PortoBridge/M_Bridge_Iron',
    'Steel': '/Game/Pryors/Environments/Interiors/PortoD2/M_Bridge_steel',
}


def _inputs():
    plan = json.loads((HERE/'BridgeLayout.json').read_text(encoding='utf-8'))
    meshes = json.loads(gzip.decompress((HERE/'BridgeMeshes.json.gz').read_bytes()))
    assert set(meshes) == set(plan['groups']) and meshes
    for name, levels in meshes.items():
        assert name.isalnum() and len(levels) == 3
        assert all(list(level) == list(levels[0]) for level in levels)
        assert all(buf and len(buf)%24 == 0 for level in levels for buf in level.values())
    return plan, meshes


def _path(obj):
    return obj.get_path_name().split('.')[0]


def _check_mesh(ue, obj, name, levels):
    assert obj and _path(obj) == DEST+PREFIX+name
    assert ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem).get_lod_count(obj) == 3
    counts = [obj.get_num_triangles(i) for i in range(3)]
    assert counts == [sum(len(buf)//24 for buf in level.values()) for level in levels], name
    assert len(obj.get_editor_property('static_materials')) == len(levels[0])
    for i, key in enumerate(levels[0]):
        assert _path(obj.get_material(i)) == MATERIALS[key], (name, key)
    return counts


def build(ue):
    """Update only the ten private static mesh packages from the Blender buffers."""
    plan, meshes = _inputs()
    library = ue.EditorAssetLibrary
    materials = {key: library.load_asset(path) for key, path in MATERIALS.items()}
    assert all(materials.values()), materials
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    success = ue.GeometryScriptOutcomePins.SUCCESS
    result = {}
    for name, levels in meshes.items():
        path = DEST+PREFIX+name
        obj = library.load_asset(path) if library.does_asset_exist(path) else None
        if obj:
            assert isinstance(obj, ue.StaticMesh) and _path(obj) == path
        for lod, level in enumerate(levels):
            mesh = ue.DynamicMesh()
            for slot, buf in enumerate(level.values()):
                data = ue.GeometryScriptSimpleMeshBuffers()
                data.vertices = [ue.Vector(*buf[i:i+3]) for i in range(0, len(buf), 8)]
                data.normals = [ue.Vector(*buf[i:i+3]) for i in range(3, len(buf), 8)]
                data.uv0 = [ue.Vector2D(*buf[i:i+2]) for i in range(6, len(buf), 8)]
                # Coordinates are already in map axes. Reverse Blender winding once.
                data.triangles = [ue.IntVector(j,j+2,j+1) for j in range(0, len(buf)//8, 3)]
                mesh.append_buffers_to_mesh(data, slot)
            if obj is None:
                options = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
                options.enable_collision = False
                obj, status = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
                    mesh, path, options)
                assert obj and status == success, name
            opts = ue.GeometryScriptCopyMeshToAssetOptions()
            opts.replace_materials = True
            opts.new_materials = [materials[key] for key in level]
            opts.new_material_slot_names = list(level)
            target = ue.GeometryScriptMeshWriteLOD()
            target.lod_index = lod
            _, status = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh, obj, opts, target)
            assert status == success, (name, lod)
        assert editor.set_lod_screen_sizes(obj, plan['groups'][name]['screens'])
        result[name] = _check_mesh(ue, obj, name, levels)
        assert library.save_loaded_asset(obj, False), name
    ue.log(f'{TAG} meshes {result}')
    return result


def _pose(t):
    p, r, s = t.translation, t.rotation.rotator(), t.scale3d
    return (p.x/100, p.y/100, p.z/100, r.yaw, r.roll, s.x, s.y, s.z, r.pitch)


def _check_pose(actual, expected):
    assert math.dist(actual[:3], expected[:3]) < .002, (actual, expected)
    assert math.dist(actual[5:8], expected[5:8]) < .0002, (actual, expected)
    assert abs(actual[8]) < .002, actual
    for idx in (3, 4):
        assert abs(math.remainder(actual[idx]-expected[idx], 360)) < .002, (actual, expected)


def _scene(ue, world, plan):
    assert world and world == ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    manager = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    pending = dict(plan['hosts'])
    children = {}
    rails = []
    for actor in manager.get_all_level_actors():
        if actor.actor_has_tag(TAG):
            assert isinstance(actor, ue.PryorsScenery)
            comp = actor.get_editor_property('pieces')
            path = _path(comp.static_mesh)
            name = path.removeprefix(DEST+PREFIX)
            assert path == DEST+PREFIX+name and name in plan['groups'] and name not in children, path
            children[name] = actor
        elif actor.actor_has_tag('PortoBridge') and isinstance(actor, ue.PryorsScenery):
            comp = actor.get_editor_property('pieces')
            if _path(comp.get_material(0)) == MATERIALS['Iron']:
                assert _path(comp.static_mesh) == '/Engine/BasicShapes/Cube'
                assert comp.is_query_collision_enabled() and comp.get_instance_count() == 364
                for i in range(comp.get_instance_count()):
                    p = _pose(comp.get_instance_transform(i, world_space=True))
                    if p[5] > 200:
                        rails.append(p)
        elif isinstance(actor, ue.StaticMeshActor):
            c = actor.static_mesh_component
            for tag, host in plan['hosts'].items():
                if actor.actor_has_tag(tag) and c.static_mesh and _path(c.static_mesh) == host['asset']:
                    _check_pose(_pose(actor.get_actor_transform()), [*host['pos'], host['yaw'], 0, 1, 1, 1])
                    assert c.is_query_collision_enabled(), tag
                    pending.pop(tag)
    assert not pending and len(rails) == 4, (pending, rails)
    for p, rail in zip(sorted(rails), plan['parapets']):
        _check_pose(p, [*rail[:4], 0, *rail[4:]])
    return manager, children


def _distances(group):
    return group['reach']*80, group['reach']*100


def place(ue):
    """Reuse owned actors on a second pass. Reject missing or displaced hosts first."""
    plan, meshes = _inputs()
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    manager, old = _scene(ue, world, plan)
    models = {n: ue.EditorAssetLibrary.load_asset(DEST+PREFIX+n) for n in meshes}
    for name, model in models.items():
        _check_mesh(ue, model, name, meshes[name])
    for name, group in plan['groups'].items():
        actor = old.get(name)
        if actor is None:
            actor = manager.spawn_actor_from_class(ue.PryorsScenery, ue.Vector(), ue.Rotator())
            actor.set_actor_label(TAG+' '+name)
            actor.set_editor_property('tags', ['FozWorld', TAG])
        else:
            actor.modify()
        actor.set_actor_enable_collision(False)
        comp = actor.get_editor_property('pieces')
        comp.modify()
        comp.clear_instances()
        comp.set_static_mesh(models[name])
        comp.set_collision_profile_name('NoCollision')
        comp.set_cast_shadow(False)
        comp.set_cull_distances(*_distances(group))
        poses = [ue.Transform(location=ue.Vector(100*x,100*y,100*z),
                              rotation=ue.Rotator(yaw=yaw,roll=roll), scale=ue.Vector(sx,sy,sz))
                 for x,y,z,yaw,roll,sx,sy,sz in group['poses']]
        comp.add_instances(poses, False, True, False)
    manager.select_nothing()
    return verify(world)


def verify(world):
    """Validate the saved HISM population independent of actor names and instance order."""
    import unreal as ue
    plan, meshes = _inputs()
    _, actors = _scene(ue, world, plan)
    assert set(actors) == set(meshes), sorted(actors)
    counts, triangles = {}, {}
    for name, levels in meshes.items():
        actor = actors[name]
        assert actor.actor_has_tag('FozWorld') and not actor.get_actor_enable_collision()
        comp = actor.get_editor_property('pieces')
        assert not comp.is_query_collision_enabled() and not comp.get_editor_property('cast_shadow')
        assert comp.get_editor_property('visible') and str(comp.get_collision_profile_name()) == 'NoCollision'
        group = plan['groups'][name]
        assert tuple(comp.get_cull_distances()) == _distances(group)
        triangles[name] = _check_mesh(ue, comp.static_mesh, name, levels)
        for i, key in enumerate(levels[0]):
            assert _path(comp.get_material(i)) == MATERIALS[key], (name, key)
        counts[name] = comp.get_instance_count()
        assert counts[name] == len(group['poses'])
        # Use unique nearest locations instead of rounding across centimetre boundaries.
        remaining = list(group['poses'])
        for i in range(counts[name]):
            actual = _pose(comp.get_instance_transform(i, world_space=True))
            match = min(remaining, key=lambda row: math.dist(actual[:3], row[:3]))
            _check_pose(actual, match)
            remaining.remove(match)
    report = dict(actors=len(actors), instances=sum(counts.values()), modules=counts,
                  triangles=triangles, collision=False, shadows=False)
    ue.log(f'{TAG} verified {report}')
    return report

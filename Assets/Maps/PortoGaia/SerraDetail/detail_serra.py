"""Lot 295. The central editor owns all level loads, placement order and saves."""
import gzip
import json
import math
from pathlib import Path


TAG = 'PortoSerraDetail'
DEST = '/Game/Pryors/Art/PortoGaia/SerraDetail/'
HOST = '/Game/Pryors/Environments/SerraPilar/SM_SerraPilar'
OPEN = DEST + 'SM_SerraPilar'
ORIGIN = (20043.6, 31680., 3292.8)
SCALE = 1.30
SURFACES = {
    'Granite': '/Game/Pryors/Environments/PortoBridge/M_Bridge_Granite',
    'Ashlar': '/Game/Pryors/Art/Town/PortoV3/M_PortoGranite',
    'Iron': '/Game/Pryors/Environments/PortoBridge/M_Bridge_Iron',
}
# The architectural skyline stays visible across the Douro. Fine trim fades sooner.
DISTANCE = {'Orders': 32000., 'Belvedere': 16000.}
SCREENS = {'Orders': [1., .64, .27], 'Belvedere': [1., .95, .48]}


def _asset(name):
    return DEST + 'SM_Serra' + name


def _path(obj):
    return obj.get_path_name().split('.')[0]


def _payload():
    data = json.loads(gzip.decompress(Path(__file__).with_name('SerraDetail.json.gz').read_bytes()))
    assert set(data) == set(DISTANCE)
    for levels in data.values():
        assert len(levels) == 3
        for level in levels:
            assert list(level) == list(SURFACES)
            assert all(row and len(row) % 24 == 0 for row in level.values())
    return data


def _check_mesh(ue, obj, name, levels):
    assert isinstance(obj, ue.StaticMesh) and _path(obj) == _asset(name), name
    assert ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem).get_lod_count(obj) == 3
    assert len(obj.get_editor_property('static_materials')) == len(SURFACES)
    for index, path in enumerate(SURFACES.values()):
        assert _path(obj.get_material(index)) == path
    counts = [obj.get_num_triangles(i) for i in range(3)]
    assert counts == [sum(len(buf)//24 for buf in level.values()) for level in levels], (name, counts)
    return counts


def _dynamic_mesh(ue, level):
    mesh = ue.DynamicMesh()
    for slot, buf in enumerate(level.values()):
        data = ue.GeometryScriptSimpleMeshBuffers()
        data.vertices = [ue.Vector(*buf[i:i+3]) for i in range(0, len(buf), 8)]
        data.normals = [ue.Vector(*buf[i:i+3]) for i in range(3, len(buf), 8)]
        data.uv0 = [ue.Vector2D(*buf[i:i+2]) for i in range(6, len(buf), 8)]
        # Same coordinate frame as the host. Change handedness once.
        data.triangles = [ue.IntVector(j, j+2, j+1) for j in range(0, len(buf)//8, 3)]
        mesh.append_buffers_to_mesh(data, slot)
    return mesh


def build(ue):
    """Import two detail meshes and one private replacement. No shared package writes."""
    library = ue.EditorAssetLibrary
    mats = [library.load_asset(path) for path in SURFACES.values()]
    assert all(mats), SURFACES
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    result = {}
    for name, levels in _payload().items():
        path = _asset(name)
        obj = library.load_asset(path) if library.does_asset_exist(path) else None
        if obj:
            assert isinstance(obj, ue.StaticMesh) and _path(obj) == path
        for lod, level in enumerate(levels):
            mesh = _dynamic_mesh(ue, level)
            if obj is None:
                create = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
                create.enable_collision = False
                obj, status = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
                    mesh, path, create)
                assert obj and status == ue.GeometryScriptOutcomePins.SUCCESS, name
            opts = ue.GeometryScriptCopyMeshToAssetOptions()
            opts.replace_materials = True
            opts.new_materials, opts.new_material_slot_names = mats, list(SURFACES)
            target = ue.GeometryScriptMeshWriteLOD()
            target.lod_index = lod
            _, status = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh, obj, opts, target)
            assert status == ue.GeometryScriptOutcomePins.SUCCESS, (name, lod)
        assert editor.set_lod_screen_sizes(obj, SCREENS[name])
        result[name] = _check_mesh(ue, obj, name, levels)
        assert library.save_loaded_asset(obj, False), name
    import serra_shell
    result['Pilar'] = serra_shell.build(ue, HOST, OPEN, mats, _dynamic_mesh)
    ue.log(f'{TAG} build {result}')
    return result


def _check_transform(actor, location, yaw, scale):
    def xyz(p):
        return p.x, p.y, p.z
    label = actor.get_actor_label()
    assert math.dist(xyz(actor.get_actor_location()), location) < .1, label
    assert math.dist(xyz(actor.get_actor_scale3d()), scale) < .0001, label
    r = actor.get_actor_rotation()
    assert max(abs(math.remainder(r.yaw-yaw, 360)), abs(r.pitch), abs(r.roll)) < .002, label


def _scene(ue, world):
    assert world and world == ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    manager = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    expected = {'SerraPilar': (ORIGIN, 180, (1, 1, SCALE)),
                'Terrace': ((20043.6, 31612., 2947.8), 0, (41.6, 25.44, 6.9))}
    for j in range(4):
        expected[f'Step{j}'] = ((20843.6, 32902.+36*j, 2939.3-8.5*j), 0, (5.2, .36, 6.73-.17*j))
    children, hosts = {}, {}
    labels = {TAG+'_'+key: key for key in DISTANCE}
    for a in manager.get_all_level_actors():
        if a.actor_has_tag(TAG):
            name = labels[a.get_actor_label()]
            assert name not in children and isinstance(a, ue.StaticMeshActor), name
            assert not a.actor_has_tag('Porto02') and a.actor_has_tag('FozWorld')
            assert _path(a.static_mesh_component.static_mesh) == _asset(name)
            children[name] = a
        elif a.actor_has_tag('Porto02'):
            key = a.get_actor_label().removeprefix('Porto02_')
            assert key in expected and key not in hosts and isinstance(a, ue.StaticMeshActor)
            c = a.static_mesh_component
            assert _path(c.static_mesh) in ((HOST,OPEN) if key == 'SerraPilar' else ('/Engine/BasicShapes/Cube',))
            _check_transform(a, *expected[key])
            assert c.is_query_collision_enabled(), key
            hosts[key] = a
    assert set(hosts) == set(expected), sorted(hosts)
    return manager, hosts['SerraPilar'], children


def place(ue):
    """Call after the district fit. Reuse this pass's actors on every subsequent call."""
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    manager, church, children = _scene(ue, world)
    models = {k: ue.EditorAssetLibrary.load_asset(_asset(k)) for k in DISTANCE}
    for key, levels in _payload().items():
        _check_mesh(ue, models[key], key, levels)
    import serra_shell
    serra_shell.place(ue, church, HOST, OPEN)
    p, r = church.get_actor_location(), church.get_actor_rotation()
    for name, mesh in models.items():
        actor = children.get(name)
        if actor is None:
            actor = manager.spawn_actor_from_class(ue.StaticMeshActor, p, r)
            actor.set_actor_label(TAG+'_'+name)
            actor.set_editor_property('tags', ['FozWorld', TAG])
        else:
            actor.modify()
            actor.set_actor_location_and_rotation(p, r, False, True)
        actor.set_actor_scale3d(church.get_actor_scale3d() if name == 'Orders' else ue.Vector(1,1,1))
        actor.set_actor_enable_collision(False)
        comp = actor.static_mesh_component
        comp.modify()
        comp.set_static_mesh(mesh)
        comp.set_collision_profile_name('NoCollision')
        comp.set_cast_shadow(False)
        comp.set_editor_property('ld_max_draw_distance', DISTANCE[name])
    manager.select_nothing()
    return verify(world)


def verify(world):
    """Strict checks, stable output independent of actor enumeration, names or save count."""
    import unreal as ue
    _, church, actors = _scene(ue, world)
    assert set(actors) == set(DISTANCE), sorted(actors)
    counts = {}
    for name, levels in _payload().items():
        actor = actors[name]
        _check_transform(actor, ORIGIN, 180, (1, 1, SCALE if name == 'Orders' else 1))
        c = actor.static_mesh_component
        assert not actor.get_actor_enable_collision() and not c.is_query_collision_enabled()
        assert str(c.get_collision_profile_name()) == 'NoCollision'
        assert c.get_editor_property('visible') and not c.get_editor_property('cast_shadow')
        assert abs(c.get_editor_property('ld_max_draw_distance') - DISTANCE[name]) < .1
        counts[name] = _check_mesh(ue, c.static_mesh, name, levels)
        assert [_path(c.get_material(i)) for i in range(c.get_num_materials())] == list(SURFACES.values())
    import serra_shell
    court = serra_shell.verify(ue, world, church, HOST, OPEN, ORIGIN)
    result = dict(actors=len(actors), triangles=counts, trim_collision=False, trim_shadows=False,
                  court=court)
    ue.log(f'{TAG} verified {result}')
    return result

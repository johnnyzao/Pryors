"""Add two static fittings to the existing Porto buildings. No level I/O."""
import gzip
import json
import math
from pathlib import Path


HERE = Path(__file__).resolve().parent
TAG = 'PortoCafeDetail'
DEST = '/Game/Pryors/Art/PortoGaia/CafeDetail'
HOSTS = {
    'Tavern': ('Porto27', '/Game/Pryors/Maps/Porto27/SM_Porto27_Tavern'),
    'CafeVilar': ('Porto28', '/Game/Pryors/Environments/CafeVilar/SM_CafeVilar'),
}
CULL_CM = 8400.
SCREEN = [1., .78, .35]


def _manifest():
    return json.loads((HERE / 'manifest.json').read_bytes())['sites']


def _asset(site):
    return DEST + '/SM_CafeDetail_' + site


def _package(obj):
    return obj.get_path_name().split('.')[0]


def _check_mesh(mesh, site, info):
    assert mesh and _package(mesh) == _asset(site), site
    actual = [mesh.get_num_triangles(i) for i in range(3)]
    assert actual == info['triangles'], (site, actual)
    bounds = mesh.get_bounding_box()
    for corner, expected in zip((bounds.min, bounds.max), info['bounds_cm']):
        assert math.dist((corner.x, corner.y, corner.z), expected) < .15, (site, corner, expected)
    slots = mesh.get_editor_property('static_materials')
    refs = list(info['materials'].values())
    assert len(slots) == len(refs)
    assert [_package(mesh.get_material(i)) for i in range(len(refs))] == refs
    return actual


def build(ue):
    """Import the six authored levels into two mesh packages. Share all materials."""
    spec = _manifest()
    data = json.loads(gzip.decompress((HERE / 'CafeMeshes.json.gz').read_bytes()))
    assert set(spec) == set(data) == set(HOSTS)
    lib = ue.EditorAssetLibrary
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    mats = {p: lib.load_asset(p) for p in sorted({p for s in spec.values() for p in s['materials'].values()})}
    assert all(mats.values()), [p for p, obj in mats.items() if not obj]
    result = {}
    for site, info in spec.items():
        path = _asset(site)
        asset = lib.load_asset(path) if lib.does_asset_exist(path) else None
        if asset:
            assert isinstance(asset, ue.StaticMesh) and _package(asset) == path
        assert len(data[site]) == len(SCREEN)
        for lod, level in enumerate(data[site]):
            assert list(level) == list(info['materials'])
            dynamic = ue.DynamicMesh()
            for index, values in enumerate(level.values()):
                assert values and len(values) % 24 == 0
                buffers = ue.GeometryScriptSimpleMeshBuffers()
                buffers.vertices = [ue.Vector(*values[j:j+3]) for j in range(0, len(values), 8)]
                buffers.normals = [ue.Vector(*values[j:j+3]) for j in range(3, len(values), 8)]
                buffers.uv0 = [ue.Vector2D(*values[j:j+2]) for j in range(6, len(values), 8)]
                # Source normals face outwards. Geometry Script expects clockwise faces.
                buffers.triangles = [ue.IntVector(j, j+2, j+1) for j in range(0, len(values)//8, 3)]
                dynamic.append_buffers_to_mesh(buffers, index)
            assert dynamic.get_triangle_count() == info['triangles'][lod]
            if asset is None:
                options = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
                options.enable_collision = False
                asset, status = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
                    dynamic, path, options)
                assert asset and status == ue.GeometryScriptOutcomePins.SUCCESS, site
            copy = ue.GeometryScriptCopyMeshToAssetOptions()
            copy.replace_materials = True
            copy.new_materials = [mats[p] for p in info['materials'].values()]
            copy.new_material_slot_names = list(level)
            target = ue.GeometryScriptMeshWriteLOD()
            target.lod_index = lod
            _, status = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dynamic, asset, copy, target)
            assert status == ue.GeometryScriptOutcomePins.SUCCESS, (site, lod)
        assert editor.set_lod_screen_sizes(asset, SCREEN) and editor.get_lod_count(asset) == 3
        result[site] = _check_mesh(asset, site, info)
        assert lib.save_loaded_asset(asset, False)
    return dict(directory=DEST, triangles=result)


def _actors(ue, world):
    manager = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    assert world and world == ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    hosts, owned = {}, {}
    labels = {tag + '_' + site: site for site, (tag, _) in HOSTS.items()}
    for a in manager.get_all_level_actors():
        if not isinstance(a, ue.StaticMeshActor):
            assert not a.actor_has_tag(TAG)
            continue
        label = a.get_actor_label()
        mesh = a.static_mesh_component.static_mesh
        if a.actor_has_tag(TAG):
            site = label.removeprefix(TAG + '_')
            assert site in HOSTS and site not in owned and label == TAG + '_' + site
            assert mesh and _package(mesh) == _asset(site) and a.get_world() == world
            owned[site] = a
        elif label in labels:
            site = labels[label]
            tag, path = HOSTS[site]
            assert site not in hosts and a.actor_has_tag(tag) and a.get_world() == world
            assert mesh and _package(mesh) == path, label
            s = a.get_actor_scale3d()
            assert min(s.x, s.y, s.z) > 0
            hosts[site] = a
        else:
            assert not label.startswith(TAG + '_'), label
            assert not mesh or not _package(mesh).startswith(DEST + '/'), label
    assert set(hosts) == set(HOSTS), list(hosts)
    return manager, hosts, owned


def place(ue):
    """Run after district fitting. Copy the full live transform, including the floor offset."""
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    manager, hosts, owned = _actors(ue, world)
    meshes = {site: ue.EditorAssetLibrary.load_asset(_asset(site)) for site in HOSTS}
    spec = _manifest()
    for site in HOSTS:
        _check_mesh(meshes[site], site, spec[site])
    for site, host in hosts.items():
        pos, rot = host.get_actor_location(), host.get_actor_rotation()
        a = owned.get(site)
        if a is None:
            a = manager.spawn_actor_from_class(ue.StaticMeshActor, pos, rot)
            a.set_actor_label(TAG + '_' + site)
            a.set_editor_property('tags', [ue.Name(TAG)])
        else:
            a.modify()
            a.set_actor_location_and_rotation(pos, rot, False, True)
        a.set_actor_scale3d(host.get_actor_scale3d())
        c = a.static_mesh_component
        c.modify()
        c.set_static_mesh(meshes[site])
        c.set_collision_profile_name('NoCollision')
        c.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
        a.set_actor_enable_collision(False)
        c.set_cast_shadow(False)
        c.set_editor_property('ld_max_draw_distance', CULL_CM)
    manager.select_nothing()
    return verify(world)


def verify(world):
    """Read only. Compare the saved fittings to their own live hosts after reload."""
    import unreal as ue
    _, hosts, owned = _actors(ue, world)
    assert set(owned) == set(HOSTS), list(owned)
    spec = _manifest()
    counts = {}
    for site, host in hosts.items():
        a = owned[site]
        assert (a.get_actor_location() - host.get_actor_location()).length() < .02
        assert (a.get_actor_scale3d() - host.get_actor_scale3d()).length() < .0001
        for axis in ('pitch', 'roll', 'yaw'):
            delta = getattr(a.get_actor_rotation(), axis) - getattr(host.get_actor_rotation(), axis)
            assert abs(math.remainder(delta, 360)) < .001
        c = a.static_mesh_component
        assert str(c.get_collision_profile_name()) == 'NoCollision'
        assert not c.is_query_collision_enabled() and not a.get_actor_enable_collision()
        assert c.get_editor_property('visible') and not c.get_editor_property('cast_shadow')
        assert abs(c.get_editor_property('ld_max_draw_distance') - CULL_CM) < .1
        refs = [_package(c.get_material(i)) for i in range(c.get_num_materials())]
        assert refs == list(spec[site]['materials'].values()), (site, refs)
        counts[site] = _check_mesh(c.static_mesh, site, spec[site])
    return dict(tag=TAG, actors=len(owned), triangles=counts, collision=False)


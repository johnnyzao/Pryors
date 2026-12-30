"""Two non-blocking PortoGaia exterior meshes. The calling editor owns level saves."""
import gzip
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
TAG = 'PortoLiteraryDetail'
DEST = '/Game/Pryors/Art/PortoGaia/LiteraryDetail'
LARGE = '/Game/Pryors/Art/PortoGaia/BookshopHall/SM_BookshopHall'
SITES = {'Bookshop': (11, 'SM_Porto11'), 'Chapel': (14, 'SM_Chapel')}
FINISH = '/Game/Pryors/Art/PortoGaia/LandmarkFinishes/M_Landmark_'
IRON = '/Game/Pryors/Environments/PortoBridge/M_Bridge_Iron'
SLOTS = {
    'Bookshop': {'Quoin': FINISH+'Quoin', 'Iron': IRON, 'Bronze': FINISH+'Cast'},
    'Chapel': {'Basalt': FINISH+'Basalt', 'Iron': IRON, 'Quoin': FINISH+'Quoin'},
}
# These are frontage-sized meshes. Shed the small relief before the host.
SCREEN = [1., .78, .39]
LIMIT = 9400.


def asset(name):
    return DEST + '/SM_Literary' + name


def source(name):
    site, mesh = SITES[name]
    return f'/Game/Pryors/Environments/Porto{site}/{mesh}'


def package(obj):
    return obj.get_path_name().split('.')[0]


def manifest():
    return json.loads((HERE / 'manifest.json').read_bytes())['sites']


def build(ue):
    """Import just the two unique mesh packages after LandmarkFinishes.build."""
    lib = ue.EditorAssetLibrary
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    result = {}
    records = manifest()
    groups = json.loads(gzip.decompress((HERE / 'Literary.json.gz').read_bytes()))
    materials = {p: lib.load_asset(p) for paths in SLOTS.values() for p in paths.values()}
    for path, mat in materials.items():
        if not mat:
            raise RuntimeError(f'{TAG} missing shared finish {path}')
    for name in SITES:
        path = asset(name)
        obj = lib.load_asset(path) if lib.does_asset_exist(path) else None
        slots = SLOTS[name]
        for lod, level in enumerate(groups[name]):
            assert list(level) == list(slots)
            mesh = ue.DynamicMesh()
            for index, values in enumerate(level.values()):
                assert values and len(values) % 24 == 0
                buf = ue.GeometryScriptSimpleMeshBuffers()
                buf.vertices = [ue.Vector(*values[i:i+3]) for i in range(0, len(values), 8)]
                buf.normals = [ue.Vector(*values[i:i+3]) for i in range(3, len(values), 8)]
                buf.uv0 = [ue.Vector2D(*values[i:i+2]) for i in range(6, len(values), 8)]
                # Outward cross products in the source, clockwise faces for Geometry Script.
                buf.triangles = [ue.IntVector(j, j+2, j+1) for j in range(0, len(values)//8, 3)]
                mesh.append_buffers_to_mesh(buf, index)
            assert mesh.get_triangle_count() == records[name]['triangles'][lod]
            if obj is None:
                options = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
                options.enable_collision = False
                obj, status = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
                    mesh, path, options)
                assert obj and status == ue.GeometryScriptOutcomePins.SUCCESS, path
            options = ue.GeometryScriptCopyMeshToAssetOptions()
            options.replace_materials = True
            options.new_materials = [materials[p] for p in slots.values()]
            options.new_material_slot_names = list(slots)
            target = ue.GeometryScriptMeshWriteLOD()
            target.lod_index = lod
            _, status = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh, obj, options, target)
            assert status == ue.GeometryScriptOutcomePins.SUCCESS, (path, lod)
        assert editor.set_lod_screen_sizes(obj, SCREEN) and editor.get_lod_count(obj) == 3
        assert package(obj) == path
        result[name] = [obj.get_num_triangles(i) for i in range(3)]
        assert result[name] == records[name]['triangles']
        assert lib.save_loaded_asset(obj, False), path
    return result


def _find(ue):
    manager = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    labels = {f'Porto{site}_{name}': name for name, (site, _) in SITES.items()}
    owned = {TAG+'_'+name: name for name in SITES}
    hosts, children = {}, {}
    for actor in manager.get_all_level_actors():
        label = actor.get_actor_label()
        if actor.actor_has_tag(TAG):
            assert label in owned and owned[label] not in children, label
            assert isinstance(actor, ue.StaticMeshActor)
            children[owned[label]] = actor
        elif label in labels:
            name = labels[label]
            assert name not in hosts and actor.actor_has_tag('Porto'+str(SITES[name][0]))
            path = package(actor.static_mesh_component.static_mesh)
            assert path == source(name) or (name == 'Bookshop' and path == LARGE), path
            hosts[name] = actor
    assert set(hosts) == set(SITES), list(hosts)
    if package(hosts['Bookshop'].static_mesh_component.static_mesh) == LARGE:
        # The full-width hall already includes the scaled portal and wing ornament.
        del hosts['Bookshop']
    return manager, hosts, children


def place(ue):
    """Run after district fitting. Copy the live transform once, including height offsets."""
    manager, hosts, children = _find(ue)
    meshes = {k: ue.EditorAssetLibrary.load_asset(asset(k)) for k in hosts}
    assert all(meshes.values())
    if 'Bookshop' not in hosts and 'Bookshop' in children:
        old = children.pop('Bookshop')
        assert package(old.static_mesh_component.static_mesh) == asset('Bookshop')
        assert manager.destroy_actor(old)
    for name, host in hosts.items():
        pos, rot = host.get_actor_location(), host.get_actor_rotation()
        actor = children.get(name)
        if actor is None:
            actor = manager.spawn_actor_from_class(ue.StaticMeshActor, pos, rot)
            actor.set_actor_label(TAG+'_'+name)
            actor.set_editor_property('tags', ['FozWorld', TAG])
        else:
            actor.modify()
            actor.set_actor_location_and_rotation(pos, rot, False, True)
        actor.set_actor_scale3d(host.get_actor_scale3d())
        comp = actor.static_mesh_component
        comp.modify()
        comp.set_static_mesh(meshes[name])
        comp.set_collision_profile_name('NoCollision')
        comp.set_cast_shadow(False)
        comp.set_editor_property('ld_max_draw_distance', LIMIT)
    manager.select_nothing()
    return verify(ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world())


def verify(world):
    """Validate identities, transforms, material bindings and budget on the open level."""
    import unreal as ue
    assert world == ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    _, hosts, children = _find(ue)
    assert set(children) == set(hosts)
    records = manifest()
    report = {}
    for name, host in hosts.items():
        actor = children[name]
        assert (actor.get_actor_location()-host.get_actor_location()).length() < .02
        assert (actor.get_actor_scale3d()-host.get_actor_scale3d()).length() < .0001
        for axis in ('yaw', 'roll', 'pitch'):
            d = getattr(actor.get_actor_rotation(), axis)-getattr(host.get_actor_rotation(), axis)
            assert abs((d+180) % 360-180) < .001
        comp = actor.static_mesh_component
        assert package(comp.static_mesh) == asset(name)
        assert not comp.is_query_collision_enabled()
        assert str(comp.get_collision_profile_name()) == 'NoCollision'
        assert not comp.get_editor_property('cast_shadow')
        assert abs(comp.get_editor_property('ld_max_draw_distance')-LIMIT) < .1
        mats = [package(comp.get_material(i)) for i in range(comp.get_num_materials())]
        assert mats == list(SLOTS[name].values()), (name, mats)
        counts = [comp.static_mesh.get_num_triangles(i) for i in range(3)]
        assert counts == records[name]['triangles'], (name, counts)
        report[name] = counts
    return {'tag': TAG, 'actors': len(children), 'triangles': report}

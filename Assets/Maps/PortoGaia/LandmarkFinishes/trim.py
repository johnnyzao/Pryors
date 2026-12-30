"""Fit the authored flashings, stonework and ironwork to their six hosts."""
import gzip
import json
from pathlib import Path


TAG = 'PortoTrim'
DEST = '/Game/Pryors/Art/PortoGaia/LandmarkFinishes/'
MATERIALS = {'Stone': DEST+'M_Landmark_Quoin',
             'Iron': '/Game/Pryors/Environments/PortoBridge/M_Bridge_Iron'}
HOSTS = {'Clerigos': 'Porto03', 'Cathedral': 'Porto04', 'SaoBento': 'Porto05',
         'Porto09_Hall': 'Porto09', 'PalacioBolsa': 'Porto12', 'Carmo': 'Porto13'}
LIMIT = 11000.


def _station_hall(levels):
    """Keep the original wing drains and omit all five central plinth grilles."""
    hall = []
    for lod, level in enumerate(levels):
        kept = {slot: [] for slot in level}
        removed = 0
        for key, values in level.items():
            for i in range(0, len(values), 24):
                triangle = values[i:i+24]
                # All measurements here are local centimetres from the Blender export.
                inside = [abs(x) < 820 and 630 < y < 650 and 10 < z < 60
                          for x, y, z in zip(triangle[::8], triangle[1::8], triangle[2::8])]
                assert all(inside) or not any(inside), ('Unexpected station trim boundary', lod)
                if all(inside):
                    removed += 1
                else:
                    kept[key].extend(triangle)
        assert removed == (900, 300, 60)[lod], ('Station grille geometry changed', lod, removed)
        hall.append(kept)
    return hall


def _data():
    rows = json.loads(gzip.decompress(Path(__file__).with_name('Trim.json.gz').read_bytes()))
    assert set(rows) == set(HOSTS)
    rows['SaoBentoHall'] = _station_hall(rows['SaoBento'])
    return rows


def _asset(name):
    return DEST+'SM_Trim_'+name


def _variant(name, host):
    if name == 'SaoBento' and host.static_mesh_component.static_mesh.get_name() == 'SM_SaoBentoHall':
        return 'SaoBentoHall'
    return name


def build(ue):
    """Write only the separate detail meshes, after the surface pass."""
    assets = ue.EditorAssetLibrary
    mats = [assets.load_asset(p) for p in MATERIALS.values()]
    assert all(mats), mats
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    ok = ue.GeometryScriptOutcomePins.SUCCESS
    result = {}
    for name, levels in _data().items():
        path = _asset(name)
        obj = assets.load_asset(path) if assets.does_asset_exist(path) else None
        sizes = []
        for lod, level in enumerate(levels):
            assert list(level) == list(MATERIALS)
            mesh = ue.DynamicMesh()
            for slot, data in enumerate(level.values()):
                assert data and len(data)%24 == 0
                buf = ue.GeometryScriptSimpleMeshBuffers()
                buf.vertices = [ue.Vector(*data[i:i+3]) for i in range(0, len(data), 8)]
                buf.normals = [ue.Vector(*data[i:i+3]) for i in range(3, len(data), 8)]
                buf.uv0 = [ue.Vector2D(*data[i:i+2]) for i in range(6, len(data), 8)]
                buf.triangles = [ue.IntVector(j, j+2, j+1) for j in range(0, len(data)//8, 3)]
                mesh.append_buffers_to_mesh(buf, slot)
            if not obj:
                options = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
                options.enable_collision = False
                obj, status = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh, path, options)
                assert obj and status == ok
            opts = ue.GeometryScriptCopyMeshToAssetOptions()
            opts.replace_materials, opts.new_materials, opts.new_material_slot_names = True, mats, list(level)
            target = ue.GeometryScriptMeshWriteLOD()
            target.lod_index = lod
            _, status = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh, obj, opts, target)
            assert status == ok
            sizes.append(mesh.get_triangle_count())
        assert editor.set_lod_screen_sizes(obj, [1., .55, .22])
        assert assets.save_loaded_asset(obj, False)
        assert [obj.get_num_triangles(i) for i in range(3)] == sizes
        result[name] = sizes
    ue.log(f'{TAG} meshes {result}')
    return result


def _actors(ue):
    if __package__:
        from .finishes import original_mesh
    else:
        from finishes import original_mesh
    manager = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    owners, children = {}, {}
    for a in manager.get_all_level_actors():
        if not isinstance(a, ue.StaticMeshActor):
            continue
        mesh = a.static_mesh_component.static_mesh
        if not mesh:
            continue
        if a.actor_has_tag(TAG):
            child = mesh.get_name().removeprefix('SM_Trim_')
            key = original_mesh('SM_'+child).removeprefix('SM_')
            assert key in HOSTS and key not in children
            children[key] = a
        else:
            key = original_mesh(mesh.get_name()).removeprefix('SM_')
            if key in HOSTS and a.actor_has_tag(HOSTS[key]):
                assert key not in owners
                owners[key] = a
    assert set(owners) == set(HOSTS), owners.keys()
    return manager, owners, children


def place(ue):
    manager, owners, children = _actors(ue)
    assets = {k: ue.EditorAssetLibrary.load_asset(_asset(_variant(k, a))) for k, a in owners.items()}
    assert all(assets.values()), assets
    for name, host in owners.items():
        p, rotation = host.get_actor_location(), host.get_actor_rotation()
        a = children.get(name)
        if a is None:
            a = manager.spawn_actor_from_class(ue.StaticMeshActor, p, rotation)
            a.set_actor_label(TAG+' '+name)
            a.set_editor_property('tags', ['FozWorld', TAG])
        else:
            a.modify()
            a.set_actor_location_and_rotation(p, rotation, False, True)
        a.set_actor_scale3d(host.get_actor_scale3d())
        c = a.static_mesh_component
        c.modify()
        c.set_static_mesh(assets[name])
        c.set_collision_profile_name('NoCollision')
        c.set_cast_shadow(False)
        c.set_editor_property('ld_max_draw_distance', LIMIT)
    manager.select_nothing()
    return verify(ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world())


def verify(world):
    import unreal as ue
    assert world == ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    _, owners, children = _actors(ue)
    assert set(children) == set(HOSTS)
    data = _data()
    counts = {}
    for name, a in children.items():
        host = owners[name]
        assert (a.get_actor_location()-host.get_actor_location()).length() < .02
        assert (a.get_actor_scale3d()-host.get_actor_scale3d()).length() < .0001
        for attr in ('pitch', 'yaw', 'roll'):
            angle = getattr(a.get_actor_rotation(), attr) - getattr(host.get_actor_rotation(), attr)
            assert abs((angle+180)%360-180) < .001
        c = a.static_mesh_component
        variant = _variant(name, host)
        assert c.static_mesh.get_path_name().split('.')[0] == _asset(variant)
        assert not c.is_query_collision_enabled()
        assert abs(c.get_editor_property('ld_max_draw_distance')-LIMIT) < .1
        assert [c.get_material(i).get_path_name().split('.')[0] for i in range(c.get_num_materials())] == list(MATERIALS.values())
        sizes = [c.static_mesh.get_num_triangles(i) for i in range(3)]
        assert sizes == [sum(len(slot)//24 for slot in level.values()) for level in data[variant]]
        counts[name] = sizes
    report = dict(sites=len(children), triangles=counts)
    ue.log(f'{TAG} verified {report}')
    return report

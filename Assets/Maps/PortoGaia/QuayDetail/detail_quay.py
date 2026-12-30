"""Shared editor entry points for the non-blocking Porto quay details.

Run build(ue) in the editor, then place(ue) after the district transforms.
Only the map owner saves the level. verify(world) is read-only.
"""
import gzip
import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
TAG = 'PortoQuayDetail'
DEST = '/Game/Pryors/Art/PortoGaia/QuayDetail'
MATERIALS = {
    'Ashlar': '/Game/Pryors/Art/Town/PortoV3/M_PortoGranite',
    'Granite': '/Game/Pryors/Environments/PortoBridge/M_Bridge_Granite',
    'Iron': '/Game/Pryors/Environments/PortoBridge/M_Bridge_Iron',
    'Timber': '/Game/Pryors/Environments/Pharmacy/MI_Pharmacy_wood',
}
NAMES = ('Cellar39', 'Cellar458', 'Cellar459', 'GaiaWest', 'GaiaMiddle', 'GaiaEast',
         'RibeiraWest', 'RibeiraMiddle', 'RibeiraEast')


def _path(name):
    return DEST + '/SM_Quay_' + name


def _records():
    data = json.loads((HERE/'quay.json').read_bytes())
    assert tuple(data['meshes']) == NAMES
    return data


def _reach(row):
    # The upper fascia stays out of long-distance sign views. Show the water
    # edge from the other bank and let its last LOD carry the outline.
    return 34500. if row['host']=='RiverGround0' else 13500.


def build(ue):
    """Write just the nine detail mesh packages. No source material edits."""
    data = _records()
    archive = (HERE/'geometry.json.gz').read_bytes()
    assert hashlib.sha256(archive).hexdigest() == data['geometry_sha256']
    payload = json.loads(gzip.decompress(archive))
    assert tuple(payload)==NAMES
    assets = ue.EditorAssetLibrary
    materials = {key: assets.load_asset(path) for key,path in MATERIALS.items()}
    for key, mat in materials.items():
        assert mat and mat.get_path_name().split('.')[0]==MATERIALS[key], key
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    if editor is None:
        raise RuntimeError('PortoQuayDetail needs -ExecutePythonScript and StaticMeshEditorSubsystem')
    success = ue.GeometryScriptOutcomePins.SUCCESS
    result = {}
    for name, row in data['meshes'].items():
        path = _path(name)
        asset = assets.load_asset(path) if assets.does_asset_exist(path) else None
        if asset:
            assert asset.get_path_name().split('.')[0] == path, path
        slots = row['slots']
        assert len(payload[name])==3 and list(payload[name][0])==slots
        for lod, level in enumerate(payload[name]):
            mesh = ue.DynamicMesh()
            for key, values in level.items():
                assert values and len(values)%24==0
                buf = ue.GeometryScriptSimpleMeshBuffers()
                buf.vertices = [ue.Vector(*values[i:i+3]) for i in range(0,len(values),8)]
                buf.normals = [ue.Vector(*values[i:i+3]) for i in range(3,len(values),8)]
                buf.uv0 = [ue.Vector2D(*values[i:i+2]) for i in range(6,len(values),8)]
                # Blender Y has already been reflected. These faces are clockwise.
                buf.triangles = [ue.IntVector(j,j+1,j+2) for j in range(0,len(values)//8,3)]
                mesh.append_buffers_to_mesh(buf,slots.index(key))
            assert mesh.get_triangle_count() == row['triangles'][lod], (name,lod)
            if not asset:
                create = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
                create.enable_collision = False
                asset, status = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
                    mesh, path, create)
                assert asset and status==success, path
            options = ue.GeometryScriptCopyMeshToAssetOptions()
            options.replace_materials = True
            options.new_materials = [materials[key] for key in slots]
            options.new_material_slot_names = slots
            target = ue.GeometryScriptMeshWriteLOD()
            target.lod_index = lod
            _, status = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh, asset, options, target)
            assert status==success, (path,lod)
        assert editor.set_lod_screen_sizes(asset, [1., .78, .35])
        assert editor.get_lod_count(asset)==3
        assert assets.save_loaded_asset(asset,False), path
        counts = [asset.get_num_triangles(i) for i in range(3)]
        assert counts == row['triangles'], (name, counts)
        result[name] = counts
    ue.log(f'{TAG} meshes {result}')
    return result


def _find(ue, rows):
    manager = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    targets = {row['host']: row['mesh'] for row in rows.values()}
    hosts, children = {}, {}
    for actor in manager.get_all_level_actors():
        label = actor.get_actor_label()
        if actor.actor_has_tag(TAG):
            name = label.removeprefix(TAG+'_')
            assert isinstance(actor,ue.StaticMeshActor) and name in rows and name not in children, label
            children[name] = actor
        elif label in targets:
            assert isinstance(actor,ue.StaticMeshActor) and label not in hosts, label
            comp = actor.static_mesh_component
            expected = targets[label]
            if label == 'RiverGround0' and actor.actor_has_tag('PortoCoastRim'):
                # The surveyed bank retains the origin and material slots. Accept
                # only the exact generated revision with its solid collision.
                import coast_rim
                info, _ = coast_rim.read()
                coast_rim.check_mesh(ue,comp.static_mesh,info)
                expected = info['path'] + '.SM_RiverGround0'
            assert comp.static_mesh and comp.static_mesh.get_path_name()==expected, label
            assert comp.is_query_collision_enabled(), label
            assert label=='RiverGround0' or actor.actor_has_tag('Porto08'), label
            hosts[label] = actor
    assert set(hosts)==set(targets), (TAG, set(targets)-set(hosts))
    return manager, hosts, children


def _pose(ue, host, row):
    t = host.get_actor_transform()
    # The three closed cellars have matching local origins. Each quay reach
    # instead offsets from the terrain origin to give it local culling bounds.
    pos = host.get_actor_location()
    if row['host']=='RiverGround0':
        pos = t.transform_location(ue.Vector(*(100*v for v in row['position'])))
    return pos, host.get_actor_rotation(), host.get_actor_scale3d()


def place(ue):
    """Update owned actors in place, preserving host materials and collision."""
    rows = _records()['meshes']
    manager, hosts, children = _find(ue,rows)
    meshes = {name: ue.EditorAssetLibrary.load_asset(_path(name)) for name in rows}
    assert all(meshes.values()), TAG
    poses = {name:_pose(ue,hosts[row['host']],row) for name,row in rows.items()}
    for name, row in rows.items():
        pos, rot, scale = poses[name]
        actor = children.get(name)
        if actor is None:
            actor = manager.spawn_actor_from_class(ue.StaticMeshActor,pos,rot)
            actor.set_actor_label(TAG+'_'+name)
            actor.set_editor_property('tags',[ue.Name(TAG),ue.Name('FozWorld')])
        else:
            actor.modify()
            actor.set_actor_location_and_rotation(pos,rot,False,True)
        actor.set_actor_scale3d(scale)
        comp = actor.static_mesh_component
        comp.modify()
        comp.set_static_mesh(meshes[name])
        comp.set_collision_profile_name('NoCollision')
        actor.set_actor_enable_collision(False)
        comp.set_cast_shadow(False)
        comp.set_editor_property('ld_max_draw_distance',_reach(row))
    manager.select_nothing()
    return verify(ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world())


def verify(world):
    """Return a stable JSON report before and after the coordinator's reload."""
    import unreal as ue
    assert world and world==ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    rows = _records()['meshes']
    _, hosts, children = _find(ue,rows)
    assert set(children)==set(rows), (TAG, set(rows)-set(children))
    counts = {}
    for name, row in rows.items():
        actor = children[name]
        pos, rot, scale = _pose(ue,hosts[row['host']],row)
        assert (actor.get_actor_location()-pos).length() < .05, name
        assert (actor.get_actor_scale3d()-scale).length() < .0001, name
        for axis in ('pitch','yaw','roll'):
            delta = getattr(actor.get_actor_rotation(),axis)-getattr(rot,axis)
            assert abs((delta+180)%360-180) < .001, (name,axis)
        comp = actor.static_mesh_component
        assert comp.static_mesh.get_path_name().split('.')[0]==_path(name)
        assert not actor.get_actor_enable_collision() and not comp.is_query_collision_enabled()
        assert str(comp.get_collision_profile_name())=='NoCollision'
        assert not comp.get_editor_property('cast_shadow')
        assert abs(comp.get_editor_property('ld_max_draw_distance')-_reach(row)) < .1
        paths = [comp.get_material(i).get_path_name().split('.')[0] for i in range(comp.get_num_materials())]
        assert paths == [MATERIALS[key] for key in row['slots']], (name,paths)
        counts[name] = [comp.static_mesh.get_num_triangles(i) for i in range(3)]
        assert counts[name]==row['triangles'], (name,counts[name])
    result = dict(tag=TAG, actors=len(children), triangles=counts)
    ue.log(f'{TAG} verified {result}')
    return result

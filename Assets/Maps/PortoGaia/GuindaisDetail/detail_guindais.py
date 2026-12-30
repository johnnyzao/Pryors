"""Guindais editor API. Only the coordinator writes the loaded level."""
import gzip
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAG = 'PortoGuindaisDetail'
DEST = '/Game/Pryors/Art/PortoGaia/GuindaisDetail'
HOSTS = {
    'Line': ('Porto15_Guindais', '/Game/Pryors/Environments/Guindais/SM_GuindaisLine'),
    'Wall': ('Porto16_Guindais', '/Game/Pryors/Art/PortoGaia/GuindaisWall/SM_GuindaisWall'),
}
MATERIALS = {
    'Iron': '/Game/Pryors/Environments/PortoBridge/M_Bridge_Iron',
    'Steel': '/Game/Pryors/Environments/Interiors/PortoD2/M_Bridge_steel',
    'Granite': '/Game/Pryors/Environments/PortoBridge/M_Bridge_Granite',
}
SLOTS = {'Line': ['Iron','Steel','Granite'], 'Wall': ['Iron','Granite']}
LIMIT_CM = {'Line': 9700., 'Wall': 12300.}


def path(key):
    return DEST+'/SM_GuindaisDetail'+key


def package(obj):
    return obj.get_path_name().split('.')[0]


def manifest():
    return json.loads((HERE/'manifest.json').read_bytes())


def buffers(data):
    raw = (HERE/'GuindaisDetail.json.gz').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==data['payload_sha256'], TAG
    groups = json.loads(gzip.decompress(raw))
    assert set(groups)==set(HOSTS)
    for key, levels in groups.items():
        assert len(levels)==3
        for lod, rows in enumerate(levels):
            assert list(rows)==SLOTS[key]
            assert all(row and len(row)%24==0 for row in rows.values())
            assert sum(map(len,rows.values()))==24*data['meshes'][key][lod]['triangles']
    return groups


def check_mesh(key, asset, levels):
    assert package(asset)==path(key)
    counts = [asset.get_num_triangles(i) for i in range(3)]
    assert counts==[row['triangles'] for row in levels], (key,counts)
    box = asset.get_bounding_box()
    for v, xyz in zip((box.min,box.max), levels[0]['bounds_m']):
        assert math.dist((v.x,v.y,v.z), [100*q for q in xyz])<.2, (key,v,xyz)
    for i,slot in enumerate(SLOTS[key]):
        assert package(asset.get_material(i))==MATERIALS[slot], (key,slot)
    return counts


def build(ue):
    """Import only the two private meshes. Preserve all host and material packages."""
    data = manifest()
    groups = buffers(data)
    assets = ue.EditorAssetLibrary
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    assert editor, 'Run with editor services enabled'
    materials = {s:assets.load_asset(p) for s,p in MATERIALS.items()}
    for slot,mat in materials.items():
        assert mat and package(mat)==MATERIALS[slot], slot
    result = {}
    ok = ue.GeometryScriptOutcomePins.SUCCESS
    for key,levels in groups.items():
        dest = path(key)
        asset = assets.load_asset(dest) if assets.does_asset_exist(dest) else None
        if asset:
            assert isinstance(asset,ue.StaticMesh) and package(asset)==dest, dest
        for lod,rows in enumerate(levels):
            mesh = ue.DynamicMesh()
            for index,values in enumerate(rows.values()):
                buf = ue.GeometryScriptSimpleMeshBuffers()
                buf.vertices = [ue.Vector(*values[i:i+3]) for i in range(0,len(values),8)]
                buf.normals = [ue.Vector(*values[i:i+3]) for i in range(3,len(values),8)]
                buf.uv0 = [ue.Vector2D(*values[i:i+2]) for i in range(6,len(values),8)]
                # The Blender export reflected Y and already has clockwise triangles.
                buf.triangles = [ue.IntVector(j,j+1,j+2) for j in range(0,len(values)//8,3)]
                mesh.append_buffers_to_mesh(buf,index)
            assert mesh.get_triangle_count()==data['meshes'][key][lod]['triangles']
            if asset is None:
                create = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
                create.enable_collision = False
                asset,state = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
                    mesh,dest,create)
                assert asset and state==ok and package(asset)==dest
            options = ue.GeometryScriptCopyMeshToAssetOptions()
            options.replace_materials = True
            options.new_materials = [materials[s] for s in SLOTS[key]]
            options.new_material_slot_names = SLOTS[key]
            target = ue.GeometryScriptMeshWriteLOD()
            target.lod_index = lod
            _,state = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,asset,options,target)
            assert state==ok,(dest,lod)
        assert editor.set_lod_screen_sizes(asset,[1.,.79,.36]) and editor.get_lod_count(asset)==3
        result[key] = check_mesh(key,asset,data['meshes'][key])
        assert assets.save_loaded_asset(asset,False),dest
    return dict(directory=DEST,triangles=result)


def _pose(actor):
    p,r,s = actor.get_actor_location(),actor.get_actor_rotation(),actor.get_actor_scale3d()
    return (p.x,p.y,p.z),(r.roll,r.pitch,r.yaw),(s.x,s.y,s.z)


def _same_pose(a,b):
    (p,r,s),(q,t,u) = _pose(a),_pose(b)
    assert math.dist(p,q)<.02 and math.dist(s,u)<.00001
    assert all(abs((x-y+180)%360-180)<.001 for x,y in zip(r,t))


def _find(ue):
    editor = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    anchors = {'Guindais_'+key:key for key in HOSTS}
    own = {TAG+'_'+key:key for key in HOSTS}
    hosts,children,cars = {},{},[]
    for actor in editor.get_all_level_actors():
        label = actor.get_actor_label()
        if actor.actor_has_tag(TAG):
            assert label in own and own[label] not in children and isinstance(actor,ue.StaticMeshActor),label
            key = own[label]
            assert package(actor.static_mesh_component.static_mesh)==path(key),label
            children[key] = actor
        elif label in own:
            raise RuntimeError(f'Unowned actor using Guindais detail label {label}')
        elif label in anchors:
            key = anchors[label]
            tag,mesh = HOSTS[key]
            assert key not in hosts and actor.actor_has_tag(tag) and isinstance(actor,ue.StaticMeshActor)
            c = actor.static_mesh_component
            assert c.is_query_collision_enabled() and package(c.static_mesh)==mesh,label
            hosts[key] = actor
        elif label=='Guindais_Funicular':
            assert actor.actor_has_tag(HOSTS['Line'][0])
            cars.append(actor)
    assert set(hosts)==set(HOSTS) and len(cars)==1
    _same_pose(hosts['Line'],cars[0])
    for key,host in hosts.items():
        # Reject a changed site until its clearances have been surveyed again.
        p,r,s = _pose(host)
        site = ((9821.28,-28960.72,3005.),-104.036247) if key=='Line' else (
                (12786.95,-34643.94,3750.),-35.340107)
        assert math.dist(p,site[0])<.1 and math.dist(s,(1,1,1))<.00001,key
        assert abs(r[0])+abs(r[1])+abs((r[2]-site[1]+180)%360-180)<.001,key
    return editor,hosts,children


def place(ue):
    """Attach visually by matching the fixed meshes. Do not parent to either car."""
    editor,hosts,children = _find(ue)
    assets = {k:ue.EditorAssetLibrary.load_asset(path(k)) for k in HOSTS}
    data = manifest()
    for key,asset in assets.items():
        check_mesh(key,asset,data['meshes'][key])
    for key,host in hosts.items():
        actor = children.get(key)
        if actor is None:
            actor = editor.spawn_actor_from_class(ue.StaticMeshActor,host.get_actor_location(),
                                                  host.get_actor_rotation())
            assert actor,key
            actor.set_actor_label(TAG+'_'+key)
            actor.set_editor_property('tags',[ue.Name(TAG)])
        else:
            actor.modify()
            actor.set_actor_location_and_rotation(host.get_actor_location(),host.get_actor_rotation(),False,True)
        actor.set_actor_scale3d(host.get_actor_scale3d())
        comp = actor.static_mesh_component
        comp.modify()
        comp.set_static_mesh(assets[key])
        comp.set_collision_profile_name('NoCollision')
        comp.set_editor_property('generate_overlap_events',False)
        actor.set_actor_enable_collision(False)
        comp.set_cast_shadow(False)
        comp.set_editor_property('ld_max_draw_distance',LIMIT_CM[key])
    editor.select_nothing()
    return verify(ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world())


def verify(world):
    """Read-only and independent of transient actor names and order."""
    import unreal as ue
    assert world==ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    _,hosts,children = _find(ue)
    assert set(children)==set(HOSTS)
    data = manifest()
    report = {}
    for key in HOSTS:
        actor = children[key]
        _same_pose(hosts[key],actor)
        comp = actor.static_mesh_component
        assert not actor.get_actor_enable_collision() and not comp.is_query_collision_enabled()
        assert str(comp.get_collision_profile_name())=='NoCollision' and not comp.get_editor_property('generate_overlap_events')
        assert not comp.get_editor_property('cast_shadow') and comp.get_editor_property('visible')
        assert abs(comp.get_editor_property('ld_max_draw_distance')-LIMIT_CM[key])<.1
        assert comp.get_num_materials()==len(SLOTS[key])
        assert [package(comp.get_material(i)) for i in range(comp.get_num_materials())]==[
            MATERIALS[s] for s in SLOTS[key]]
        report[key] = check_mesh(key,comp.static_mesh,data['meshes'][key])
    return dict(tag=TAG,actors=len(report),triangles=report,collision=False)

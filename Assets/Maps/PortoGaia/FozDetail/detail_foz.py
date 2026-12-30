"""Editor adapter for the fixed Felgueiras pier. The caller owns the level."""
import gzip
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEST = '/Game/Pryors/Art/PortoGaia/FozDetail'
TAG = 'PortoFozDetail'
HOST = '/Game/Pryors/Environments/Felgueiras/SM_Felgueiras'
NAMES = ('SM_FozBreakwater', 'SM_FozLantern')
ANGLE = -450/700
ORIGIN = (80600*math.cos(ANGLE), 80600*math.sin(ANGLE), 220.)


def _manifest():
    plan = json.loads((HERE/'Foz.json').read_bytes())
    assert tuple(plan['meshes']) == NAMES
    return plan


def _path(obj):
    return obj.get_path_name().split('.')[0]


def _check_mesh(mesh, name, plan):
    spec = plan['meshes'][name]
    assert mesh and _path(mesh) == DEST+'/'+name, name
    bounds = mesh.get_bounding_box()
    for actual, expected in zip((bounds.min,bounds.max),spec['bounds_cm']):
        assert math.dist((actual.x,actual.y,actual.z),expected)<.3, (name,actual,expected)
    counts = [mesh.get_num_triangles(i) for i in range(3)]
    assert counts == spec['triangles'], (name,counts)
    assert len(mesh.get_editor_property('static_materials')) == len(plan['materials']), name
    for i, path in enumerate(plan['materials'].values()):
        assert _path(mesh.get_material(i)) == path, (name,i)
    return counts


def _buffers(ue, level, slots):
    mesh = ue.DynamicMesh()
    assert list(level) == list(slots)
    for index,data in enumerate(level.values()):
        assert data and len(data)%24 == 0
        buf = ue.GeometryScriptSimpleMeshBuffers()
        buf.vertices = [ue.Vector(*data[i:i+3]) for i in range(0,len(data),8)]
        buf.normals = [ue.Vector(*data[i:i+3]) for i in range(3,len(data),8)]
        buf.uv0 = [ue.Vector2D(*data[i:i+2]) for i in range(6,len(data),8)]
        # Centimetre coordinates are already in the host frame. Reverse
        # only triangle winding for Unreal, preserving the exported normals.
        buf.triangles = [ue.IntVector(j,j+2,j+1) for j in range(0,len(data)//8,3)]
        mesh.append_buffers_to_mesh(buf,index)
    return mesh


def build(ue):
    """Import the six authored levels into two dedicated static mesh packages."""
    plan = _manifest()
    data = json.loads(gzip.decompress((HERE/'FozMeshes.json.gz').read_bytes()))
    assert tuple(data) == NAMES
    lib = ue.EditorAssetLibrary
    materials = [lib.load_asset(p) for p in plan['materials'].values()]
    assert all(materials), plan['materials']
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    result = {}
    ok = ue.GeometryScriptOutcomePins.SUCCESS
    for name,spec in plan['meshes'].items():
        path = DEST+'/'+name
        obj = lib.load_asset(path) if lib.does_asset_exist(path) else None
        if obj:
            assert isinstance(obj,ue.StaticMesh) and _path(obj) == path, path
        assert len(data[name]) == 3
        for lod,level in enumerate(data[name]):
            mesh = _buffers(ue,level,plan['materials'])
            assert mesh.get_triangle_count() == spec['triangles'][lod]
            if obj is None:
                options = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
                options.enable_collision = False
                obj,status = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
                    mesh,path,options)
                assert status == ok and obj and _path(obj) == path, path
            opts = ue.GeometryScriptCopyMeshToAssetOptions()
            opts.replace_materials = True
            opts.new_materials = materials
            opts.new_material_slot_names = list(plan['materials'])
            target = ue.GeometryScriptMeshWriteLOD()
            target.lod_index = lod
            _,status = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,obj,opts,target)
            assert status == ok, (name,lod)
        assert editor.set_lod_screen_sizes(obj,spec['screen']), name
        result[name] = _check_mesh(obj,name,plan)
        assert lib.save_loaded_asset(obj,False), name
    return dict(directory=DEST,triangles=result)


def _pose(actor):
    p, r, s = actor.get_actor_location(), actor.get_actor_rotation(), actor.get_actor_scale3d()
    assert math.dist((p.x,p.y,p.z),ORIGIN) < .1, actor.get_actor_label()
    assert abs(r.pitch)+abs(r.roll)+abs(r.yaw-math.degrees(ANGLE)) < .001
    assert math.dist((s.x,s.y,s.z),(1.,1.,1.)) < .0001


def _owners(ue,world):
    assert world and world == ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    owned, hosts = {}, []
    labels = {TAG+'_'+name[3:]:name for name in NAMES}
    for a in actors.get_all_level_actors():
        if a.actor_has_tag('Porto25'):
            hosts.append(a)
        if a.actor_has_tag(TAG):
            label = a.get_actor_label()
            assert label in labels and isinstance(a,ue.StaticMeshActor), label
            name = labels[label]
            assert name not in owned and a.get_world() == world, label
            assert _path(a.static_mesh_component.static_mesh) == DEST+'/'+name, label
            owned[name] = a
        elif a.get_actor_label() in labels:
            raise RuntimeError('Unowned actor using a Felgueiras detail label')
    assert len(hosts) == 1, 'Expected one Porto25 actor'
    host = hosts[0]
    assert isinstance(host,ue.StaticMeshActor) and host.get_world() == world
    assert _path(host.static_mesh_component.static_mesh) == HOST
    assert host.static_mesh_component.is_query_collision_enabled()
    _pose(host)
    return actors,host,owned


def place(ue):
    """Attach the detail visually, leaving the pier and all other actors untouched."""
    plan = _manifest()
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    actors,host,owned = _owners(ue,world)
    assets = {name:ue.EditorAssetLibrary.load_asset(DEST+'/'+name) for name in NAMES}
    for name,asset in assets.items():
        _check_mesh(asset,name,plan)
    p, r = host.get_actor_location(), host.get_actor_rotation()
    for name,spec in plan['meshes'].items():
        a = owned.get(name)
        if a is None:
            a = actors.spawn_actor_from_class(ue.StaticMeshActor,p,r)
            assert a, name
            a.set_actor_label(TAG+'_'+name[3:])
            a.set_editor_property('tags',[ue.Name('FozWorld'),ue.Name(TAG)])
        a.modify()
        c = a.static_mesh_component
        c.modify()
        c.set_static_mesh(assets[name])
        c.set_collision_profile_name('NoCollision')
        c.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
        a.set_actor_enable_collision(False)
        a.set_actor_location_and_rotation(p,r,False,True)
        a.set_actor_scale3d(host.get_actor_scale3d())
        c.set_mobility(ue.ComponentMobility.STATIC)
        c.set_cast_shadow(name == 'SM_FozLantern')
        c.set_editor_property('ld_max_draw_distance',spec['cull_cm'])
    return verify(world)


def verify(world):
    """Read-only check. Stable across installation, repeat placement and map reload."""
    import unreal as ue
    plan = _manifest()
    _,host,owned = _owners(ue,world)
    assert set(owned) == set(NAMES), sorted(owned)
    counts = {}
    for name,spec in plan['meshes'].items():
        a = owned[name]
        _pose(a)
        assert a.actor_has_tag('FozWorld') and not a.get_actor_enable_collision()
        assert (a.get_actor_location()-host.get_actor_location()).length() < .02
        c = a.static_mesh_component
        assert not c.is_query_collision_enabled() and c.get_collision_enabled() == ue.CollisionEnabled.NO_COLLISION
        assert c.get_editor_property('visible') and c.get_editor_property('cast_shadow') == (name == 'SM_FozLantern')
        assert abs(c.get_editor_property('ld_max_draw_distance')-spec['cull_cm']) < .1
        counts[name] = _check_mesh(c.static_mesh,name,plan)
        actual = [_path(c.get_material(i)) for i in range(c.get_num_materials())]
        assert actual == list(plan['materials'].values()), (name,actual)
    return dict(tag=TAG,host='Porto25',actors=len(owned),triangles=counts,collision=False)

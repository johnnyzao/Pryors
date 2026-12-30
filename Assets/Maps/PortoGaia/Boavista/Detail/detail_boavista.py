"""Boavista pedestal and summit relief. Central assembly owns placement and level saves."""
import json
import math
from pathlib import Path


TAG = 'PortoBoavistaDetail'
HERE = Path(__file__).resolve().parent
ORIGIN = (900, -60200, 4500)
ROOT = '/Game/Pryors/Art/PortoGaia/'
HOST = ROOT+'Boavista/SM_BoavistaCentral'
MESH = ROOT+'Boavista/Detail/SM_BoavistaRelief'
CROWN = ROOT+'Boavista/Detail/SM_BoavistaCrown'
MATERIALS = {
    'Quoin': ROOT+'LandmarkFinishes/M_Landmark_Quoin',
    'Basalt': ROOT+'LandmarkFinishes/M_Landmark_Basalt',
    'Cast': ROOT+'LandmarkFinishes/M_Landmark_Cast',
    'Bronze': '/Game/Pryors/Environments/Interiors/PortoA1/M_A1_Bronze',
}
# Isolate the crown's projected size from the ground inlay and use a longer
# draw distance for the skyline. Both actors share the same world transform.
PARTS = {
    MESH: ('Relief', 'Boavista pedestal relief', MATERIALS, [1., .63, .28], 11000.),
    CROWN: ('Crown', 'Boavista lion and eagle', {'Cast':MATERIALS['Cast']}, [1., .23, .095], 17000.),
}


def _source(path=MESH):
    name,_,materials,screen,_ = PARTS[path]
    levels = json.loads((HERE/(name+'.json')).read_bytes())
    assert len(levels) == len(screen)
    for level in levels:
        assert list(level) == list(materials)
        assert all(rows and len(rows)%3 == 0 for rows in level.values())
    return levels


def _check_mesh(asset, levels, path):
    assert asset and asset.get_path_name().split('.')[0] == path
    counts = [asset.get_num_triangles(i) for i in range(len(levels))]
    assert counts == [sum(len(rows)//3 for rows in lod.values()) for lod in levels], counts
    for i, material in enumerate(PARTS[path][2].values()):
        assert asset.get_material(i).get_path_name().split('.')[0] == material, material
    return counts


def _build_mesh(ue,path):
    name,_,materials,screen,_ = PARTS[path]
    assets = ue.EditorAssetLibrary
    levels = _source(path)
    mats = [assets.load_asset(p) for p in materials.values()]
    assert all(mats), list(zip(materials,mats))
    asset = assets.load_asset(path) if assets.does_asset_exist(path) else None
    success = ue.GeometryScriptOutcomePins.SUCCESS
    for index, level in enumerate(levels):
        mesh = ue.DynamicMesh()
        for slot, rows in enumerate(level.values()):
            for start in range(0,len(rows),24000):
                data = rows[start:start+24000]
                buf = ue.GeometryScriptSimpleMeshBuffers()
                buf.vertices = [ue.Vector(*p[:3]) for p in data]
                buf.uv0 = [ue.Vector2D(*p[3:5]) for p in data]
                buf.normals = [ue.Vector(*p[5:]) for p in data]
                # Like BoavistaCentral, the exchange has already reversed Y.
                buf.triangles = [ue.IntVector(j,j+1,j+2) for j in range(0,len(data),3)]
                mesh.append_buffers_to_mesh(buf,slot)
        assert mesh.get_triangle_count() == sum(len(rows)//3 for rows in level.values())
        if not asset:
            options = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
            options.enable_collision = False
            asset,status = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,options)
            assert asset and status == success
        opts = ue.GeometryScriptCopyMeshToAssetOptions()
        opts.replace_materials = True
        opts.new_materials,opts.new_material_slot_names = mats,list(level)
        target = ue.GeometryScriptMeshWriteLOD()
        target.lod_index = index
        _,status = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,asset,opts,target)
        assert status == success
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    assert editor.set_lod_screen_sizes(asset,screen)
    assert assets.save_loaded_asset(asset,False)
    counts = _check_mesh(asset,levels,path)
    ue.log(f'{TAG} built {name} {counts}')
    return dict(mesh=path,triangles=counts)


def build(ue):
    """Write only these two independent assets. Reuse installed materials."""
    return {spec[0]:_build_mesh(ue,path) for path,spec in PARTS.items()}


def _aligned(actor):
    p = actor.get_actor_location()
    scale = actor.get_actor_scale3d()
    rot = actor.get_actor_rotation()
    assert math.dist((p.x,p.y,p.z),ORIGIN)<.05, p
    assert math.dist((scale.x,scale.y,scale.z),(1.,1.,1.))<.0001, scale
    assert max(abs((x+180)%360-180) for x in (rot.yaw,rot.pitch,rot.roll))<.001, rot


def _actors(ue,world):
    assert world == ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name() == 'PortoGaia'
    manager = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    actors = manager.get_all_level_actors()
    base = [a for a in actors if a.actor_has_tag('Porto24')]
    assert len(base) == 4, 'Expected one junction, one contact batch and two planted batches'
    host, = [a for a in base if isinstance(a,ue.StaticMeshActor)]
    mesh = host.static_mesh_component.static_mesh
    assert mesh and mesh.get_path_name().split('.')[0] == HOST, 'Install the central junction first'
    _aligned(host)
    own = {}
    for a in actors:
        if a.actor_has_tag(TAG):
            assert isinstance(a,ue.StaticMeshActor) and a not in base
            path = a.static_mesh_component.static_mesh.get_path_name().split('.')[0]
            assert path in PARTS and path not in own, path
            own[path] = a
    return manager, own


def place(ue):
    """Upgrade the pedestal-only installation, preserving the four Porto24 actors."""
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    manager, own = _actors(ue,world)
    assets = {path:ue.EditorAssetLibrary.load_asset(path) for path in PARTS}
    for path,asset in assets.items():
        _check_mesh(asset,_source(path),path)
    for path,asset in assets.items():
        _,label,_,_,limit = PARTS[path]
        if path in own:
            actor = own[path]
            actor.modify()
            actor.set_actor_location_and_rotation(ue.Vector(*ORIGIN),ue.Rotator(),False,True)
            actor.set_actor_scale3d(ue.Vector(1.,1.,1.))
        else:
            actor = manager.spawn_actor_from_class(ue.StaticMeshActor,ue.Vector(*ORIGIN),ue.Rotator())
            actor.set_actor_label(label)
            actor.set_editor_property('tags',['FozWorld',TAG])
        comp = actor.static_mesh_component
        comp.modify()
        comp.set_static_mesh(asset)
        comp.set_collision_profile_name('NoCollision')
        comp.set_editor_property('ld_max_draw_distance',limit)
    manager.select_nothing()
    return verify(world)


def verify(world):
    """Read back fixed references and sweep the island without inspecting transient IDs."""
    import unreal as ue
    _,own = _actors(ue,world)
    assert own.keys() == PARTS.keys()
    meshes = {}
    for path,(name,_,materials,_,limit) in PARTS.items():
        actor = own[path]
        _aligned(actor)
        comp = actor.static_mesh_component
        assert actor.actor_has_tag('FozWorld') and not comp.is_query_collision_enabled()
        assert str(comp.get_collision_profile_name()) == 'NoCollision'
        assert abs(comp.get_editor_property('ld_max_draw_distance')-limit)<.1
        counts = _check_mesh(comp.static_mesh,_source(path),path)
        assert comp.get_num_materials() == len(materials)
        paths = [comp.get_material(i).get_path_name().split('.')[0] for i in range(len(materials))]
        assert paths == list(materials.values())
        meshes[name] = dict(mesh=path,triangles=counts,slots=list(materials),distance_cm=limit)
    args = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],ue.DrawDebugTrace.NONE,False)
    def pivot(r,a,z):
        return ue.Vector(ORIGIN[0]+r*math.cos(a),ORIGIN[1]+r*math.sin(a),ORIGIN[2]+z)
    sweeps = 0
    for i in range(32):
        a,b = math.tau*i/32,math.tau*(i+1)/32
        start = pivot(550,a,138)
        end = pivot(550,b,138)
        assert not ue.SystemLibrary.capsule_trace_single(world,start,end,42,96,*args), i
        sweeps += 1
        if i%8 == 0:
            assert not ue.SystemLibrary.capsule_trace_single(world,start,pivot(775,a,138),42,96,*args), i
            hit = ue.SystemLibrary.line_trace_single(world,start,pivot(550,a,-10),*args)
            assert hit and abs(hit.to_tuple()[5].z-(ORIGIN[2]+25.02))<1, i
            sweeps += 1
    return dict(actors=len(own),meshes=meshes,sweeps=sweeps,
                origin_cm=list(ORIGIN),collision='NoCollision')

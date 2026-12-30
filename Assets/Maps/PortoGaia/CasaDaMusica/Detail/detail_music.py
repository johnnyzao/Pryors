"""Editor adapter for the open Casa da Musica and its fixed fittings.

Run build after LandmarkFinishes.build and place after Districts.placement,
before the component material overrides. Never replace the original package.
Level persistence and native traversal belong to Tools/porto_landmarks.py.
"""
import gzip
import json
from pathlib import Path


TAG = 'PortoMusicDetail'
HOST = '/Game/Pryors/Art/PortoGaia/CasaDaMusica/SM_CasaDaMusica'
DEST = '/Game/Pryors/Art/PortoGaia/CasaDaMusica/Detail/SM_MusicDetail'
HALL = '/Game/Pryors/Art/PortoGaia/CasaDaMusica/Detail/SM_CasaDaMusicaHall'
FINISH = '/Game/Pryors/Art/PortoGaia/LandmarkFinishes/M_Landmark_'
DOCK = '/Game/Pryors/Environments/Interiors/PortoD2/M_Bridge_'
PHARMACY = '/Game/Pryors/Environments/Pharmacy/'
MATERIALS = {
    HALL: {'Concrete': '/Game/Pryors/Art/PortoGaia/CasaDaMusica/M_CasaDaMusicaConcrete',
           'stone': DOCK+'stone', 'steel': DOCK+'steel', 'lamp': DOCK+'lamp',
           'glass': DOCK+'glass', 'pane': '/Game/Pryors/Environments/Interiors/M_ShopGlass'},
    DEST: {'Concrete': FINISH+'Formwork', 'stone': FINISH+'Granite',
           'lamp': DOCK+'lamp', 'steel': DOCK+'steel', 'glass': FINISH+'Glazing',
           'wood': PHARMACY+'MI_Pharmacy_wood', 'tube': PHARMACY+'M_Pharmacy_Tube'},
}
SCREENS = [1., .54, .24]
LIMIT_CM = 12500.
SOURCE = Path(__file__).with_name('MusicDetail.json.gz')


def _data(path):
    if path == HALL:
        levels, boxes, slopes = json.loads(gzip.decompress(SOURCE.with_name('MusicHall.json.gz').read_bytes()))
    else:
        levels = json.loads(gzip.decompress(SOURCE.read_bytes()))
        boxes, slopes = [], []
    assert len(levels) == len(SCREENS)
    for row in levels:
        assert list(row) == list(MATERIALS[path])
        assert all(data and len(data) % 24 == 0 for data in row.values())
    return levels, boxes, slopes


def _check_mesh(ue, asset, path):
    assert asset and asset.get_path_name().split('.')[0] == path
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    assert editor.get_lod_count(asset) == len(SCREENS)
    sizes = [asset.get_num_triangles(i) for i in range(len(SCREENS))]
    rows,boxes,slopes = _data(path)
    assert sizes == [sum(len(data)//24 for data in row.values()) for row in rows], sizes
    assert [asset.get_material(i).get_path_name().split('.')[0]
            for i in range(len(MATERIALS[path]))] == list(MATERIALS[path].values())
    if path == HALL:
        agg = asset.get_editor_property('body_setup').get_editor_property('agg_geom')
        assert len(agg.get_editor_property('box_elems')) == len(boxes)+len(slopes)
        assert not agg.get_editor_property('convex_elems')
    return dict(triangles=sizes, boxes=len(boxes)+len(slopes), sections=len(MATERIALS[path]))


def _collision(ue, asset, boxes, slopes):
    shapes = []
    for x,y,z,X,Y,Z in boxes:
        shapes.append(((x+X)/2, (y+Y)/2, (z+Z)/2, X-x, Y-y, Z-z, 0.))
    elements = []
    for x,y,z,w,d,h,angle in [*shapes,*slopes]:
        elem = ue.KBoxElem()
        for key,value in dict(center=ue.Vector(x,y,z),x=w,y=d,z=h).items():
            elem.set_editor_property(key,value)
        if angle:
            elem.set_editor_property('rotation',ue.Rotator(pitch=angle))
        elements.append(elem)
    body = asset.get_editor_property('body_setup')
    agg = body.get_editor_property('agg_geom')
    agg.set_editor_property('box_elems',elements)
    agg.set_editor_property('convex_elems',[])
    body.set_editor_property('agg_geom',agg)


def _build(ue, path):
    lib = ue.EditorAssetLibrary
    slots = MATERIALS[path]
    materials = [lib.load_asset(p) for p in slots.values()]
    assert all(materials), ('Missing shared surface', list(slots.values()), materials)
    asset = lib.load_asset(path) if lib.does_asset_exist(path) else None
    if asset:
        assert isinstance(asset, ue.StaticMesh) and asset.get_path_name().split('.')[0] == path
    ok = ue.GeometryScriptOutcomePins.SUCCESS
    levels,boxes,slopes = _data(path)
    for index, row in enumerate(levels):
        mesh = ue.DynamicMesh()
        for slot, data in enumerate(row.values()):
            buf = ue.GeometryScriptSimpleMeshBuffers()
            buf.vertices = [ue.Vector(*data[i:i+3]) for i in range(0,len(data),8)]
            buf.normals = [ue.Vector(*data[i:i+3]) for i in range(3,len(data),8)]
            buf.uv0 = [ue.Vector2D(*data[i:i+2]) for i in range(6,len(data),8)]
            buf.triangles = [ue.IntVector(j,j+2,j+1) for j in range(0,len(data)//8,3)]
            mesh.append_buffers_to_mesh(buf, slot)
        if not asset:
            create = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
            create.enable_collision = False
            asset, status = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
                mesh, path, create)
            assert asset and status == ok, status
        opts = ue.GeometryScriptCopyMeshToAssetOptions()
        opts.replace_materials = True
        opts.new_materials, opts.new_material_slot_names = materials, list(slots)
        target = ue.GeometryScriptMeshWriteLOD()
        target.lod_index = index
        _, status = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh, asset, opts, target)
        assert status == ok, (index, status)
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    assert editor.set_lod_screen_sizes(asset, [1.,.47,.19] if path==HALL else SCREENS)
    if path == HALL:
        _collision(ue,asset,boxes,slopes)
    assert lib.save_loaded_asset(asset, False)
    return _check_mesh(ue, asset, path)


def build(ue):
    """Write only two dedicated static mesh packages. Keep all existing materials."""
    return {path: _build(ue,path) for path in MATERIALS}


def _actors(ue, world):
    assert world and world == ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    hosts, children = [], []
    for actor in actors.get_all_level_actors():
        if actor.actor_has_tag('Porto22'):
            hosts.append(actor)
        if actor.actor_has_tag(TAG):
            children.append(actor)
    assert len(hosts) == 1 and len(children) <= 1, (TAG,len(hosts),len(children))
    host = hosts[0]
    assert isinstance(host, ue.StaticMeshActor) and host.get_world() == world
    assert host.static_mesh_component.static_mesh.get_path_name().split('.')[0] in (HOST,HALL)
    assert host.static_mesh_component.is_query_collision_enabled()
    child = children[0] if children else None
    if child:
        assert isinstance(child, ue.StaticMeshActor) and child != host and child.get_world() == world
        assert child.static_mesh_component.static_mesh.get_path_name().split('.')[0] == DEST
    return actors, host, child


def place(ue):
    """Follow the installed actor, including its non-uniform scale. Never refit Porto22."""
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    actors, host, child = _actors(ue, world)
    asset = ue.EditorAssetLibrary.load_asset(DEST)
    hall = ue.EditorAssetLibrary.load_asset(HALL)
    _check_mesh(ue, asset, DEST)
    _check_mesh(ue, hall, HALL)
    at, rotation = host.get_actor_location(), host.get_actor_rotation()
    if host.static_mesh_component.static_mesh != hall:
        host.modify()
        comp = host.static_mesh_component
        comp.modify()
        comp.set_static_mesh(hall)
        comp.set_collision_profile_name('BlockAll')
    if child is None:
        child = actors.spawn_actor_from_class(ue.StaticMeshActor, at, rotation)
        child.set_actor_label(TAG)
        child.set_editor_property('tags', ['FozWorld', TAG])
    else:
        child.modify()
        child.set_actor_location_and_rotation(at, rotation, False, True)
    child.set_actor_scale3d(host.get_actor_scale3d())
    comp = child.static_mesh_component
    comp.modify()
    comp.set_static_mesh(asset)
    comp.set_collision_profile_name('NoCollision')
    comp.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    comp.set_cast_shadow(True)
    comp.set_editor_property('ld_max_draw_distance', LIMIT_CM)
    actors.select_nothing()
    return verify(world)


def verify(world):
    """Report only stable installed state, including after a central save and reload."""
    import unreal as ue
    _, host, child = _actors(ue, world)
    assert child and child.actor_has_tag('FozWorld')
    assert (child.get_actor_location()-host.get_actor_location()).length() < .02
    assert (child.get_actor_scale3d()-host.get_actor_scale3d()).length() < .0001
    for axis in ('pitch','yaw','roll'):
        delta = getattr(child.get_actor_rotation(),axis)-getattr(host.get_actor_rotation(),axis)
        assert abs((delta+180)%360-180) < .001
    comp = child.static_mesh_component
    assert not comp.is_query_collision_enabled()
    assert comp.get_collision_enabled() == ue.CollisionEnabled.NO_COLLISION
    assert comp.get_editor_property('cast_shadow') and comp.get_editor_property('visible')
    assert abs(comp.get_editor_property('ld_max_draw_distance')-LIMIT_CM) < .1
    structure = _check_mesh(ue, host.static_mesh_component.static_mesh, HALL)
    fittings = _check_mesh(ue, comp.static_mesh, DEST)
    assert [comp.get_material(i).get_path_name().split('.')[0]
            for i in range(comp.get_num_materials())] == list(MATERIALS[DEST].values())
    return dict(tag=TAG, actors=1, host='Porto22', hall=structure,
                detail=fittings, detail_collision=False, max_distance_cm=LIMIT_CM)

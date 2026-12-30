"""One Porto05 host, one new mesh package. The calling map installer owns the save."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
DEST = '/Game/Pryors/Art/PortoGaia/StationHall'
NAME = 'SM_SaoBentoHall'
PATH = DEST+'/'+NAME
SOURCE = '/Game/Pryors/Environments/SaoBento/SM_SaoBento'
LABEL = 'Porto05_SaoBento'
DATA = json.loads((HERE/'hall.json').read_bytes())
INTERIOR = json.loads((HERE/'interior.json').read_bytes())


def _set(obj, **fields):
    for k,v in fields.items():
        obj.set_editor_property(k,v)
    return obj


def _asset(obj):
    return obj.get_path_name().split('.')[0]


def _slots(mesh):
    for i,slot in enumerate(mesh.get_editor_property('static_materials')):
        key = str(slot.get_editor_property('imported_material_slot_name')).split('.')[0]
        yield i, key


def _mesh_report(mesh):
    assert _asset(mesh)==PATH
    slots = list(_slots(mesh))
    assert len(slots)==len(DATA['materials'])
    assert {k for i,k in slots}==set(DATA['materials'])
    for i,k in slots:
        assert _asset(mesh.get_material(i))==DATA['materials'][k], (k,mesh.get_material(i))
    bounds = mesh.get_bounding_box()
    for vec,known in zip((bounds.min,bounds.max),DATA['bounds']):
        assert max(abs(p-100*q) for p,q in zip(vec.to_tuple(),known))<.2,vec
    counts = [mesh.get_num_triangles(i) for i in range(3)]
    assert counts[0]>counts[1]>counts[2]>1000
    assert all(abs(n-m)<m*.01 for n,m in zip(counts,DATA['triangles'])),counts
    geom = mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    boxes = geom.get_editor_property('box_elems')
    assert not geom.get_editor_property('convex_elems')
    assert len(boxes)==len(DATA['collision'])
    for box,(_, *row) in zip(boxes,DATA['collision']):
        values = [*box.get_editor_property('center').to_tuple(),
                  *[box.get_editor_property(k) for k in ('x','y','z')]]
        assert max(abs(x-100*y) for x,y in zip(values,row))<.05, (row,values)
    return dict(mesh=NAME,triangles=counts,boxes=len(boxes),materials=len(slots))


def build(ue):
    """Reuse the station's legacy FBX import settings and the native surface library."""
    lib = ue.EditorAssetLibrary
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    mats = {k:lib.load_asset(p) for k,p in DATA['materials'].items()}
    assert all(mats.values())
    files = [str(HERE/f'{NAME}_L{lod}.fbx') for lod in range(3)]
    assert all(Path(path).is_file() for path in files)
    opt = _set(ue.FbxImportUI(),automated_import_should_detect_type=False,
               import_mesh=True,import_as_skeletal=False,mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH,
               import_materials=False,import_textures=False,import_animations=False)
    _set(opt.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,
         generate_lightmap_u_vs=False,build_nanite=False,
         normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task = _set(ue.AssetImportTask(),filename=files[0],destination_path=DEST,destination_name=NAME,
                automated=True,save=False,replace_existing=True,replace_existing_settings=True,options=opt)
    flag = 'Interchange.FeatureFlags.Import.FBX'
    previous = ue.SystemLibrary.get_console_variable_int_value(flag)
    ue.SystemLibrary.execute_console_command(None,flag+' 0')
    try:
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        imported = task.get_editor_property('imported_object_paths')
        assert imported and all(str(p).split('.')[0]==PATH for p in imported),imported
        mesh = lib.load_asset(PATH)
        assert mesh and _asset(mesh)==PATH
        for lod in (1,2):
            assert editor.import_lod(mesh,lod,files[lod])==lod
    finally:
        ue.SystemLibrary.execute_console_command(None,flag+' '+str(previous))
    for i,key in _slots(mesh):
        mesh.set_material(i,mats[key])
    assert editor.set_lod_screen_sizes(mesh,DATA['screen'])
    boxes = [_set(ue.KBoxElem(),center=ue.Vector(100*x,100*y,100*z),x=100*w,y=100*d,z=100*h)
             for _,x,y,z,w,d,h in DATA['collision']]
    body = mesh.get_editor_property('body_setup')
    geom = body.get_editor_property('agg_geom')
    _set(geom,box_elems=boxes,convex_elems=[],sphere_elems=[],sphyl_elems=[])
    _set(body,agg_geom=geom,collision_trace_flag=ue.CollisionTraceFlag.CTF_USE_SIMPLE_AND_COMPLEX)
    report = _mesh_report(mesh)
    assert lib.save_loaded_asset(mesh,False)
    return report


def _host(ue,world):
    manager = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    host, = [a for a in manager.get_all_level_actors()
             if a.actor_has_tag('Porto05') and a.get_actor_label()==LABEL]
    assert host.get_world()==world and host.actor_has_tag('PortoDistrictFit')
    assert host.actor_has_tag('FozWorld') and isinstance(host,ue.StaticMeshActor)
    assert max(abs(a-b) for a,b in zip(host.get_actor_scale3d().to_tuple(),DATA['scale']))<.0001
    return host


def place(ue):
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    host = _host(ue,world)
    component = host.static_mesh_component
    current = _asset(component.static_mesh)
    assert current in (SOURCE,PATH),current
    if current==SOURCE:
        mesh = ue.EditorAssetLibrary.load_asset(PATH)
        _mesh_report(mesh)
        host.modify()
        component.modify()
        component.set_static_mesh(mesh)
        component.set_collision_profile_name('BlockAll')
    return verify(world)


def verify(world):
    """Same report before surface overrides, after installation and on reload."""
    import unreal as ue
    host = _host(ue,world)
    component = host.static_mesh_component
    report = _mesh_report(component.static_mesh)
    assert component.is_query_collision_enabled()
    assert all(component.get_material(i) for i in range(report['materials']))
    trace = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],ue.DrawDebugTrace.NONE,False)
    transform = host.get_actor_transform()
    def point(p):
        return transform.transform_location(ue.Vector(*(100*a for a in p[:3])))
    for p in [INTERIOR['mission'],*INTERIOR['loot']]:
        target = point(p)
        dz = ue.Vector(0,0,20)
        hit = ue.SystemLibrary.line_trace_single(world,target+dz,target-dz,*trace)
        assert hit and abs(hit.to_tuple()[5].z-target.z)<1.,p
    sweeps = 0
    for route in INTERIOR['routes']:
        # Principal installer also tests the floor and step profile at 13 cm.
        raised = [point(p)+ue.Vector(0,0,110) for p in route]
        for a,b in zip(raised,raised[1:]):
            hit = ue.SystemLibrary.capsule_trace_single(world,a,b,42,96,*trace)
            assert not hit, (LABEL,a,b,hit.to_tuple()[-5:])
            sweeps += 1
    for a,b in [((0,-6.61,1.24),(0,-9.56,1.24)),((-5.1,.85,.58),(-5.1,2.95,.58)),
                ((5.1,.85,.58),(5.1,2.95,.58)),((3.8,7.3,1.2),(3.8,4.5,1.2))]:
        assert ue.SystemLibrary.line_trace_single(world,point(a),point(b),*trace), (a,b)
    return dict(report,sweeps=sweeps,cover=4,contacts=4)

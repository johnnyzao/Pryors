"""Isolated Guindais installer. The caller owns the map save."""
import math
from pathlib import Path
import unreal as u

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'Assets/Environments/Guindais'
DEST='/Game/Pryors/Environments/Guindais'
TAG='Porto15_Guindais'
ACT=u.get_editor_subsystem(u.EditorActorSubsystem)
LIB=u.EditorAssetLibrary
PARTS={'body_mesh':'Cabin','up_mesh':'AxleUp','down_mesh':'AxleDown','bellows_mesh':'Bellows',
       'chassis_mesh':'Chassis','left_mesh':'DoorLeft','right_mesh':'DoorRight'}
MATERIALS={'Steel':'Art/Helicopter/M_Flight_Steel','Frame':'Environments/PortoBridge/M_Bridge_Iron',
           'Granite':'Art/Town/PortoV3/M_PortoGranite','Glass':'Environments/Interiors/M_LiftGlass',
           'Light':'Art/Palette/M_light','Floor':'Environments/PortoBridge/M_Bridge_Walk',
           'White':'Environments/PortoBridge/M_Bridge_White','Rubber':'Art/Helicopter/M_Flight_Rubber'}


def point(x=0,y=0,z=0):
    s,o=18+x,7.65-y
    return u.Vector(100*(110-(s+4*o)/math.sqrt(17)),100*(-274-(4*s-o)/math.sqrt(17)),100*(30.05+z))


def props(obj,**kw):
    for k,v in kw.items():
        obj.set_editor_property(k,v)
    return obj


def asset(name):
    obj=LIB.load_asset(DEST+'/SM_Guindais'+name)
    assert obj,name
    return obj


def build():
    u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
    u.SystemLibrary.execute_console_command(None,'Editor.AsyncStaticMeshCompilation 0')
    mat={key:LIB.load_asset('/Game/Pryors/'+path) for key,path in MATERIALS.items()}
    assert all(mat.values())
    sub=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    for name in ['Line',*PARTS.values()]:
        source=(SRC if name=='Line' else SRC/'Cabin')/('SM_Guindais'+name+'.fbx')
        opts=props(u.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,
                   mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,import_as_skeletal=False,
                   import_materials=False,import_textures=False,import_animations=False)
        props(opts.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,build_nanite=False,
              generate_lightmap_u_vs=False,convert_scene=True,force_front_x_axis=False,
              normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        task=props(u.AssetImportTask(),filename=str(source),destination_path=DEST,options=opts,
                   automated=True,save=False,replace_existing=True,replace_existing_settings=True)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        assert task.imported_object_paths
        mesh=asset(name)
        for i,slot in enumerate(mesh.get_editor_property('static_materials')):
            mesh.set_material(i,mat[str(slot.get_editor_property('material_slot_name'))])
        bounds=mesh.get_bounding_box()
        if name=='Cabin':
            assert abs(bounds.max.x-240)<1 and abs(bounds.max.y-140)<1,bounds
        if name=='DoorLeft':
            assert bounds.max.x<1 and bounds.min.y>120,bounds
        if name=='Line':
            assert bounds.max.x<=2701 and bounds.max.y<416 and bounds.min.y>=-236,bounds
            props(mesh.get_editor_property('body_setup'),collision_trace_flag=u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        lod=props(u.StaticMeshReductionOptions(),auto_compute_lod_screen_size=False,
                  reduction_settings=[props(u.StaticMeshReductionSettings(),percent_triangles=p,screen_size=s)
                                      for p,s in [(1.,1.),(.6,.28),(.32,.1)]])
        assert sub.set_lods(mesh,lod)==3
        assert LIB.save_loaded_asset(mesh,False)
        u.log(f'PORTO15 {name} {bounds} {[mesh.get_num_triangles(i) for i in range(3)]}')


def installed():
    return [a for a in ACT.get_all_level_actors() if a.actor_has_tag(TAG)]


def place():
    old=installed()
    frame=u.Rotator(yaw=math.degrees(math.atan2(-4,-1)))
    line=ACT.spawn_actor_from_object(asset('Line'),point(),frame)
    assert line
    line.static_mesh_component.set_collision_profile_name('BlockAll')
    line.set_actor_label('Guindais_Line')
    props(line,tags=[u.Name(TAG)])
    cars=ACT.spawn_actor_from_class(u.PryorsFunicular,point(),frame)
    assert cars
    props(cars,tags=[u.Name(TAG)],**{key:asset(value) for key,value in PARTS.items()})
    cars.set_actor_label('Guindais_Funicular')
    if old: assert ACT.destroy_actors(old)
    ACT.select_nothing()


def verify(world):
    actors=installed()
    assert len(actors)==2
    cars,=[a for a in actors if isinstance(a,u.PryorsFunicular)]
    line,=[a for a in actors if isinstance(a,u.StaticMeshActor)]
    assert line.static_mesh_component.static_mesh==asset('Line')
    assert all(cars.get_editor_property(k)==asset(v) for k,v in PARTS.items())
    assert len(cars.get_components_by_class(u.BoxComponent))==24
    assert all(c.static_mesh for c in cars.get_components_by_class(u.StaticMeshComponent))
    for x,z in [(0,0),(24,6)]:
        for y in (1.85,2.4,3.35):
            hit=u.SystemLibrary.line_trace_single(world,point(x,y,z+1),point(x,y,z-.3),
                u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[cars],u.DrawDebugTrace.NONE,True)
            assert hit and abs(hit.to_tuple()[4].z-point(x,y,z).z)<3,(x,y,hit)
    u.log('PORTO15 RELOAD PASS')

"""Guindais curtain and towers. Call install() after terrain. Caller owns the save."""
from pathlib import Path
import math
import unreal as u

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'Assets/Maps/PortoGaia/GuindaisWall'
DEST = '/Game/Pryors/Art/PortoGaia/GuindaisWall'
MESH = DEST+'/SM_GuindaisWall'
ACT = u.get_editor_subsystem(u.EditorActorSubsystem)
LIB = u.EditorAssetLibrary
TAG = 'Porto16_Guindais'
YAW = math.degrees(math.atan2(-78,110))


def point(x,y,z):
    a,b = x+40,y-6.5
    r = math.hypot(110,78)
    return u.Vector(100*(99+(110*a+78*b)/r),100*(-318+(110*b-78*a)/r),100*(37.5+z))


def props(obj, **values):
    for key,value in values.items():
        obj.set_editor_property(key,value)
    return obj


def ashlar():
    # Reuse the V3 projection, DirectX normal, ORM and VTD grain. Replace only
    # the colour calculation with irregular courses and joint-driven damp.
    path = DEST+'/M_GuindaisAshlar'
    mat = (LIB.load_asset(path) if LIB.does_asset_exist(path) else
           LIB.duplicate_asset('/Game/Pryors/Art/Town/PortoV3/M_PortoGranite',path))
    expr = u.MaterialEditingLibrary.get_material_property_input_node(mat,u.MaterialProperty.MP_BASE_COLOR)
    assert isinstance(expr,u.MaterialExpressionCustom)
    expr.set_editor_property('code',(SOURCE/'Ashlar.ush').read_text(encoding='utf8'))
    u.MaterialEditingLibrary.recompile_material(mat)
    assert LIB.save_loaded_asset(mat,False)
    return mat


def build():
    sub = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    if not sub and u.get_editor_subsystem(u.AssetEditorSubsystem):
        sub = u.get_default_object(u.StaticMeshEditorSubsystem)
    assert sub, 'Use -ExecutePythonScript with editor services enabled'
    materials = {'ashlar':ashlar(),'coping':LIB.load_asset('/Game/Pryors/Environments/PortoBridge/M_Bridge_Granite')}
    assert all(materials.values())
    u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
    opts = props(u.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,
                 mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,import_as_skeletal=False,
                 import_materials=False,import_textures=False,import_animations=False)
    props(opts.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,
          build_nanite=False,generate_lightmap_u_vs=False,convert_scene=True,force_front_x_axis=False,
          normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task = props(u.AssetImportTask(),filename=str(SOURCE/'SM_GuindaisWall.fbx'),destination_path=DEST,
                 options=opts,automated=True,save=False,replace_existing=True,replace_existing_settings=True)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert task.imported_object_paths
    mesh = LIB.load_asset(MESH)
    slots = mesh.get_editor_property('static_materials')
    assert len(slots)==2
    for i,slot in enumerate(slots):
        mesh.set_material(i,materials[str(slot.get_editor_property('material_slot_name')).lower()])
    box = mesh.get_bounding_box()
    assert abs(box.max.x-1294)<1 and abs(box.max.y-194)<1,box
    lods = props(u.StaticMeshReductionOptions(),auto_compute_lod_screen_size=False,
                 reduction_settings=[props(u.StaticMeshReductionSettings(),percent_triangles=p,screen_size=s)
                                     for p,s in [(1.,1.),(.49,.54),(.24,.23)]])
    assert sub.set_lods(mesh,lods)==3
    props(mesh.get_editor_property('body_setup'),collision_trace_flag=u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert LIB.save_loaded_asset(mesh,False)
    u.log(f'PORTO16 IMPORT PASS {box} triangles={[mesh.get_num_triangles(i) for i in range(3)]}')
    return mesh


def install():
    mesh = LIB.load_asset(MESH)
    assert mesh
    old = [a for a in ACT.get_all_level_actors() if a.actor_has_tag(TAG)]
    assert all(isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh==mesh for a in old)
    wall = ACT.spawn_actor_from_object(mesh,point(0,0,0),u.Rotator(yaw=YAW))
    assert wall
    wall.set_actor_label('Guindais_Wall')
    wall.set_editor_property('tags',[u.Name(TAG)])
    wall.static_mesh_component.set_collision_profile_name('BlockAll')
    if old:
        assert ACT.destroy_actors(old)
    ACT.select_nothing()
    return wall


place = install

"""Install Porto 25 after the coast, or inspect a separate test level."""
import math
import os
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[1]
SRC = '/Game/Pryors/Maps/PortoGaia'
DEST = '/Game/Pryors/Maps/Porto25/PortoGaia'
ART = '/Game/Pryors/Environments/Felgueiras'
ANGLE = -450/700
C, S = math.cos(ANGLE), math.sin(ANGLE)
editor = u.EditorLoadingAndSavingUtils
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
lib = u.EditorAssetLibrary


def point(r, y=0, z=0):
    return u.Vector(100*(C*r-S*y), 100*(S*r+C*y), 100*z)


def trace(world, start, end, complex=False):
    return u.SystemLibrary.line_trace_single(world, start, end,
        u.TraceTypeQuery.ECC_VISIBILITY, complex, [], u.DrawDebugTrace.NONE, False)


def survey(world):
    for r in range(774, 869, 2):
        results = []
        for y in (-3,0,3):
            hit = trace(world, point(r,y,50), point(r,y,-20), True)
            results.append(round(hit.to_tuple()[4].z/100,3) if hit else None)
        u.log(f'PORTO25 survey {r} {results}')
    for a in actors.get_all_level_actors():
        if any(s in a.get_actor_label().lower() for s in ('ocean','water','bound','sea ', 'limit')):
            u.log(f'PORTO25 actor {a.get_actor_label()} {a.get_actor_bounds(False)}')


def props(obj, **kw):
    for key, value in kw.items():
        obj.set_editor_property(key, value)
    return obj


def build():
    u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
    options = props(u.FbxImportUI(), automated_import_should_detect_type=False,
                    mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,
                    import_materials=False, import_textures=False, import_as_skeletal=False,
                    import_animations=False)
    props(options.get_editor_property('static_mesh_import_data'), combine_meshes=True,
          auto_generate_collision=False, generate_lightmap_u_vs=False, build_nanite=False,
          convert_scene=True, force_front_x_axis=False, one_convex_hull_per_ucx=True,
          normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    source = ROOT/'Assets/Maps/PortoGaia/Felgueiras/SM_Felgueiras.fbx'
    task = props(u.AssetImportTask(), filename=str(source), destination_path=ART,
                 automated=True, save=False, replace_existing=True,
                 replace_existing_settings=True, options=options)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh = lib.load_asset(ART+'/SM_Felgueiras')
    assert mesh, task.imported_object_paths
    bounds = mesh.get_bounding_box()
    meshes = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    hulls = mesh.get_editor_property('body_setup').get_editor_property('agg_geom').get_editor_property('convex_elems')
    u.log(f'PORTO25 bounds {bounds.min} {bounds.max} hulls {len(hulls)}')
    assert abs(bounds.max.x-5800)<10 and abs(bounds.min.x+2200)<10
    assert len(hulls)>=39
    bridge = 'Environments/PortoBridge/M_Bridge_'
    palette = dict(Granite=bridge+'Granite', GraniteDark='Art/Town/MI_Town_Stone_garage',
                   Paving='Art/Town/PortoV3/M_PortoGranite', Mortar=bridge+'Iron',
                   Red='Equipment/MI_Equip_red', Iron=bridge+'Iron',
                   White='Environments/Pharmacy/MI_Pharmacy_render',
                   Glass='Environments/Interiors/M_ShopGlass')
    for i, slot in enumerate(mesh.get_editor_property('static_materials')):
        name = str(slot.get_editor_property('material_slot_name')).split('.')[0]
        mat = lib.load_asset('/Game/Pryors/'+palette[name])
        assert mat, name
        mesh.set_material(i, mat)
    lods = props(u.StaticMeshReductionOptions(), auto_compute_lod_screen_size=False,
        reduction_settings=[props(u.StaticMeshReductionSettings(), percent_triangles=p, screen_size=s)
                            for p,s in [(1.,1.),(.48,.68),(.18,.32),(.072,.14)]])
    assert meshes.set_lods(mesh,lods)==4
    assert lib.save_loaded_asset(mesh,False)
    u.log(f'PORTO25 LOD {[mesh.get_num_triangles(i) for i in range(4)]}')


def install():
    """Apply in memory only. The central coordinator owns the shared map save."""
    mesh = lib.load_asset(ART+'/SM_Felgueiras')
    assert mesh
    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag('Porto25')]
    assert all(isinstance(item,u.StaticMeshActor) and item.static_mesh_component.static_mesh==mesh
               for item in old), 'Unexpected owner of Porto25'
    a = actors.spawn_actor_from_class(u.StaticMeshActor, point(806,0,2.2), u.Rotator(yaw=math.degrees(ANGLE)))
    assert a
    a.set_actor_label('Porto25 Felgueiras')
    props(a,tags=[u.Name('Porto25')])
    comp = a.static_mesh_component
    comp.set_static_mesh(mesh)
    comp.set_collision_profile_name('BlockAll')
    comp.set_mobility(u.ComponentMobility.STATIC)
    for previous in old:
        assert actors.destroy_actor(previous)
    return a


def verify(world):
    assert len([a for a in actors.get_all_level_actors() if a.actor_has_tag('Porto25')])==1
    for r in range(783,852):
        z = 2.2 + min(0,r-806)*.89/22
        hit = trace(world,point(r,0,z+.75),point(r,0,z-.5))
        assert hit, r
        floor = hit.to_tuple()[4].z/100
        u.log(f'PORTO25 floor {r} {floor:.3f}')
        assert abs(floor-z)<(.5 if r<786 else .13), (r,floor,z)
    for r,y,end,side in [(786,0,806,0),(806,0,850,0),(850,0,854,-3.15),(854,-3.15,860,-3.15),
                         (850,0,854,3.15),(854,3.15,860,3.15)]:
        hit = u.SystemLibrary.capsule_trace_single(world,point(r,y,3.32+min(0,r-806)*.89/22),
            point(end,side,3.32),42,96,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,False)
        assert not hit, (r,hit.to_tuple())
    for y in (-4,4):
        assert trace(world,point(831,0,2.85),point(831,y,2.85)), y
    assert trace(world,point(850,0,3.3),point(859,0,3.3))
    u.log('PORTO25 routes and barriers PASS')


if __name__ == '__main__':
    u.SystemLibrary.execute_console_command(None,'Editor.AsyncStaticMeshCompilation 0')
    ground = lib.load_asset('/Game/Pryors/Art/PortoGaia/River/SM_RiverGround0')
    assert ground and ground.get_num_triangles(0)>0
    mode = os.environ.get('PORTO25_MODE','survey')
    if mode=='survey':
        survey(editor.load_map(SRC))
    elif mode=='stage':
        build()
        world = editor.load_map(SRC)
        assert world and editor.save_map(world,DEST)
        world = editor.load_map(DEST)
        assert world and world.get_path_name().startswith(DEST+'.')
        install()
        install()
        actors.select_nothing()
        assert editor.save_map(world,DEST)
        world = editor.load_map(DEST)
        survey(world)
        verify(world)
    elif mode=='verify':
        verify(editor.load_map(DEST))

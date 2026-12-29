"""Install Porto 20 after the river. Only the central builder saves PortoGaia."""
from pathlib import Path
from math import atan2, cos, degrees, hypot, pi, sin
import unreal as u

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'Assets/Environments/Infante/Infante.fbx'
DEST = '/Game/Pryors/Environments/Infante'
MESH = DEST + '/SM_Infante'
LEVEL = '/Game/Pryors/Maps/PortoGaia'
TRIAL = '/Game/Pryors/Maps/Porto20High/PortoGaia'
TAG = 'Porto20'
FINISH = {s: '/Game/Pryors/Environments/PortoBridge/M_Bridge_' + s
          for s in ('Road', 'Walk', 'Granite', 'Iron', 'White')}
FINISH['Concrete'] = '/Game/Pryors/Environments/Studies/KnollPolyHaven/M_Knoll_Concrete_PH'
lib = u.EditorAssetLibrary
actors = u.get_editor_subsystem(u.EditorActorSubsystem) or u.EditorLevelLibrary


def props(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def import_mesh(low=False):
    source = SOURCE.with_name('InfanteLow.fbx') if low else SOURCE
    target = MESH + ('Low' if low else '')
    assert source.is_file(), source
    u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
    options = props(u.FbxImportUI(), automated_import_should_detect_type=False,
                    mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,
                    import_mesh=True, import_as_skeletal=False, import_materials=False,
                    import_textures=False, import_animations=False)
    props(options.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False,
          one_convex_hull_per_ucx=True, build_nanite=False, generate_lightmap_u_vs=False,
          convert_scene=True, convert_scene_unit=True, force_front_x_axis=False,
          normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task = props(u.AssetImportTask(), filename=str(source), destination_path=DEST,
                 destination_name=target.split('/')[-1], automated=True, save=False, options=options,
                 replace_existing=True, replace_existing_settings=True)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert task.imported_object_paths, SOURCE
    mesh = lib.load_asset(task.imported_object_paths[0])
    assert mesh.get_path_name().split('.')[0] == target, mesh
    editor = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    if editor:
        for level in (1, 2):
            lod = source.with_name(f'{source.stem}_LOD{level}.fbx')
            assert editor.import_lod(mesh, level, str(lod)) == level
        assert editor.set_lod_screen_sizes(mesh, [1., .68, .32])
    counts = [mesh.get_num_triangles(i) for i in range(3 if editor else 1)]
    hulls = mesh.get_editor_property('body_setup').get_editor_property('agg_geom').get_editor_property('convex_elems')
    u.log(f'PORTO20 triangles={counts} hulls={len(hulls)}')
    assert len(hulls) >= 5 and counts[0] > 0
    if editor:
        assert counts[0] > counts[1] > counts[2] > 0
    slots = [str(s.get_editor_property('material_slot_name')) for s in mesh.get_editor_property('static_materials')]
    u.log(f'PORTO20 slots={slots} bounds={mesh.get_bounding_box()}')
    assert set(slots) == set(FINISH), slots
    for index, slot in enumerate(slots):
        mat = lib.load_asset(FINISH[slot])
        assert mat, slot
        mesh.set_material(index, mat)
    bounds = mesh.get_bounding_box()
    assert abs(max(bounds.max.y, bounds.max.x)-14813) < 3, bounds
    assert abs(min(bounds.min.y, bounds.min.x)+14813) < 3, bounds
    assert 970 <= min(bounds.max.x, bounds.max.y) <= 1200, bounds
    if not editor:
        u.log('PORTO20 FBX preflight only. Use -ExecutePythonScript for LODs and placement.')
        return False
    assert lib.save_loaded_asset(mesh, False)
    u.log(f'PORTO20 imported triangles={mesh.get_num_triangles(0)}')
    return True


def install(low=True):
    world = (u.get_editor_subsystem(u.UnrealEditorSubsystem) or u.EditorLevelLibrary).get_editor_world()
    assert world.get_name() == 'PortoGaia', world
    mesh, block, concrete = map(lib.load_asset, (MESH + ('Low' if low else ''), '/Engine/BasicShapes/Cube', FINISH['Concrete']))
    assert mesh and block and concrete
    for actor in actors.get_all_level_actors():
        if actor.actor_has_tag(TAG):
            assert actors.destroy_actor(actor)

    def add(name, model, y, z):
        actor = actors.spawn_actor_from_class(u.StaticMeshActor, u.Vector(40000, y, z), u.Rotator())
        actor.set_actor_label(TAG + '_' + name)
        props(actor, tags=[u.Name(TAG)])
        component = actor.static_mesh_component
        component.set_static_mesh(model)
        component.set_collision_profile_name('BlockAll')
        return actor

    bridge = add('Infante', mesh, 0, 400 if low else 4500)
    if mesh.get_bounding_box().max.x > 12000:
        bridge.set_actor_rotation(u.Rotator(yaw=90), False)
    if low:
        asphalt = lib.load_asset('/Game/Pryors/Environments/Ground/M_Ground_Road')
        walk_mat, kerb, paint = (lib.load_asset(FINISH[key]) for key in ('Walk', 'Granite', 'White'))
        assert asphalt and walk_mat and kerb and paint
        for side, label in ((-1, 'North'), (1, 'South')):
            def slab(name, x, width, y0, y1, z0, z1, material, depth=30):
                angle = atan2(z1-z0, y1-y0)
                shape = add(label + name, block, side*(y0+y1)/2, (z0+z1-depth)/2)
                shape.set_actor_scale3d(u.Vector(width/100, hypot(y1-y0,z1-z0)/100, depth/100))
                shape.set_actor_rotation(u.Rotator(roll=-side*degrees(angle)), False)
                shape.set_actor_location(u.Vector(40000+x, side*(y0+y1)/2, (z0+z1-depth)/2), False, False)
                shape.static_mesh_component.set_material(0, material)
                return shape

            # Cover the original 9 cm curb without changing the continuous river mesh.
            for name, y0, y1, z0, z1 in (('Entry', 14813, 15500, 400, 411),
                                         ('Apron', 15500, 15780, 411, 411),
                                         ('Exit', 15780, 16100, 411, 400)):
                slab(name, 0, 1400, y0, y1, z0, z1, asphalt)
            for i in range(6):
                mark = slab(f'Yield{i}', -side*(60+112*i), 74, 15514, 15552, 412, 412, paint, 1.5)
                mark.static_mesh_component.set_collision_profile_name('NoCollision')
            for edge in (-1, 1):
                end = 'West' if edge < 0 else 'East'
                for part, x, width, material in (('Walk', 861, 278, walk_mat), ('Kerb', 711, 22, kerb)):
                    slab(end+part, edge*x, width, 14813, 15270, 415, 415, material)
                    slab(end+part+'Drop', edge*x, width, 15270, 15490, 415, 400, material)
        return bridge
    # Keep both ends closed until the upper streets have been connected.
    for side, label in ((-1, 'North'), (1, 'South')):
        stop = add(label + 'Stop', block, side * 14760, 4565)
        stop.set_actor_scale3d(u.Vector(19.6, .56, 1.30))
        stop.static_mesh_component.set_material(0, concrete)
    return bridge



def verify(world=None):
    """Check the loaded connected span without importing, modifying or saving the world."""
    if world is None:
        world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    group = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    assert len(group) == 35, group
    query = u.TraceTypeQuery.ECC_VISIBILITY
    draw = u.DrawDebugTrace.NONE
    system = u.SystemLibrary


    def line(a, end):
        return system.line_trace_single(world, u.Vector(*a), u.Vector(*end), query, False, [], draw, True)


    def sweep(a, end, size):
        return system.box_trace_single(world, u.Vector(*a), u.Vector(*end), u.Vector(*size),
                                       u.Rotator(), query, False, [], draw, True)


    def height(y):
        return 400 + 700 * max(0, 1-(y/14813)**2)**2


    for offset in (-835, -525, -175, 175, 525, 835):
        x = 40000 + offset
        walk = abs(offset) > 700
        last = None
        for y in range(-17000, 17001, 100):
            z = height(y)
            allowance = 25 if abs(y) >= 14800 else 3
            floor = z + (15 if walk and abs(y) < 14800 else 0)
            assert line((x, y, floor+allowance), (x, y, floor-allowance)), (x, y, floor)
            point = (x, y, z+130)
            if last:
                if walk:
                    hit = system.capsule_trace_single(world, u.Vector(*last), u.Vector(*point),
                          42, 100, query, False, [], draw, True)
                else:
                    hit = sweep(last, point, (110, 250, 105))
                assert not hit, (point, hit)
            last = point
        u.log(f'PORTO20 route clear x={x}')
    for side in (-1, 1):
        for y in range(-14500, 14501, 500):
            z = height(y)+90
            assert line((40000+side*900, y, z), (40000+side*1050, y, z)), (side, y)
        assert not sweep((38500, side*16973, 610), (41500, side*16973, 610), (100, 105, 195)), side
        # Check the turning radius of a 5 m car through both turns at each junction.
        for turn in (-1, 1):
            last = None
            for step in range(19):
                angle = step*pi/36
                point = (40000+turn*1000*(1-cos(angle)), side*(15973+1000*sin(angle)), 536)
                if last:
                    hit = system.box_trace_single(world, u.Vector(*last), u.Vector(*point),
                          u.Vector(125, 250, 105), u.Rotator(yaw=-side*turn*(step-.5)*5),
                          query, False, [], draw, True)
                    assert not hit, (point, hit)
                last = point
    assert not sweep((37000, 0, 325), (43000, 0, 325), (350, 3500, 300))
    u.log('PORTO20 LOW PASS 2046 floor samples, four lanes, two walks, guards, quays and river')
    return True

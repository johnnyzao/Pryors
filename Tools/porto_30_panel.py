"""Fit the panel to the Porto 13 marker. Standalone use only saves the trial map."""
import unreal as u

PANEL = '/Game/Pryors/Art/PortoGaia/CarmoPanel/SM_CarmoPanel'
TRIAL = '/Game/Pryors/Maps/PortoGaia_Carmo30'
TAG = 'Porto30'
actors = u.get_editor_subsystem(u.EditorActorSubsystem)


def spawn(label, mesh, location, rotation, solid=False):
    actor = actors.spawn_actor_from_class(u.StaticMeshActor, location, rotation)
    actor.set_actor_label(label)
    actor.set_editor_property('tags', [u.Name(TAG)])
    component = actor.static_mesh_component
    component.set_static_mesh(mesh)
    component.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
    return actor


def install(trial=False):
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    existing = actors.get_all_level_actors()
    if trial:
        assert world.get_name() == 'PortoGaia_Carmo30'
        pivot = u.Vector(-31384.9, -58517.6, 4590)
        rotation = u.Rotator(yaw=-1.8634)
    else:
        markers = [a for a in existing if a.get_actor_label() == 'Porto13_CarmoPanel']
        assert len(markers) == 1, 'Expected one installed church anchor'
        pivot = markers[0].get_actor_location()
        rotation = markers[0].get_actor_rotation()
        assert (pivot - u.Vector(-31387.2, -58587.6, 4590)).length() < 150
    mesh = u.EditorAssetLibrary.load_asset(PANEL)
    assert mesh
    for actor in existing:
        if actor.actor_has_tag(TAG):
            assert actors.destroy_actor(actor)
    if trial:
        cube = u.EditorAssetLibrary.load_asset('/Engine/BasicShapes/Cube')
        granite = u.EditorAssetLibrary.load_asset('/Game/Pryors/Art/Town/PortoV3/M_PortoGranite')
        assert cube and granite
        backing = spawn('Porto30_TrialSupport', cube, pivot + u.Vector(-1.14, -34.98, 335),
                        rotation, True)
        backing.set_actor_scale3d(u.Vector(15.3, .7, 9.1))
        backing.static_mesh_component.set_material(0, granite)
    panel = spawn('Porto30_CarmoPanel', mesh, pivot, rotation)
    u.log(f'PORTO30 FIT {panel.get_actor_bounds(False)} trial={trial}')
    return panel


def verify(level, trial=False):
    """Read-only check after the central installer reopens the combined map."""
    existing = actors.get_all_level_actors()
    group = [a for a in existing if a.actor_has_tag(TAG)]
    assert len(group) == (2 if trial else 1)
    panel = next(a for a in group if a.get_actor_label() == 'Porto30_CarmoPanel')
    assert panel.static_mesh_component.static_mesh == u.EditorAssetLibrary.load_asset(PANEL)
    if not trial:
        anchors = [a for a in existing if a.get_actor_label() == 'Porto13_CarmoPanel']
        assert len(anchors) == 1
        anchor = anchors[0]
        assert (panel.get_actor_location() - anchor.get_actor_location()).length() < .1
        assert (panel.get_actor_right_vector() - anchor.get_actor_right_vector()).length() < .001
    assert panel.static_mesh_component.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
    base = panel.get_actor_location()
    normal = panel.get_actor_right_vector()
    along = panel.get_actor_forward_vector()
    center = base + u.Vector(0, 0, 15)
    for distance in (65, 135, 205):
        middle = center + normal * distance
        hit = u.SystemLibrary.capsule_trace_single(level, middle - along * 850,
            middle + along * 850, 40, 90, u.TraceTypeQuery.TRACE_TYPE_QUERY1,
            False, [], u.DrawDebugTrace.NONE, True)
        assert not hit, f'Blocked lane at {distance} cm: {hit}'
    hit = u.SystemLibrary.line_trace_single(level, center + normal * 150, center - normal * 50,
        u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], u.DrawDebugTrace.NONE, True)
    assert hit, 'Missing support collision'
    u.log('PORTO30 CLEARANCE PASS three 17 m sweeps, solid backing')


if __name__ == '__main__':
    editor = u.EditorLoadingAndSavingUtils
    level = editor.load_map('/Game/Pryors/Maps/PortoGaia')
    assert level and editor.save_map(level, TRIAL)
    level = editor.load_map(TRIAL)
    install(trial=True)
    assert editor.save_map(level, TRIAL)
    verify(editor.load_map(TRIAL), trial=True)
    u.log('PORTO30 TRIAL PASS')

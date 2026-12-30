"""Install Porto's six street buyers on the loaded map. No build or save.

East, south, height in metres. The pivot sits below the middle of the sill.
The actor faces along the street. Its service side points to local -Y.
"""
from collections import Counter
import math

TAG = 'PortoSelling'
WINDOW = 'PortoSaleWindow'
CARGO = 'PortoSaleCargo'
TRUCK = '/Game/Pryors/Equipment/TradeTruck/SM_TradeTruck'
TABLE = '/Game/Pryors/Equipment/Cash/SM_CashTable'

# Key, category, street, ground pivot, nose yaw, distance from street edge.
SITES = (
    ('NorthWest', WINDOW, 'Rua das Taipas', -397.1463, -650.6700, 45., 85.32575, 8),
    ('NorthEast', WINDOW, 'Rua de Sá da Bandeira', 290.1842, -623.9035, 45., 104.84545, 8),
    ('NorthCargo', CARGO, 'Rua dos Clérigos', 204.8982, -561.2469, 45., 23.24727, 8),
    ('SouthWest', WINDOW, 'Rua de Luís de Camões', -357.9753, 560.2137, 45., -15.44245, 8),
    ('SouthEast', WINDOW, 'Rua de Guilherme Gomes Fernandes', 480.2336, 608.2369, 45., -110.3015, 8),
    ('SouthCargo', CARGO, 'Avenida da República', 6.1359, 494.1116, 45., 68.07444, 8),
)


def point(site, forward=0., across=0., height=0.):
    x, y, z, angle = site[3:7]
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return (x + forward*c - across*s, y + forward*s + across*c, z + height)


def chart():
    """Use the counter, never the nearby shop, mission or wharf, for a pin."""
    return [dict(key=site[0], kind='cargo' if site[1] == CARGO else 'inventory',
                 street=site[2], x=site[3], y=site[4], z=site[5], yaw=site[6])
            for site in SITES]


def exclusions():
    """Truck, tables, two routes, and a pedestrian lane to the kerb."""
    return [[point(site, a, b)[:2] for a, b in
             ((-4.45, -site[7]), (4.35, -site[7]), (4.35, 3.55), (-4.45, 3.55))]
            for site in SITES]


def parts(site):
    # The two tables use the TestZone offsets, transformed into the truck frame.
    yield site[1], TRUCK, point(site), site[6]
    yield 'PortoSaleTableA', TABLE, point(site, -2.06, -.85), site[6]
    yield 'PortoSaleTableB', TABLE, point(site, -3.14, -1.93), site[6]-90.


def paths(site):
    """Two independent approaches and the walk from the window to the payment."""
    yield [(2.4, -site[7]), (2.4, -1.8), (0., -1.45)]
    yield [(-.60, -site[7]), (-.60, -1.9), (0., -1.45)]
    yield [(0., -1.45), (-.95, -2.35), (-2.06, -2.35)]
    yield [(-2.06, -2.35), (-2.12, -3.27), (-3.14, -3.27)]


def _scene(ue, world):
    if not world.get_name().endswith('PortoGaia'):
        raise RuntimeError('PortoSelling needs the loaded PortoGaia map')
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    return actors, [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]


def _check_routes(ue, world, ignore):
    trace = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, ignore, ue.DrawDebugTrace.NONE, False)
    system = ue.SystemLibrary
    segments = 0
    for site in SITES:
        for route in paths(site):
            previous = None
            for a, b in route:
                x, y, z = (n*100 for n in point(site, a, b))
                hit = system.line_trace_single(world, ue.Vector(x, y, z+60), ue.Vector(x, y, z-55), *trace)
                if not hit or abs(hit.to_tuple()[5].z - z) > 22:
                    raise RuntimeError(f'{site[0]} unexpected ground at {a}, {b}')
                at = ue.Vector(x, y, hit.to_tuple()[5].z+112)
                if previous is not None:
                    if system.capsule_trace_single(world, previous, at, 42, 94, *trace):
                        raise RuntimeError(f'{site[0]} blocked approach at {a}, {b}')
                    segments += 1
                previous = at
    return segments


def place(ue):
    """Replace only this module's tagged pieces. The coordinator saves the level."""
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    actors, previous = _scene(ue, world)
    meshes = {path: ue.load_asset(path) for path in (TRUCK, TABLE)}
    if not all(meshes.values()):
        raise RuntimeError('Missing the TestZone trade truck or payment table')
    _check_routes(ue, world, previous)
    trace = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, previous, ue.DrawDebugTrace.NONE, False)
    for site in SITES:
        for a, b in ((-2.6, .4), (-2.6, 2.25), (2.35, .4), (2.35, 2.25),
                     (0., 1.3), (-2.06, -.85), (-3.14, -1.93)):
            x, y, z = (n*100 for n in point(site, a, b))
            hit = ue.SystemLibrary.line_trace_single(world, ue.Vector(x, y, z+300),
                                                      ue.Vector(x, y, z-50), *trace)
            if not hit or abs(hit.to_tuple()[5].z - z) > 3:
                raise RuntimeError(f'{site[0]} obstacle or uneven support at {a}, {b}')
    new = []
    try:
        for site in SITES:
            for role, path, position, yaw in parts(site):
                actor = actors.spawn_actor_from_class(ue.StaticMeshActor,
                              ue.Vector(*(100*n for n in position)), ue.Rotator(yaw=yaw))
                if not actor:
                    raise RuntimeError(f'Could not spawn {role} at {site[0]}')
                new.append(actor)
                actor.set_actor_label(f'{role} {site[0]}')
                actor.set_editor_property('tags', ['FozWorld', TAG, role, TAG+site[0]])
                component = actor.static_mesh_component
                component.set_static_mesh(meshes[path])
                component.set_collision_profile_name('BlockAll')
                component.set_collision_enabled(ue.CollisionEnabled.QUERY_AND_PHYSICS)
                actor.set_actor_enable_collision(True)
        _check_routes(ue, world, previous)
    except Exception:
        for actor in new:
            actors.destroy_actor(actor)
        raise
    for actor in previous:
        actors.destroy_actor(actor)
    return verify(world)


def verify(world):
    """Check all eighteen pieces and routes again after a level reload."""
    import unreal as ue
    _, owned = _scene(ue, world)
    assert len(owned) == 3*len(SITES), len(owned)
    counts = Counter()
    for site in SITES:
        for role, path, position, yaw in parts(site):
            actor, = [a for a in owned if a.actor_has_tag(role) and a.actor_has_tag(TAG+site[0])]
            component = actor.static_mesh_component
            assert component.get_editor_property('static_mesh').get_path_name().split('.')[0] == path
            assert component.is_query_collision_enabled()
            loc = actor.get_actor_location()
            assert math.dist((loc.x, loc.y, loc.z), [100*n for n in position]) < .2
            assert abs((actor.get_actor_rotation().yaw-yaw+180)%360-180) < .02
            counts[role] += 1
    assert (counts[WINDOW], counts[CARGO]) == (4, 2)
    result = dict(inventory=counts[WINDOW], cargo=counts[CARGO], tables=len(owned)-6,
                  sweeps=_check_routes(ue, world, []))
    ue.log(f'PORTO_SELLING {result}')
    return result

"""Two planted approaches beyond the stadium promenade. No level saves."""
from collections import defaultdict
import math

import apron


TAG = 'PortoForecourt'
# Local metres, direction along the seating, outward side, terrain survey height.
# The southern row follows the contour so all feet can remain on the pavement.
COURTS = ((13.5, -47., 22., -1, 45.), (25.5, 39.5, -58., 1, 44.23))
FEET = {'Bench': (.62, 1.80), 'PortoCorujeira': (.49, 2.48),
        'PortoCathedral': (.26, .26), 'LitterBin': (.48, .48)}


def shift(x, y, angle, u, v):
    a = math.radians(angle)
    return x + u*math.cos(a) - v*math.sin(a), y + u*math.sin(a) + v*math.cos(a)


def layout(ground):
    """Return world transforms and the walking and cover probes, all in metres."""
    parts, routes, probes = [], [], []
    for x, y, angle, sign, hint in COURTS:
        yaw = apron.YAW+angle

        def point(u, v):
            return apron.world(*shift(x, y, angle, u, sign*v))

        def footing(u, v, rotation, width, depth):
            pos = point(u, v)
            samples = [ground(*shift(*pos, rotation, i*width, j*depth), hint)
                       for i, j in ((-.5, -.5), (-.5, .5), (.5, -.5), (.5, .5), (0, 0))]
            return min(samples), max(samples)

        def prop(key, u, v, turn):
            rotation = yaw+turn
            low, high = footing(u, v, rotation, *FEET[key])
            assert high-low < .036, (key, low, high)
            pos = point(u, v)
            parts.append((key, *pos, low-.005, rotation, 1., 1., 1.))
            probes.append((key, *pos, low+.32, rotation, .46))

        def bed(u, v, length, depth, rise, tree):
            low, high = footing(u, v, yaw, length, depth)
            assert high-low < .20
            base, head, edge = low-.13, high+rise, .22
            soil = head-.09
            parts.append(('Soil', *point(u, v), (base+soil)/2, yaw,
                          length-2*edge, depth-2*edge, soil-base))
            for side in (-1, 1):
                # The four returns meet at their ends. The cap rests on the wall.
                for du, dv, w, d, along in (
                    (0., side*(depth-edge)/2, length, edge, 90.),
                    (side*(length-edge)/2, 0., edge, depth-2*edge, 0.),
                ):
                    at = point(u+du, v+dv)
                    parts.append(('Wall', *at, (base+head)/2, yaw, w, d, head-base))
                    cap = (w+.06, d+.06) if along else (w+.06, d-.06)
                    parts.append(('Coping', *at, head+.04, yaw, *cap, .08))
                    probes.append(('Wall', *at, head-.12, yaw+along, .27))
            if tree:
                parts.append(('Olive', *point(u-.43, v), soil-.024, yaw+32*sign, 1., 1., 1.))
            else:
                parts.append(('Rosemary', *point(u-.66, v+.07), soil-.02, yaw-14, .63, .63, .63))
            scale = .58 if tree else .67
            parts.append(('Rosemary', *point(u+.71, v-.10), soil-.02, yaw+17, scale, scale, scale))

        if sign < 0:
            bed(-3.62, .34, 3.80, 1.90, 1.08, True)
            bed(3.43, -.22, 3.34, 1.84, .75, False)
            prop('Bench', -3.48, -1.30, 90)
            prop('LitterBin', -5.10, -1.31, 90)
            prop('PortoCorujeira', 3.43, -1.70, 90)
            prop('PortoCathedral', 5.86, -.24, 90)
        else:
            bed(-3.12, .48, 2.96, 1.86, .77, False)
            bed(3.32, .19, 3.28, 1.96, 1.03, True)
            prop('PortoCorujeira', -5.25, .48, 180)
            prop('LitterBin', -5.23, -1.31, 180)
            prop('PortoCathedral', -3.40, -1.12, -90)
            prop('Bench', 5.64, .16, 0)

        # A continuous approach from the ramp and two flanking routes.
        for start, end in (((0., -7.), (0., 3.)),
                           ((-6.9, -3.10), (6.9, -3.10)),
                           ((-6.9, 2.90), (6.9, 2.90))):
            route = []
            count = math.ceil(math.dist(start, end))
            for j in range(count+1):
                pos = point(*(a + (b-a)*j/count for a, b in zip(start, end)))
                route.append((*pos, ground(*pos, hint)))
            routes.append(route)
    return parts, routes, probes


def _read(ue, world, ignore):
    import install_links as links

    def ground(x, y, z):
        hits = ue.SystemLibrary.line_trace_single(
            world, ue.Vector(x*100, y*100, z*100+140), ue.Vector(x*100, y*100, z*100-110),
            links.TRACE[0], False, ignore, links.TRACE[3], False)
        assert hits, ('Missing forecourt floor', x, y, z)
        return hits.to_tuple()[5].z/100

    parts, routes, probes = layout(ground)
    batches = defaultdict(list)
    for kind, *row in links.components({'parts': parts}):
        batches[kind].append(row)
    return batches, routes, probes


def _owned(links):
    return [a for a in links.ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)]


def place(ue):
    import install_links as links
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    old = _owned(links)
    batches, _, _ = _read(ue, world, old)
    if old:
        assert links.ACTORS.destroy_actors(old)
    for kind, rows in sorted(batches.items()):
        links.batch(kind, 'Ribeira', 23, rows, tag=TAG)
    links.ACTORS.select_nothing()
    return verify(world)


def verify(world):
    import unreal as ue
    import install_links as links
    actors = _owned(links)
    expected, paths, probes = _read(ue, world, actors)
    counts = {}
    for actor in actors:
        kind = actor.get_actor_label().split()[1]
        c = actor.get_editor_property('pieces')
        assert c.get_editor_property('static_mesh').get_path_name().split('.')[0] == links.mesh(kind)
        assert c.get_num_materials() and all(c.get_material(i) for i in range(c.get_num_materials()))
        assert c.is_query_collision_enabled() == (kind not in links.SOFT and kind != 'Bench')
        if kind in links.SURFACES:
            assert c.get_material(0).get_name() == links.SURFACES[kind].split('/')[-1]
        if kind == 'SeatContact':
            assert c.get_editor_property('hidden_in_game')
        rows = expected.pop(kind)
        assert c.get_instance_count() == len(rows)
        for index in range(len(rows)):
            p = c.get_instance_transform(index, world_space=True).translation
            error, j = min((math.dist((p.x/100, p.y/100, p.z/100), r[:3]), j) for j, r in enumerate(rows))
            assert error < .003, (kind, error)
            rows.pop(j)
        counts[kind] = c.get_instance_count()
    assert not expected
    for path in paths:
        assert links.walkable(world, {'walk': path}), path
    for key, x, y, z, angle, r in probes:
        a, b = [ue.Vector(*(100*t for t in (*shift(x, y, angle, dx, 0.), z))) for dx in (-r, r)]
        assert ue.SystemLibrary.line_trace_single(world, a, b, *links.TRACE), (key, x, y, z)
    result = dict(courts=len(COURTS), batches=len(actors), pieces=counts, instances=sum(counts.values()),
                  sweeps=sum(len(path)-1 for path in paths), cover_probes=len(probes))
    ue.log(f'{TAG} verified {result}')
    return result

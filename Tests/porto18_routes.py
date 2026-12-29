"""Probe the market in the loaded Unreal world without modifying it. Units are cm."""
import math
import unreal as ue

ANGLE = math.atan2(-15.705, 36.789)
COS, SIN = math.cos(ANGLE), math.sin(ANGLE)
ARGS = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], ue.DrawDebugTrace.NONE, False)


def point(x, y, z):
    return ue.Vector(-24785 + COS*x - SIN*y, 19549.35 + SIN*x + COS*y, z)


def verify(world):
    trace = ue.SystemLibrary.line_trace_single
    sweeps = 0
    routes = {
        'north-south': ((0, -960, 505), (0, -899, 512), (0, -568, 810),
                        (0, 667, 810), (0, 899, 754), (0, 960, 763)),
        'west': ((-2050, 0, 704), (-1999, 0, 702), (-1825, 0, 810),
                 (-1580, 0, 810), (-1580, -220, 810)),
        'north aisle': ((-1580, -220, 810), (1580, -220, 810)),
        'south aisle': ((-1580, 230, 810), (1580, 230, 810)),
    }
    for name, nodes in routes.items():
        previous = None
        for start, end in zip(nodes, nodes[1:]):
            count = math.ceil(math.dist(start, end)/18)
            for step in range(int(previous is not None), count+1):
                x, y, z = (a+(b-a)*step/count for a, b in zip(start, end))
                hit = trace(world, point(x,y,z+47), point(x,y,z-55), *ARGS)
                assert hit, (name, 'missing floor', x, y, z)
                floor = hit.to_tuple()[5].z
                assert abs(floor-z) < 27, (name, 'floor level', x, y, floor, z)
                # Extra clearance for the rounded capsule foot on the steepest approach.
                current = point(x,y,floor+113)
                if previous is not None:
                    assert abs(previous.z-current.z) <= 25, (name, 'step', previous, current)
                    blocked = ue.SystemLibrary.capsule_trace_single(world,previous,current,42,96,*ARGS)
                    assert not blocked, (name, x, y, blocked.to_tuple())
                    sweeps += 1
                previous = current
        ue.log(f'PORTO18 route clear: {name}')
    for x in (-1000, 1000):
        for side in (-1, 1):
            assert trace(world, point(x,side*230,875), point(x,side*510,875), *ARGS), (
                'counter collision missing', x, side)
    ue.log(f'PORTO18 ROUTES PASS sweeps={sweeps} counters=4')

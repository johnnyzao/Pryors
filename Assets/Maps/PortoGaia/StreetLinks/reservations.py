"""Common furniture footprint and entrance reservations."""
from collections import defaultdict
import math

# Footprints on the ground in metres, forward x across. The lamp arm is
# overhead, so only its 24 cm base enters the pedestrian envelope.
FEET = {'Bench': (.62, 1.80), 'PortoCorujeira': (.49, 2.48),
        'StreetLamp': (.24, .24), 'PortoCathedral': (.26, .26),
        'Planter': (.60, 1.40), 'LitterBin': (.48, .48), 'Bollard': (.16, .16)}


class StreetClearance:
    """Reserve a 3 m radius around existing props and planted roots, even without collision."""
    def __init__(self, points):
        self.bins = defaultdict(list)
        for x, y in points:
            self.bins[math.floor(x/3), math.floor(y/3)].append((x, y))

    def overlaps(self, group):
        for _, x, y, *_ in group['parts']:
            i, j = math.floor(x/3), math.floor(y/3)
            for u in range(i-1, i+2):
                for v in range(j-1, j+2):
                    if any(math.hypot(a-x, b-y) < 3 for a, b in self.bins.get((u, v), ())):
                        return True
        return False


def limits(poly):
    xs, ys = zip(*poly)
    return min(xs), min(ys), max(xs), max(ys)


def blocked(group, exclude, boxes):
    if exclude.intersection(group['lots']):
        return True
    # Conservative boxes keep branches and the whole approach off new sites.
    x, y, u, v = group['bounds']
    a, b, c, d = limits([p[:2] for p in group['walk']])
    return any(max(u, c)+3 > left and min(x, a)-3 < right and
               max(v, d)+3 > bottom and min(y, b)-3 < top
               for left, bottom, right, top in boxes)

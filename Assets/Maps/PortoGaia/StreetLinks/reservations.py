"""Common furniture footprint and entrance reservations."""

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

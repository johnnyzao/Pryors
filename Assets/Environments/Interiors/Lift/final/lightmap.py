"""Where each face of the lift finds its light in T_LiftLight, 512 x 512. The place comes only from where the face is and where it looks,
so the three levels share it and nothing has to be unwrapped. Centimetres in the axes of Unreal. light.py fills the picture."""
SIZE = 512
# name: (x, y, w, h) on the picture, then the axes and ranges that run across and down it: axis, from, to
SPOT = {'back': ((4, 4, 160, 124), (1, 151, -151), (2, 234, 0)), 'side': ((172, 4, 156, 124), (0, -323, -30), (2, 234, 0)), 'door': ((336, 4, 160, 124), (1, -151, 151), (2, 234, 0)),
        'floor': ((4, 136, 156, 160), (0, -323, -30), (1, 151, -151)), 'ceil': ((168, 136, 156, 160), (0, -323, -30), (1, 151, -151)), 'front': ((4, 304, 250, 140), (1, 235, -235), (2, 262, 0)),
        'wall': ((262, 304, 165, 48), (0, -330, -20), (2, 90, 0)), 'end': ((262, 360, 170, 48), (1, 160, -160), (2, 90, 0)), 'below': ((262, 416, 170, 48), (1, -160, 160), (2, 90, 0)), 'dim': ((440, 304, 24, 24), (0, 0, 1), (2, 0, 1)), 'none': ((472, 304, 24, 24), (0, 0, 1), (2, 0, 1))}


def spot(part, n, c):
    """n: where the face looks, c: its middle."""
    a = max(range(3), key=lambda i: abs(n[i])); up = n[a] > 0
    if 'Glow' in part or 'Glass' in part or part == 'Line': return 'none'
    if part == 'Body': return 'front' if (a == 0 and up and c[0] > -9) or (a != 0 and c[0] > -3) else 'dim'
    if part in ('LeftIn', 'LeftOut', 'RightIn', 'RightOut'): return ('front' if up else 'door') if a == 0 else 'dim'
    if part == 'Cabin':
        if a == 0: return 'back' if up and c[0] < -60 else 'door' if not up and c[0] > -320 else 'dim'
        if a == 1: return 'side' if n[1]*c[1] < 0 or abs(c[1]) < 146 else 'dim'
        return ('floor' if c[2] < 60 else 'side') if up else 'ceil' if c[2] > 210 else 'dim'
    if part == 'Walls': return 'end' if a == 0 else 'wall'
    return 'below'


def second(o, part):
    layer = o.data.uv_layers.new(name='Light'); T = o.location; cm = lambda q: (-(q[0] + T[0])*100, (q[1] + T[1])*100, (q[2] + T[2])*100)
    for p in o.data.polygons:
        name = spot(part, (-p.normal[0], p.normal[1], p.normal[2]), cm(p.center)); (x, y, w, h), U, V = SPOT[name]
        for i in p.loop_indices:
            q = cm(o.data.vertices[o.data.loops[i].vertex_index].co); u, v = [min(max((q[k] - a)/(b - a), 0), 1) for k, a, b in (U, V)] if name not in ('dim', 'none') else (.5, .5)
            layer.data[i].uv = ((x + .5 + u*(w - 1))/SIZE, 1 - (y + .5 + v*(h - 1))/SIZE)
    o.data.uv_layers.active_index = 0

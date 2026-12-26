"""Where each face of the inside finds its light in T_ContainerInsideLight, 256 x 256. The place comes from where the face is and where it looks,
so the three levels share it. Centimetres in the axes of Unreal. light.py fills the picture."""
SIZE = 256
SPOT = {'wall': ((3, 3, 250, 50), (0, -604, 604), (2, 278, 16)), 'ceil': ((3, 59, 250, 60), (0, -604, 604), (1, 239, -239)), 'floor': ((3, 125, 250, 60), (0, -604, 604), (1, 239, -239)),
        'end': ((3, 191, 100, 50), (1, 239, -239), (2, 278, 16)), 'full': ((112, 191, 16, 16), (0, 0, 1), (2, 0, 1)), 'dim': ((136, 191, 16, 16), (0, 0, 1), (2, 0, 1))}


def spot(n, c, lit):
    a = max(range(3), key=lambda i: abs(n[i]))
    if lit: return 'full'
    if a == 2: return 'ceil' if n[2] < 0 else 'floor' if c[2] < 30 else 'wall'
    return 'end' if a == 0 and c[0] < -600 else 'wall'


def second(o, lit):
    """lit: rectangle of the lamp on the sheet, as u0, v0, u1, v1 with v from the top."""
    first = o.data.uv_layers[0]; layer = o.data.uv_layers.new(name='Light'); cm = lambda q: (-q[0]*100, q[1]*100, q[2]*100)
    for p in o.data.polygons:
        u = [first.data[i].uv for i in p.loop_indices]; x, y = sum(q[0] for q in u)/len(u), 1 - sum(q[1] for q in u)/len(u)
        name = spot((-p.normal[0], p.normal[1], p.normal[2]), cm(p.center), lit[0] < x < lit[2] and lit[1] < y < lit[3]); (X, Y, w, h), U, V = SPOT[name]
        for i in p.loop_indices:
            q = cm(o.data.vertices[o.data.loops[i].vertex_index].co); s, t = [min(max((q[k] - a)/(b - a), 0), 1) for k, a, b in (U, V)] if name not in ('full', 'dim') else (.5, .5)
            layer.data[i].uv = ((X + .5 + s*(w - 1))/SIZE, 1 - (Y + .5 + t*(h - 1))/SIZE)
    o.data.uv_layers.active_index = 0

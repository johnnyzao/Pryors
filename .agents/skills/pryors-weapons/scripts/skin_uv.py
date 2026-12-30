"""The second UV of the level parts, only for skins. UVMap keeps the approved look and is never touched.

Each part group (optic, drum, muzzle...) is projected from its six sides in weapon space, so a drawing runs
over it as it runs over the gun and every level of detail lands on the same place. Used inside Blender:

    plan = skin_uv.plan({'optic': [objects of LOD0], ...})      once, with LOD0 of every part of every level
    skin_uv.apply(obj, plan, 'optic')                            each part object, each level of detail
    skin_uv.empty(obj)                                           the approved gun pieces of slot 0, before the join
    skin_uv.save(plan, path)

`places(plan)` needs only numpy: for each texel of the sheet, its point on the weapon, for the paint script."""
import json, math
import numpy as np
SIZE, PAD, NAME = 1024, 6, 'Skin'
# side: axis of the normal, its sign, (axis, direction) across and up, so letters read right from outside. +X is the muzzle.
SIDES = dict(left=(1, -1, (0, 1), (2, 1)), right=(1, 1, (0, -1), (2, 1)), top=(2, 1, (0, 1), (1, 1)),
             bottom=(2, -1, (0, 1), (1, -1)), front=(0, 1, (1, 1), (2, 1)), back=(0, -1, (1, -1), (2, 1)))

def _fit(rects, d):
    x = y = row = PAD; out = {}
    for key, w, h in sorted(rects, key=lambda r: -r[2]):
        w, h = math.ceil(w * d) + PAD, math.ceil(h * d) + PAD
        if x + w > SIZE: x, y, row = PAD, y + row, 0
        if x + w > SIZE or y + h > SIZE: return None
        out[key] = (x, y); x += w; row = max(row, h)
        if y == PAD: row = max(row, h)
    return out
def plan(groups):
    box, rects = {}, []
    for g, objs in groups.items():
        v = np.concatenate([np.array([o.matrix_world @ p.co for p in o.data.vertices]) for o in objs])
        lo, hi = v.min(0), v.max(0); box[g] = [lo.tolist(), hi.tolist()]
        rects += [(f'{g}/{s}', hi[a[0]] - lo[a[0]], hi[b[0]] - lo[b[0]]) for s, (_, _, a, b) in SIDES.items()]
    low, high = 0., 1e6
    for _ in range(60):
        mid = (low + high) / 2
        if _fit(rects, mid): low = mid
        else: high = mid
    return dict(size=SIZE, density=low, box=box, at=_fit(rects, low))
def _across(value, lo, hi, direction): return value - lo if direction > 0 else hi - value
def apply(o, p, group):
    d = o.data; lo, hi = np.array(p['box'][group]); layer = d.uv_layers.get(NAME) or d.uv_layers.new(name=NAME, do_init=False)
    v = np.array([o.matrix_world @ q.co for q in d.vertices]); r = np.array(o.matrix_world.to_3x3()); uv = np.zeros((len(d.loops), 2))
    for f in d.polygons:
        n = r @ np.array(f.normal); k = int(np.argmax(np.abs(n)))
        side = next(s for s, (axis, sign, _, _) in SIDES.items() if axis == k and (n[k] > 0) == (sign > 0))
        _, _, a, b = SIDES[side]; at = p['at'][f'{group}/{side}']
        for l in f.loop_indices:
            q = np.clip(v[d.loops[l].vertex_index], lo, hi)
            uv[l] = [(at[i] + _across(q[c[0]], lo[c[0]], hi[c[0]], c[1]) * p['density']) / SIZE for i, c in enumerate((a, b))]
    layer.data.foreach_set('uv', uv.astype('f4').ravel()); d.uv_layers.active_index = 0
def empty(o):
    d = o.data; layer = d.uv_layers.get(NAME) or d.uv_layers.new(name=NAME, do_init=False)
    layer.data.foreach_set('uv', np.zeros(len(d.loops) * 2, 'f4')); d.uv_layers.active_index = 0
def save(p, path): open(path, 'w', encoding='utf-8', newline='\n').write(json.dumps(p, indent=1) + '\n')

def places(p):
    """Point on the weapon (same unit as the model) and side of each texel, row 0 at the bottom. The padding continues the chart."""
    n, d = p['size'], p['density']; pos = np.full((n, n, 3), np.nan); side = np.full((n, n), -1); group = np.full((n, n), -1)
    for gi, (g, (lo, hi)) in enumerate(p['box'].items()):
        for si, (s, (axis, sign, a, b)) in enumerate(SIDES.items()):
            x, y = p['at'][f'{g}/{s}']; w, h = (math.ceil((hi[c[0]] - lo[c[0]]) * d) for c in (a, b)); m = PAD // 2
            X, Y = np.meshgrid(np.arange(x - m, min(n, x + w + m)), np.arange(y - m, min(n, y + h + m))); q = np.zeros(X.shape + (3,))
            q[..., axis] = hi[axis] if sign > 0 else lo[axis]
            for c, t in ((a, X - x + .5), (b, Y - y + .5)): q[..., c[0]] = lo[c[0]] + t / d if c[1] > 0 else hi[c[0]] - t / d
            pos[Y, X], side[Y, X], group[Y, X] = q, si, gi
    return pos, side, group

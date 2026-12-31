"""Shared tree wood in centimetres. The crown and its split normals stay on the input mesh."""
from math import cos, sin, tau
from mathutils import Vector
import bmesh

# Atlas row, juvenile stem radius, fork centre and radius, crown centre height,
# bearing of the first scaffold, radial reach of each limb in the existing crown.
FORMS = {
    "oak": (.125, 19, (-5, 0, 149), 17.8, 290, .15, (113, 96, 93)),
    "cork": (.250, 35, (-9, -4, 154), 29, 312, .16, (155, 143, 102)),
    "birch": (.250, 35, (-9, -4, 154), 29, 312, .16, (135, 125, 92)),
    "pine": (.375, 24, (-25, -4, 389), 19, 615, .14, (195, 68, 127)),
    "olive": (.3125, 25, (-8, 0, 154), 17, 298, -.44, (98, 97, 82, 44)),
    "orange": (.250, 16, (-5, 0, 96), 12, 208, -.43, (77, 77, 82, 31)),
    "tree": (None, 18, (-6, -3, 174), 12, 315, .34, (83, 96, 74)),
    "cypress": (None, 14, (0, 0, 80), 12, 80, 0, ()),
    "lotcypress": (.250, 14, (0, 0, 60), 12, 60, 0, ()),
}
UP = Vector((0, 0, 1))


def radial(angle):
    return Vector((cos(angle), sin(angle), 0))


def centre(ring):
    return sum((v.co for v in ring), Vector()) / len(ring)


def grow(obj, kind, lod, variant):
    row, radius, fork, neck, height, bearing, reach = FORMS[kind]
    lot = kind in ("olive", "orange", "lotcypress")
    detail = variant == "TreesV2" and lod < 2
    unit = obj.scale.x * 100
    stretch = (1.16 if variant == "Trees" else 1.04) if kind == "birch" else 1
    fork = Vector(fork)
    fork.z *= stretch
    height *= stretch
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv = bm.loops.layers.uv.active
    slot = next(i for i, m in enumerate(mesh.materials) if "Solid" in m.name or "Bark" in m.name)
    old = [f for f in bm.faces if f.material_index == slot and
           (row is None or sum(l[uv].uv.y for l in f.loops) < .5 * len(f.loops))]
    bottom = min(v.co.z for f in old for v in f.verts) * unit
    bmesh.ops.delete(bm, geom=old, context="FACES")
    crown = set(bm.faces)
    span = .058 if lot else .118
    # The existing V2 birch material applies its tint only within this stripe.
    if kind == "birch" and variant == "TreesV2":
        span = .029
    start = (row or 0) + (.002 if lot else .003)
    density = .005 if lot else .004 if kind in ("birch", "cork") else .011
    edge_uv = {}

    def band(a, b):
        # The atlas is a strip per panel. Stretching one strip around the
        # whole perimeter loses the grain. Use the same length scale on both
        # axes, accounting for the atlas aspect ratio and taper.
        if (a, b) not in edge_uv:
            width = min(1, (a.co-b.co).length*density/(span*2))
            edge_uv[a, b] = (.5-width*.5, .5+width*.5)
        return edge_uv[a, b]

    def face(verts, coords):
        f = bm.faces.new(verts)
        f.material_index = slot
        f.smooth = True
        for loop, (distance, across) in zip(f.loops, coords):
            loop[uv].uv = (distance*density, start + across*span) if row is not None else (across, distance*.01)
        return f

    def bridge(a, b, d, length, offset=0, width=1, sector=False, target=None):
        for i in range(len(a)):
            j = (i+1) % len(a)
            lo, hi = offset + width*i/len(a), offset + width*(i+1)/len(a)
            left, right = lo, hi
            if target:
                begin, size = target
                lo = begin + size*i/len(a)
                hi = begin + size*(i+1)/len(a)
            if sector and i < len(a)-2:
                left = offset + width*i/(len(a)-2)
                right = offset + width*(i+1)/(len(a)-2)
            if row is not None:
                left, right = band(a[i], a[j])
                lo, hi = band(b[i], b[j])
            face((a[i], a[j], b[j], b[i]), ((d, left), (d, right), (d+length, hi), (d+length, lo)))

    def cap(ring, d):
        face(ring, [(d+2*cos(tau*i/len(ring)), .5+.08*sin(tau*i/len(ring))) for i in range(len(ring))])

    # Split the last ring into sectors sharing radial edges. Each child inherits
    # its outer arc from the parent, including its bark phase at the crotch.
    def split(ring, count, rise):
        hub = bm.verts.new(centre(ring) + UP*rise)
        for i in range(count):
            a, b = round(i*len(ring)/count), round((i+1)*len(ring)/count)
            yield (ring + ring[:1])[a:b+1] + [hub], a, b

    def limb(base, goal, r, d, offset, width, steps, depth):
        c = centre(base)
        axis = (goal-c).normalized()
        x = base[0].co-c
        x = (x-axis*x.dot(axis)).normalized()
        y = axis.cross(x)
        bend = y*(goal-c).length*.065
        for j in range(1, steps+1):
            t = j/steps
            p = c.lerp(goal, t) + bend*sin(t*3.14159265)
            rad = r*(1-.59*t)
            new = [bm.verts.new(p + rad*(x*cos(tau*i/len(base)) + y*sin(tau*i/len(base))))
                   for i in range(len(base))]
            length = (p-centre(base)).length
            # Match the transverse texel density at each ring. Keep the
            # inherited outer seam and put the UV cut inside the fork.
            size = min(1, rad/neck)
            begin = max(0, min(1-size, offset + (width-size)*.5))
            bridge(base, new, d, length, offset, width, j == 1, (begin, size))
            offset, width = begin, size
            d += length
            base = new
        if not depth:
            cap(base, d)
            return
        for child, a, b in split(base, 2, 0):
            direction = (centre(child)-goal).normalized()
            end = goal + (axis*.68 + direction*.72 + UP*.23)*(47 if depth == 2 else 31)
            limb(child, end, r*.31, d, offset+width*a/len(base), width*(b-a)/len(base), 2, depth-1)

    # At long range the crown already hides the scaffold. Carry a single
    # tapered stem inside it, with a closed tip even on the seven-face budget.
    count = len(reach)
    far = lod >= 2 or not count
    if far:
        sides = 3 if lod >= 2 else (6 if lod == 0 else 4)
    elif detail:
        sides = count*(6 if lod == 0 else 4)
    else:
        sides = count*2
    angle = bearing - tau/(2*max(count, 1))
    foot = Vector((0, 0, bottom))
    profile = [(foot, radius*(1.25 if sides == 3 else 1.12 if far else 1.35))]
    if detail or (lod == 0 and not far):
        profile.append((Vector((-3, -1, 29)), radius*1.04))
    if detail:
        if lod == 0:
            profile.insert(1, (Vector((-1, 0, 6)), radius*1.17))
        mid = fork*.60
        if kind == "olive":
            profile[2 if lod == 0 else 1] = (Vector((-10, -5, 46)), radius)
            mid = Vector((3, -9, 100))
        profile.append((mid, (radius+neck)*.51))
        profile.append((fork-UP*19, neck*.98))
    if far and count:
        if lod == 2 and kind != "tree":
            profile.append((fork, neck*1.19))
        # Compensate for the triangular silhouette at the last distance.
        single = lod == 3 or kind == "tree"
        lean = height/fork.z if single else 1
        profile.append((Vector((fork.x*lean, fork.y*lean, height)), neck*(.99 if single else .42)))
    else:
        profile.append((fork, neck))
    d = 0
    prev = None
    for p, r in profile:
        ring = []
        for i in range(sides):
            theta = angle + tau*i/sides
            flare = max(0, 1-max(0, p.z)/30) if not far else 0
            size = r*(1 + .035*sin(theta*3+.4) + flare*(.20*cos(theta*4+.7)+.06*sin(theta*5)))
            ring.append(bm.verts.new(p + radial(theta)*size))
        if prev:
            length = (centre(ring)-centre(prev)).length
            bridge(prev, ring, d, length)
            d += length
        prev = ring
    if far:
        cap(prev, d)
    else:
        for i, (base, a, b) in enumerate(split(prev, count, neck*.36)):
            end = fork + radial(bearing+tau*i/count)*reach[i]
            end.z = height + (i-1)*12
            if count == 4 and i == 3:
                end.z += 28
            if lod == 1 and not detail:
                tip = bm.verts.new(end)
                for k, v in enumerate(base):
                    if row is not None:
                        other = base[(k+1) % len(base)]
                        lo, hi = band(v, other)
                        face((v, other, tip), ((d, lo), (d, hi), (d+(end-fork).length, .5)))
                        continue
                    face((v, base[(k+1) % len(base)], tip),
                         ((d, (a+k)/sides if k < b-a else k/len(base)),
                          (d, (a+k+1)/sides if k < b-a else (k+1)/len(base)),
                          (d+(end-fork).length, (a+b)/sides*.5)))
                continue
            depth = (2 if lod == 0 else 1) if detail else 0
            steps = (6 if lod == 0 else 4) if detail else (2 if lod == 0 and kind not in ("tree", "orange") else 1)
            limb(base, end, neck*(.76 if count == 3 else .64), d, a/sides, (b-a)/sides, steps, depth)

    wood = [f for f in bm.faces if f not in crown]
    verts = {v for f in wood for v in f.verts}
    for v in verts:
        v.co /= unit
    bm.normal_update()
    tris = sum(len(f.verts)-2 for f in wood)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return tris

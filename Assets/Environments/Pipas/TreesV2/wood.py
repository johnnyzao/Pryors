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
    # Unreal flips V on import. Keep both birch sets above V=.65 in
    # engine space, clear of the tint masks, using the full safe grain.
    if kind == "birch":
        span = .091
    start = (row or 0) + (.002 if lot else .003)
    density = .0046 if lot else .0036 if kind in ("birch", "cork") else .009
    grain = {}

    def stem_grain(ring, distance):
        # The long axis of the strip wraps. V must stay inside the species
        # row. Stagger the fissures in physical space, with a common phase field
        # at a given bearing on all levels. The short axis varies in reach
        # and direction so neighbouring flutes do not reflect one another.
        n = len(ring)
        for i, v in enumerate(ring):
            t = angle + tau*i/n
            phase = .21*sin(t+.7) + .093*sin(2*t-1.6) + .052*sin(5*t+.3)
            phase += .014*sin(3*t+distance*.029)
            side = (1 if i%2 else -1) * (.39+.068*sin(7*t+1.6)+.026*sin(distance*.025+t))
            # Bound the shear across wide facets on the distant stems.
            if n == 3:
                phase *= .085
                side = (-.43, .45, .035)[i]
            elif n <= 8:
                phase *= .42
            if kind == "olive" and n > 8:
                # Alternate single and double panel furrows. Maintain a
                # minimum span even at a bend in the olive trunk.
                side = (-.39, .03, .41, -.27, .39, -.045, -.41, .32)[i%8]
                side += .048*sin(5*t+.023*distance)
                phase *= .53
            grain[v] = (distance*density + phase, .5+side)

    def branch_grain(base, ring, length, radius):
        # Carry each point of the parent arc through the fork. As the limb
        # narrows, bring its grain towards the centre of its own strip.
        mean = sum(grain[v][0] for v in base)/len(base)
        scale = min(1, tau*radius*density/(2*span*len(base)))
        for i, (v, w) in enumerate(zip(base, ring)):
            u, across = grain[v]
            sign = 1 if across > .5 else -1
            reach = .5 + sign*scale*(.41+.055*sin(i*2.7+mean))
            grain[w] = (mean + (u-mean)*.78 + length*density, across*.36 + reach*.64)

    def face(verts, coords):
        f = bm.faces.new(verts)
        f.material_index = slot
        f.smooth = True
        for loop, (distance, across) in zip(f.loops, coords):
            if row is None:
                loop[uv].uv = (across, distance*.01)
            else:
                u, v = grain[loop.vert]
                loop[uv].uv = (u, start + v*span)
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
            face((a[i], a[j], b[j], b[i]), ((d, left), (d, right), (d+length, hi), (d+length, lo)))

    def cap(ring, d):
        face(ring, [(d+2*cos(tau*i/len(ring)), .5+.08*sin(tau*i/len(ring))) for i in range(len(ring))])

    # Split the last ring into sectors sharing radial edges. Each child inherits
    # its outer arc from the parent, including its bark phase at the crotch.
    def split(ring, count, rise):
        hub = bm.verts.new(centre(ring) + UP*rise)
        if row is not None:
            grain[hub] = (sum(grain[v][0] for v in ring)/len(ring) + rise*density, .56)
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
            if row is not None:
                branch_grain(base, new, length, rad)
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
        if row is not None:
            stem_grain(ring, p.z-bottom)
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
                if row is not None:
                    grain[tip] = (sum(grain[v][0] for v in base)/len(base) + (end-fork).length*density, .5)
                for k, v in enumerate(base):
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

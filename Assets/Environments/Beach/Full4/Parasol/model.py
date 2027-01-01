# Eight sewn gores. The crown, sagging cloth and loose valance share a stitched edge.
steps = (3, 2, 1)[lod]
pipe([(0, 0, 0), (0, 0, 2.32)], .025, 3, (8, 6, 5)[lod], True, True)

def canopy(g, t, radius, skirt=0):
    a = (g + t) * pi / 4
    slack = sin(pi*t)
    r = radius * (1.097 - .042*slack) - skirt * (.018 + .032*slack)
    drop = (.083 + .014*sin(3*g + 2*t)) * slack * radius
    z = 2.267 - .355*radius**1.65 + .184*r*cos(a) - drop
    z -= skirt * (.042 + .096*slack + .018*sin(3*a))
    return V((r*cos(a), r*sin(a), z))

def vertex(g, t, r, skirt, valance):
    point = canopy(g, t, r, skirt)
    tangent = canopy(g, t+.001, r, skirt) - canopy(g, t-.001, r, skirt)
    if valance:
        outward = canopy(g, t, 1, 1) - canopy(g, t, 1)
    else:
        outward = canopy(g, t, r+.001) - canopy(g, t, max(0, r-.001))
    normal = outward.cross(tangent).normalized() if r else V((-.184, 0, 1)).normalized()
    uv = (128+g*192+92*(t-.5)*r, 896+8+99*r+13*skirt)
    return point, uv, normal

rings = [(0, 0), (.55, 0), (1, 0), (1, 1)] if not lod else [(0, 0), (1, 0), (1, 1)]
for g in range(8):
    for i in range(steps):
        t, w = i/steps, (i+1)/steps
        for inner, outer in zip(rings, rings[1:]):
            corners = [(t, inner), (t, outer), (w, outer)]
            if inner[0]:
                corners.append((w, inner))
            q, uv, ns = zip(*(vertex(g, s, r, h, outer[1]) for s, (r, h) in corners))
            face(q, 7, uv, ns)
            order = (0, 2, 1) if len(q)==3 else (0, 3, 2, 1)
            face([q[k] for k in order], 7, [uv[k] for k in order], [-ns[k] for k in order])
    if lod < 2:
        tip = canopy(g, 0, 1)
        joint = canopy(g, 0, .55) if not lod else canopy(g, 0, 0).lerp(tip, .55)
        brace = [V((.042*cos(g*pi/4), .042*sin(g*pi/4), 1.807)), joint-.009*Z]
        if not lod:
            brace.append(tip-.009*Z)
        pipe(brace, .011, 2, 3, False)
if not lod:
    for z in [1.804, 2.291]:
        pipe([(0, 0, z-.031), (0, 0, z+.028)], .047, 5, 5)
for j in range(4):
    a = 2*pi*(j+.5)/4
    collision((.435*cos(a), .435*sin(a), 2.055+.080*cos(a)), (1.02, 1.04, .095), degrees(a), -14+10*cos(a))


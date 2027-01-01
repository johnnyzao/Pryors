# The round foot fixes the footprint and pivot at every level.
sides = (8, 6, 4)[lod]
foot = [V((.125*cos(2*pi*i/sides), .125*sin(2*pi*i/sides), 0)) for i in range(sides)]
rim = [p + .016*Z for p in foot]
join(foot, rim, 10)
cap(rim, 9)
pipe([(0, 0, .015), (0, 0, 3.92 if lod == 0 else 4)], .041, 9, sides, False)
collision((0, 0, 2), (.084, .084, 4))

if not lod:
    pipe([(0, 0, 3.91), (0, 0, 3.95), (0, 0, 4)], [.037, .054, .019], 5, 5)
    pipe([(0, 0, .016), (0, 0, .064)], [.046, .042], 10, 4, False)
    beam((.034, 0, 1.6), (.078, 0, 1.6), .038, .054, 6, ends=False)
    beam((.078, 0, 1.47), (.078, 0, 1.73), .026, .026, 5)
    pipe([(.062, 0, 1.6), (.092, 0, 3.71), (.034, 0, 3.91),
          (.043, -.012, 1.6)], .006, 6, 3, False)
else:
    pipe([(.032, 0, 3.87), (.092, 0, 3.71), (.035, 0, 1.6)], .009, 6, 3, False)

# Pin the hoist to the halyard. Use a single continuous UV over both sides.
def flag_point(t, h):
    x = .092 - .009*(1-h) + .783*t - .033*t**4*sin(pi*h)
    y = (.058 + .048*t)*sin(8*t - 2*h)*min(1, 4*t)
    y += .014*t*sin(11*h+6*t)
    z = 3.14 + .57*h - (.098 + .077*h)*t + .018*sin(7*t)*h
    return V((x, y, z))

def flag_normal(t, h):
    dt = flag_point(t+.001, h)-flag_point(t-.001, h)
    dh = flag_point(t, h+.001)-flag_point(t, h-.001)
    return dt.cross(dh).normalized()

cols = ([0, .08, .22, .375, .515, .685, .83, 1], [0, .08, .33, .64, 1], [0, .08, .47, 1])[lod]
bands = (3, 2, 1)[lod]
for a, b in zip(cols, cols[1:]):
    row = 7 if a == 0 else 11
    for j in range(bands):
        coords = [(a, j/bands), (b, j/bands), (b, (j+1)/bands), (a, (j+1)/bands)]
        panel = [flag_point(t, h) for t, h in coords]
        tex = [(320+150*t, row*128+120-112*h) for t, h in coords]
        ns = [flag_normal(t, h) for t, h in coords]
        face(panel, row, tex, ns)
        order = (0, 3, 2, 1)
        face([panel[k] for k in order], row, [tex[k] for k in order], [-ns[k] for k in order])

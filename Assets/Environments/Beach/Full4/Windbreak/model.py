# Wind bows the whole panel. A worn slit breaks the lower hem near the last pole.
points = [(-2.46, .39), (-.887, -.302), (.847, -.283), (2.46, .39)]
for i, (x, y) in enumerate(points):
    pipe([(x, y, 0), (x+.014*i, y, 1.426+.015*(i%2))], .041, 3, [7, 5, 4][lod], True, True)
    if not lod:
        for h in (.162, 1.307):
            pipe([(x+.014*i*h/1.43, y, h-.016), (x+.014*i*h/1.43, y, h+.016)], .052, 6, 4, False)
    if i == 0:
        continue
    a, b = points[i-1]
    cols = ((0, .21, .45, .648, .676, .73, 1) if i == 3 else (0, .15, .31, .51, .69, .86, 1),
            (0, .26, .5, .76, 1), (0, .5, 1))[lod]
    levels = ((0, .31, .71, 1), (0, .55, 1), (0, 1))[lod]

    def drape(t, f):
        slack = sin(t*pi)
        z = .087+1.251*f - (.036+.066*f)*slack + .015*sin(15*t+i)*(1-f)**2
        if not lod and i == 3:
            z += .158*max(0, 1-abs(t-.676)/.026)*max(0, 1-4*f)
        bow = slack*(.116+.069*sin(8*f+.66*i+1.5*slack)+.016*sin(14*t+i))
        return V((a+(x-a)*t+.014*(i-1+t)*f, b+(y-b)*t-bow, z))

    def panel_vertex(t, f):
        dt = drape(t+.001, f) - drape(t-.001, f)
        df = drape(t, f+.001) - drape(t, f-.001)
        return drape(t, f), (i*423+180*t, 896+120-112*f), dt.cross(df).normalized()

    for lo, hi in zip(cols, cols[1:]):
        for low, high in zip(levels, levels[1:]):
            corners = [(lo, low), (hi, low), (hi, high), (lo, high)]
            q, uv, ns = zip(*(panel_vertex(t, f) for t, f in corners))
            face(q, 7, uv, ns)
            order = (0, 3, 2, 1)
            face([q[k] for k in order], 7, [uv[k] for k in order], [-ns[k] for k in order])
    railhit((a, b-.053, .703), (x, y-.053, .703), .06, 1.178)

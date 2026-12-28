"""The shapes themselves. Each takes the kit and the level (0 near, 1 middle, 2 far) and returns one mesh. Plan metres, front towards -y."""
import math


def SnackBar(k, lod):
    m = k.mesh(); L, D, H, G = 13.2, 5.4, 3.25, .19; F, B = -D/2, D/2; T = G + H; near, mid = lod == 0, lod < 2; c = .015 if near else 0; X0, X1 = -L/2, L/2
    # slab with a rounded step
    a, b = L/2 + .8, D/2 + 1.3
    k.quad(m, [(-a, F + .2, G), (a, F + .2, G), (a, -b, G), (-a, -b, G)], (0, 0, 1), 'conc') if lod == 2 else [k.quad(m, [(x, F + .2, G), (x + 2*a/6, F + .2, G), (x + 2*a/6, -b, G), (x, -b, G)], (0, 0, 1), 'conc', [(i % 2, 0), (1 - i % 2, 0), (1 - i % 2, 1), (i % 2, 1)]) for i in range(6) for x in (-a + i*2*a/6,)]
    for s in (-1, 1): k.quad(m, [(s*X1, b, G), (s*a, b, G), (s*a, F + .2, G), (s*X1, F + .2, G)] if s > 0 else [(-a, b, G), (X0, b, G), (X0, F + .2, G), (-a, F + .2, G)], (0, 0, 1), 'conc', [(0, 0), (.3, 0), (.3, 1), (0, 1)])
    n = 5 if near else 2; [k.quad(m, [(X0 + i*L/n, b, G), (X0 + (i + 1)*L/n, b, G), (X0 + (i + 1)*L/n, B - .02, G), (X0 + i*L/n, B - .02, G)], (0, 0, 1), 'conc', [(i % 2, .1), (1 - i % 2, .1), (1 - i % 2, .5), (i % 2, .5)]) for i in range(n)]      # walk at the back
    for p, q in (((-a, -b), (a, -b)), ((a, -b), (a, b)), ((-a, b), (-a, -b)), ((a, b), (-a, b))): n = 5 if near else 2; [k.wall(m, tuple(p[j] + (q[j] - p[j])*i/n for j in (0, 1)), tuple(p[j] + (q[j] - p[j])*(i + 1)/n for j in (0, 1)), 0, G, 'conc', v=(.05, .20)) for i in range(n)]
    # outside walls round the two openings
    for p, q, z0, z1, u in (((X0, F), (-5.4, F), G, T, .1), ((.4, F), (2.1, F), G, T, .33), ((5.7, F), (X1, F), G, T, .7), ((-5.4, F), (.4, F), G + 2.55, T, .12), ((2.1, F), (5.7, F), G + 2.55, T, .4), ((X1, F), (X1, B), G, T, .2), ((X0, B), (X0, F), G, T, .6), ((X1, B), (X0, B), G, T, .05)): k.plaster(m, p, q, z0, z1, u, G)
    i = F + .2                                                # reveals of the openings
    for x, s, z0 in ((-5.4, 1, G + .98), (.4, -1, G + .98), (2.1, 1, G), (5.7, -1, G)): k.plaster(m, (x, i) if s > 0 else (x, F), (x, F) if s > 0 else (x, i), z0, G + 2.55, .5, G)
    for x0, x1 in ((-5.4, .4), (2.1, 5.7)): k.bar(m, (x0, F, G + 2.54), (x1, i, G + 2.55), 'b', 'cream')
    # counter: two red fronts, a top of planks with a steel edge
    for x, u in ((-5.4, (0, 1)), (-2.5, (1, 0))): k.wall(m, (x, F - .001), (x + 2.9, F - .001), G, G + .98, 'front', sub=u)
    k.bar(m, (-5.5, F - .33, G + .98), (.5, F + .29, G + 1.05), 'fbtlr' + ('k' if near else ''), 'wood', .1, c)
    if near:
        k.bar(m, (-5.505, F - .335, G + .985), (.505, F - .325, G + 1.0), 'ft', 'steel')
        for x in (-5.1, -3.8, -2.5, -1.2, .1): k.bar(m, (x - .02, F - .26, G + .80), (x + .02, F, G + .98), 'flr', 'steel', .1)
    # inside the counter room
    b2, x0, x1 = B - .28, -6.4, 1.16
    n = 4 if near else 2
    for j in range(n): s = (x1 - x0)/n; k.wall(m, (x0 + j*s, b2), (x0 + (j + 1)*s, b2), G, T - .02, 'inner', sub=(j % 2, 1 - j % 2))
    for p, q in (((x0, i), (x0, b2)), ((x1, b2), (x1, i))): k.wall(m, p, q, G, T - .02, 'inner', sub=(0, 1))
    for x in ((-6.4, -5.4), (.4, 1.16)): k.wall(m, (x[1], i), (x[0], i), G, T - .02, 'inner', sub=(0, .4))
    k.wall(m, (.4, i), (-5.4, i), G, G + .97, 'inner')
    for y in range(4 if near else 1): s = (b2 - i)/(4 if near else 1); k.quad(m, [(x0, i + (y + 1)*s, G + .02), (x1, i + (y + 1)*s, G + .02), (x1, i + y*s, G + .02), (x0, i + y*s, G + .02)], (0, 0, 1), 'wood', [(y*.3, 0), (y*.3 + (x1 - x0)/8.533, 0), (y*.3 + (x1 - x0)/8.533, 1), (y*.3, 1)])
    for y in range(2): s = (b2 - i)/2; k.quad(m, [(x0, i + y*s, T - .03), (x1, i + y*s, T - .03), (x1, i + (y + 1)*s, T - .03), (x0, i + (y + 1)*s, T - .03)], (0, 0, -1), 'inner')
    k.isle(m, (-2.3, b2 - .05, G + 1.2), (.8, b2 - .0005, G + 2.85), {'f': 'slat', 'tlrb': ('slat', (0, .4, .9, .46))} if mid else {'f': 'slat'})      # the weapon board
    for z in (1.45, 1.95, 2.45):                              # shelves on brackets
        k.bar(m, (-5.45, B - .58, G + z), (-2.35, b2, G + z + .035), 'ft' + ('lr' if mid else '') + ('b' if near else ''), 'wood', z)
        if near: [k.bar(m, (x - .012, B - .55, G + z - .13), (x + .012, b2, G + z), 'flrb', 'steel', .2) for x in (-5.1, -3.9, -2.7)]
    # the film can rack: back, sides and four levels
    r = B - 1.94; k.wall(m, (1.34, r), (6.4, r), G, T - .02, 'inner', sub=(0, 1)); k.wall(m, (1.34, i), (1.34, r), G, T - .02, 'inner', sub=(0, .7)); k.wall(m, (6.4, r), (6.4, i), G, T - .02, 'inner', sub=(0, .7)); k.wall(m, (2.1, i), (1.34, i), G, T - .02, 'inner', sub=(0, .4)); k.wall(m, (6.4, i), (5.7, i), G, T - .02, 'inner', sub=(0, .4))
    k.quad(m, [(1.34, r, G + .02), (6.4, r, G + .02), (6.4, i, G + .02), (1.34, i, G + .02)], (0, 0, 1), 'wood', [(0, 0), (.6, 0), (.6, 1), (0, 1)]); k.quad(m, [(1.34, i, T - .03), (6.4, i, T - .03), (6.4, r, T - .03), (1.34, r, T - .03)], (0, 0, -1), 'inner')
    for q in range(4): z = G + .12 + q*.6; k.bar(m, (2.18, -1.96, z - .05), (5.62, -1.54, z - .005), 'ft' + ('b' if near else ''), 'wood', q*.23); near and k.bar(m, (2.23, -1.975, z - .005), (5.57, -1.955, z + .035), 'ftk', 'steel', q*.17)
    for x in (2.2, 3.9, 5.6): k.bar(m, (x - .03, -1.97, G + .02), (x + .03, -1.53, G + 2.5), 'flr' if mid else 'f', 'wood', x*.1)
    # roof: a cream fascia with a red lip, soffit all round
    e, y0, y1 = L/2 + .35, F - .45, B + .45
    k.bar(m, (-e, y0, T), (e, y1, T + .24), 'fklr', 'cream', .1, c); k.quad(m, [(-e, y1, T + .24), (e, y1, T + .24), (e, y0, T + .24), (-e, y0, T + .24)], (0, 0, 1), 'conc')
    k.bar(m, (-e - .01, y0 - .03, T + .015), (e + .01, y0 - .001, T + .215), 'ftb' + ('lr' if mid else ''), 'red', .2)
    for p, q, u, w in (((-e, y0), (e, F), 0, .45), ((-e, B), (e, y1), .3, .45)): k.quad(m, [(p[0], p[1], T), (q[0], p[1], T), (q[0], q[1], T), (p[0], q[1], T)], (0, 0, -1), 'cream', [(u, 0), (u + 2*e/8.533, 0), (u + 2*e/8.533, 1), (u, 1)])
    if mid: [k.quad(m, [(s*X1, F, T), (s*e, F, T), (s*e, B, T), (s*X1, B, T)] if s > 0 else [(-e, F, T), (X0, F, T), (X0, B, T), (-e, B, T)], (0, 0, -1), 'cream', [(0, 0), (0, 1), (.63, 1), (.63, 0)]) for s in (-1, 1)]
    # awning: cloth that sags a little between its ribs, a hem, poles and struts
    ay0, ay1, az0, az1 = F - 2.55, F - .001, G + 2.44, G + 2.86; ax0, ax1 = -6, 1; n = 2 if near else 1
    for j in range(3):
        xa, xb = ax0 + j*7/3, ax0 + (j + 1)*7/3
        for h in range(n):
            f0, f1 = h/n, (h + 1)/n; sag = lambda f: -.05*math.sin(math.pi*f) if n > 1 else 0; pt = lambda x, f: (x, ay1 + (ay0 - ay1)*f, az1 + (az0 - az1)*f + sag(f)); nn = lambda s: (0, -.16*s, .987*s)
            for s in ((1, -1) if mid else (1,)): k.quad(m, [pt(xa, f0), pt(xb, f0), pt(xb, f1), pt(xa, f1)], nn(s), 'cloth', [(0, f0), (1, f0), (1, f1), (0, f1)])
        k.quad(m, [(xa, ay0, az0), (xb, ay0, az0), (xb, ay0 - .012, az0 - .22), (xa, ay0 - .012, az0 - .22)], (0, -1, 0), 'hem'); near and k.quad(m, [(xa, ay0, az0), (xb, ay0, az0), (xb, ay0 - .012, az0 - .22), (xa, ay0 - .012, az0 - .22)], (0, 1, 0), 'hem')
    for x, s in ((ax0, -1), (ax1, 1)): [k.face(m, [(-ay1*100, -x*100, az1*100), (-ay0*100, -x*100, az0*100), (-ay0*100, -x*100, az0*100 - 20), (-ay1*100, -x*100, az1*100 - 14)], (0, -s*d, 0), 'hem', [(0, 0), (1, 0), (1, 1), (0, 1)]) for d in ((1, -1) if mid else (1,))]
    for x in (-5.95, .95):
        k.rod(m, (x, F - 2.5, 0), (x, F - 2.5, az0 - .01), .03, 8 if near else 4)
        if near: k.isle(m, (x - .09, F - 2.59, 0), (x + .09, F - 2.41, .02), {'flrkt': ('steel', (.02, 0, .06, 1))}); k.rod(m, (x, F - .02, G + 2.35), (x, F - 2.5, az0 - .03), .018, 6)
    mid and k.rod(m, (-5.95, F - 2.5, az0 - .025), (.95, F - 2.5, az0 - .025), .022, 6 if near else 3)
    # signs
    k.isle(m, (-4.3, F - .56, T + .25), (-.7, F - .46, T + .99), {'f': 'snack', 'lrt': ('snack', (.02, .02, .05, .9)), 'k': ('snack', (0, 0, .1, .1))}, c)
    k.isle(m, (2.4, F - .05, G + 2.64), (5.4, F - .001, G + 3.06), {'f': 'plate', 'lrtb': ('plate', (.01, .1, .99, .2))}); k.isle(m, (.675, F - .05, G + 1.15), (1.825, F - .001, G + 2.3), {'f': 'chalk', 'lrtb': ('wood', (.1, .1, .2, .3))}, .008 if near else 0)
    # projection booth
    q0, q1, r0, r1, z0, z1 = -5.55, -1.65, -.9, 2.3, T + .24, T + 2.39
    for p, q, u in (((q0, r0), (q1, r0), .36), ((q1, r0), (q1, r1), .1), ((q0, r1), (q0, r0), .55), ((q1, r1), (q0, r1), .2)): k.wall(m, p, q, z0, z1, 'upper', u, (.0, 2.15/2.27))
    k.bar(m, (q0 - .2, r0 - .2, z1), (q1 + .2, r1 + .2, z1 + .16), 'fklr' + 'b', 'cream', .4, c); k.quad(m, [(q0 - .2, r1 + .2, z1 + .16), (q1 + .2, r1 + .2, z1 + .16), (q1 + .2, r0 - .2, z1 + .16), (q0 - .2, r0 - .2, z1 + .16)], (0, 0, 1), 'conc')
    for x in (-4.4, -3.1): k.isle(m, (x - .31, r0 - .04, z0 + 1.2), (x + .31, r0 - .001, z0 + 1.7), {'f': 'glass', 'lrtb': ('glass', (.02, .02, .08, .9))} if near else {'f': 'glass'})
    # what a working place has on its walls: door, meter, vents, air machine, pipe
    e2 = X1 + .001; k.wall(m, (e2 + .03, .55), (e2 + .03, 1.51), G, G + 2.08, 'door'); mid and k.isle(m, (e2, .47, G), (e2 + .06, .55, G + 2.16), {'rfk': ('cream', (.1, 0, .35, .4), True)}); mid and k.isle(m, (e2, 1.51, G), (e2 + .06, 1.59, G + 2.16), {'rfk': ('cream', (.5, 0, .75, .4), True)}); mid and k.isle(m, (e2, .55, G + 2.08), (e2 + .06, 1.51, G + 2.16), {'rtb': ('cream', (.1, 0, .2, .4))})
    if mid:
        k.isle(m, (e2, -1.55, G + 1.25), (e2 + .16, -1.19, G + 1.75), {'r': 'meter', 'fktb': ('spside', (.1, .5, .9, .95))}); k.isle(m, (e2, -.75, G + 2.3), (e2 + .34, .15, G + 2.92), {'r': 'aircon', 'fktb': ('aircon', (.88, .02, .99, .98))})
        k.isle(m, (-6.33, F - .025, G + 2.05), (-5.71, F - .001, G + 2.37), {'f': 'vent', 'lrtb': ('vent', (.01, .02, .05, .9))}); k.isle(m, (e2, 1.75, G + 2.55), (e2 + .025, 2.37, G + 2.87), {'r': 'vent'})
    if near:
        k.rod(m, (e2 + .05, -1.37, G + 1.75), (e2 + .05, -1.37, T), .018, 6); k.rod(m, (X0 - .06, F + .25, G), (X0 - .06, F + .25, T), .045, 8, 'cream'); k.rod(m, (e2 + .2, .15, G + 2.4), (e2 + .05, .3, G + .1), .012, 5, 'rust')
        for z in (.5, 1.7, 2.9): k.bar(m, (X0 - .115, F + .195, G + z), (X0, F + .305, G + z + .03), 'flktb', 'steel', z*.1)
        k.bar(m, (e2, -.7, G + 2.24), (e2 + .3, -.66, G + 2.3), 'fkrb', 'steel'); k.bar(m, (e2, .06, G + 2.24), (e2 + .3, .1, G + 2.3), 'fkrb', 'steel')
    # the voice of the place, on the counter
    k.isle(m, (-1.6, F - .08, G + 1.05), (-1.3, F + .12, G + 1.39), {'f': 'speak', 'lr': 'spside', 't': 'spcap'}, .012 if near else 0)
    # roof frame and the name
    for x in (-1, 1.1, 3.2, 5.3): k.bar(m, (x - .035, .515, z0), (x + .035, .585, z0 + 2.46), 'flrk', 'steel', x*.13); near and k.rod(m, (x, .58, z0 + 1.9), (x, 1.9, z0), .022, 5, 'rust')
    for z in (.39, 1.99): k.bar(m, (-1.2, .47, z0 + z), (5.5, .515, z0 + z + .07), 'ftb' + ('k' if mid else ''), 'steel', z)
    k.isle(m, (6.36, .35, T + .24), (6.62, .8, T + .9), {'fr': ('conc', (.1, .1, .4, .6)), 'lkt': ('conc', (.5, .1, .8, .6))}); near and k.rod(m, (6.49, .57, T + .9), (6.49, .57, T + 1.2), .09, 8, 'steel', cap=None)
    return m


ALL_ = [(0, 0), (1, 0), (1, 1), (0, 1)]


def Popcorn(k, lod):
    m = k.mesh(); c = .012 if lod == 0 else 0
    k.isle(m, (-.31, -.23, 0), (.31, .23, .20), {'fk': 'pop', 'lr': ('pop', (0, 0, .75, 1)), 't': 'black'}, c)
    k.isle(m, (-.33, -.25, .81), (.33, .25, .97), {'fk': 'pop', 'lr': ('pop', (0, 0, .75, 1)), 't': ('red', (.1, 0, .16, 1)), 'b': 'black'}, c)
    for x in (-.29, .29):
        for y in (-.21, .21): k.isle(m, (x - .012, y - .012, .2), (x + .012, y + .012, .81), {'flrk': ('canside', (.1, .3, .5, .6), True)} if lod < 2 else {'f': ('canside', (.1, .3, .5, .6), True)})
    # a heap, higher at the back and left
    n = (6, 3, 1)[lod]; f = lambda u, v: .20 + .205*math.sin(math.pi*min(max(u, 0), 1))**.7*(.45 + .55*v) + .02*math.sin(9*u + 5*v); P = lambda i, j: (-.265 + .53*i/n, -.19 + .38*j/n, f(i/n, j/n) if lod < 2 else .3)
    for i in range(n):
        for j in range(n):
            q = [P(i, j + 1), P(i + 1, j + 1), P(i + 1, j), P(i, j)]; e = .02; no = []
            for a, b in ((i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)): u, v = a/n, b/n; gx, gy = (f(u + e, v) - f(u - e, v))/(2*e*.53), (f(u, v + e) - f(u, v - e))/(2*e*.38); g = math.sqrt(1 + gx*gx + gy*gy); no.append((-gx/g, -gy/g, 1/g))
            k.face(m, [(-p[1]*100, -p[0]*100, p[2]*100) for p in q], [(-v[1], -v[0], v[2]) for v in no], 'corn', [(a/n, 1 - b/n) for a, b in ((i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j))])
    if lod < 2:
        for i in range(n): k.quad(m, [P(i, 0), P(i + 1, 0), (P(i + 1, 0)[0], -.19, .19), (P(i, 0)[0], -.19, .19)], (0, -1, 0), 'corn', [(i/n, .3), ((i + 1)/n, .3), ((i + 1)/n, .8), (i/n, .8)])
        k.rod(m, (0, 0, .64), (0, 0, .76), .085, 10 if lod == 0 else 6, 'canside', cap='black', r2=.11); k.rod(m, (0, 0, .76), (0, 0, .81), .015, 5)
    if lod == 0: k.rod(m, (-.2, -.262, .10), (.2, -.262, .10), .009, 6); [k.bar(m, (x - .008, -.262, .092), (x + .008, -.231, .108), 'lrtb', 'steel') for x in (-.19, .19)]
    return m


def FilmCanRust(k, lod): return FilmCan(k, lod, "canr", "rust")


def FilmCan(k, lod, lid="can", side="canside"):
    """Stands on its edge, the lid to the viewer. The middle of the lid is the origin; the name of its owner is written by the game."""
    m = k.mesh(); n = (22, 12, 7)[lod]; r = .255; s = 1 if side == 'canside' else .19; T = [2*math.pi*(i + .5)/n for i in range(n + 1)]
    k.disc(m, 0, 0, 0, r, n, lid)
    for i in range(n):
        if lod == 2 and math.sin(T[i]) < -.5: continue
        a, b = T[i], T[i + 1]; p = lambda t, y: (-y*100, -r*math.cos(t)*100, r*math.sin(t)*100); o = lambda t: (0, -math.cos(t), math.sin(t))
        k.face(m, [p(a, 0), p(b, 0), p(b, .16), p(a, .16)], [o(a), o(b), o(b), o(a)], side, [(i/n*s, 0), ((i + 1)/n*s, 0), ((i + 1)/n*s, 1), (i/n*s, 1)])
    if lod == 0: k.isle(m, (-.022, -.008, .222), (.022, .05, .262), {'flrt': ('steel', (.03, .1, .035, .6))})
    return m


def SpeakerPost(k, lod):
    m = k.mesh(); c = .008 if lod == 0 else 0
    k.rod(m, (0, 0, 0), (0, 0, .36), .17, (10, 6, 4)[lod], 'conc', r2=.135); k.disc(m, 0, 0, .36, .135, (10, 6, 4)[lod], 'conc', True)
    k.rod(m, (0, 0, .36), (0, 0, 1.36), .035, (8, 5, 3)[lod]); k.isle(m, (-.19, -.05, 1.33), (.19, .05, 1.41), {'flrk': ('steel', (.04, 0, .085, 1)), 't': 'spcap', **({'b': 'spcap'} if lod == 0 else {})}, c)
    for s in (-1, 1):
        k.isle(m, (s*.175 - .115, -.10, 1.01), (s*.175 + .115, .05, 1.32), {'fk': 'speak', 'lr': 'spside', **({'tb': ('spside', (.1, .6, .9, .95))} if lod < 2 else {})}, .014 if lod == 0 else 0)
        if lod == 0: k.rod(m, (s*.175, -.103, 1.066), (s*.175, -.128, 1.066), .016, 8, 'red'); k.disc(m, s*.175, -.128, 1.066, .016, 8, 'red')
    if lod < 2: k.isle(m, (-.10, -.066, 1.42), (.10, -.054, 1.57), {'fk': 'card', **({'lrt': ('steel', (.02, 0, .04, 1))} if lod == 0 else {})})
    if lod == 0:
        k.isle(m, (-.012, -.054, 1.40), (.012, -.03, 1.54), {'lrkt': ('steel', (.02, 0, .03, 1))})
        P = [(-.29, .02, 1.05), (-.335, .0, .92), (-.30, -.02, .72), (-.16, -.03, .60), (-.034, -.01, .66)]       # the cable of the left one
        for a, b in zip(P, P[1:]): k.rod(m, a, b, .008, 4, 'black')
    return m


def TicketBooth(k, lod):
    m = k.mesh(); near, mid = lod == 0, lod < 2; c = .015 if near else 0; W, F, B = 1.1, -.9, 1.1; Z = 2.49
    k.isle(m, (-1.25, -1.15, 0), (1.25, 1.15, .14), {'f': ('conc', (0, .4, 1, .5)), 'k': ('conc', (0, .5, 1, .6)), 'lr': ('conc', (0, .3, .9, .4)), 't': 'conc'}, c)
    for p, q, u in (((-W, F), (W, F), .05), ((W, F), (W, B), .36), ((-W, B), (-W, F), .70), ((W, B), (-W, B), .10)): k.plaster(m, p, q, .14, Z, u, .14)
    f = F - .03; k.isle(m, (-W - .01, f, .14), (W + .01, F - .001, 1.09), {'f': ('front', (0, 0, .76, 1)), 'lr': ('front', (0, .1, .01, .9)), 't': ('red', (.1, 0, .36, .2))})
    k.isle(m, (-.675, F - .03, 1.16), (.675, F - .001, 2.11), {'f': 'window', **({'lrt': ('window', (.02, .005, .98, .04))} if mid else {})}); k.bar(m, (-.82, F - .32, 1.092), (.82, F, 1.158), 'flrtb', 'wood', .3, c)
    for x in ((-.42, -.21, .21, .42) if mid else ()): k.rod(m, (x, F - .06, 1.158), (x, F - .06, 2.13), .010, 6 if near else 3)
    if mid: k.bar(m, (-.70, F - .075, 2.12), (.70, F - .045, 2.15), 'ftblr', 'steel', .4)
    k.bar(m, (-1.4, -1.2, Z), (1.4, 1.4, Z + .16), 'fklrb', 'cream', .55, c); k.quad(m, [(-1.4, 1.4, Z + .16), (1.4, 1.4, Z + .16), (1.4, -1.2, Z + .16), (-1.4, -1.2, Z + .16)], (0, 0, 1), 'conc')
    k.isle(m, (-1.25, -1.27, Z - .05), (1.25, -1.21, Z + .37), {'f': 'blue', 'lrtbk': ('blue', (.01, .02, .06, .1))} if mid else {'f': 'blue'}); k.isle(m, (-.45, F - .05, 2.20), (.45, F - .001, 2.38), {'f': 'tag', **({'lrtb': ('tag', (.01, .1, .03, .9))} if mid else {})})
    if mid:
        k.wall(m, (.48, B + .03), (-.48, B + .03), .14, 2.22, 'door'); k.isle(m, (.48, B, .14), (.55, B + .06, 2.29), {'klr': ('cream', (.1, 0, .35, .3), True)}); k.isle(m, (-.55, B, .14), (-.48, B + .06, 2.29), {'klr': ('cream', (.5, 0, .75, .3), True)}); k.isle(m, (-.48, B, 2.22), (.48, B + .06, 2.29), {'kb': ('cream', (.1, 0, .2, .3))})
        k.isle(m, (W, -.2, 1.30), (W + .16, .16, 1.80), {'r': 'meter', 'fktb': ('spside', (.1, .5, .9, .95))}); k.isle(m, (-W - .025, -.1, 1.98), (-W, .52, 2.30), {'l': 'vent', **({'fktb': ('vent', (.01, .02, .05, .9))} if near else {})})
    if near:
        k.rod(m, (W + .05, -.02, 1.8), (W + .05, -.02, Z), .016, 6); k.rod(m, (W + .05, .95, .14), (W + .05, .95, Z), .04, 8, 'cream')
        for x in (-1.0, 1.0): k.bar(m, (x - .02, -1.21, Z - .02), (x + .02, -1.2, Z + .3), 'lr', 'steel')
        for x in (-.55, .55): k.bar(m, (x - .018, F - .26, .93), (x + .018, f, 1.092), 'flrb', 'steel', .2)
    return m


def MovieScreen(k, lod):
    m = k.mesh(); W, H, Z = 31, 13.6, 4.1; nx, ny = 12, 6; w, h = W/nx, H/ny; gone = {(11, 5), (10, 5), (0, 1)}; mid = lod < 2
    for i in range(nx):
        for j in range(ny):
            if (i, j) in gone: continue
            x, z = -W/2 + i*w, Z + j*h; q = (i*7 + j*5 + i*j) % 4; u, v = (q % 2)/2, (q//2)/2; s = [(u + a*.5, v + b*.5) for a, b in ALL_]; s = [s[1], s[0], s[3], s[2]] if (i + j) % 3 == 0 else s
            k.quad(m, [(x, 0, z + h), (x + w, 0, z + h), (x + w, 0, z), (x, 0, z)], (0, -1, 0), 'screen', s); mid and k.quad(m, [(x, .07, z + h), (x + w, .07, z + h), (x + w, .07, z), (x, .07, z)], (0, 1, 0), 'screen', s)
            if mid:                                           # thickness where a panel has no neighbour
                for di, dj, p, n in ((1, 0, [(x + w, 0, z + h), (x + w, .07, z + h), (x + w, .07, z), (x + w, 0, z)], (1, 0, 0)), (-1, 0, [(x, .07, z + h), (x, 0, z + h), (x, 0, z), (x, .07, z)], (-1, 0, 0)), (0, 1, [(x, .07, z + h), (x + w, .07, z + h), (x + w, 0, z + h), (x, 0, z + h)], (0, 0, 1)), (0, -1, [(x, 0, z), (x + w, 0, z), (x + w, .07, z), (x, .07, z)], (0, 0, -1))):
                    if not (0 <= i + di < nx and 0 <= j + dj < ny) or (i + di, j + dj) in gone: k.quad(m, p, n, 'cream', [(0, 0), (.3, 0), (.3, .3), (0, .3)])
    b = W/6.2
    for i in range(7):
        x = (i - 3)*b; k.bar(m, (x - .16, .29, .5), (x + .16, .61, Z + H - .2), 'fklr' if mid else 'fl', 'steel', i*.13); mid and k.quad(m, [(x - .16, .61, Z + H - .2), (x + .16, .61, Z + H - .2), (x + .16, .29, Z + H - .2), (x - .16, .29, Z + H - .2)], (0, 0, 1), 'steel', [(0, 0), (.04, 0), (.04, 1), (0, 1)])
        if lod == 0:                                          # the web of an H section: a dark hollow at both sides
            for s in (-1, 1): k.quad(m, [(x + s*.161, .33, 4), (x + s*.161, .57, 4), (x + s*.161, .57, .55), (x + s*.161, .33, .55)] if s > 0 else [(x - .161, .57, 4), (x - .161, .33, 4), (x - .161, .33, .55), (x - .161, .57, .55)], (s, 0, 0), 'rust', [(0, 0), (0, 1), (.4, 1), (.4, 0)])
        k.isle(m, (x - .55, -.45, 0), (x + .55, 1.15, .5), {'flrk': ('conc', (.1, .2, .5, .5)), 't': ('conc', (.1, .1, .6, .9))}, .02 if lod == 0 else 0)
        k.rod(m, (x, 4.8, .1), (x, .6, Z + H*.62), .11, (8, 5, 3)[lod], 'steel', i*.2); k.isle(m, (x - .4, 4.4, 0), (x + .4, 5.2, .3), {'flrkt': ('conc', (.5, .4, .85, .8))}) if mid else None
        if lod == 0: [k.isle(m, (x - .24, .21, .5), (x + .24, .69, .525), {'flrkt': ('steel', (.05, 0, .10, 1))})]; [k.rod(m, (x + a*.19, .45 + c*.19, .525), (x + a*.19, .45 + c*.19, .57), .022, 6, 'rust', cap='rust') for a in (-1, 1) for c in (-1, 1)]
        if i < 6 and mid:
            for s in (0, 1): k.rod(m, (x + s*b, .40 + s*.1, .75), (x + (1 - s)*b, .40 + s*.1, Z - .25), .04, 5 if lod == 0 else 3, 'rust', i*.11)
    for j in range(5 if mid else 2): z = Z + .3 + j*(H/4.4 if mid else H*.9); k.bar(m, (-W/2, .18, z), (W/2, .32, z + .16), 'ftb' + 'k', 'steel', j*.21)
    k.bar(m, (-W/2 - .15, -.25, Z - .24), (W/2 + .15, .05, Z - .02), 'fblrt', 'rust', .2)
    if mid:                                                   # walkway of the painter, with its rail, and a ladder up to it
        for x in range(13): k.rod(m, (-W/2 + .1 + x*2.56, -.23, Z - .02), (-W/2 + .1 + x*2.56, -.23, Z + .5), .014, 4 if lod == 0 else 3)
        k.rod(m, (-W/2 + .1, -.23, Z + .5), (W/2 - .1, -.23, Z + .5), .014, 4 if lod == 0 else 3)
        for s in (-1, 1): k.bar(m, (W/2 - 1.2 + s*.2 - .02, -.30, .4), (W/2 - 1.2 + s*.2 + .02, -.255, Z + .5), 'flrk', 'steel', .3)
        if lod == 0: [k.rod(m, (W/2 - 1.4, -.28, .7 + r*.32), (W/2 - 1.0, -.28, .7 + r*.32), .013, 4) for r in range(12)]
    return m


def MarqueeSign(k, lod):
    m = k.mesh(); near, mid = lod == 0, lod < 2; c = .02 if near else 0
    for x in (-2.3, 2.3):
        k.bar(m, (x - .08, -.08, 0), (x + .08, .08, 2.1), 'flrk', 'steel', x*.1, .01 if near else 0)
        if near: k.isle(m, (x - .2, -.2, 0), (x + .2, .2, .03), {'flrkt': ('steel', (.05, 0, .1, 1))}); [k.rod(m, (x + a*.15, b*.15, .03), (x + a*.15, b*.15, .07), .018, 6, 'rust', cap='rust') for a in (-1, 1) for b in (-1, 1)]
        if mid: k.rod(m, (x, .06, 1.5), (x, .9, .02), .035, 6 if near else 3, 'steel')
    k.isle(m, (-2.7, -.175, 2.1), (2.7, .175, 4.1), {'fk': 'marquee', 'lr': ('red', (.1, 0, .16, 1)), 'tb': ('red', (.1, 0, .73, 1))}, c)
    if mid:                                                   # a raised frame that keeps the lamps
        for z0, z1 in ((2.1, 2.2), (4.0, 4.1)): k.bar(m, (-2.7, -.225, z0), (2.7, -.18, z1), 'ftblr', 'red', z0*.1)
        for x0, x1 in ((-2.7, -2.6), (2.6, 2.7)): k.bar(m, (x0, -.225, 2.2), (x1, -.18, 4.0), 'flr', 'red', .4)
        # arrow on the roof that points at the screen
        k.quad(m, [(-1.1, -.03, 4.62), (.5, -.03, 4.62), (.5, -.03, 4.38), (-1.1, -.03, 4.38)], (0, -1, 0), 'red', [(.2, 0), (.39, 0), (.39, 1), (.2, 1)]); k.face(m, [(3, -50, 480), (3, -110, 450), (3, -50, 420)], (1, 0, 0), 'red', [(.4, 0), (.47, .5), (.4, 1)]); k.quad(m, [(.5, .03, 4.62), (-1.1, .03, 4.62), (-1.1, .03, 4.38), (.5, .03, 4.38)], (0, 1, 0), 'red', [(.2, 0), (.39, 0), (.39, 1), (.2, 1)]); k.face(m, [(-3, -50, 480), (-3, -110, 450), (-3, -50, 420)], (-1, 0, 0), 'red', [(.4, 0), (.47, .5), (.4, 1)])
        for x in (-.7, .3): k.bar(m, (x - .025, -.025, 4.1), (x + .025, .025, 4.6), 'flrk', 'steel')
    return m


def chair(k, lod, region):
    m = k.mesh(); near = lod == 0; e = (region, (.02, .02, .98, .10)); c = .008 if near else 0
    k.isle(m, (-.22, -.21, .42), (.22, .21, .45), {'t': region, 'b': region, 'flrk': e}, c)
    a = math.radians(10); s, o = math.sin(a), math.cos(a); y, z = .20, .45; h = .40                     # leaning back
    P = lambda x, up, d: (x, y + up*s + d*o, z + up*o - d*s)
    k.quad(m, [P(-.21, h, 0), P(.21, h, 0), P(.21, 0, 0), P(-.21, 0, 0)], (0, -o, s), region); k.quad(m, [P(.21, h, .025), P(-.21, h, .025), P(-.21, 0, .025), P(.21, 0, .025)], (0, o, -s), region)
    k.quad(m, [P(-.21, h, .025), P(.21, h, .025), P(.21, h, 0), P(-.21, h, 0)], (0, s, o), region, [(.02, .02), (.98, .02), (.98, .08), (.02, .08)])
    if lod < 2: [k.quad(m, [P(t*.21, h, 0), P(t*.21, h, .025), P(t*.21, 0, .025), P(t*.21, 0, 0)], (t, 0, 0), region, [(.02, .02), (.06, .02), (.06, .98), (.02, .98)]) for t in (-1, 1)]
    leg = (region, (.02, .03, .09, .97))
    for x in (-1, 1):
        for q in (-1, 1):                                     # legs open towards the floor
            top, bot = (x*.19, q*.18), (x*.225, q*.215); t = .021
            for n, d in (((1, 0), (0, 1)), ((-1, 0), (0, -1)), ((0, 1), (-1, 0)), ((0, -1), (1, 0))) if lod < 2 else (((0, -1), (1, 0)), ((x, 0), (0, x))):
                p = lambda b, g, zz: (b[0] + n[0]*t + d[0]*g*t, b[1] + n[1]*t + d[1]*g*t, zz); k.quad(m, [p(top, -1, .42), p(top, 1, .42), p(bot, 1, 0), p(bot, -1, 0)], (*n, 0), region, [(.02, .03), (.09, .03), (.09, .97), (.02, .97)])
        if lod < 2: k.isle(m, (x*.24 - .022, -.20, .62), (x*.24 + .022, .235, .645), {'tb': (region, (.02, .1, .09, .9)), 'flr': e}, .006 if near else 0); k.isle(m, (x*.24 - .02, -.19, .45 - .02), (x*.24 + .02, -.15, .62), {'flrk': leg})
    return m


def PlasticChair(k, lod): return chair(k, lod, 'plastic')
def PlasticChairRed(k, lod): return chair(k, lod, 'plasticr')


def PlasticTable(k, lod):
    m = k.mesh(); n = (24, 12, 8)[lod]; e = 'plain'
    k.rod(m, (0, 0, .70), (0, 0, .735), .46, n, e); k.disc(m, 0, 0, .735, .46, n, 'top', True)
    if lod < 2: k.face(m, [(46*math.cos(-2*math.pi*(i + .5)/n), 46*math.sin(-2*math.pi*(i + .5)/n), 70) for i in range(n)], (0, 0, -1), 'top', [(.5 + .49*math.cos(2*math.pi*(i + .5)/n), .5 + .49*math.sin(2*math.pi*(i + .5)/n)) for i in range(n)])
    k.rod(m, (0, 0, .03 if lod < 2 else 0), (0, 0, .70), .035, (10, 5, 4)[lod], e)
    for i in range(4):
        a = math.pi/4 + i*math.pi/2; c, s = math.cos(a), math.sin(a); r = .30; w = .03; q = lambda u, v, z: (c*u - s*v, s*u + c*v, z)
        k.quad(m, [q(.0, w, .09), q(r, w*.8, .03), q(r, -w*.8, .03), q(.0, -w, .09)], (c*.2, s*.2, .96), e)
        for t in (1, -1) if lod < 2 else (): k.quad(m, [q(.0, t*w, .09), q(r, t*w*.8, .03), q(r, t*w*.8, 0), q(.0, t*w, .0)], (-s*t, c*t, 0), e)
        if lod < 2: k.quad(m, [q(r, w*.8, .03), q(r, -w*.8, .03), q(r, -w*.8, 0), q(r, w*.8, 0)], (c, s, 0), e)
    return m

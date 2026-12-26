"""Inside of the large container: walls, ceiling and floor with their detail in the textures, triangles only on what stands out.
Same axes and pivot as the container. Nothing here changes a size of the shell, the lift shaft or a collision."""
import math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path += [str(ROOT/'Assets/Environments/Shared/SteelProps'), str(HERE)]
from steel import Steel  # noqa: E402
from lightmap import second  # noqa: E402


class Inside(Steel):
    def _object(self, mesh, name, pivot):
        o = super()._object(mesh, name, pivot); x, y, w, h = self.regions['lamp']; second(o, (x/1024, y/1024, (x + w)/1024, (y + h)/1024)); return o


kit = Inside(__file__); TILE, FL, TOP = 261, 16, 277.6
Y, X0, X1 = 238.7, -603.7, 584                 # inner faces of the shell
PIT = (-595, -285, -160, 160); LIFT = -265     # shaft, and the front of the lift


def strip(m, p, q, z0, z1, n, region, at=0, v=(0, 1)):
    """Upright strip that repeats along the wall, seen from inside, from p to q left to right."""
    g = ((q[0] - p[0])**2 + (q[1] - p[1])**2)**.5/TILE; kit.face(m, [(*p, z0), (*q, z0), (*q, z1), (*p, z1)], n, region, [(at, v[1]), (at + g, v[1]), (at + g, v[0]), (at, v[0])])


def shelf(m, a, b, z, n, region, v):
    """Narrow level face, a and b opposite corners in plan, long side along x."""
    g = (b[0] - a[0])/TILE; kit.face(m, [(a[0], a[1], z), (b[0], a[1], z), (b[0], b[1], z), (a[0], b[1], z)], (0, 0, n), region, [(0, v[0]), (g, v[0]), (g, v[1]), (0, v[1])])


def tag(m, s, x, z1, w, h, region, off=.35):
    """Plate on a side wall, x its middle, read from inside."""
    y = s*(Y - off); a, b = (x + w/2, x - w/2) if s > 0 else (x - w/2, x + w/2); kit.face(m, [(a, y, z1), (b, y, z1), (b, y, z1 - h), (a, y, z1 - h)], (0, -s, 0), region, [(0, 0), (1, 0), (1, 1), (0, 1)])


def build(lod):
    m = kit.mesh(); ends = [(X1, X0) if s > 0 else (X0, X1) for s in (1, -1)]
    for s, (a, b) in zip((1, -1), ends):
        near = 'r' if s > 0 else 'l'; k = Y - 1.6; t = Y - 1.4; at = .2 + .37*(s > 0)
        if lod == 2: strip(m, (a, s*Y), (b, s*Y), FL, TOP, (0, -s, 0), 'wall', at); continue
        for p, q in ((a, LIFT), (LIFT, b)): strip(m, (p, s*Y), (q, s*Y), 38 if X1 in (p, q) else FL, TOP, (0, -s, 0), 'wall', at + abs(p - a)/TILE)      # whole sheet behind the lift, seen through its glass
        a = X1 if s > 0 else LIFT; b = LIFT if s > 0 else X1                                     # behind the lift the wall stays plain
        strip(m, (a, s*k), (b, s*k), FL, 38, (0, -s, 0), 'kick', at)
        if lod == 0: shelf(m, (LIFT, min(s*k, s*Y)), (X1, max(s*k, s*Y)), 38, 1, 'kick', (.01, .06))
        for z0, z1 in ((103, 114), (196, 207)):                                                    # rails for load straps, the lower one in line with the handrail of the lift
            strip(m, (a, s*t), (b, s*t), z0, z1, (0, -s, 0), 'track', at)
            if lod == 0: y0, y1 = sorted((s*t, s*Y)); shelf(m, (LIFT, y0), (X1, y1), z1, 1, 'track', (.02, .12)); shelf(m, (LIFT, y0), (X1, y1), z0, -1, 'track', (.88, .98))
    strip(m, (X0, -Y), (X0, Y), FL, TOP, (1, 0, 0), 'wall', .45)
    for s in (1, -1): g = (X1 - X0)/TILE; kit.face(m, [(X0, s*Y, TOP), (X1, s*Y, TOP), (X1, 0, TOP), (X0, 0, TOP)], (0, 0, -1), 'ceil', [(0, 0), (g, 0), (g, 1), (0, 1)])
    # floor: planks along the container, cut round the shaft
    def boards(x0, x1, y0, y1):
        n = max(1, round((y1 - y0)/60)); d = (y1 - y0)/n
        for i in range(n):
            u = (i*.37 + .13) % 1; v = min(1, d/60); g = (x1 - x0)/TILE; kit.face(m, [(x0, y0 + i*d, FL), (x1, y0 + i*d, FL), (x1, y0 + (i + 1)*d, FL), (x0, y0 + (i + 1)*d, FL)], (0, 0, 1), 'floor', [(u, 0), (u + g, 0), (u + g, v), (u, v)])
    if lod < 2: boards(PIT[1], 604, -Y, Y); boards(PIT[0], PIT[1], -Y, PIT[2]); boards(PIT[0], PIT[1], PIT[3], Y)
    else: boards(LIFT, 604, -Y, Y)
    if lod < 2:                                             # checker plates at the doors and before the lift, yellow edge inwards to the room
        for x0, x1, v0, v1 in ((LIFT + .5, LIFT + 28, 1, 0), (574, 602, 0, 1)):
            z = FL + .4; y = 226 if x0 > 0 else 107; g = 2*y/TILE; kit.face(m, [(x0, -y, z), (x1, -y, z), (x1, y, z), (x0, y, z)], (0, 0, 1), 'tread', [(0, v0), (0, v1), (g, v1), (g, v0)])
        tag(m, 1, -60, 192, 90, 30, 'way'); tag(m, -1, 455, 190, 40, 52, 'notice')
    # two lamps under the ceiling, their pipe and the switch by the doors
    for x in (20, 390):
        kit.bx(m, (x - 8, -58, TOP - 7), (x + 8, 58, TOP), {'fklr' if lod < 2 else 'fk': ('galv', (0, .05, 1, .5))}, 0); kit.face(m, [(x - 8, -58, TOP - 7), (x + 8, -58, TOP - 7), (x + 8, 58, TOP - 7), (x - 8, 58, TOP - 7)], (0, 0, -1), 'lamp', [(0, 0), (0, 1), (1, 1), (1, 0)])
    if lod == 2: return {'Room': m}
    # a pipe is one face from below at a distance
    pipe = ('galv', (.38, .1, .6, .9)); x = 520; s = -1; y0, y1 = -Y, -Y + 2.4
    for a, b in ((28, 382), (398, x + 1.2)): kit.bx(m, (a, -1.2, TOP - 2.4), (b, 1.2, TOP), {'lrb' if lod == 0 else 'b': pipe})
    kit.bx(m, (x - 1.2, y0, TOP - 2.4), (x + 1.2, -1.2, TOP), {'fkb' if lod == 0 else 'b': pipe}); kit.bx(m, (x - 1.2, y0, 158), (x + 1.2, y1, TOP - 2.4), {'fkl' if lod == 0 else 'l': pipe})
    kit.bx(m, (x - 9, y0, 132), (x + 9, -Y + 7, 158), {'l': 'case', 'fktb': ('case', (.02, .1, .1, .9))}, .5 if lod == 0 else 0)
    # fire bottle on the other side of the doors
    x, y = 520, Y - 9.5; n = 12 if lod == 0 else 5
    for i in range(n):
        p, q = [2*math.pi*k/n for k in (i, i + 1)]; u0 = 1 - ((i + round(n*.75)) % n)/n; u1 = u0 - 1/n      # its label looks into the room
        P = lambda k, r, z: (x + r*math.cos(k), y + r*math.sin(k), z); N = lambda k: (math.cos(k), math.sin(k), 0)
        kit.face(m, [P(p, 7.5, 92), P(q, 7.5, 92), P(q, 7.5, 138), P(p, 7.5, 138)], [N(p), N(q), N(q), N(p)], 'bottle', [(u0, 1), (u1, 1), (u1, 0), (u0, 0)])
        kit.face(m, [P(p, 7.5, 138), P(q, 7.5, 138), P(q, 2.4, 144), P(p, 2.4, 144)], [N(p), N(q), N(q), N(p)], 'bottle', [(u0, .02), (u1, .02), (u1, .001), (u0, .001)])
    if lod: return {'Room': m}
    kit.bx(m, (x - 2.2, y - 2.2, 144), (x + 2.2, y + 2.2, 149), {'fklrt': 'black'}); kit.bx(m, (x - 1.2, y - 11, 149), (x + 1.2, y + 3, 150.6), {'fklrtb': 'black'}); kit.bx(m, (x - 8, y - 1, 104), (x + 8, Y, 107), {'fktb': ('galv', (0, .1, .2, .9))})
    return {'Room': m}


kit.done(build)

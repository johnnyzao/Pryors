"""Open plot wall: one bay between two pillars, 532 cm from pillar centre to pillar centre, 300 high.
Unreal axes in cm: street +X, viewer's left +Y, ground z 0. The bay is drawn with a pillar at y 266 and a corner at y -266; each part has its own pivot."""
import sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'Assets/Environments/Shared/SteelProps'))
from steel import Steel  # noqa: E402
kit = Steel(__file__)
B, TILE = 266, 266                    # half a bay, one repeat of the strips
TOP, LOW = 120, 112                   # coping top, wall top
P = 30                                # half width of every pillar, gate ones included


def run(m, x0, z0, x1, z1, n, region, at, y=B, v=(0, 1)):
    """Face along the wall. (x0, z0) is its upper or outer edge. Read from the side the normal points to."""
    s = -1 if n[0] >= 0 and not (n[2] and n[0] == 0 and n[2] < 0) else 1; u = lambda q: at + s*q/TILE
    kit.face(m, [(x0, y, z0), (x0, -y, z0), (x1, -y, z1), (x1, y, z1)], n, region, [(u(y), v[0]), (u(-y), v[0]), (u(-y), v[1]), (u(y), v[1])])


def base(m, lod):
    for s, at in ((1, .5), (-1, .13)):
        run(m, s*12, LOW, s*12, 0, (s, 0, 0), 'wall', at)
        c = 1 if lod == 0 else 0; run(m, s*17, TOP - c, s*17, LOW, (s, 0, 0), 'edge', at, v=(c/8, 1))
        if c: run(m, s*16, TOP, s*17, TOP - 1, (s*.707, 0, .707), 'edge', at, v=(0, .15))
        if lod < 2: run(m, s*17, LOW, s*12, LOW, (0, 0, -1), 'edge', at, v=(.2, .8))
    c = 1 if lod == 0 else 0; run(m, 17 - c, TOP, -17 + c, TOP, (0, 0, 1), 'coping', .5)


def pillar(m, y, d, lod):
    """d: half depth. The four faces carry different sheets, so neighbours never look alike."""
    c = .9 if lod == 0 else 0; f = {'f': 'front', 'k': 'back'}
    f |= {'l': 'side', 'r': ('side', (1, 0, 0, 1))} if d < P else {'l': 'back', 'r': 'front'}
    kit.bx(m, (-d, y - P, 0), (d, y + P, 292), f, c)
    e = P + 5; a = d + 5; j = lambda w, s: ('edge', (s, 0, s + 2*w/TILE, 1))
    kit.bx(m, (-a, y - e, 292), (a, y + e, 300), {'f': j(e, .05), 'k': j(e, .30), 'l': j(a, .55), 'r': j(a, .02), 't': 'cap', **({'b': 'cap'} if lod < 2 else {})}, c)


def square(m, x, y, h, z0, z1, region, faces='fklr', top=None):
    """Square tube standing up, each side with its own quarter of the island."""
    i = {'f': 0, 'r': 1, 'k': 2, 'l': 3}; f = {k: (region, (i[k]/4 + .01, 0, i[k]/4 + .24, 1)) for k in faces}
    if top: f['t'] = (region, (.02, .02, .23, .04))
    kit.bx(m, (x - h, y - h, z0), (x + h, y + h, z1), f)


def prism(m, y, h, region):
    """Bar seen from far: flat to the street, two slanted sides behind. Same width from every side."""
    a, b, c = (h, y + h), (h, y - h), (-h, y); g = .7
    for (p, q), n, k in (((a, b), (1, 0, 0), 0), ((b, c), (-.45, -.9, 0), 1), ((c, a), (-.45, .9, 0), 2)):
        kit.face(m, [(*p, 295), (*q, 295), (*q, TOP), (*p, TOP)], n, region, [(k/4 + .01, 0), (k/4 + .24, 0), (k/4 + .24, 1), (k/4 + .01, 1)])


def rail(m, y0, y1, z, flip, ends=False):
    v = lambda i: (i/4 + .01, i/4 + .24); lo, hi = (-2.5, y0, z), (2.5, y1, z + 5); t = lambda i: ('rail', (1, v(i)[0], 0, v(i)[1]) if flip else (0, v(i)[0], 1, v(i)[1]))
    kit.bx(m, lo, hi, {'f': t(0), 't': t(1), 'k': t(2), 'b': t(3)})


def bars(m, lod):
    n = 17 if lod < 2 else 9; a, b = P, B*1 - 4                        # from pillar face to slim post, measured from the pillar centre
    for s in (1, -1):
        for i in range(n):
            y = s*(B - a - (i + .5)*(b - a)/n); r = f'bar{(i*5 + (s > 0)*2) % 6}'
            if lod == 0: square(m, 0, y, 1.5, TOP, 295, r, top=True)
            else: prism(m, y, 1.5 if lod == 1 else 2.7, r)
        if lod == 0:
            y0, y1 = sorted((s*4, s*(B - a + .5)))
            for z in (134, 272):
                rail(m, y0, y1, z, s < 0); p0, p1 = sorted((s*(B - a + 5), s*(B - a - 1.2)))        # plate bolted to the pillar
                kit.bx(m, (-5, p0, z - 3.5), (5, p1, z + 8.5), {('r' if s > 0 else 'l'): 'plate', 'fktb': ('plate', (.3, .4, .7, .6))})
    if lod:
        for z in (134, 272): rail(m, -B + a, B - a, z, False)


def post(m, lod):
    square(m, 0, 0, 4, TOP, 295, 'post', top=lod < 2)
    if lod == 0: kit.bx(m, (-7, -7, TOP), (7, 7, TOP + 1), {'t': 'plate', 'fklr': ('plate', (.3, .4, .7, .6))})


def build(lod):
    M = {k: kit.mesh() for k in ('Base', 'Bars', 'Post', 'Pillar', 'Corner')}
    base(M['Base'], lod); bars(M['Bars'], lod); post(M['Post'], lod); pillar(M['Pillar'], B, 22, lod); pillar(M['Corner'], -B, P, lod); return M


kit.done(build)

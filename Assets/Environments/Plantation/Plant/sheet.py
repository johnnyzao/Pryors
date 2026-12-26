"""Sheet of the plantation plant, 1024 x 1024: T_PlantationPlant_* and regions.json. python sheet.py. The alpha of BaseColor cuts the leaves.
The relief is drawn here as heights in metres, then worked by surface.py. Chosen by the player: coca, left side of ../imagem/conceito/planta-1.jpg"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
from packsheet import pack  # noqa: E402
N = 1024; step = lambda v, a, b: (lambda t: t*t*(3 - 2*t))(np.clip((v - a)/(b - a), 0, 1))
def noise(seed, h, w, s): v = gaussian_filter(np.random.default_rng(seed).standard_normal((h, w)), s, mode='wrap'); return v/v.std()
rgba = lambda c, a=1.: Image.fromarray((np.dstack([np.clip(c, 0, 1), np.ones(c.shape[:2])*a])*255).astype('u1'), 'RGBA')
mix = lambda c, k, to: c*(1 - np.clip(k, 0, 1)[..., None]) + np.asarray(to)*np.clip(k, 0, 1)[..., None]


def save(name, H, width, height):
    H = H - H.min(); d = float(H.max()); Image.fromarray((H/d*65535 + .5).astype('u2')).save(HERE/f'maps/{name}.png'); (HERE/f'maps/{name}.json').write_text(json.dumps(dict(width_m=width, height_m=height, depth_m=d)))


LEAVES = {'young': ([.42, .56, .20], 0), 'mid': ([.235, .42, .135], 0), 'dark': ([.145, .30, .115], 0), 'turn': ([.42, .47, .13], .55), 'yellow': ([.66, .53, .14], .8), 'dry': ([.40, .27, .135], 1)}
LW, LH = 120, 256; CUT = {}


def leaf(name, colour, age, seed):
    """Lens shape inside the polygon of the mesh: base at the bottom, tip at the top. Veins, blade domed between them."""
    h, w = 512, 240; y, x = np.mgrid[0:h, 0:w]; t = 1 - (y + .5)/h; u = ((x + .5)/w - .5)*2; r = np.random.default_rng(seed)
    wave = np.interp(t, np.linspace(0, 1, 14), r.uniform(-.03, .03, 14)); half = np.clip(np.sin(np.pi*np.clip(t, 0, 1)**.92)**.78*(.93 + wave) - .02, 0, 1); s = np.abs(u)
    along = t - s*.34; k = 9.0; f = (along*k) % 1; vein = np.exp(-(np.minimum(f, 1 - f)/.10)**2)*step(half - s, 0, .25)*step(t, .05, .15); rib = np.exp(-(u/.045)**2)*(1.15 - t*.6); side = np.exp(-((s - .46)/.03)**2)*.35*step(half, .5, .8)      # the two faint lines beside the rib of a coca leaf
    dome = np.sin(np.pi*f)**.7*(1 - np.exp(-(s/.12)**2)); H = dome*.00042 - vein*.0002 - rib*.0008 - side*.0002 + noise(seed, h, w, 2.2)*.00005 + (noise(seed + 9, h, w, 14)*.0002)
    save('leaf_' + name, H, .042, .09); c = np.ones((h, w, 3))*np.array(colour)*(1 + noise(seed + 1, h, w, 12)*.05 + dome*.10 - .05)[..., None]; pale = np.clip(np.array(colour)*1.25 + .10, 0, 1)
    c = mix(c, np.clip(rib*.85 + vein*.42 + side*.3, 0, 1), pale); edge = step(s/np.maximum(half, .02), .62, 1.0)
    if age: b = np.clip(edge*.7 + (noise(seed + 2, h, w, 16) > 1.0 - age*.5)*.55 + step(t, .75, 1)*.5, 0, 1)*age; c = mix(c, gaussian_filter(b, 3), [.37, .24, .10])
    else: c = mix(c, edge*.30, np.array(colour)*1.22)
    bite = np.zeros((h, w))
    if name in ('turn', 'dry', 'dark'):
        for _ in range(2 if name != 'dark' else 1): a, sd = r.uniform(.3, .8), r.choice([-1, 1]); bite = np.maximum(bite, step(.11 - np.hypot((u - sd*np.sin(np.pi*a)*.88)*.47, t - a), 0, .012))
    CUT['leaf_' + name] = np.clip((half - s)*w*.25 + .5, 0, 1)*(1 - bite); return rgba(c, 0)


def turned(name, h, w, width, height, rings):
    """Clay thrown on a wheel: rings, dents, a few chips on the edges."""
    y = np.linspace(0, 1, h)[:, None]; H = np.sin(y*rings*2*np.pi)*.00007 + noise(5, h, w, (3, 160))*.00007 + noise(6, h, w, 14)*.00012; k = noise(7, h, w, (5, 8)); H = H - (k > 2.55)*.0014
    if name == 'rim': H = H - step(np.abs(y - .5), .40, .5)*.0025
    save(name, H, width, height); c = np.ones((h, w, 3))*np.array([.50, .325, .245])*(1 + noise(8, h, w, 26)*.045 + noise(9, h, w, (3, 160))*.015)[..., None]
    lime = step(noise(10, h, w, (22, 120)) + noise(11, h, w, 9)*.35 + (np.abs(y - .62)*-3.2 + 1.5 if name == 'pot' else -.2), .4, 3.2)*.62*(.75 + .25*np.clip(noise(12, h, w, 3)*.6 + .5, 0, 1)); c = mix(c, lime, [.80, .735, .64]); damp = step(y, .72, 1)*.32 if name == 'pot' else np.zeros((h, 1)); c = mix(c, damp*np.ones((h, w)), [.27, .15, .10])
    return rgba(mix(c, (k > 2.55)*.8, [.68, .42, .30]))


def soil(name, dry):
    n = 440; r = np.random.default_rng(3); H = noise(20, n, n, 7)*.0016 + noise(21, n, n, 2.5)*.0009; y, x = np.mgrid[0:n, 0:n]; top = np.zeros((n, n))
    for _ in range(150):                                            # crumbs and small stones
        a, b, q = r.uniform(0, n), r.uniform(0, n), r.uniform(4, 13); d = np.hypot(x - a, (y - b)*r.uniform(.8, 1.3))/q; top = np.maximum(top, np.sqrt(np.clip(1 - d**2, 0, 1))*q*.00030)
    H = H + top; stone = step(top, .0022, .0028)
    if dry: v = np.abs(noise(22, n, n, 17)); H = H*.6 - np.exp(-(v/.055)**2)*.0035
    save(name, H, .28, .28); c = np.ones((n, n, 3))*np.array([.30, .225, .16] if dry else [.155, .105, .072])*(1 + noise(23, n, n, 5)*.14)[..., None]; return rgba(mix(c, stone*.7, [.50, .44, .36] if dry else [.36, .31, .25]))


def bark(name, colour, seed):
    h, w = 80, 1024; H = noise(seed, h, w, (1.5, 26))*.0002
    for x in np.linspace(40, w - 40, 11): H = H + np.exp(-((np.arange(w) - x)/7)**2)[None]*.0009
    save(name, H, .60, .047); return rgba(np.ones((h, w, 3))*np.array(colour)*(1 + noise(seed + 1, h, w, (2, 18))*.12)[..., None])


def items():
    clay = dict(tile='x', colour=[.50, .325, .245], seed=4, chip=0, rust=0, run=0, ground=0, grime=.12, edge=.16, fade=.06, rough=.82, grain=.05, streak=0, shade=.7); wood = dict(tile='x', chip=0, rust=0, run=0, ground=0, grime=.6, edge=.3, fade=.08, rough=.8, grain=.06, streak=0)
    out = {'pot': ((0, 0, N, 200), clay | dict(paint=turned('pot', 400, 2048, .80, .17, 9))), 'rim': ((0, 208, N, 60), clay | dict(paint=turned('rim', 120, 2048, 1.0, .06, 2), seed=5)),
           'stem': ((0, 276, N, 40), wood | dict(paint=bark('stem', [.36, .255, .165], 31), colour=[.36, .255, .165])), 'shoot': ((0, 324, N, 40), wood | dict(paint=bark('shoot', [.33, .38, .16], 33), colour=[.33, .38, .16], rough=.6)),
           'soil': ((300, 300), dict(tile='', paint=soil('soil', 0), colour=[.155, .105, .072], chip=0, rust=0, run=0, ground=0, grime=.5, edge=.12, fade=.08, rough=.80, grain=.15, streak=0)), 'soildry': ((300, 300), dict(tile='', paint=soil('soildry', 1), colour=[.30, .225, .16], chip=0, rust=0, run=0, ground=0, grime=.6, edge=.2, fade=.08, rough=.95, grain=.15, streak=0)),
           'berry': ((40, 40), dict(flat=True, colour=[.62, .055, .04], rough=.55)), 'cane': ((40, 256), dict(flat=True, colour=[.60, .47, .29], rough=.75))}
    for i, (n, (c, age)) in enumerate(LEAVES.items()): out['leaf_' + n] = ((LW, LH), dict(tile='', paint=leaf(n, c, age, 40 + i*7), colour=c, chip=0, rust=0, run=0, ground=0, grime=.30, edge=.10, fade=.03, rough=.60 + .22*(age > .6), grain=.02, streak=0, shade=.55))
    return out


if __name__ == '__main__':
    R = pack(HERE, 'PlantationPlant', (N, N), items()); A = np.ones((N, N))
    for n, a in CUT.items(): x, y, w, h = R[n]; A[max(y - 4, 0):y + h + 4, max(x - 4, 0):x + w + 4] = 0; A[y:y + h, x:x + w] = np.asarray(Image.fromarray((a*255).astype('u1')).resize((w, h), Image.LANCZOS))/255
    p = HERE/'T_PlantationPlant_BaseColor.png'; c = np.asarray(Image.open(p).convert('RGB')); Image.fromarray(np.dstack([c, (A*255 + .5).astype('u1')])).save(p, optimize=True)

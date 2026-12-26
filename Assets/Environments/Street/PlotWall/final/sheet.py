"""Heights, colours and sheet T_PlotWallProps_* (1024 x 2048) of the open plot wall. python sheet.py
Strips of full width repeat along U every 2.66 m: wall, coping, edge. The rest are islands. Render and concrete are drawn as heights
here instead of being modelled: they have no shape, only grain. Metres; the picture's top row is the top of the wall."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
TEAL, CREAM, GREY, MORTAR = [.17, .33, .33], [.79, .765, .70], [.60, .585, .55], [.53, .51, .47]
T = 2.66


class Panel:
    def __init__(self, name, w, h, px, seed, tile=False):
        self.name, self.w, self.h, self.m = name, w, h, w/px; self.r = np.random.default_rng(seed); self.tile = tile
        self.H = np.zeros((round(h/self.m), px)); y, x = np.mgrid[:self.H.shape[0], :px]; self.x, self.z = (x + .5)*self.m, h - (y + .5)*self.m      # z grows upwards

    def noise(self, s, sy=None):
        k = gaussian_filter(self.r.standard_normal(self.H.shape), (( sy or s)/self.m, s/self.m), mode=('nearest', 'wrap')); k -= k.mean(); return k/k.std()

    def save(self):
        lo, hi = self.H.min(), self.H.max(); Image.fromarray(((self.H - lo)/(hi - lo)*65535).astype('u2')).save(HERE/f'maps/{self.name}.png')
        (HERE/f'maps/{self.name}.json').write_text(json.dumps(dict(width_m=self.w, height_m=self.h, depth_m=float(hi - lo))))


def soft(v, a, b): t = np.clip((v - a)/(b - a), 0, 1); return t*t*(3 - 2*t)
def mix(c, k, to): return c*(1 - k[..., None]) + np.array(to)*k[..., None]
def rgba(c, a=1.): return Image.fromarray((np.dstack([np.clip(c, 0, 1), np.ones(c.shape[:2])*a])*255 + .5).astype('u1'), 'RGBA')


def trowel(p, depth=.00042):
    """Render smoothed with a float: faint strokes that change direction softly, sand grain and a few pinholes."""
    ways = ((.060, .007), (.009, .050), (.040, .010), (.014, .030)); q = [np.exp(1.6*p.noise(.13)) for _ in ways]
    p.H += sum(p.noise(a, b)*w for (a, b), w in zip(ways, q))/sum(q)*depth + p.noise(.0016)*.00018 + p.noise(.005)*.00010 + p.noise(.28)*.0011
    holes = soft(p.noise(.0030), 2.9, 3.4); p.H -= holes*.0012; return holes


def crack(p, x, z, steps, lean):
    """Hairline, as a mask."""
    k = np.zeros_like(p.H); y = p.H.shape[0] - z/p.m; x /= p.m; a = lean
    for _ in range(int(steps/p.m)):
        a += p.r.normal(0, .16) + (lean - a)*.06; x += np.sin(a); y -= np.cos(a); i, j = int(y), int(x)
        if 0 <= i < k.shape[0]: k[i, j % k.shape[1] if p.tile else min(max(j, 0), k.shape[1] - 1)] = 1
    return np.clip(gaussian_filter(k, .0008/p.m)*(.0008/p.m)*2.6, 0, 1)


def masonry(p, top_run, cracks=(), chips=(), edges=False):
    holes = trowel(p); lines = sum((crack(p, *q) for q in cracks), np.zeros_like(p.H)); p.H -= lines*.0014
    c = np.ones((*p.H.shape, 3))*CREAM*(1 + p.noise(.32)*.022 + p.noise(.06)*.012 + p.noise(.012)*.010)[..., None]
    c = mix(c, soft(p.noise(.20), .6, 2.)*.16, [.70, .66, .57])                                     # older, warmer areas
    damp = soft(.20 + p.noise(.09, .05)*.045 + p.noise(.02)*.012 - p.z, 0, .13); c = mix(c, damp*.42, [.46, .43, .36])
    c = mix(c, soft(.055 + p.noise(.16, .05)*.012 + p.noise(.012)*.010 - p.z, 0, .08)*.40, [.27, .25, .19])
    line = np.exp(-((p.z - .27 - p.noise(.12)*.045)/.02)**2); c = mix(c, line*.10, [.93, .92, .88])  # pale salt where the damp ends
    run = soft(p.noise(.011, .16), .5, 2.)*np.exp(-(p.h - p.z)/.17)*top_run; c = mix(c, run*.5, [.42, .40, .34])
    c = mix(c, np.exp(-(p.h - p.z)/.022)*.28, [.42, .40, .35])                                        # shade of dirt right under the coping
    c = mix(c, np.clip(lines*.75 + holes*.35, 0, .8), [.30, .28, .24])
    if edges:
        e = np.minimum(p.x, p.w - p.x); p.H -= np.exp(-e/.006)*.004; c = mix(c, np.exp(-e/.012)*.22, [.90, .885, .84])
    for x, z, rx, rz in chips:
        d = np.hypot((p.x - x)/rx, (p.z - z)/rz) + p.noise(.012)*.13 + p.noise(.004)*.05; k = 1 - soft(d, .92, 1.0); inner = p.noise(.004)*.0011 + p.noise(.012)*.0012
        p.H = p.H*(1 - k) + (-.007 + inner)*k; c = mix(c, k, MORTAR); c = c*(1 + (p.noise(.005)*.07)[..., None]*k[..., None]); c = mix(c, (soft(d, .82, .95) - soft(d, 1.0, 1.10)).clip(0, 1)*.35, [.36, .34, .30])
    p.save(); return rgba(c)


def concrete(p, joints=(), damp=.25):
    p.H += p.noise(.0022)*.00022 + p.noise(.012)*.00025 + p.noise(.12)*.0005; holes = soft(p.noise(.0035), 2.2, 2.8); p.H -= holes*.0016
    c = np.ones((*p.H.shape, 3))*GREY*(1 + p.noise(.25)*.035 + p.noise(.03)*.022 + p.noise(.004)*.03)[..., None]
    c = mix(c, soft(p.noise(.07), .4, 1.9)*damp, [.38, .375, .32]); c = mix(c, soft(p.noise(.018), 1.5, 2.3)*.35, [.70, .69, .62])
    for x in joints:
        d = abs((p.x - x + p.w/2) % p.w - p.w/2); p.H -= (1 - soft(d, .0025, .006))*.006; c = mix(c, (1 - soft(d, .002, .010))*.55, [.30, .29, .26])
    c = mix(c, holes*.5, [.27, .26, .23]); p.save(); return rgba(c)


def folded(p, n):
    """n sides of a square tube side by side: rounded edges between them."""
    d = p.w/n; e = np.minimum(p.x % d, d - p.x % d); p.H -= (1 - soft(e, 0, .0035))*.0014; return d


def beads(p, zs, r=.0035):
    for z in zs: p.H += np.maximum(0, 1 - ((p.z - z)/r)**2)**.5*r*.75*(.75 + .25*np.cos(p.x/.0045*6.283 + p.noise(.01)*.5))


def steel(p, zs=(), foot=False):
    """Weld beads and, at the foot, rust that climbs a few centimetres."""
    beads(p, zs); p.H += p.noise(.02)*.00006; c = np.ones((*p.H.shape, 3))*TEAL*(1 + p.noise(.15)*.05 + p.noise(.02)*.03)[..., None]; a = np.ones_like(p.H)
    for z in zs: k = np.exp(-(abs(p.z - z)/.012)**2)*soft(p.noise(.010), .2, 1.3); c = mix(c, k*.55, [.30, .17, .10])
    if foot: k = soft(.030 + p.noise(.012)*.016 - p.z, 0, .03); c = mix(c, k*.85, [.33, .175, .09]); c = mix(c, k*soft(p.noise(.004), .4, 1.2)*.6, [.17, .09, .05])
    return rgba(c, a)


def main():
    from packsheet import pack
    plain = dict(tile='', colour=CREAM, chip=0, rust=0, run=0, ground=0, fade=.03, streak=0, grime=.07, shade=.40, edge=.06, rough=.86, grain=.05)
    stone = plain | dict(colour=GREY, rough=.80, grime=.22, edge=.15, shade=.5)
    metal = dict(tile='', colour=TEAL, chip=.10, rust=.55, run=.25, ground=0, fade=.08, grime=.45, edge=.40, gather=.3, rough=.46, streak=.3, grain=.03, apart=True)
    I = {}
    p = Panel('wall', T, 1.12, 2048, 3, True); I['wall'] = ((0, 0, 1024, 432), plain | dict(tile='x', seed=3, paint=masonry(p, .5)))
    p = Panel('coping', T, .34, 2048, 5, True); I['coping'] = ((0, 440, 1024, 110), stone | dict(tile='x', seed=5, paint=concrete(p, (.665, 1.995), .4)))
    p = Panel('edge', T, .08, 2048, 6, True); I['edge'] = ((0, 558, 1024, 32), stone | dict(tile='x', seed=6, paint=concrete(p, (.665, 1.995), .3)))
    for i, (n, w, px, cr, ch) in enumerate((('front', .60, 231, [(.17, 1.75, .55, .35)], [(.60, 1.02, .030, .055), (0, .24, .022, .035)]), ('back', .60, 231, [(.44, .9, .45, -.3)], [(0, 1.55, .024, .045)]), ('side', .44, 169, [], [(.44, .55, .020, .038)]))):
        p = Panel(n, w, 2.92, px*2, 11 + i); I[n] = (((0, 239, 478)[i], 686, px, 1124), plain | dict(seed=11 + i, edge=.10, apart=True, paint=masonry(p, .9, cr, ch, True)))
    p = Panel('cap', .70, .70, 600, 21); I['cap'] = ((660, 1400, 270, 270), stone | dict(seed=21, paint=concrete(p, (), .5)))
    for i in range(6):
        p = Panel(f'bar{i}', .12, 1.75, 104, 31 + i); folded(p, 4); q = steel(p, (.134, .196, 1.514, 1.576), True); p.save(); I[p.name] = ((660 + i*56, 686, 48, 700), metal | dict(seed=31 + i, paint=q, chip=(.02, .05, .015, .07, .03, .04)[i]))
    p = Panel('rail', 2.36, .20, 1888, 41); d = .05; e = np.minimum(p.z % d, d - p.z % d); p.H -= (1 - soft(e, 0, .0035))*.0014; q = steel(p); p.save(); I['rail'] = ((0, 598, 944, 80), metal | dict(seed=41, paint=q, chip=.07))
    p = Panel('post', .32, 1.75, 256, 42); folded(p, 4); q = steel(p, (.012, .134, .196, 1.514, 1.576), True); p.save(); I['post'] = ((660 + 280, 1400, 76, 400), metal | dict(seed=42, paint=q, chip=.05))
    p = Panel('plate', .10, .12, 200, 43); e = np.minimum(np.minimum(p.x, p.w - p.x), np.minimum(p.z, p.h - p.z)); p.H -= (1 - soft(e, 0, .004))*.002
    for x in (.022, .078):
        for z in (.024, .096): d = np.hypot(p.x - x, p.z - z); p.H += (1 - soft(d, .0095, .0105))*.0035 + (1 - soft(d, .013, .0138))*.0012
    q = steel(p); p.save(); I['plate'] = ((952, 598, 66, 80), metal | dict(seed=43, paint=q, chip=.12))
    pack(HERE, 'PlotWallProps', (1024, 2048), I)


if __name__ == '__main__': main()

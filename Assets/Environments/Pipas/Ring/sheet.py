"""Fight ring of tyres and chain: T_FightRing_* (2048) and T_FightRingFloor_* (2048, one quarter of the raked floor). python sheet.py [floor]
Every relief is worked out here in numbers, in centimetres, and then worn with the shared surface tools."""
import hashlib, json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates, spline_filter
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
import packsheet; from packsheet import pack; from surface import work  # noqa: E402,E702
FONT = str(ROOT/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf')
st = lambda v, a, b: (lambda t: t*t*(3 - 2*t))(np.clip((v - a)/(b - a), 0, 1))
tri = lambda t: 2*np.abs((t % 1)*2 - 1) - 1


def grid(w, h, ppc): y, x = np.mgrid[:round(h*ppc), :round(w*ppc)]; return (x + .5)/ppc, (y + .5)/ppc
def noise(shape, s, seed, mode='wrap'):
    s = np.array([s, s] if np.isscalar(s) else s, 'f8'); k = [int(max(1, v//3)) for v in s]; small = [max(8, -(-n//q)) for n, q in zip(shape, k)]      # broad noise is made small and enlarged
    a = gaussian_filter(np.random.default_rng(seed).standard_normal(small).astype('f4'), [v/q for v, q in zip(s, k)], mode=mode)
    if small != list(shape): b = np.pad(a, 3, 'wrap'); y, x = [(np.arange(n) + .5)*m/n + 2.5 for n, m in zip(shape, small)]; a = zoomed(b, y, x)
    return (a - a.mean())/a.std()


def zoomed(b, y, x):
    b = spline_filter(b, 3); out = np.empty((len(y), len(x)), 'f4')
    for i in range(0, len(y), 512): out[i:i + 512] = map_coordinates(b, np.meshgrid(y[i:i + 512], x, indexing='ij'), order=3, prefilter=False)
    return out


def save(name, cm, width):
    lo, hi = cm.min(), cm.max(); h, w = cm.shape
    Image.fromarray(((cm - lo)/(hi - lo)*65535).astype('u2')).save(HERE/f'maps/{name}.png')
    (HERE/f'maps/{name}.json').write_text(json.dumps(dict(width_m=width/100, height_m=width/100*h/w, depth_m=float(hi - lo)/100)))


TREAD, WALL, DRUM = (157., 36.), (120., 21.), (182., 88.)


def tread():
    """Worn lorry tyre: two zigzag grooves, blocks on both shoulders, thin cuts in the middle rib."""
    x, y = grid(*TREAD, 14); y = y - TREAD[1]/2; n = 24; p = x/TREAD[0]*n; a = np.abs(y); z = np.zeros_like(x)
    groove = lambda d, w, k: st(np.abs(d), w*.5 + .16, w*.5 - .10)*k
    for s in (-1, 1):
        cut = groove(y - s*4.4 - .95*tri(p + .25*s), 1.25, 1.35)
        z -= cut
        q = p + (.5 if s > 0 else 0) + (y*s - 6)*.045; d = (np.abs((q % 1) - .5) - .5)*TREAD[0]/n
        z = np.where(y*s > 4.6, np.minimum(z, -groove(d, 1.7, 1.35)*st(y*s, 5.0, 5.8)), z)
        d2 = (np.abs(((q + .5) % 1) - .5) - .5)*TREAD[0]/n
        z = np.where(y*s > 6.6, np.minimum(z, -groove(d2, .28, .7)*st(y*s, 6.6, 7)*st(y*s, 11.5, 11)), z)
    d = ((p*2 + y*.10) % 1 - .5)*TREAD[0]/n/2
    z = np.where(a < 3.0, np.minimum(z, -groove(d, .24, .6)*st(a, 2.7, 2.3)), z)
    z -= st(a, 12.4, 17)*.9                                               # lugs fade into the side
    z += noise(z.shape, 9, 1)*.03 + noise(z.shape, 2, 2)*.012
    save('tread', z, TREAD[0]); return z


def wall():
    """Side of the tyre, from the rim (top) to the shoulder (bottom), with raised size letters and rings."""
    x, y = grid(*WALL, 16); z = np.sin(np.clip(y/WALL[1], 0, 1)*np.pi)*.35
    for c, w, k in ((1.3, .7, .35), (3.2, .22, .16), (4.0, .22, .16), (15.6, .30, .22), (17.0, .8, .3)): z += st(np.abs(y - c), w*.5 + .12, w*.5 - .05)*k
    im = Image.new('L', x.shape[::-1]); d = ImageDraw.Draw(im); f, g = ImageFont.truetype(FONT, 78), ImageFont.truetype(FONT, 40)
    for t, u, v, q in (('11.00 R20', 12, 9.7, f), ('HEAVY DUTY', 43, 9.7, f), ('TUBE TYPE', 71, 8.6, g), ('LOAD RANGE H', 71, 11.2, g), ('REGROOVABLE', 96, 9.7, g)): d.text((u*16, v*16), t, font=q, fill=255, anchor='lm')
    z += gaussian_filter(np.asarray(im)/255., 1.3)*.22
    n = 48; p = (x/WALL[0]*n) % 1; z += np.where(y > 17.6, st(np.abs(p - .5), .30, .22)*.45*st(y, 17.6, 18.6), 0)
    z += noise(z.shape, 10, 3)*.02 + noise(z.shape, (1.4, 6), 4)*.012; save('wall', z, WALL[0]); return z


def drum():
    """Oil drum: two rolled hoops, folded rims, upright seam and real dents. Closes on itself along X."""
    x, y = grid(*DRUM, 12); z = np.zeros_like(x)
    for c in (29.5, 58.5): z += np.exp(-((y - c)/1.25)**2)*1.5 - np.exp(-((np.abs(y - c) - 3)/1.0)**2)*.18
    for c in (.9, 87.1): z += st(np.abs(y - c), 1.1, .6)*.9
    z += st(np.abs(x - 91), .8, .3)*.16*st(np.minimum(y, 88 - y), 1.6, 2.4)
    g = np.random.default_rng(8)
    for _ in range(26):
        cx, cy, r, k = g.random()*DRUM[0], g.choice([14, 44, 73]) + g.normal(0, 6), g.uniform(2.5, 9), g.uniform(.25, 1.15)
        dx = (x - cx + 91) % 182 - 91; t = np.hypot(dx/g.uniform(.8, 1.7), (y - cy)*g.uniform(.8, 1.3) + dx*g.uniform(-.4, .4))/r
        z -= k*np.exp(-t**2*1.6) - .18*k*np.exp(-((t - 1.25)/.25)**2)
    z += noise(z.shape, 34, 5)*.12 + noise(z.shape, 7, 6)*.012; save('drum', z, DRUM[0]); return z


def small():
    x, y = grid(58, 58, 12); r = np.hypot(x - 29, y - 29); z = st(np.abs(r - 28), .9, .5)*1.0 - st(r, 27, 25.8)*.5 + noise(x.shape, 40, 7)*.10*(r < 26)
    for cx, cy, q in ((29, 9.5, 3.2), (44, 41, 2.0)): d = np.hypot(x - cx, y - cy); z += st(d, q + .25, q - .1)*.7 - st(d, q - .8, q - 1.1)*.45 + (st(np.abs(y - cy), .5, .3)*st(d, q - .9, q - 1.1))*.45
    for i in range(6): a = i*1.047; z += st(np.hypot(x - 29 - 7.4*np.cos(a), y - 29 - 7.4*np.sin(a)), 1.0, .75)*.5
    save('lid', z, 58)
    x, y = grid(48, 12, 20); z = noise(x.shape, 22, 9)*.03; e = np.minimum(np.minimum(x, 48 - x), np.minimum(y, 12 - y)); z += st(e, 0, .35)*.3
    for cx in (6, 19, 41): d = np.hypot(x - cx, y - 6); z += st(d, 1.9, 1.75)*.14 + st(np.maximum(d, np.abs(x - cx)*.866 + np.abs(y - 6)*.5), 1.25, 1.08)*.6
    z += st(np.abs(x - 30), .5, .1)*st(np.abs(y - 6), 5.4, 5)*.22*(1 + .35*np.sin(y*9)); save('plate', z, 48)
    x, y = grid(40, 8, 24); z = np.sin(y/8*np.pi)*.02 + noise(x.shape, (3, 20), 10)*.035 + noise(x.shape, 3, 11)*.03; save('link', z, 40)
    x, y = grid(80, 14, 14); z = noise(x.shape, 5, 12)*.03
    for c in (3, 40, 77): z += st(np.abs(x - c), 2.4, 2.2)*.45
    save('pipe', z, 80)
    x, y = grid(60, 14, 14); z = noise(x.shape, 9, 13)*.04 + st(np.abs(y - 13.2), .8, .5)*.35 + st(np.abs(y - 3.4), .5, .3)*.3; z += st(np.abs((x % 6) - 3), 1.0, .8)*st(np.abs(y - 1.7), .9, .7)*-.35; save('shade', z, 60)


def dusty(z, base, dust, amount, seed, extra=0):
    """Colour of a dark body with pale earth caught in the hollows and rubbed over the raised parts in patches."""
    lo = gaussian_filter(z, 26, mode=('nearest', 'wrap')); deep = np.clip((lo - z)/(np.percentile(lo - z, 97) + 1e-9), 0, 1); s = z.shape
    broad, mid, fine = noise(s, 60, seed), noise(s, 12, seed + 1), noise(s, 1.6, seed + 2)
    k = np.clip(amount*(.75*deep + .30*st(broad + .6*mid, .1, 1.7) + .16) + .05*fine*amount + extra, 0, .92)
    c = np.array(base)*(1 + .10*mid + .07*fine + .08*broad)[..., None]; c = c*(1 - k[..., None]) + np.array(dust)*(1 + .10*fine + .06*mid)[..., None]*k[..., None]
    return Image.fromarray((np.dstack([np.clip(c, 0, 1), np.full(s, .5)])*255).astype('u1'), 'RGBA')


def painted(name, base, under, share, seed):
    """Old black paint on a drum or plate: grey where it is rubbed, brown rust in groups, tone that runs down."""
    z = np.asarray(Image.open(HERE/f'maps/{name}.png'), 'f8'); s = z.shape; b, m, f = noise(s, s[0]*.10, seed), noise(s, s[0]*.022, seed + 1), noise(s, 3.2, seed + 2); v = noise(s, (s[0]*.12, 2.5), seed + 3)
    c = np.array(base)*(1 + .10*b + .08*m + .05*f + .05*v)[..., None]
    t = np.percentile(b*.8 + m*.7 + f*.16, 100*(1 - share)); k = st(b*.8 + m*.7 + f*.16, t - .10, t + .22)[..., None]; r = np.array(under)*(1 + .22*m + .16*f)[..., None]
    halo = st(gaussian_filter(k[..., 0], 9), .04, .5)[..., None]*.45; c = c*(1 - halo) + np.array(under)*.62*halo; c = c*(1 - k) + r*k
    return Image.fromarray((np.dstack([np.clip(c, 0, 1), np.full(s, 1.)])*255).astype('u1'), 'RGBA')


def lens(w=200, h=120):
    x, y = np.linspace(-1, 1, w), np.linspace(0, 1, h); k = (.72 + .28*np.exp(-(((y - .45)/.32)**2)))[:, None]*(1 - .12*np.abs(np.sin(x*18)))[None]
    return Image.fromarray((np.dstack([k*v for v in (1, .86, .62)]).clip(0, 1)*255).astype('u1')).convert('RGBA')


def items():
    zt, zw = tread(), wall(); drum(); small(); D = (.47, .395, .30); K = (.150, .146, .142); rub = dict(metal=0, rough=.84, chip=0, rust=0, run=0, streak=0, ground=0, grime=.30, fade=.06, grain=.02, dent=0, shade=1.0)
    iron = dict(metal=.35, chip=.10, gather=.7, rust=.30, run=.30, streak=.5, ground=0, grime=.6, edge=.7, fade=.14, grain=.05, dent=.5, shade=.95, under=None); R = (.205, .128, .088); F = lambda im=None, **k: dict(flat=True, **({'paint': im} if im else {}), **k)
    col = lambda im: list(np.asarray(im.convert('RGB')).mean((0, 1))/255); P = {n: painted(n, *a) for n, a in dict(drum=((.30, .252, .205), R, .42, 20), lid=((.30, .255, .21), R, .46, 24), plate=((.25, .235, .215), R, .20, 28), link=((.30, .27, .24), (.205, .135, .095), .26, 32), pipe=((.20, .185, .168), R, .30, 36), shade=((.155, .152, .148), R, .10, 40)).items()}
    ir = lambda n, **k: iron | dict(tile='', apart=True, paint=P[n], colour=col(P[n]), rough=.56) | k
    return {'tread': ((0, 0, 2048, 460), rub | dict(tile='x', paint=dusty(zt, K, D, .62, 50), colour=[.2, .2, .2], edge=.55, seed=1)),
        'wall': ((0, 468, 2048, 300), rub | dict(tile='x', paint=dusty(zw, K, D, .36, 60), colour=[.2, .2, .2], edge=.45, seed=2, rough=.78)),
        'drum': ((0, 776, 2048, 930), ir('drum', tile='x', streak=.2, apart=False, seed=3, gather=.55, run=.45)),
        'lid': ((320, 320), ir('lid', seed=4)), 'plate': ((560, 140), ir('plate', seed=5)), 'link': ((560, 112), ir('link', seed=6, metal=.45, rough=.44, edge=.95)), 'pipe': ((560, 98), ir('pipe', seed=7)), 'shade': ((480, 112), ir('shade', seed=8, run=.15)),
        'lens': ((200, 120), F(lens(), rough=.35)), 'inner': ((40, 40), F(colour=[.055, .052, .05], rough=.95)), 'bevel': ((420, 12), F(colour=[.36, .345, .325], rough=.42, metal=.4)), 'wire': ((60, 20), F(colour=[.20, .19, .175], rough=.5, metal=.4))}


SIDE = 470.                                                               # cm from the middle to the edge of the floor piece


def floor(n=2048):
    """One quarter, turned four times. Raked rings inside, trodden heart, gravel and dug earth under the tyres."""
    c = SIDE/n; y, x = np.mgrid[:n, :n]; x, y = (x + .5)*c, (n - y - .5)*c; r, a = np.hypot(x, y), np.arctan2(y, x)
    N = 2*n + 200; big = {}
    def field(s, seed):                                                    # noise over the whole floor, joined where the quarters meet
        if (s, seed) not in big: big[s, seed] = noise((N, N), s, seed)
        q = big[s, seed]; at = lambda u, v: q[np.clip((N/2 - v/c).astype(int), 0, N - 1), np.clip((N/2 + u/c).astype(int), 0, N - 1)]
        w = st(a, 0, .45); return (at(x, y)*w + at(-y, x)*(1 - w))/np.sqrt(w*w + (1 - w)**2)
    wob = 2.6*field(90, 1) + .7*field(24, 2); p = (r + wob)/11.5
    strength = st(r, 40, 110)*st(r, 372, 340)*(.35 + .65*st(field(110, 3) + .4*field(30, 4), -1.0, .5))
    z = (np.sin(p*2*np.pi) + .35*np.sin(p*6*np.pi + 1))*.85*strength
    trod = st(field(60, 5) - r/260, -.6, .8)*(r < 330); z = z*(1 - .8*trod) + (.24*field(9, 6) + .30*field(34, 7))*(.35 + trod*.8 + st(r, 340, 380)*.8)
    z += .10*field(3, 8) + .05*field(1.3, 9)
    g = np.random.default_rng(5); lum = np.zeros((n, n)); peb = np.zeros((n, n))
    for _ in range(1500):                                                   # small stones, thicker near the tyres
        q = g.random(); rr = (g.uniform(345, 455) if q < .72 else g.uniform(20, 345)); aa = g.uniform(.02, 1.55); s = g.uniform(.5, 1.5) if g.random() < .9 else g.uniform(1.5, 3.2); u, v = rr*np.cos(aa), rr*np.sin(aa); i, j = int((SIDE - v)/c), int(u/c); k = int(s/c) + 2
        if not (k < i < n - k and k < j < n - k): continue
        yy, xx = np.mgrid[-k:k + 1, -k:k + 1]*c; t = np.hypot(xx*g.uniform(.8, 1.2), yy*g.uniform(.7, 1.3))/s; w = np.sqrt(np.clip(1 - t*t, 0, 1)); sl = (slice(i - k, i + k + 1), slice(j - k, j + k + 1)); z[sl] += w*s*.55; peb[sl] = np.maximum(peb[sl], w > .15); lum[sl] = np.where(w > .15, g.uniform(-.10, .16), lum[sl])
    earth = Image.open(HERE/'earth.jpg').convert('RGB').resize((1024, 1024), Image.LANCZOS); e = np.asarray(earth)/255.; mean = e.mean((0, 1)); e = np.tile(e, (2, 2, 1)); w = st(np.minimum(x, y), 0, 40)[..., None]
    base = mean*np.array([.90, .885, .86])*(1 + .05*field(70, 10) + .025*field(14, 11) + .05*field(2, 12))[..., None]; col = (e*.72 + base*.28)*w + base*(1 - w)
    lo = gaussian_filter(z, 11, mode='nearest'); d = z - lo; col *= (1 + np.clip(d*.20, -.20, .12))[..., None]
    damp = st(r, 385, 350)[..., None]; col = col*(1 - damp) + col*np.array([.88, .85, .81])*damp                                     # turned earth is a little darker
    dug = np.exp(-((r - 388 + 6*field(40, 13))/22)**2)[..., None]; col = col*(1 - dug*.24); stain = st(field(46, 14) - r/420, 1.15, 1.7)[..., None]*.12; col = col*(1 - stain) + np.array([.23, .15, .115])*stain
    col = np.where(peb[..., None] > 0, (.62*np.array([.60, .565, .51]) + .38*col)*(1 + lum[..., None]), col)
    gy, gx = np.gradient(z, c); nn = np.dstack([-gx, gy, np.ones_like(z)]); nn /= np.linalg.norm(nn, axis=2, keepdims=True)
    ao = np.clip(1 + (z - gaussian_filter(z, 14, mode='nearest'))*.30, .45, 1); rough = np.clip(.93 - .05*trod + .02*field(5, 15), .8, 1)
    for t, v in (('BaseColor', np.clip(col, 0, 1)), ('Normal', nn*.5 + .5), ('ORM', np.dstack([ao, rough, np.zeros_like(z)]))): Image.fromarray((v*255 + .5).clip(0, 255).astype('u1')).save(HERE/f'T_FightRingFloor_{t}.png', optimize=True)
    print('floor', mean.round(3), 'relief', round(float(z.std()), 2))


def cached(job):
    """Works a panel again only when its height or its recipe changed."""
    folder, name, size, recipe = job; h = hashlib.sha1(repr((size, sorted((k, hashlib.sha1(v.tobytes()).hexdigest() if hasattr(v, 'tobytes') else v) for k, v in recipe.items()))).encode()); f = Path(folder)/f'maps/{name}.png'
    if f.exists() and not recipe.get('flat'): h.update(f.read_bytes())
    c = Path(folder)/f'maps/cache/{name}-{h.hexdigest()[:16]}.npz'
    if not c.exists(): c.parent.mkdir(exist_ok=True); np.savez(c, *WORK(job))
    with np.load(c) as z: return [z[k] for k in z.files]


WORK = packsheet.one; packsheet.one = cached
if __name__ == '__main__': (floor() if 'floor' in sys.argv else pack(HERE, 'FightRing', (2048, 2048), items()))

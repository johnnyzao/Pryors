"""One 2048 sheet for the betting tables: T_BettingTable_* and regions.json. python sheet.py
Wood comes from a flat photograph made for this piece; its height is read from the grain. The rest comes from panels.py."""
import hashlib, json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
import packsheet  # noqa: E402
from packsheet import pack  # noqa: E402
FONT = ROOT/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf'
ORDER = [0,32,15,19,4,21,2,25,17,34,6,27,13,36,11,30,8,23,10,5,24,16,33,1,20,14,31,9,22,18,29,7,28,12,35,3,26]
REDS = {1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36}
photo = Image.open(HERE/'images/wood.png').convert('RGB')


def height(name, v, width_m, depth):
    """Writes a height map the way height.py does. v from 0 to 1."""
    Image.fromarray((np.clip(v, 0, 1)*65535).astype('u2')).save(HERE/f'maps/{name}.png'); h, w = v.shape
    (HERE/f'maps/{name}.json').write_text(json.dumps(dict(width_m=width_m, height_m=width_m*h/w, depth_m=depth)))


def wood(name, crop, size, width_m, depth=.004, tone=1., turn=False):
    im = photo.crop(crop); im = im.rotate(90, expand=True) if turn else im
    im = im.resize(size, Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 90, 2)); c = np.asarray(im)/255.
    # less orange, sober walnut, and a little more spread between pale and dark grain
    g = c.mean(2, keepdims=True); c = g + (c - g)*.82; mid = gaussian_filter(g[..., 0], 60)[..., None]; c = np.clip((mid + (c - mid)*1.18)*tone, 0, 1)
    l = g[..., 0]; fine = l - gaussian_filter(l, 7); gap = np.clip((.085 - gaussian_filter(l, .8))/.05, 0, 1)
    height(name, .80 + np.clip(fine*1.5, -.14, .14) - gap*.62, width_m, depth)
    return Image.fromarray((np.dstack([c, np.ones(l.shape)])*255).astype('u1'), 'RGBA')


W, H = photo.size
deck = wood('deck', (0, 0, W, H), (2048, 955), 3.0, .006, 1.22)


def staves(count=8, size=(1024, 76)):
    """Polished bowl of the wheel: short walnut staves, each cut from a clean part of the photo, so the ring has no visible seam."""
    rng = np.random.default_rng(4); lum = gaussian_filter(np.asarray(photo.convert('L'), 'f4')/255., 2); w, h = size[0]//count, size[1]; cw, ch = w*2, h*2; found = []
    for _ in range(4000):
        x, y = int(rng.integers(0, W - cw)), int(rng.integers(0, H - ch)); a = lum[y:y + ch, x:x + cw]
        found.append((float(a.std() + max(0, .16 - a.min())*3), x, y))
    picks = []
    for f in sorted(found):
        if all(abs(f[1] - q[1]) > cw*.7 or abs(f[2] - q[2]) > ch*.7 for q in picks): picks.append(f)
        if len(picks) == count: break
    out = np.concatenate([np.asarray(photo.crop((x, y, x + cw, y + ch)).resize((w, h), Image.LANCZOS))[..., :3]/255. for _, x, y in picks], 1)
    for i in range(count): part = out[:, i*w:(i + 1)*w]; part *= (.255 + .03*((i*5) % 3 - 1))/part.mean(); part[:, :1] *= .45; part[:, -1:] *= .45
    g = out.mean(2, keepdims=True); out = np.clip(g + (out - g)*.82, 0, 1); l = g[..., 0]
    height('bowl', .80 + np.clip((l - gaussian_filter(l, 5))*.5, -.05, .05), 1.3, .0015)
    return Image.fromarray((np.dstack([out, np.ones(l.shape)])*255).astype('u1'), 'RGBA')


bowl = staves()


def rotor(n=1320):
    """Wheel seen from above: numbers, pockets and turned wood. Height: pockets sunk, thin steel walls proud."""
    y, x = np.mgrid[:n, :n]; q = (n - 1)/2; x, y = (x - q)/q, (y - q)/q; r, a = np.hypot(x, y), (np.degrees(np.arctan2(x, -y)) + 360/74) % 360; k = (a/360*37).astype(int) % 37
    wd = np.asarray(photo.crop((340, 524, 1240, 632)).resize((n, n), Image.LANCZOS))/255.; seg = (a/360*18).astype(int); rng = np.random.default_rng(3)
    # eighteen turned wedges, each cut from another place in the wood
    turned = np.zeros((n, n, 3)); ang = np.radians(a % 20)
    for s in range(18):
        m = seg == s; ox, oy = rng.integers(0, n, 2); turned[m] = wd[((r[m]*np.sin(ang[m])*q*1.0 + oy).astype(int)) % n, ((r[m]*q*1.2 + ox).astype(int)) % n]*rng.uniform(.80, 1.08)
    colour = np.array([(.80, .765, .69) if v == 0 else (.40, .105, .075) if v in REDS else (.062, .058, .055) for v in ORDER])[k]
    c = np.where((r > .60)[..., None], colour, turned*.95); steel = np.array((.40, .395, .385)); wall = np.abs((a/360*37) % 1 - .5) > .5 - .028/np.clip(r, .3, 1)
    pocket = (r > .62) & (r < .80); lines = (wall & (r > .62) & (r < .985)) | (np.abs(r - .61) < .012) | (np.abs(r - .81) < .010) | (r > .985)
    c = np.where(pocket[..., None], c*.80, c); c = np.where(lines[..., None], steel, c)
    v = np.where(pocket, .10, np.where(r < .60, .55, .50)); v = np.where((np.abs(a % 20 - 10) > 9.75) & (r < .6), .42, v); v = np.where(lines, .95, v)
    im = Image.fromarray((np.dstack([np.clip(c, 0, 1), np.ones((n, n))])*255).astype('u1'), 'RGBA'); f = ImageFont.truetype(str(FONT), int(n*.066))
    for i, num in enumerate(ORDER):
        t = Image.new('RGBA', (n, n)); ImageDraw.Draw(t).text((n/2, n/2 - q*.898), str(num), font=f, fill=(24, 21, 19, 255) if num == 0 else (222, 214, 199, 255), anchor='mm'); im.alpha_composite(t.rotate(-i*360/37, Image.BICUBIC))
    height('rotor', gaussian_filter(v, 1.2), .66, .010); im.putalpha(Image.fromarray((np.where(lines, .8, .55)*255).astype('u1'))); return im


def lens(w=1100, h=120):
    """Lit glass of the lamp: six fields behind a wire guard."""
    x, y = np.linspace(0, 6, w) % 1, np.abs(np.linspace(-1, 1, h)); k = np.clip(np.minimum(x, 1 - x)*14, .25, 1)[None]*(1.0 - .30*y[:, None]**3)*(.93 + .07*np.cos(np.linspace(0, 6*44*np.pi, w)))[None]
    return Image.fromarray((np.dstack([k*v for v in (1, .955, .87)]).clip(0, 1)*255).astype('u1')).convert('RGBA')


def worked(name, base, pale=None, n=70, seed=5):
    """Paint of a steel panel: mottled blacking, fine scratches in groups, small flakes. pale: where the metal was never painted."""
    info = json.loads((HERE/f'maps/{name}.json').read_text()); w = min(1600, max(300, round(info['width_m']*1500))); h = round(w*info['height_m']/info['width_m']); g = np.random.default_rng(seed); px = w/info['width_m']
    nz = lambda s: (lambda a: (a - a.mean())/a.std())(gaussian_filter(g.standard_normal((h, w)), s, mode='wrap')); c = np.ones((h, w, 3))*base
    c *= (1 + .10*nz(.05*px) + .07*nz(.012*px) + .05*nz(.003*px))[..., None]
    if pale:
        y, x = np.mgrid[:h, :w]; k = gaussian_filter(pale((x + .5)/px - info['width_m']/2, info['height_m']/2 - (y + .5)/px).astype(float), 1.2)[..., None]; c = c*(1 - k) + np.array([.34, .333, .32])*(1 + .06*nz((.0008*px, .02*px)))[..., None]*k
    im = Image.fromarray((np.clip(c, 0, 1)*255).astype('u1')).convert('RGBA'); over = Image.new('RGBA', im.size); d = ImageDraw.Draw(over)
    for _ in range(n//7):
        cx, cy, a = g.random()*w, g.random()*h, g.uniform(-.5, .5) + (1.57 if g.random() < .25 else 0)
        for _ in range(7):
            l = g.uniform(.01, .11)*px; q = a + g.normal(0, .16); u, v = cx + g.normal(0, .05)*px, cy + g.normal(0, .03)*px
            d.line((u, v, u + l*np.cos(q), v + l*np.sin(q)), fill=(168, 164, 156, int(g.uniform(35, 135))), width=int(g.choice([1, 1, 1, 2])))
    for _ in range(n*2): u, v, q = g.random()*w, g.random()*h, g.uniform(.0006, .0026)*px; d.ellipse((u - q, v - q*.7, u + q, v + q*.7), fill=(150, 146, 138, int(g.uniform(60, 190))))
    im.alpha_composite(over); im.putalpha(255); return im


def reel(x, y):
    q = np.hypot(x, y); hole = np.zeros_like(q, bool)
    for i in range(6): a = 6.28319*i/6 + .5236; hole |= np.hypot(x - .158*np.cos(a), y - .158*np.sin(a)) < .060
    return (q < .280) & ~hole


flat = lambda im=None, **k: dict(flat=True, **({'paint': im} if im else {}), **k)
# Raw mill steel with its dark scale left on, rubbed bright where hands and boots pass; the plates and bars are paler
black = dict(tile='', apart=True, colour=[.44, .445, .45], under=[.72, .715, .70], metal=.35, rough=.44, chip=.05, gather=.35, rust=0, run=.10, streak=.35, ground=.14, grime=.62, edge=.85, fade=.20, grain=.05, dent=1.0, shade=.9)
bare = dict(tile='', apart=True, colour=[.57, .57, .565], under=[.78, .77, .755], metal=.45, rough=.36, chip=.07, gather=.35, rust=0, run=.06, streak=.25, ground=0, grime=.72, edge=.95, fade=.24, grain=.05, dent=.7, shade=.9)
timber = dict(metal=0, rough=.56, chip=0, rust=0, run=0, streak=0, ground=0, grime=.25, edge=.25, fade=.06, grain=.02, dent=.5, shade=.9)
bone = dict(tile='', apart=True, colour=[.78, .745, .665], under=[.34, .30, .25], metal=0, rough=.68, chip=.09, rust=0, run=.1, streak=0, ground=0, grime=.6, edge=.2, fade=.12)
ITEMS = {
 'deck': ((0, 0, 2048, 955), timber | dict(tile='', paint=deck, seed=1)),
 'band': ((0, 963, 2048, 61), bare | dict(tile='x', apart=False, gather=.2, seed=2, chip=.06)),
 'louvre': ((340, 479), black | dict(seed=3)), 'hatch': ((402, 479), black | dict(seed=4)), 'cashback': ((556, 479), black | dict(seed=5)), 'reel': ((720, 456), black | dict(seed=6)),
 'cash': ((420, 300), black | dict(seed=7, colour=[.50, .50, .495], chip=.07)), 'rotor': ((440, 440), timber | dict(tile='', apart=True, paint=rotor(), seed=8, rough=.42, grime=.35, edge=.6, shade=1.)),
 'hood': ((640, 113), black | dict(seed=9, colour=[.35, .355, .36])), 'hoodend': ((150, 70), black | dict(seed=10)), 'tray': ((260, 100), bare | dict(seed=11, metal=.4)), 'post': ((420, 75), black | dict(seed=12, colour=[.46, .46, .46])),
 'side': ((190, 106), black | dict(seed=13)), 'foot': ((96, 96), bare | dict(seed=14, ground=.2)), 'rim': ((640, 64), bare | dict(tile='x', apart=False, seed=15)), 'lockplate': ((70, 77), bare | dict(seed=16)), 'number': ((90, 90), bone | dict(seed=17)),
 'bowl': ((640, 48), timber | dict(tile='x', paint=bowl, seed=18, rough=.40, edge=.4)), 'bar': ((420, 32), bare | dict(seed=19, metal=.45, rough=.34, chip=.05)), 'plain': ((200, 120), black | dict(seed=20)),
 'lens': ((420, 46), flat(lens(), rough=.4)), 'bevel': ((420, 12), flat(colour=[.40, .392, .38], rough=.38, metal=.4)), 'dark': ((24, 24), flat(colour=[.022, .021, .020], rough=.9)),
}
for i, (n, (size, recipe)) in enumerate(ITEMS.items()):
    if 'paint' not in recipe and not recipe.get('flat') and n != 'number': recipe['paint'] = worked(n, recipe['colour'], reel if n == 'reel' else None, 40 if size[0]*size[-1] < 30000 else 110, i)


def cached(job):
    """Works a panel again only when its height or its recipe changed."""
    folder, name, size, recipe = job; h = hashlib.sha1(repr((size, sorted((k, v.tobytes() if hasattr(v, 'tobytes') else v) for k, v in recipe.items()))).encode()); f = Path(folder)/f'maps/{name}.png'
    if f.exists() and not recipe.get('flat'): h.update(f.read_bytes())
    c = Path(folder)/f'maps/cache/{name}-{h.hexdigest()[:16]}.npz'
    if not c.exists(): c.parent.mkdir(exist_ok=True); np.savez(c, *WORK(job))
    with np.load(c) as z: return [z[k] for k in z.files]


WORK = packsheet.one
if __name__ == '__main__': packsheet.one = cached; pack(HERE, 'BettingTable', (2048, 2048), ITEMS)

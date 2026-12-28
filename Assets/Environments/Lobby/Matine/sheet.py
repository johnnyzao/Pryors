"""One 2048 x 2048 sheet for every new Matine piece: T_MatineProps_* and regions.json. python sheet.py
The seven strips on top are as wide as the sheet and repeat along U every 8.53 m. All words are invented and in English."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
from packsheet import pack, plate, fit, S  # noqa: E402
from surface import read  # noqa: E402
FONT = ROOT/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf'; hx = lambda s: [int(s[i:i + 2], 16)/255 for i in (0, 2, 4)]; c8 = lambda c: tuple(int(255*v) for v in c)
LIME, CREAM, RED, CLOTH, STEEL, RUST, WOOD, CONC, TIN, DARK, BLUE = map(hx, ('e6decb', 'e9e2d0', 'b8442f', 'c24b35', '6a757c', '7a5742', '80603f', 'a09a8e', '979c9a', '2a2e31', '335c85'))
OLD = hx('8a4c2b'); INK, BRICK = (40, 36, 32), hx('a27c5e')


def zone(name, base, parts):
    """More than one paint on a panel. parts: (test on x, y, height above the deepest point; colour; wear there 0 or 1)."""
    H, m = read(HERE/f'maps/{name}.png'); H = H - H.min(); h, w = H.shape; y, x = np.mgrid[:h, :w]; x, y = (x + .5)*m - w*m/2, h*m/2 - (y + .5)*m
    c, a = np.ones((h, w, 3))*base, np.ones((h, w))
    for test, colour, wear in parts: k = gaussian_filter(np.asarray(test(x, y, H), float), .8); c = c*(1 - k[..., None]) + np.array(colour)*k[..., None]; a = a*(1 - k) + wear*k
    return Image.fromarray((np.dstack([c, a]).clip(0, 1)*255).astype('u1'), 'RGBA')


def wood(w, h, rows, base, seed=5):
    r = np.random.default_rng(seed); c = np.zeros((h, w, 3)); f = gaussian_filter(r.standard_normal((h, w)), (.8, 55), mode='wrap'); g = gaussian_filter(r.standard_normal((h, w)), (5, 170), mode='wrap'); g = f/f.std()*.09 + g/g.std()*.11
    for i in range(rows): a, b = i*h//rows, (i + 1)*h//rows; c[a:b] = np.array(base)*(r.uniform(.86, 1.12) + np.roll(g, r.integers(w), 1)[a:b, :, None])
    return Image.fromarray((np.dstack([c.clip(0, 1), np.ones((h, w))])*255).astype('u1'), 'RGBA')


def planks(name, base, n, seed):
    """Boards standing side by side, each with a slightly different tone."""
    r = np.random.default_rng(seed); H, m = read(HERE/f'maps/{name}.png'); h, w = H.shape; t = r.uniform(.93, 1.05, n)[np.arange(w)*n//w]
    return Image.fromarray((np.dstack([(np.array(base)*t[None, :, None]*np.ones((h, w, 3))).clip(0, 1), np.ones((h, w))])*255).astype('u1'), 'RGBA')


def chalk():
    H, m = read(HERE/'maps/chalk.png'); h, w = H.shape; r = np.random.default_rng(8); y, x = np.mgrid[:h, :w]; x, y = (x + .5)*m - .575, .575 - (y + .5)*m
    smear = gaussian_filter(r.standard_normal((h, w)), (9, 34)); smear = np.clip(smear/smear.std()*.35 + .35, 0, 1)*np.clip(1.15 - 1.6*np.hypot(x, y), 0, 1); c = np.array(hx('2b3532')) + smear[..., None]*.085
    k = ((abs(x) > .53) | (abs(y) > .53) | ((y < -.498) & (abs(x) < .50)))[..., None]; c = np.where(k, np.array(WOOD), c); return Image.fromarray((np.dstack([c, k[..., 0]])*255).astype('u1'), 'RGBA')


def corn():
    H, m = read(HERE/'maps/corn.png'); r = np.random.default_rng(3); n = gaussian_filter(r.standard_normal(H.shape), 7); n = n/n.std(); k = np.clip((H - np.percentile(H, 5))/(np.percentile(H, 99) - np.percentile(H, 5)), 0, 1)
    c = np.array([.62, .38, .10])*(1 - k[..., None]) + np.array([.96, .84, .52])*k[..., None]; return Image.fromarray(((c*(1 + .05*n[..., None])).clip(0, 1)*255).astype('u1')).convert('RGBA')


CARD, d = plate(100, 75, c8(CREAM)); d.rectangle([v*S for v in (4, 4, 96, 26)], fill=(*c8(RED), 255)); fit(d, FONT, (10, 7, 90, 23), 'TUNE IN', c8(CREAM), True); fit(d, FONT, (10, 32, 90, 48), 'HANG ON WINDOW', INK, True); fit(d, FONT, (10, 52, 90, 68), 'TURN KNOB', INK, True)
METER = zone('meter', hx('7d8482'), [(lambda x, y, H: (abs(x) < .075) & (y < -.03) & (y > -.17), hx('d9a52c'), 1), (lambda x, y, H: (abs(x) < .082) & (y > .058) & (y < .152), [.10, .12, .13], 0)])
d = ImageDraw.Draw(METER); k = METER.width/.36; d.polygon([(q[0]*k, q[1]*k) for q in ((.180, .295), (.215, .365), (.145, .365))], outline=(*INK, 255), width=5); d.polygon([(q[0]*k, q[1]*k) for q in ((.186, .312), (.172, .338), (.180, .338), (.175, .358), (.190, .331), (.181, .331))], fill=(*INK, 255))
import PIL.ImageFont as F  # noqa: E402
d.text((.18*k, .395*k), 'DANGER', font=F.truetype(str(FONT), int(.045*k)), fill=(*INK, 255), anchor='mm')
DOOR = zone('door', hx('6f8078'), [(lambda x, y, H: (abs(x) < .40) & (y < -.74) & (y > -.965), hx('8a8d8a'), 1), (lambda x, y, H: (abs(x) < .20) & (y > .42) & (y < .58), CREAM, 1), (lambda x, y, H: (x > .335) & (x < .385) & (y > -.06) & (y < .13), hx('9a8a5c'), 1)])
d = ImageDraw.Draw(DOOR); k = DOOR.width/.96; q = 10
while d.textlength('STAFF ONLY', font=F.truetype(str(FONT), q)) < .33*k: q += 1
d.text((.48*k, (1.04 - .50)*k), 'STAFF ONLY', font=F.truetype(str(FONT), q), fill=(*c8(RED), 255), anchor='mm')
GLASS = hx('22323a'); frame = lambda t: (lambda x, y, H: H < t)

old = dict(rust=0, streak=.55, grime=.45, edge=.25, fade=.09, run=.30, ground=.10, rough=.82, grain=.55, dent=5)                 # painted plaster and boards outside
iron = dict(rust=.65, chip=.14, gather=.5, grime=.55, edge=.45, fade=.13, run=.4, ground=0, rough=.55, dent=.8, grain=.05)            # painted steel outside
one = dict(tile='', apart=True)
ITEMS = {
 'upper': ((2048, 520), old | dict(colour=LIME, under=BRICK, chip=.028, gather=.45, run=.38, ground=0, seed=2)),
 'dado': ((2048, 235), old | dict(colour=LIME, under=BRICK, chip=.05, gather=.45, ground=.55, seed=3)),
 'wood': ((2048, 149), dict(paint=wood(2048, 298, 4, WOOD), colour=WOOD, chip=0, rust=0, run=0, streak=0, grime=.6, edge=.35, fade=.08, ground=0, rough=.62, grain=.08, seed=4)),
 'cream': ((2048, 62), iron | dict(colour=CREAM, chip=.07, run=.6, seed=5)), 'red': ((2048, 48), iron | dict(colour=RED, seed=6)),
 'steel': ((2048, 38), iron | dict(colour=STEEL, chip=.2, seed=7)), 'rust': ((2048, 29), iron | dict(colour=RUST, chip=.6, rust=.9, rough=.8, seed=8)),
 'front': ((760, 257), one | iron | dict(colour=RED, paint=zone('front', RED, [(lambda x, y, H: y < -.35, hx('767b7b'), 1)]), chip=.045, rust=.2, gather=.6, ground=.30, run=.2, streak=.4, grime=.7, rough=.6, seed=9)),
 'cloth': ((330, 361), dict(tile='x', colour=CLOTH, metal=0, chip=0, rust=0, run=0, edge=.35, grime=.55, fade=.20, ground=.22, rough=.93, grain=.14, streak=.8, seed=10)),
 'hem': ((330, 38), dict(tile='x', colour=CLOTH, chip=0, rust=0, run=0, edge=.35, grime=.6, fade=.14, ground=.3, rough=.93, grain=.14, streak=.5, seed=11)),
 'screen': ((470, 412), one | dict(paint=zone('screen', hx('ddd6c6'), [(lambda x, y, H: (x < 0) & (y > 0), hx('d5cdba'), 1), (lambda x, y, H: (x > 0) & (y < 0), hx('c9c0ab'), 1)]), colour=hx('d9d2c1'), chip=.018, rust=.6, run=.40, grime=.5, edge=.3, fade=.07, ground=0, rough=.8, dent=5, grain=.1, seed=12)),
 'conc': ((360, 194), one | dict(colour=CONC, chip=0, rust=0, run=0, streak=0, grime=.45, edge=.3, fade=.18, ground=0, rough=.9, grain=.3, dent=2, seed=13)),
 'inner': ((420, 250), dict(tile='', paint=planks('inner', hx('d6c7a4'), 16, 4), colour=hx('d6c7a4'), chip=0, rust=0, run=0, grime=.6, edge=.2, fade=.07, ground=0, rough=.7, streak=.3, seed=14)),
 'slat': ((440, 234), one | dict(paint=wood(960, 510, 18, hx('b8976a'), 9), colour=hx('b8976a'), chip=0, rust=0, run=0, streak=0, grime=.6, edge=.3, fade=.05, ground=0, rough=.6, seed=15)),
 'chalk': ((262, 262), one | dict(paint=chalk(), colour=hx('2b3532'), chip=0, rust=0, run=0, streak=0, grime=.4, edge=.3, fade=.05, ground=0, rough=.85, seed=16)),
 'snack': ((560, 115), one | iron | dict(colour=DARK, paint=zone('snack', DARK, [(lambda x, y, H: (abs(x) < 1.55) & (abs(y) < .27) & (H > .0145), hx('ef7c5e'), 1)]), chip=.05, run=.25, grime=.45, seed=17)),
 'plate': ((480, 67), one | iron | dict(colour=CREAM, chip=.08, run=.4, seed=18)), 'blue': ((440, 74), one | iron | dict(colour=BLUE, chip=.12, run=.3, seed=19)), 'tag': ((240, 48), one | iron | dict(colour=CREAM, chip=.12, run=.15, seed=20)),
 'speak': ((120, 162), one | iron | dict(colour=hx('818a8b'), paint=zone('speak', hx('818a8b'), [(lambda x, y, H: (abs(x) < .092) & (y > -.052) & (y < .130) & (H < .0195), [.055, .06, .065], 0), (lambda x, y, H: np.hypot(x, y + .098) < .025, RED, 1), (lambda x, y, H: (abs(x) < .002) & (y > -.098) & (y < -.083) & (H > .03), CREAM, 1)]), chip=.10, seed=21)),
 'spside': ((72, 149), one | iron | dict(colour=hx('818a8b'), seed=22)), 'spcap': ((136, 40), one | iron | dict(colour=STEEL, seed=23)), 'card': ((100, 75), one | iron | dict(paint=CARD, colour=CREAM, rust=.3, chip=.06, run=.1, under=hx('8b8e8c'), seed=24)),
 'can': ((226, 226), one | dict(colour=TIN, metal=.3, paint=zone('can', TIN, [(lambda x, y, H: (abs(x) < .17) & (y < -.018) & (y > -.082), hx('e4dcc4'), 1), (lambda x, y, H: np.min([np.hypot(x - .148*np.cos(2.0944*k - 1.5708), y - .148*np.sin(2.0944*k - 1.5708)) for k in range(3)], 0) < .026, [.09, .095, .10], 0)]), chip=.10, under=hx('6f6a62'), rust=.35, run=.15, streak=.2, grime=.65, edge=.7, fade=.16, ground=0, rough=.42, dent=1.5, grain=.04, seed=25)),
 'canr': ((170, 170), one | dict(colour=OLD, metal=.1, paint=zone('can', OLD, [(lambda x, y, H: (abs(x) < .17) & (y < -.018) & (y > -.082), hx('e4dcc4'), 1), (lambda x, y, H: np.min([np.hypot(x - .148*np.cos(2.0944*k - 1.5708), y - .148*np.sin(2.0944*k - 1.5708)) for k in range(3)], 0) < .026, [.09, .095, .10], 0)]), chip=.30, under=hx('6f6a62'), rust=.9, run=.15, streak=.2, grime=.65, edge=.7, fade=.16, ground=0, rough=.72, dent=1.5, grain=.04, seed=45)),
 'canside': ((400, 40), one | dict(colour=TIN, metal=.3, chip=.15, under=hx('6f6a62'), rust=.4, run=.1, streak=.3, grime=.6, edge=.6, fade=.14, ground=0, rough=.42, seed=26)),
 'window': ((350, 246), one | iron | dict(colour=CREAM, paint=zone('window', CREAM, [(lambda x, y, H: (H < .0148) & ~((abs(x) < .285) & (y < -.265)), GLASS, 0), (lambda x, y, H: (np.hypot(x + .30, y - .10) < .076) & (H > .0025), hx('8b9190'), 1), (lambda x, y, H: (abs(x) < .265) & (y > -.405) & (y < -.285), [.05, .055, .06], 0)]), chip=.07, run=.25, rough=.45, seed=27)),
 'door': ((210, 455), one | iron | dict(paint=DOOR, colour=hx('6f8078'), chip=.09, ground=.45, seed=28)), 'meter': ((108, 150), one | iron | dict(paint=METER, colour=hx('7d8482'), chip=.10, seed=29)),
 'vent': ((168, 87), one | iron | dict(colour=hx('8a8f8d'), chip=.02, rust=.4, seed=30)), 'aircon': ((230, 158), one | iron | dict(colour=hx('d5d2c6'), paint=zone('aircon', hx('d5d2c6'), [(lambda x, y, H: (np.hypot(x + .13, y) < .240) & (np.hypot(x + .13, y) > .047) & (H < .013), [.07, .075, .08], 0)]), chip=.03, run=.6, seed=31)),
 'corn': ((160, 111), dict(tile='', paint=corn(), colour=[.92, .76, .42], chip=0, rust=0, run=0, streak=0, grime=.35, edge=.3, fade=.05, ground=0, rough=.85, seed=32)),
 'pop': ((220, 67), one | iron | dict(colour=RED, paint=zone('pop', RED, [(lambda x, y, H: (abs(y) < .056) & (np.floor((x + .33)/.055) % 2 == 1), CREAM, 1)]), chip=.05, rust=.2, run=.05, rough=.4, seed=33)),
 'marquee': ((420, 151), one | iron | dict(colour=hx('e3dfd2'), paint=zone('marquee', hx('e3dfd2'), [(lambda x, y, H: (abs(x) > 2.455) | (abs(y) > .855), RED, 1), (lambda x, y, H: (H > .0205) & (abs(x) < 2.45) & (abs(y) < .87), hx('85898a'), 1)]), chip=.03, run=.55, grime=.6, seed=34)),
 'plastic': ((150, 150), one | dict(colour=hx('dedbd0'), chip=0, rust=0, run=0, streak=.15, grime=.62, edge=.2, fade=.09, ground=0, rough=.5, grain=.05, seed=35)), 'plasticr': ((150, 150), one | dict(colour=hx('b8442f'), chip=0, rust=0, run=0, streak=.15, grime=.55, edge=.5, fade=.16, ground=0, rough=.55, grain=.05, seed=36)),
 'top': ((190, 190), one | dict(colour=hx('dedbd0'), chip=0, rust=0, run=0, streak=0, grime=.6, edge=.2, fade=.10, ground=0, rough=.48, grain=.05, seed=37)),
 'glass': ((150, 121), one | iron | dict(colour=CREAM, paint=zone('glass', CREAM, [(frame(.0125), GLASS, 0)]), chip=.10, rough=.4, seed=38)),
 'black': ((60, 60), dict(flat=True, colour=[.045, .047, .05], rough=.8))}


def settle(items, W, H, pad=8):
    """Finds a place for every island by trying many orders on a skyline. Strips stay on top."""
    top, out = 0, {}
    for n, v in items.items():
        if v[0][0] == W: out[n] = (0, top, *v[0]); top += v[0][1] + pad
    r = np.random.default_rng(0); isl = {n: v[0] for n, v in items.items() if v[0][0] != W}; best = None
    for t in range(1500):
        order = sorted(isl, key=lambda n: -isl[n][1]*(1 if not t else r.uniform(.6, 1.5))); sky = np.full(W + pad, top); q = {}
        for n in order:
            w, h = isl[n]; steps = sorted({0, *(np.nonzero(np.diff(sky))[0] + 1)}); c = [(sky[x:x + w + pad].max(), x) for x in steps if x + w <= W]; y, x = min(c); q[n] = (int(x), int(y), w, h); sky[x:x + w + pad] = y + h + pad
        k = sky.max() - pad
        if best is None or k < best[0]: best = (k, q)
        if k <= H: break
    print('PLACES', best[0], 'of', H, 'after', t + 1, flush=True); assert best[0] <= H; return {n: ((out | best[1])[n], v[1]) for n, v in items.items()}


if __name__ == '__main__': pack(HERE, 'MatineProps', (2048, 2048), settle(ITEMS, 2048, 2048))

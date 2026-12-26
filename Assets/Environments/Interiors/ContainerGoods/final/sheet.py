"""Sheet of the goods, 1024 x 1024: T_ContainerGoods_* and regions.json. python sheet.py. Every text is invented."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
from packsheet import pack  # noqa: E402
FONT = str(ROOT/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf'); K = 900                     # pixels a metre while painting
smooth = lambda r, h, w, s: (lambda v: v/v.std())(gaussian_filter(r.standard_normal((h, w)), s))
image = lambda c, a=1.: Image.fromarray((np.dstack([np.clip(c, 0, 1), np.ones(c.shape[:2])*a])*255).astype('u1'), 'RGBA')


def wood(w, h, tone, seed, n, across=True):
    """Pine boards, each cut from another place."""
    r = np.random.default_rng(seed); W, H = round(w*K), round(h*K); a, b = (H, W) if across else (W, H); g = smooth(r, a*2, b, (1.1, 70))*.06 + smooth(r, a*2, b, (5, 200))*.07; c = np.zeros((a, b, 3))
    for i in range(n): p, q = a*i//n, a*(i + 1)//n; o = int(r.integers(0, a)); c[p:q] = (np.array(tone)*r.uniform(.86, 1.10) + r.uniform(-.012, .012, 3))*(1 + g[o:o + q - p])[..., None]
    for _ in range(round(w*h*9)):                                                                # knots
        y, x = int(r.integers(9, a - 9)), int(r.integers(20, b - 20)); yy, xx = np.ogrid[-9:9, -20:20]; k = np.exp(-((yy/3.6)**2 + (xx/8)**2))[..., None]; c[y - 9:y + 9, x - 20:x + 20] *= 1 - .55*k
    return image(c if across else c.transpose(1, 0, 2))


def write(im, w, lines, seed=1, worn=.0):
    """lines: (x, y of the middle in metres, height of the letters, text, colour). worn: share of a stencil that did not take."""
    top = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(top); k = im.width/w
    for x, y, s, text, c in lines: d.text((im.width/2 + x*k, im.height/2 - y*k), text, font=ImageFont.truetype(FONT, round(s*k*1.38)), fill=(*c, 255), anchor='mm')
    return over(im, top, seed, worn)


def over(im, top, seed=1, worn=.0):
    a = np.asarray(top).astype(float)
    if worn: n = smooth(np.random.default_rng(seed), im.height, im.width, 3) + .6*smooth(np.random.default_rng(seed + 1), im.height, im.width, 14); a[..., 3] *= np.clip((n - np.quantile(n, worn))*2.5, 0, 1)*.88
    out = im.copy(); out.alpha_composite(Image.fromarray(a.astype('u1'), 'RGBA')); return out


def logo(name, w):
    """The approved PRYORS letters, w pixels wide. Never another font for the name of the game."""
    im = Image.open(ROOT/f'Assets/Interface/Brand/{name}.png').convert('RGBA'); im = im.crop(im.getchannel('A').point(lambda v: 255*(v > 40)).getbbox()); return im.resize((round(w), round(w*im.height/im.width)), Image.LANCZOS)


def stamp(im, w, x, y, size, seed=1, worn=.0):
    """The logo in ink, size metres wide, with its middle at x, y."""
    k = im.width/w; top = Image.new('RGBA', im.size, (0, 0, 0, 0)); l = logo('LogoDark', size*k); top.alpha_composite(l, (round(im.width/2 + x*k - l.width/2), round(im.height/2 - y*k - l.height/2))); return over(im, top, seed, worn)


def shape(im, w, draw, seed=1, worn=.0): top = Image.new('RGBA', im.size, (0, 0, 0, 0)); k = im.width/w; draw(ImageDraw.Draw(top), lambda x, y: (im.width/2 + x*k, im.height/2 - y*k)); return over(im, top, seed, worn)


def plain(w, h, c, seed, n=.05): r = np.random.default_rng(seed); W, H = round(w*K), round(h*K); return image(np.array(c)*(1 + n*.5*smooth(r, H, W, 1) + n*.5*smooth(r, H, W, (2, 40)))[..., None])


INK, RED, CREAM, TAPE = (34, 33, 31), (150, 42, 34), (224, 218, 200), (158, 122, 78)
CARD, PINE, OLD = [.52, .40, .275], [.50, .415, .30], [.43, .355, .255]; TEAL, OCHRE, BLUE, GREEN, DARK = [.185, .30, .30], [.62, .42, .14], [.19, .275, .335], [.285, .315, .22], [.135, .14, .145]


def carton():
    im = plain(.52, .36, CARD, 1); im = shape(im, .52, lambda d, p: (d.rectangle([*p(-.03, .19), *p(.03, .10)], fill=(*TAPE, 255)), d.rectangle([*p(.055, .01), *p(.215, -.13)], fill=(*CREAM, 255)), d.rectangle([*p(.055, .01), *p(.215, -.028)], fill=(*RED, 255)), [d.rectangle([*p(.075 + i*.0083, -.095), *p(.075 + i*.0083 + (.0025 if i*7 % 5 < 3 else .005), -.120)], fill=(*INK, 255)) for i in range(15)]))
    im = write(im, .52, [(.135, -.009, .022, 'PORT SOUTH', CREAM), (.135, -.050, .020, 'GATE 4', INK), (.135, -.076, .014, 'KEEP DRY', INK), (-.14, -.041, .016, 'STORES', INK)], 2); im = stamp(im, .52, -.14, .004, .176, 2)
    return shape(im, .52, lambda d, p: [d.polygon([p(x - .022, -.105), p(x + .022, -.105), p(x + .022, -.098), p(x - .022, -.098)], fill=(*INK, 255)) or d.polygon([p(x, -.055), p(x - .018, -.074), p(x - .007, -.074), p(x - .007, -.094), p(x + .007, -.094), p(x + .007, -.074), p(x + .018, -.074)], fill=(*INK, 255)) for x in (-.17, -.11)], 3, .05)


def stripe(w, h, y0, y1, seed): return shape(plain(w, h, CARD, seed), w, lambda d, p: d.rectangle([*p(-w, y1), *p(w, y0)] if y0 < 0 else [*p(-.03, y1), *p(.03, y0)], fill=(*TAPE, 255)))


crate = write(wood(1.2, .8, PINE, 5, 6), 1.2, [(0, -.065, .060, 'PORT SOUTH  -  No. 0318', INK), (-.24, -.245, .055, 'FRAGILE', RED), (.22, -.245, .045, '180 KG', INK)], 6, .05); crate = stamp(crate, 1.2, 0, .115, .66, 6, .05)
end = write(wood(.8, .8, PINE, 7, 6), .8, [(0, -.04, .10, '0318', INK), (0, -.215, .050, 'THIS SIDE UP', INK)], 8, .05)
chest = write(plain(.8, .45, DARK, 9, .03), .8, [(0, -.075, .060, 'SPARES', CREAM), (0, -.145, .030, 'LOT 27  -  HANDLE WITH CARE', CREAM)], 10)
tote = write(plain(.6, .32, BLUE, 11, .02), .6, [(0, -.028, .045, 'TOOLS', CREAM)], 12, .02)
can = plain(.34, .44, GREEN, 13, .02)

steel = dict(tile='', apart=True, rust=.35, chip=.10, gather=.35, grime=.55, edge=.45, fade=.10, run=.05, streak=.3, ground=0, rough=.48, grain=.04)
box_ = dict(tile='', apart=True, colour=CARD, under=[.62, .50, .36], rust=0, chip=.035, run=0, streak=0, grime=.42, edge=.22, fade=.12, ground=.12, rough=.88, grain=.10, dent=2.5)
timber = dict(tile='', apart=True, colour=PINE, under=[.64, .53, .38], rust=0, chip=.05, run=0, streak=.15, grime=.75, edge=.32, fade=.14, ground=.22, rough=.82, grain=.18)
plastic = dict(tile='', apart=True, rust=0, chip=.02, run=0, streak=.1, grime=.55, edge=.28, fade=.10, ground=.18, rough=.50, grain=.04)
trunk = plastic | dict(colour=DARK, under=[.40, .40, .39], chip=.05, rough=.46, edge=.5)
ITEMS = {
 'post': ((26, 600), steel | dict(colour=TEAL, seed=1)), 'beam': ((420, 30), steel | dict(colour=OCHRE, seed=2, chip=.12)), 'board': ((400, 160), timber | dict(paint=wood(1.28, .52, OLD, 3, 3), colour=OLD, seed=3, grime=.5)),
 'carton': ((216, 150), box_ | dict(paint=carton(), seed=4)), 'ctop': ((170, 138), box_ | dict(paint=stripe(.52, .42, -.03, .03, 5), seed=5)), 'cend': ((150, 128), box_ | dict(paint=stripe(.42, .36, .10, .19, 6), seed=6)),
 'tote': ((216, 116), plastic | dict(paint=tote, colour=BLUE, seed=7)), 'toteend': ((140, 106), plastic | dict(colour=BLUE, seed=8)), 'lid': ((160, 112), plastic | dict(colour=[v*.9 for v in BLUE], seed=9)),
 'can': ((124, 160), steel | dict(paint=can, colour=GREEN, seed=10, dent=1.5)), 'canend': ((56, 154), steel | dict(colour=GREEN, seed=11)), 'cloth': ((190, 178), box_ | dict(paint=shape(plain(.8, .75, [.31, .325, .225], 12), .8, lambda d, p: [d.rectangle([*p(x - .018, .4), *p(x + .018, -.4)], fill=(52, 48, 40, 255)) for x in (-.24, .24)]), colour=[.31, .325, .225], under=[.34, .36, .24], chip=0, seed=12, grime=.6, fade=.2)), 'clothend': ((64, 64), box_ | dict(colour=[.32, .34, .23], chip=0, seed=13, grime=.9)),
 'crate': ((420, 280), timber | dict(paint=crate, seed=14)), 'crateend': ((280, 280), timber | dict(paint=end, seed=15)), 'cratetop': ((288, 192), timber | dict(paint=wood(1.2, .8, PINE, 16, 7), seed=16, ground=0)),
 'chest': ((300, 169), trunk | dict(paint=chest, seed=27, chip=.03)), 'chestend': ((170, 153), trunk | dict(seed=18)), 'chesttop': ((240, 150), trunk | dict(seed=19, ground=0, fade=.2)),
 'pallet': ((420, 45), timber | dict(paint=wood(1.3, .14, OLD, 20, 2), colour=OLD, seed=20))}
if __name__ == '__main__': pack(HERE, 'ContainerGoods', (1024, 1024), ITEMS)

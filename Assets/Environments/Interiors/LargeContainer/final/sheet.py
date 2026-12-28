"""Works the height maps into one 1024 x 2048 sheet, T_ContainerProps_*, and regions.json. python sheet.py
Strips of full width repeat along U: wall, inner, rail and floor. The rest are islands. Text and numbers are invented."""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
from surface import read, work  # noqa: E402
TEAL, WHITE, BLACK = [.17, .33, .33], (222, 219, 205), (28, 30, 31); under = TEAL
S = 3; font = lambda px: ImageFont.truetype(str(ROOT/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf'), px*S)


def plate(w, h, bg=WHITE): im = Image.new('RGBA', (w*S, h*S), (*bg, 255)); return im, ImageDraw.Draw(im)


def fit(d, box, text, fill=BLACK):
    """Stencil line that fills the box."""
    x0, y0, x1, y1 = [v*S for v in box]; k = 10; f = lambda k: d.textbbox((0, 0), text, font=font(k))
    while f(k + 1)[2] - f(k + 1)[0] < x1 - x0 and f(k + 1)[3] - f(k + 1)[1] < y1 - y0: k += 1
    b = f(k); d.text((x0 - b[0], (y0 + y1)/2 - (b[1] + b[3])/2), text, font=font(k), fill=(*fill, 255))


def logo(name, w):
    """The approved PRYORS letters, w pixels wide. Never another font for the name of the game."""
    im = Image.open(ROOT/f'Assets/Interface/Brand/{name}.png').convert('RGBA'); im = im.crop(im.getchannel('A').point(lambda v: 255*(v > 40)).getbbox()); return im.resize((round(w), round(w*im.height/im.width)), Image.LANCZOS)


ID, d = plate(336, 92); fit(d, (14, 10, 262, 82), 'PRYU 274016'); d.rectangle([v*S for v in (276, 14, 322, 78)], fill=(*BLACK, 255)); fit(d, (287, 20, 312, 72), '3', WHITE)
DATA, d = plate(240, 200)
for i, (a, b) in enumerate((('MAX GROSS', '32,500 KG'), ('TARE', '5,640 KG'), ('PAYLOAD', '26,860 KG'), ('CUBE', '128 CU.M'))):
    y = 32 + i*46
    for s, x, k in ((a, 13, 0), (b, 227, 1)): q = d.textbbox((0, 0), s, font=font(27)); d.text((x*S - q[2]*k, y*S - (q[1] + q[3])/2), s, font=font(27), fill=(*BLACK, 255))
SIGN, d = plate(88, 88, (226, 168, 34)); d.rectangle([v*S for v in (5, 5, 83, 83)], outline=(*BLACK, 255), width=3*S); fit(d, (14, 14, 74, 48), '2.9 m'); fit(d, (14, 54, 74, 76), 'HIGH LOAD')
NAME, d = plate(336, 100, tuple(int(255*v) for v in TEAL)); l = logo('LogoLight', 214*S); NAME.alpha_composite(l, (6*S, round((100*S - l.height)/2))); fit(d, (228, 24, 328, 48), 'CONTAINER LINE', (226, 168, 34)); fit(d, (228, 54, 328, 78), 'PORT SOUTH', (226, 168, 34))
HAZ, d = plate(336, 28, (226, 168, 34))
for i in range(-2, 24): d.polygon([(v[0]*S, v[1]*S) for v in ((i*28, 28), (i*28 + 14, 28), (i*28 + 42, 0), (i*28 + 28, 0))], fill=(*BLACK, 255))


def wood():
    r = np.random.default_rng(5); h, w = 470, 2048; c = np.zeros((h, w, 3)); fine = gaussian_filter(r.standard_normal((h, w)), (.8, 60), mode='wrap'); wide = gaussian_filter(r.standard_normal((h, w)), (5, 190), mode='wrap')
    g = fine/fine.std()*.10 + wide/wide.std()*.12
    for i, k in enumerate((.95, 1.12, .86, 1.03)): a, b = i*h//4, (i + 1)*h//4; c[a:b] = np.array([.40, .235, .13])*(k + np.roll(g, i*500, 1)[a:b, :, None])
    return Image.fromarray((np.dstack([np.clip(c, 0, 1), np.ones((h, w))])*255).astype('u1'), 'RGBA')


def dark(name, inside, colour, base):
    """Colours what lies in shadow or is another material; nothing wears there."""
    H, m = read(HERE/f'maps/{name}.png'); h, w = H.shape; y, x = np.mgrid[:h, :w]; x, y = (x + .5)*m - w*m/2, h*m/2 - (y + .5)*m; k = gaussian_filter(inside(x, y, H).astype(float), 1)[..., None]
    return Image.fromarray((np.dstack([np.array(base)*(1 - k) + np.array(colour)*k, 1 - k])*255).astype('u1'), 'RGBA')


seal = lambda x, y, H: ((abs(x) > 1.112) | (abs(y) > 1.257))
hole = lambda x, y, H: np.hypot(np.maximum(abs(x) - .016, 0)/.026, y/.030) < 1
label = dict(tile='', under=under, chip=.16, rust=0, run=.25, grime=.35, edge=0, fade=.10, ground=0, rough=.6, grain=.03, shade=.4)
steel = dict(tile='', colour=TEAL, chip=.35, run=.3, ground=0)
P = {  # region: place on the sheet, recipe
 'wall': ((0, 0, 1024, 856), dict(tile='x', colour=TEAL, seed=3, chip=.075, gather=.32, grime=.62, edge=.42, fade=.17, run=.5, dent=2.5)),
 'inner': ((0, 864, 1024, 160), dict(tile='x', colour=[.68, .69, .65], seed=9, chip=.03, gather=.32, grime=.3, shade=.5, edge=.25, fade=.10, run=.25, dent=2)),
 'rail': ((0, 1032, 1024, 56), dict(tile='x', colour=TEAL, seed=5, chip=.30, grime=.55, edge=.5, run=.5, ground=.12, fade=.15)),
 'floor': ((0, 1096, 1024, 136), dict(tile='xy', paint=wood(), colour=[.40, .235, .13], seed=6, chip=0, rust=0, run=0, grime=.6, edge=.25, fade=.05, rough=.72, grain=.09)),
 'door': ((0, 1240, 680, 760), dict(tile='', paint=dark('door', seal, [.045, .048, .05], TEAL), colour=TEAL, seed=12, chip=.10, grime=.62, edge=.42, run=.7, ground=.25, fade=.17, dent=2.5)),
 'id': ((688, 1240, 336, 92), label | dict(paint=ID, colour=[.87, .86, .80], seed=21)),
 'data': ((688, 1340, 240, 200), label | dict(paint=DATA, colour=[.87, .86, .80], seed=22)),
 'sign': ((936, 1340, 88, 88), label | dict(paint=SIGN, colour=[.87, .66, .13], seed=23, chip=.1)),
 'cast': ((936, 1436, 88, 72), steel | dict(paint=dark('cast', hole, [.012, .012, .013], TEAL), seed=24, chip=.8, edge=.6)),
 'seal': ((936, 1516, 88, 24), dict(tile='', colour=[.05, .053, .055], chip=0, rust=0, run=0, grime=.3, edge=.1, rough=.75, ground=0)),
 'hazard': ((688, 1548, 336, 28), label | dict(paint=HAZ, colour=[.87, .66, .13], seed=25, chip=.3)),
 'galv': ((688, 1584, 336, 40), dict(tile='xy', colour=[.40, .42, .42], metal=.75, rough=.46, seed=26, chip=.3, rust=.75, run=.2, grime=.5, edge=.2, fade=.2)),
 'pocket': ((688, 1632, 120, 40), steel | dict(paint=dark('pocket', lambda x, y, H: (abs(x) < .155) & (abs(y) < .038), [.018, .019, .02], TEAL), seed=27, chip=.5)),
 'bracket': ((816, 1632, 72, 54), steel | dict(seed=28)), 'lockbox': ((896, 1632, 72, 62), dict(tile='', colour=[.34, .36, .36], metal=.7, rough=.45, seed=29, chip=.4, run=.3, ground=0)),
 'hinge': ((688, 1702, 96, 60), steel | dict(seed=30, chip=.45)), 'steel': ((792, 1702, 100, 100), steel | dict(seed=31, chip=.3)),
 'name': ((688, 1810, 336, 100), label | dict(paint=NAME, colour=TEAL, seed=32, chip=.12))}


def one(item):
    name, ((x, y, w, h), recipe) = item; maps = work(*read(HERE/f'maps/{name}.png'), recipe); out = []
    for i, v in enumerate(maps):
        wrap = recipe['tile'].startswith('x'); v = np.pad(v, ((0, 0), (v.shape[1]//4,)*2, (0, 0)), 'wrap') if wrap else v     # scale a tile together with its neighbours
        ch = [np.asarray(Image.fromarray(v[..., k].astype('f4')).resize((w + w//4*2 if wrap else w, h), Image.LANCZOS)) for k in range(3)]; v = np.dstack(ch)
        v = v[:, w//4:w//4 + w] if wrap else v
        if i == 1: n = v*2 - 1; v = n/np.linalg.norm(n, axis=2, keepdims=True)*.5 + .5
        out.append(np.clip(v, 0, 1))
    return name, (x, y, w, h), out


if __name__ == '__main__':
    A = [np.ones((2048, 1024, 3))*np.array(c) for c in (TEAL, (.5, .5, 1), (1, .6, 0))]
    with ThreadPoolExecutor(6) as pool: done = list(pool.map(one, P.items()))
    for name, (x, y, w, h), maps in done:
        for a, v in zip(A, maps):
            g = 4; y0, y1, x0, x1 = max(y - g, 0), min(y + h + g, 2048), max(x - g, 0), min(x + w + g, 1024)    # borders carried outwards, so smaller levels do not bleed
            a[y0:y1, x0:x1] = v[np.clip(np.arange(y0, y1) - y, 0, h - 1)][:, np.clip(np.arange(x0, x1) - x, 0, w - 1)]
    for t, a in zip(('BaseColor', 'Normal', 'ORM'), A): Image.fromarray((a*255 + .5).astype('u1')).save(HERE/f'T_ContainerProps_{t}.png', optimize=True)
    (HERE/'regions.json').write_text(json.dumps({k: v[0] for k, v in P.items()})); print('SHEET', len(P), 'regions')

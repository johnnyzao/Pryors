"""Sheet of the plantation room, 2048 x 2048: T_PlantationRoom_* and regions.json. python sheet.py. Texts are invented.
Approved image: ../imagem/conceito/sala-1.jpg"""
import json, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
from packsheet import pack, plate, fit, S  # noqa: E402
FONT = ROOT/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf'; W = 2048
CREAM, GREEN, INK, OCHRE, RED = (222, 213, 186), (62, 88, 68), (34, 36, 34), (201, 146, 52), (150, 38, 30)
def smooth(r, h, w, s): k = np.repeat(np.repeat(r.standard_normal((h//4 + 1, w//4)), 4, 0), 4, 1)[:h] if np.min(s) >= 16 else r.standard_normal((h, w)); v = gaussian_filter(k, s, mode='wrap'); return v/v.std()
step = lambda v, a, b: (lambda t: t*t*(3 - 2*t))(np.clip((v - a)/(b - a), 0, 1))
rgba = lambda c, a=1.: Image.fromarray((np.dstack([np.clip(c, 0, 1), np.ones(c.shape[:2])*a])*255).astype('u1'), 'RGBA')
mix = lambda c, k, to: c*(1 - k[..., None]) + np.asarray(to)*k[..., None]


def grid(h, w, rows, cols, shift):
    """Number of the brick or tile under each pixel, and a random value for each."""
    y, x = np.mgrid[0:h, 0:w]; j = (h - 1 - y)*rows//h; i = ((x/w*cols - shift*(j % 2)) % cols).astype(int); return lambda r: r.random((rows, cols))[j, i], (x/w*cols - shift*(j % 2)) % 1, ((h - 1 - y)/h*rows) % 1


def wall():
    """Old brick under cream and green paint, flaking in a few groups. The paint has its thickness in the height too."""
    src = HERE/'maps/wall_raw.png'
    if not src.exists(): [shutil.move(HERE/f'maps/wall.{e}', HERE/f'maps/wall_raw.{e}') for e in ('png', 'json')]
    info = json.loads((HERE/'maps/wall_raw.json').read_text()); H = np.asarray(Image.open(src)).astype('f8')/65535*info['depth_m']; h, w = H.shape; r = np.random.default_rng(31)
    each, fx, fy = grid(h, w, 47, 25, .5); up = np.linspace(3.5, 0, h)[:, None]
    big, mid, fine = smooth(r, h, w, (46, 62)), smooth(r, h, w, (9, 12)), smooth(r, h, w, 2.2)
    zone = np.exp(-((up - 1.75)/.75)**2)*.55 + np.exp(-((up - .25)/.25)**2)*.35 - .25 + .15*(up > 3.0)
    f = big*1.35 + mid*.40 + fine*.16 + zone*1.2 + (each(r) - .5)*.8; t = np.percentile(f, 93.5); bare = step(f, t, t + .10); ring = step(f, t - .22, t - .12)*(1 - bare)
    joint = step(np.maximum(abs(fx - .5)*2*.24/.0745, 0), 0, 1)*0 + ((abs(fx - .5) > .5 - .0052/.24) | (abs(fy - .5) > .5 - .0052/.0745))
    a = each(r)[..., None]; brick = np.array([.44, .245, .18])*(1 - a) + np.array([.315, .17, .135])*a; brick = brick*(1 + fine[..., None]*.07 + mid[..., None]*.05); brick = np.where((each(r) > .92)[..., None], brick*.72, brick)
    brick = np.where(joint[..., None], np.array([.46, .41, .345])*(1 + fine[..., None]*.05), brick)
    cream, green = np.array(CREAM)/255*.93, np.array(GREEN)/255; low = step(1.30 + .004*mid - up, -.004, .004); paint = cream*(1 - low[..., None]) + green*low[..., None]
    band = step(up, 1.285, 1.293)*step(1.335 - up, 0, .008); paint = mix(paint, band, np.array([.125, .17, .14]))      # painted line between the two colours
    paint = paint*(1 + (each(r) - .5)[..., None]*.055 + mid[..., None]*.012)
    soot = step(up, 2.75, 3.5)*.16 + step(.45 - up, 0, .45)*.30; paint = paint*(1 - (soot*(1 + .25*np.clip(big, -1, 1)))[..., None])
    rub = np.exp(-((up - .78)/.16)**2)*np.clip(smooth(r, h, w, (1, 40)) - 1.25, 0, 1)*.5; paint = mix(paint, np.clip(rub, 0, .4), paint*.45)      # benches and boxes pushed against it
    c = mix(mix(paint, ring*.75, paint*.78 + .10), bare, brick)
    H = H + (1 - bare)*.0013 - ring*.0004*mid; H = H - H.min(); d = H.max(); Image.fromarray((H/d*65535 + .5).astype('u2')).save(HERE/'maps/wall.png'); (HERE/'maps/wall.json').write_text(json.dumps(info | dict(depth_m=float(d))))
    return rgba(c, 1 - bare)


def floor():
    r = np.random.default_rng(12); h, w = 615, W; each, fx, fy = grid(h, w, 6, 20, 0); a, b = each(r)[..., None], each(r)[..., None]; fine, mid, big = smooth(r, h, w, 1.6), smooth(r, h, w, 9), smooth(r, h, w, (60, 90))
    c = np.array([.395, .235, .175])*(1 - a) + np.array([.325, .185, .14])*a; c = np.where(b > .95, np.array([.42, .28, .215]), c); c = c*(1 + fine[..., None]*.035 + mid[..., None]*.045)
    c = mix(c, np.clip(big*.30, 0, .26), [.42, .315, .25]); g = (abs(fx - .5) > .5 - .004/.30) | (abs(fy - .5) > .5 - .004/.30); return rgba(np.where(g[..., None], np.array([.135, .115, .10]), c))


def ceil():
    """Concrete poured on sheets of 1.2 x 2 m: cloudy, small holes of air, pale lime at a few joints."""
    r = np.random.default_rng(3); h, w = 410, W; c = np.ones((h, w, 3))*np.array([.43, .405, .36]); fine, mid, big = smooth(r, h, w, 1.2), smooth(r, h, w, (8, 10)), smooth(r, h, w, (34, 48)); x = np.arange(w)*3//w; tone = np.array([-.015, .02, 0])[x][None]
    c = c*(1 + tone + fine*.022 + mid*.05 + big*.075)[..., None]; hole = gaussian_filter((r.random((h, w)) > .9988).astype(float), 1.0, mode='wrap')*5; c = mix(c, np.clip(hole, 0, .7), [.13, .12, .105])
    pale = np.clip(smooth(r, h, w, (9, 16)) - 1.6, 0, 1)*.35; return rgba(mix(c, pale, [.60, .575, .53]))


def lamp():
    n = 320; y, x = np.mgrid[-1:1:n*1j, -1:1:n*1j]; d = np.hypot(x, y); a = np.arctan2(y, x); c = np.ones((n, n, 3))*np.array([1, .93, .80])*(1.02 - .22*d**2)[..., None]
    wire = (abs(((a/(2*np.pi)*8) % 1) - .5)*2*np.pi*d/8 < .022) & (d > .16) | (abs(d - .62) < .024) | (abs(d - .16) < .03); return rgba(np.where(((d > .90) | wire)[..., None], np.array([.13, .10, .07]), c))


def strip():
    h, w = 108, 870; x, y = np.meshgrid(np.linspace(-1, 1, w), np.linspace(-1, 1, h)); glass = (abs(x) < .965) & (abs(y) < .72); return rgba(np.where(glass[..., None], np.array([1, .95, .84])*(1 - .16*y[..., None]**2), np.array([.20, .21, .20])))


def case():
    n = Image.new('RGBA', (270, 378), (*[int(v*255) for v in (.30, .34, .31)], 255)); return n


def signs():
    A, d = plate(210, 138, CREAM); d.rectangle([v*S for v in (8, 8, 202, 42)], fill=(*GREEN, 255)); fit(d, FONT, (18, 13, 192, 37), 'BEFORE YOU LEAVE', CREAM, True)
    for i, t in enumerate(('CLOSE THE WATER', 'SWITCH OFF THE BENCHES', 'KEEP THE DRAINS CLEAR')): fit(d, FONT, (18, 50 + i*27, 192, 70 + i*27), t, INK, True)
    B, d = plate(210, 138, GREEN); d.rectangle([v*S for v in (8, 96, 202, 130)], fill=(*OCHRE, 255)); fit(d, FONT, (18, 14, 192, 62), 'NO FLAMES', CREAM, True); fit(d, FONT, (18, 68, 192, 90), 'FIRE BOTTLE BY THE COLUMN', CREAM, True); fit(d, FONT, (18, 101, 192, 125), 'WET FLOOR', INK, True)
    O, d = plate(150, 132, RED); d.rectangle([v*S for v in (0, 36, 150, 92)], fill=(*CREAM, 255)); fit(d, FONT, (8, 40, 142, 66), 'FIRE', INK, True); fit(d, FONT, (8, 70, 142, 88), 'PULL PIN - AIM LOW', INK, True); return A, B, O


def items():
    A, B, O = signs(); col = lambda t: [v/255 for v in t]; metal = dict(tile='x', gather=.3, streak=.3, ground=0, grime=.6, edge=.45, fade=.16, grain=.05, chip=.10, rust=.6, run=.2)
    enamel = dict(tile='', apart=True, chip=.035, rust=.55, run=.3, grime=.35, edge=0, fade=.06, ground=0, rough=.34, streak=.3); flat = lambda im, **k: dict(flat=True, paint=im, **k)
    return {
     'wall': ((0, 0, W, 960), dict(tile='x', paint=wall(), colour=col(CREAM), seed=3, chip=.02, gather=.15, under=[.50, .42, .35], rust=0, run=.12, streak=.7, grime=.42, shade=.75, edge=.12, fade=.09, ground=.22, rough=.58, grain=.10, dent=1.5)),
     'floor': ((0, 968, W, 540), dict(tile='xy', paint=floor(), colour=[.36, .21, .155], seed=6, chip=.02, gather=.1, under=[.27, .15, .115], rust=0, run=0, streak=0, grime=.5, edge=.28, fade=.10, rough=.50, grain=.10, dent=1)),
     'ceil': ((0, 1516, W, 200), dict(tile='xy', paint=ceil(), colour=[.43, .405, .36], seed=9, chip=0, rust=0, run=0, streak=0, grime=.45, edge=.15, fade=.08, rough=.86, grain=.22, dent=2)),
     'pipe': ((0, 1724, W, 28), metal | dict(colour=[.31, .185, .13], seed=12, rough=.62, chip=.16, rust=1)),
     'drain': ((0, 1760, W, 44), metal | dict(colour=[.27, .265, .245], seed=15, metal=.4, rough=.45, shade=1, grime=.95, fade=.2)),
     'galv': ((0, 1812, W, 14), metal | dict(colour=[.40, .405, .385], seed=18, metal=.3, rough=.5)),
     'plate1': ((210, 138), enamel | dict(paint=A, colour=col(CREAM), seed=33)), 'plate2': ((210, 138), enamel | dict(paint=B, colour=col(GREEN), seed=22)),
     'bottle': ((150, 132), enamel | dict(paint=O, colour=col(RED), rust=0, under=[.45, .45, .44], seed=23)), 'case': ((90, 126), metal | dict(tile='', apart=True, colour=[.30, .34, .31], seed=24)),
     'hatch': ((160, 206), metal | dict(tile='', apart=True, colour=[.235, .32, .255], seed=26, chip=.14, run=.4)),
     'lamp': ((160, 160), flat(lamp(), rough=.35)), 'strip': ((290, 36), flat(strip(), rough=.35)), 'black': ((40, 40), flat(rgba(np.ones((8, 8, 3))*.05), rough=.6)), 'iron': ((60, 60), flat(rgba(np.ones((8, 8, 3))*np.array([.17, .125, .09])), rough=.55))}


if __name__ == '__main__': pack(HERE, 'PlantationRoom', (W, W), items())

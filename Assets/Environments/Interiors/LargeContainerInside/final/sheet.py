"""Sheet of the inside, 1024 x 1024: T_ContainerInside_* and regions.json. python sheet.py. Texts are invented."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
from packsheet import pack, plate, fit, S  # noqa: E402
FONT = ROOT/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf'
CREAM, INK, RED, YEL = (226, 221, 205), (30, 32, 33), (166, 40, 32), (222, 164, 36); WALL, TEAL = [.685, .675, .625], [.18, .32, .32]
smooth = lambda r, h, w, s: (lambda v: v/v.std())(gaussian_filter(r.standard_normal((h, w)), s, mode='wrap'))
rgba = lambda c, a=1.: Image.fromarray((np.dstack([np.clip(c, 0, 1), np.ones(c.shape[:2])*a])*255).astype('u1'), 'RGBA')


def scuffed():
    """Wall paint with rubber and pallet marks between the knee and the chest."""
    r = np.random.default_rng(4); h, w = 640, 1536; y = np.linspace(2.40, 0, h)[:, None]; band = np.exp(-((y - .55)/.28)**2)
    k = np.clip(smooth(r, h, w, (.9, 60)) - 1.0, 0, 1)*band*np.clip(smooth(r, h, w, (30, 60)) + .3, 0, 1); k = np.clip(k*.55, 0, .26)[..., None]
    low = np.clip((.45 - y)/.45, 0, 1)*(.26 + .10*np.clip(smooth(r, h, w, (20, 40)), -1, 1)); return rgba((np.ones((h, w, 3))*WALL*(1 - low[..., None]))*(1 - k) + np.array([.12, .12, .12])*k)


def boards():
    """Old hardwood: grey-brown, worn paler where people walk, darker round the screws."""
    r = np.random.default_rng(8); h, w = 480, 2048; c = np.zeros((h, w, 3)); fine, wide, soft = smooth(r, h, w, (.7, 45)), smooth(r, h, w, (4, 170)), smooth(r, h, w, (46, 90))
    for i, (k, t) in enumerate(((1.0, 0), (1.05, .008), (.94, -.006), (1.02, .012))):
        a, b = i*h//4, (i + 1)*h//4; g = np.roll(fine*.075 + wide*.055, i*517, 1)[a:b]; c[a:b] = np.array([.300 + t, .235 + t*.6, .175])*(k + g)[..., None]
    pale = np.clip(soft*.5, 0, 1)[..., None]*.42; return rgba(c*(1 - pale) + np.array([.385, .335, .275])*(.92 + .10*fine[..., None])*pale)


def edge():
    c = np.ones((112, 1024, 3))*np.array([.30, .31, .31]); a = np.ones((112, 1024)); c[:17] = np.array(YEL)/255; return Image.fromarray((np.dstack([c, a])*255).astype('u1'), 'RGBA')


def lamp():
    h, w = 108, 870; x, y = np.meshgrid(np.linspace(-1, 1, w), np.linspace(-1, 1, h)); glass = (abs(x) < .965) & (abs(y) < .72)
    c = np.where(glass[..., None], np.array([1, .95, .84])*(1 - .16*y[..., None]**2), np.array([.20, .21, .21])); wire = (abs(((x + 1)*4.5) % 1 - .5) < .018) & (abs(y) < .72); return rgba(np.where(wire[..., None], .24, c))


N, d = plate(108, 140, CREAM); d.rectangle([v*S for v in (4, 4, 104, 32)], fill=(*RED, 255)); fit(d, FONT, (10, 8, 98, 28), 'ATTENTION', CREAM, True)
for i, t in enumerate(('STRAP ALL LOADS', 'NO OPEN FLAME', 'KEEP THE LIFT CLEAR', 'LOCK BOTH DOORS')): fit(d, FONT, (10, 42 + i*24, 98, 60 + i*24), t, INK, True)
Y, d = plate(216, 72, tuple(int(255*v) for v in TEAL)); fit(d, FONT, (12, 6, 150, 48), 'BASEMENT', CREAM); fit(d, FONT, (12, 52, 150, 66), 'LIFT AHEAD  -  4 PERSONS', YEL); d.polygon([(v[0]*S, v[1]*S) for v in ((164, 27), (182, 27), (182, 14), (206, 36), (182, 58), (182, 45), (164, 45))], fill=(*YEL, 255))
O, d = plate(150, 132, RED); d.rectangle([v*S for v in (0, 36, 150, 92)], fill=(*CREAM, 255)); fit(d, FONT, (8, 40, 142, 66), 'FIRE', INK, True); fit(d, FONT, (8, 70, 142, 88), 'PULL PIN - AIM LOW', INK, True)

paint = dict(tile='x', chip=.018, gather=.22, grime=.30, edge=.30, fade=.11, run=.20, rust=.45, ground=0, rough=.56, dent=2, streak=.8, grain=.04)
metal = dict(tile='x', metal=.30, rough=.42, chip=.12, gather=.3, rust=.4, run=.15, streak=.3, ground=0, grime=.65, edge=.6, fade=.14, grain=.04)
label = dict(tile='', apart=True, chip=.09, rust=0, run=.15, grime=.35, edge=0, fade=.08, ground=0, rough=.55, streak=.3); flat = lambda im, **k: dict(flat=True, paint=im, **k)
ITEMS = {
 'wall': ((0, 0, 1024, 320), paint | dict(paint=scuffed(), colour=WALL, seed=3)),
 'floor': ((0, 328, 1024, 220), dict(tile='xy', paint=boards(), colour=[.300, .235, .175], seed=6, chip=0, rust=0, run=0, grime=.8, edge=.30, fade=.10, rough=.74, grain=.10, streak=0)),
 'ceil': ((0, 556, 1024, 112), paint | dict(colour=[.62, .615, .57], seed=9, chip=.02, run=0, streak=0, grime=.42)),
 'kick': ((0, 676, 1024, 64), metal | dict(colour=[.35, .36, .355], seed=12, chip=.16)),
 'tread': ((0, 748, 1024, 76), metal | dict(paint=edge(), colour=[.30, .31, .31], seed=15, edge=.9, grime=.8, rough=.38, chip=.10)),
 'track': ((0, 832, 1024, 36), metal | dict(colour=[.50, .51, .50], seed=18, chip=.10)),
 'notice': ((108, 140), label | dict(paint=N, colour=[.88, .86, .80], under=WALL, seed=21)), 'way': ((216, 72), label | dict(paint=Y, colour=TEAL, under=WALL, seed=22)),
 'bottle': ((150, 132), label | dict(paint=O, colour=[.65, .16, .13], under=[.45, .45, .44], rough=.35, seed=23)), 'case': ((96, 134), metal | dict(tile='', apart=True, colour=[.40, .42, .42], seed=24, chip=.1)),
 'lamp': ((290, 36), flat(lamp(), rough=.35)), 'galv': ((216, 40), metal | dict(tile='', apart=True, colour=[.46, .47, .47], seed=25)), 'black': ((60, 40), flat(rgba(np.ones((8, 8, 3))*.05), rough=.6))}
if __name__ == '__main__': pack(HERE, 'ContainerInside', (1024, 1024), ITEMS)

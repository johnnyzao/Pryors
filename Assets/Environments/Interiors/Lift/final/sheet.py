"""One sheet for the lift and its shaft, 1024 x 2048: T_LiftProps_* and regions.json. python sheet.py
Same region names as the first version. "zero" and "minus" stay 158 pixels apart: the number of the game moves along the sheet by that much."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
from packsheet import pack, plate, fit, S  # noqa: E402
from surface import read  # noqa: E402
FONT = ROOT/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf'; c8 = lambda c: tuple(int(255*v) for v in c)
TEAL, PALE, DARK, BRASS, CREAM = [.205, .325, .322], [.42, .52, .48], [.20, .205, .21], [.52, .385, .20], (226, 220, 200)

# signs: amber digits made of light, on black
def sign(text): im, d = plate(150, 57, (4, 4, 4)); fit(d, FONT, (45, 8, 105, 49), text, (255, 176, 66), True); return im
def knob(c):
    q = 44*S; y, x = np.mgrid[:q, :q]; r = np.hypot(x - q/2 + .5, y - q/2 + .5)/(q/2); k = np.clip(1.06 - .42*r**3, 0, 1)*np.where(abs(r - .80) < .035, .55, 1); return Image.fromarray((np.clip(np.array(c)*k[..., None], 0, 1)*255).astype('u1')).convert('RGBA')
def lamp():
    x = np.abs(np.linspace(-1, 1, 600)); y = np.abs(np.linspace(-1, 1, 36)); k = (.80 + .20*(1 - y**2))[:, None]*(1 - .22*np.clip((x - .90)/.1, 0, 1)**2)[None]; return Image.fromarray((np.dstack([k*v for v in (1, .955, .86)])*255).astype('u1')).convert('RGBA')
def logo(name, w):
    """The approved PRYORS letters, w pixels wide. Never another font for the name of the game."""
    im = Image.open(ROOT/f'Assets/Interface/Brand/{name}.png').convert('RGBA'); im = im.crop(im.getchannel('A').point(lambda v: 255*(v > 40)).getbbox()); return im.resize((round(w), round(w*im.height/im.width)), Image.LANCZOS)


MAKER, d = plate(240, 60, c8(BRASS)); l = logo('LogoDark', 122*S); MAKER.alpha_composite(l, (8*S, round((60*S - l.height)/2))); fit(d, FONT, (136, 8, 232, 27), 'LIFT WORKS', (38, 30, 18), True); fit(d, FONT, (136, 34, 232, 50), 'No. 0274  -  PORT SOUTH', (38, 30, 18), True)
BUTTONS, d = plate(168, 462, c8(BRASS)); INK = (38, 30, 18)
for y, text in ((.079, '0  STREET'), (-.091, '-1  BASEMENT'), (-.263, 'ALARM')): q = 231 - y*700; fit(d, FONT, (18, q - 8, 150, q + 8), text, INK, True)
for x in range(-5, 6):
    for k in (-1, 0, 1): cx, cy = 84 + x*9.8, 231 - (.268 + k*.013)*700; d.ellipse([v*S for v in (cx - 3, cy - 3, cx + 3, cy + 3)], fill=(20, 16, 10, 255))
NOTICE, d = plate(134, 190, CREAM); d.rectangle([v*S for v in (4, 4, 130, 42)], fill=(170, 42, 34, 255)); fit(d, FONT, (12, 9, 122, 37), 'MAX LOAD', CREAM, True)
fit(d, FONT, (12, 50, 122, 98), '4 PERSONS', (30, 32, 33), True); fit(d, FONT, (12, 94, 122, 132), '320 KG', (30, 32, 33), True); fit(d, FONT, (12, 142, 122, 158), 'KEEP CLEAR OF THE DOORS', (30, 32, 33), True); fit(d, FONT, (12, 162, 122, 178), 'NO USE IN CASE OF FIRE', (30, 32, 33), True)


def zone(name, base, parts):
    """Two or more paints on one panel. parts: (test on x, y, height; colour, wear there 0 or 1)."""
    H, m = read(HERE/f'maps/{name}.png'); h, w = H.shape; y, x = np.mgrid[:h, :w]; x, y = (x + .5)*m - w*m/2, h*m/2 - (y + .5)*m
    c, a = np.ones((h, w, 3))*base, np.ones((h, w))
    for inside, colour, wear in parts: k = gaussian_filter(inside(x, y, H).astype(float), .8); c = c*(1 - k[..., None]) + np.array(colour)*k[..., None]; a = a*(1 - k) + wear*k
    return Image.fromarray((np.dstack([c, a])*255).astype('u1'), 'RGBA')


def phone():
    im = zone('phone', [.60, .60, .54], [(lambda x, y, H: (x > -.083) & (x < -.009) & (y > -.121) & (y < .075), [.30, .30, .28], 1), (lambda x, y, H: ((x > -.064) & (x < -.028) & (abs(y + .023) < .078)) | (np.hypot(x + .046, y + .086) < .028) | (np.hypot(x + .046, y - .040) < .028), [.085, .085, .09], 1), (lambda x, y, H: y > .084, [.62, .15, .12], 1), (lambda x, y, H: np.hypot(x - .044, y + .022) < .015, [.75, .18, .13], 1)])
    d = ImageDraw.Draw(im); k = im.width/.20; s = 8; f = lambda q: ImageFont.truetype(str(FONT), q)
    while d.textlength('EMERGENCY', font=f(s + 1)) < .150*k: s += 1
    d.text((.10*k, .034*k), 'EMERGENCY', font=f(s), fill=(236, 230, 214, 255), anchor='mm'); return im


GALV = [.50, .51, .50]
paint = dict(tile='', apart=True, streak=.55, rust=.22, chip=.055, gather=.5, grime=.62, edge=.30, fade=.13, run=.22, ground=.16, rough=.50, dent=1.2, grain=.04)   # indoors: used, not rotten
T, P, X = paint | dict(colour=TEAL), paint | dict(colour=PALE, edge=.32), paint | dict(ground=0)
# No strong metal value: these rooms have nothing to mirror, and real metal turns black there.
metal = dict(tile='', apart=True, metal=.30, rough=.40, chip=.07, rust=.2, run=.1, streak=.3, ground=0, grime=.55, edge=.6, fade=.10, grain=.03)
B = metal | dict(colour=BRASS, under=[.42, .29, .13], chip=.08, grime=.7); flat = lambda im=None, **k: dict(flat=True, **({'paint': im} if im else {}), **k)
wall = dict(tile='', apart=True, colour=[.44, .43, .405], chip=.05, under=[.30, .29, .27], rust=0, run=.35, grime=.55, edge=.22, fade=.20, ground=0, rough=.86, streak=.15, grain=.30, dent=3)
guide = [(lambda x, y, H: (abs(x) < .125) & (abs(abs(y) - .35) < .048), GALV, 1), (lambda x, y, H: (x > 1.075) & (x < 1.215) & ((abs(x - 1.12) < .018) | (abs(x - 1.17) < .018) | (abs(abs(y) - .165) < .015)), [.36, .37, .37], 1)]
tray = [(lambda x, y, H: ((abs(x + .98) < .026) | (abs(x - 1.10) < .026)) | (((abs(x + .98) < .05) | (abs(x - 1.10) < .05)) & (abs(abs(y) - .215) < .015)), [.36, .37, .37], 1)]
ITEMS = {
 'zero': ((0, 0, 150, 57), flat(sign('0'), rough=.3)), 'minus': ((158, 0, 150, 57), flat(sign('-1'), rough=.3)),
 'knob': ((316, 0, 44, 44), flat(knob((1, .90, .70)), rough=.3)), 'kamber': ((368, 0, 44, 44), flat(knob((1, .68, .28)), rough=.3)), 'kred': ((420, 0, 44, 44), flat(knob((.95, .17, .13)), rough=.3)), 'lamp': ((472, 0, 200, 12), flat(lamp())),
 'col': ((151, 716), T | dict(seed=2)), 'edge': ((34, 716), T | dict(seed=3)), 'door': ((158, 690), T | dict(colour=[.215, .36, .36], seed=4, chip=.09, edge=.5)), 'jamb': ((122, 560), P | dict(seed=5, chip=.008, rust=.05)),
 'cabin': ((856, 246), P | dict(seed=6, chip=.035, rust=.12, paint=zone('cabin', PALE, [(lambda x, y, H: y < -.323, [.33, .36, .35], 1)]))), 'ceil': ((590, 304), X | dict(colour=[.60, .67, .63], streak=.2, seed=7, chip=.02, edge=.25, grime=.5, run=0, fade=.07, dent=.8)),
 'trim': ((880, 60), X | dict(colour=PALE, seed=8, chip=.05, run=.1)), 'head': ((620, 90), X | dict(colour=TEAL, seed=9)), 'cap': ((190, 134), X | dict(colour=TEAL, seed=10)), 'sill': ((190, 90), T | dict(seed=12, ground=.3)),
 'rubber': ((256, 264), dict(tile='', colour=[.115, .115, .112], seed=13, streak=0, chip=0, rust=0, run=0, grime=.4, edge=.55, fade=.22, ground=0, rough=.80, grain=.10)),
 'shaft': ((760, 212), wall | dict(seed=14, paint=zone('shaft', wall['colour'], guide))), 'shaftb': ((760, 204), wall | dict(seed=15, paint=zone('shaftb', wall['colour'], tray))),
 'weight': ((130, 296), metal | dict(colour=[.30, .30, .29], seed=16, rust=.6, chip=.4)), 'ribs': ((110, 250), X | dict(colour=[.17, .19, .19], seed=17, chip=.05)), 'dark': ((84, 400), X | dict(colour=DARK, seed=18)),
 'blue': ((100, 94), X | dict(colour=[.13, .32, .50], seed=19)), 'blueend': ((120, 120), X | dict(colour=[.13, .32, .50], seed=20, chip=.2)), 'red': ((120, 120), X | dict(colour=[.60, .13, .12], seed=21, chip=.25)), 'base': ((160, 79), X | dict(colour=[.42, .43, .42], seed=22, chip=.2)),
 'plate': ((90, 170), B | dict(seed=23)), 'bplate': ((164, 451), B | dict(paint=BUTTONS, seed=24, chip=.05)), 'post': ((30, 300), P | dict(seed=31, ground=0, paint=zone('post', PALE, [(lambda x, y, H: abs(abs(x) - .026) < .0045, [.10, .11, .11], 0)]))), 'phone': ((100, 140), X | dict(colour=[.60, .60, .54], paint=phone(), seed=32, chip=.03, rust=0, edge=.25)), 'brass': ((680, 31), B | dict(seed=25)), 'steel': ((300, 24), metal | dict(colour=[.42, .43, .43], seed=26)),
 'light': ((84, 180), X | dict(colour=PALE, seed=27)), 'teal': ((84, 180), X | dict(colour=TEAL, seed=28)), 'yellow': ((340, 18), X | dict(colour=[.80, .60, .16], seed=29, chip=.35, under=[.22, .21, .20], rust=0)),
 'maker': ((240, 60), B | dict(paint=MAKER, seed=30)), 'notice': ((134, 190), X | dict(paint=NOTICE, colour=[.87, .85, .77], seed=37, streak=.2, under=PALE, chip=.05, rust=0, edge=0, grime=.3, run=.15)),
 'b_teal': ((230, 8), flat(colour=[.29, .43, .43], rough=.42)), 'b_brass': ((230, 8), flat(colour=[.62, .47, .26], rough=.32, metal=.3)), 'b_light': ((230, 8), flat(colour=[.56, .66, .62], rough=.42))}
if __name__ == '__main__': pack(HERE, 'LiftProps', (1024, 2048), ITEMS)

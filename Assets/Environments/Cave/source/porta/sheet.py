"""Sheet of the cave door, 1024 x 1024. python sheet.py. Finish of ../conceito/porta.png."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists()); sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
from packsheet import pack, plate, fit  # noqa: E402
FONT = ROOT/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf'; ORANGE = np.array([.565, .30, .165]); step = lambda v, a, b: (lambda t: t*t*(3 - 2*t))(np.clip((v - a)/(b - a), 0, 1))


def leaf():
    """Burnt orange paint, darker and shinier where hands go, bare steel on the kick plate. Marks by hand, not by the general wear."""
    h, w = 1890, 1000; r = np.random.default_rng(4); y, x = np.mgrid[0:h, 0:w]/917; up = 2.06 - y; n = lambda s: (lambda v: v/v.std())(gaussian_filter(r.standard_normal((h, w)), s)); big, mid, fine = n(70), n(12), n(1.5)
    c = np.ones((h, w, 3))*ORANGE*(1 + big*.07 + mid*.035 + fine*.015)[..., None]; mix = lambda c, k, to: c*(1 - np.clip(k, 0, 1)[..., None]) + np.array(to)*np.clip(k, 0, 1)[..., None]
    c = mix(c, np.exp(-((x - .98)/.13)**2 - ((up - 1.10)/.27)**2)*(.55 + .12*mid), ORANGE*.58)                              # hands
    c = mix(c, step(.55 - up, 0, .32)*(.30 + .10*mid), ORANGE*.55); steel = (up < .222) & (up > .012) & (x > .012) & (x < 1.078)
    lines = n((1.2, 60)); c = np.where(steel[..., None], np.array([.315, .315, .31])*(1 + lines*.09 + mid*.05)[..., None], c); hit = steel*np.clip(n((2.5, 26)) - 1.2, 0, 1); c = mix(c, hit*.7, [.15, .145, .14])
    scr = np.zeros((h, w))
    for k in range(13): a, b, t, L = r.uniform(.2, 1.0), r.uniform(.30, .95), r.uniform(-.5, .5), r.uniform(.03, .12); u = (x - a)*np.cos(t) + (up - b)*np.sin(t); v = -(x - a)*np.sin(t) + (up - b)*np.cos(t); scr += (1 - step(abs(v), .0006, .0016))*step(L - abs(u), 0, .03)
    c = mix(c, scr*.55, [.62, .40, .27]); return Image.fromarray((np.clip(c, 0, 1)*255).astype('u1')).convert('RGBA')


def items():
    P, d = plate(300, 120, (196, 194, 184)); fit(d, FONT, (44, 14, 256, 62), 'KEEP IT SHUT', (120, 32, 24), True); fit(d, FONT, (44, 70, 256, 104), 'KNOCK TWICE', (32, 34, 36), True)
    one = lambda c: Image.new('RGBA', (8, 8), (*[int(v*255) for v in c], 255)); flat = lambda c, **k: dict(flat=True, paint=one(c), **k); own = dict(tile='', apart=True, streak=.3, ground=0)
    return {'leaf': ((512, 968), own | dict(paint=leaf(), colour=list(ORANGE), seed=5, chip=.09, gather=.95, rust=.45, run=.16, grime=.5, edge=.45, fade=.04, rough=.44, grain=.06, dent=1.2, shade=.9)),
            'plate': ((300, 120), own | dict(paint=P, colour=[.77, .76, .72], seed=8, chip=.05, rust=.5, run=.2, grime=.3, edge=0, rough=.36)), 'edge': ((60, 300), flat(ORANGE*.72, rough=.5)), 'steel': ((120, 120), flat((.40, .405, .41), rough=.34, metal=.45)), 'iron': ((120, 120), flat((.13, .14, .155), rough=.48))}


if __name__ == '__main__': pack(HERE, 'CaveDoor', (1024, 1024), items())

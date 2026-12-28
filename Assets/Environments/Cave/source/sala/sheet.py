"""Sheet of the cave, 2048 x 2048: T_CaveRoom_* and regions.json. python sheet.py. Finish of ../conceito/porta.png; the words are invented.
Walls, floor, ceiling and beams have their relief drawn here, in metres; the small pieces come from ../relief_panels.py."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
from packsheet import pack, plate, fit, S  # noqa: E402
FONT = ROOT/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf'; W = 2048; PX = 500                       # drawn at 2 mm a pixel
step = lambda v, a, b: (lambda t: t*t*(3 - 2*t))(np.clip((v - a)/(b - a), 0, 1))
rgba = lambda c, a=1.: Image.fromarray((np.dstack([np.clip(c, 0, 1), np.ones(c.shape[:2])*a])*255).astype('u1'), 'RGBA')
mix = lambda c, k, to: c*(1 - np.clip(k, 0, 1)[..., None]) + np.asarray(to)*np.clip(k, 0, 1)[..., None]


def smooth(r, h, w, s, mode='wrap'): s = (s, s) if np.isscalar(s) else s; v = gaussian_filter(r.standard_normal((h, w)), s, mode=mode); return v/v.std()


def save(name, H, width): H = H - H.min(); d = float(H.max()); Image.fromarray((H/d*65535 + .5).astype('u2')).save(HERE/f'maps/{name}.png'); (HERE/f'maps/{name}.json').write_text(json.dumps(dict(width_m=width, height_m=width*H.shape[0]/H.shape[1], depth_m=d)))


def pits(r, h, w, share, size): v = gaussian_filter((r.random((h, w)) > 1 - share).astype(float), size, mode='wrap'); return np.clip(v/(v.max()*.55), 0, 1)


def wall():
    """Cast concrete, 6 x 3.3 m: five panels of 1.2 m in three rows, holes of the ties, damp under some joints, dark painted foot."""
    r = np.random.default_rng(41); w, h = 6*PX, round(3.3*PX); y, x = np.mgrid[0:h, 0:w]/PX; up = 3.3 - y; i, j = (x/1.2).astype(int) % 5, (up/1.1).astype(int); fx, fy = x % 1.2, up % 1.1
    side, level = np.minimum(fx, 1.2 - fx), np.minimum(fy, 1.1 - fy); joint = 1 - step(np.minimum(side, level), .0035, .0065); soft = 1 - step(np.minimum(side, level), .004, .016)
    big, mid, fine = smooth(r, h, w, (75, 95)), smooth(r, h, w, 16), smooth(r, h, w, 1.6)
    hole = np.zeros((h, w)); ring = np.zeros((h, w)); plug = np.zeros((h, w)); full = np.random.default_rng(5).random((5, 3, 4)) < .42                                  # four in ten were filled with mortar
    for k, (cx, cy) in enumerate(((.20, .24), (.20, .86), (1.0, .24), (1.0, .86))): d = np.hypot(fx - cx, fy - cy); on = full[..., k][i, np.minimum(j, 2)]; plug = np.maximum(plug, (1 - step(d + mid*.002, .026, .034))*on); hole = np.maximum(hole, (1 - step(d, .0125, .0165))*(1 - on)); ring = np.maximum(ring, (1 - step(d, .028, .034))*(1 - hole)*(1 - on))
    tilt = r.uniform(-.0022, .0022, (5, 3))[i, np.minimum(j, 2)]; board = (abs((up*1 + .01*0) % .275 - .1375) > .1362)*1.; air = pits(r, h, w, .000035, 1.2)*.7 + pits(r, h, w, .000004, 2.4)
    H = tilt + mid*.00035 + fine*.00007 - joint*.011 - soft*.0012 - hole*.013 - ring*.0011 + board*.0008*(mid > -.4) - np.clip(air, 0, 1)*.0030
    c = np.ones((h, w, 3))*np.array([.375, .412, .452]); tone = r.uniform(-.075, .075, (5, 3))[i, np.minimum(j, 2)]; cool = r.uniform(-.012, .012, (5, 3))[i, np.minimum(j, 2)]
    c = c*(1 + tone + big*.055 + mid*.032 + fine*.016)[..., None] + cool[..., None]*np.array([1, .2, -1])
    below = step(1.1 - fy, 0, .012)*np.exp(-(1.1 - fy)/.34); drip = np.clip(smooth(r, h, w, (150, 9)) - .85, 0, 1.2); wet = below*drip*(r.random((5, 3)) > .45)[i, np.minimum(j, 2)]; c = mix(c, wet*.80, np.array([.165, .19, .215]))      # damp under the joints
    pale = np.clip(smooth(r, h, w, (12, 34)) - 1.75, 0, 1)*.32; c = mix(c, pale, [.60, .63, .65])                                                                       # lime
    run = np.zeros((h, w)); patch = np.zeros((h, w))                       # water that came down the wall, and repairs trowelled over it
    for X, top, long, wide in ((.62, 3.3, 1.5, .16), (2.95, 2.2, 1.7, .10), (4.35, 3.3, .9, .22), (5.55, 1.1, .75, .13)): e = (x - X + .05*np.sin(up*4 + X) + mid*.012)/(wide*(1 - .5*np.clip((top - up)/long, 0, 1))); run = np.maximum(run, np.exp(-e**4)*step(top - up, 0, .06)*np.exp(-np.clip(top - up, 0, 9)/long*1.6)*(.65 + .35*np.clip(smooth(r, h, w, (160, 5)), -1, 1)))
    c = mix(c, run*.75, [.17, .19, .205]); rim = np.exp(-((run - .30)/.05)**2); c = mix(c, rim*.28, [.56, .58, .57])
    for X, Z, a, b in ((1.72, 1.62, .27, .16), (3.35, .72, .20, .24), (5.0, 2.62, .30, .13)): patch = np.maximum(patch, 1 - step(((abs(x - X)/a)**3 + (abs(up - Z)/b)**3) + mid*.10 + fine*.02, .80, .95))
    c = mix(c, patch*.55, [.33, .345, .355]); H += patch*(.0016 + mid*.0004); c = mix(c, plug*.6, [.44, .455, .46]); H += plug*.0009
    crackx = 2.05 + .09*np.sin(up*3.3) + .03*np.sin(up*13) + .010*np.sin(up*47); ck = (1 - step(abs(x - crackx), .0010, .0032))*step(up, .5, .8)*(1 - step(up, 2.0, 2.3)); H -= ck*.006; c = mix(c, ck*.85, [.10, .11, .12])
    rust = np.zeros((h, w))
    for a, b in ((0, 1), (3, 0), (2, 2)): X, Z = a*1.2 + (.20, 1.0)[a % 2], b*1.1 + .24; rust += np.exp(-((x - X)/(.008 + .004*mid.clip(0, 2)))**2)*step(Z - up, 0, .02)*np.exp(-np.clip(Z - up, 0, 9)/.16)
    c = mix(c, rust*.55, [.27, .17, .11]); c = mix(c, hole*.85, [.10, .115, .13]); c = mix(c, ring*.35, [.30, .325, .35]); c = mix(c, joint, [.075, .085, .095]); c = mix(c, np.clip(air, 0, 1)*.40, [.20, .185, .20])
    edge = .285 + .0025*mid; foot = 1 - step(up, edge - .002, edge + .002); worn = step(mid*.6 + fine*.35 + big*.3 + 1.6*np.exp(-up/.05), 1.9, 2.4)*foot; paint = np.array([.175, .195, .215])*(1 + big*.05 + fine*.02)[..., None]
    c = mix(c, foot*(1 - worn*.8), paint); H = H + foot*(1 - worn)*.0005; rub = np.exp(-((up - .80)/.10)**2)*np.clip(smooth(r, h, w, (2, 60)) - 1.35, 0, 1); c = mix(c, rub*.45, [.25, .27, .29])
    c = c*(1 - step(up, 2.75, 3.3)*.20)[..., None]; save('wall', H, 6.0); return rgba(c)


def floor():
    """Five trowelled slabs of 1.2 m with cut joints. Rows are laid each at another place, so the strip has one."""
    r = np.random.default_rng(17); w, h = 6*PX, round(1.2*PX); y, x = np.mgrid[0:h, 0:w]/PX; i = (x/1.2).astype(int) % 5; fx = x % 1.2; d = np.minimum(np.minimum(fx, 1.2 - fx), np.minimum(y, 1.2 - y)); cut = 1 - step(d, .0025, .0045); lip = 1 - step(d, .004, .012)
    big, mid, fine, long = smooth(r, h, w, (60, 90)), smooth(r, h, w, 14), smooth(r, h, w, 1.5), smooth(r, h, w, (5, 40)); H = mid*.00008 + big*.0006 + fine*.00006 + r.uniform(-.0014, .0014, 5)[i] - cut*.008 - lip*.0010 - pits(r, h, w, .00005, 1.4)*.0016
    swirl = np.zeros((h, w))
    for _ in range(46): a, b, R = r.uniform(0, 6), r.uniform(0, 1.2), r.uniform(.22, .5); q = np.hypot((x - a + 3) % 6 - 3, y - b); swirl += np.exp(-((q - R)/.012)**2)*step(np.sin(np.arctan2(y - b, (x - a + 3) % 6 - 3)*2 + r.uniform(0, 6)), .1, .9)
    H += np.clip(swirl, 0, 1.5)*.00022
    c = np.ones((h, w, 3))*np.array([.445, .440, .430])*(1 + r.uniform(-.06, .06, 5)[i] + big*.055 + mid*.030 + fine*.018 + np.clip(swirl, 0, 1.4)*.035)[..., None]
    c = mix(c, np.clip(big*.5 - .35, 0, .4), [.30, .305, .31]); path = np.zeros((h, w)); crack = 9.*np.ones((h, w))
    for k in range(15): a, b, t, L = r.uniform(0, 6), r.uniform(.1, 1.1), r.uniform(-.5, .5) + (1.2 if k % 5 == 0 else 0), r.uniform(.05, .17); u = ((x - a + 3) % 6 - 3)*np.cos(t) + (y - b)*np.sin(t); v = -((x - a + 3) % 6 - 3)*np.sin(t) + (y - b)*np.cos(t) - u*u*.6; path += np.exp(-(v/.006)**2)*step(L - abs(u), 0, .05)*r.uniform(.3, .8)
    c = mix(c, path*step(fine + mid, -1, 1)*.6, [.20, .195, .19])                                                          # rubber of the soles
    q = 2.62 + .16*np.sin(y*5.1) + .05*np.sin(y*17) + .012*np.sin(y*71); crack = abs(x - q); on = step(1.05 - y, 0, .3); k = (1 - step(crack, .0008, .0024))*on; H -= k*.004; c = mix(c, k*.8, [.14, .14, .14])
    stain = step(1 - np.hypot(((x - 4.35 + 3) % 6 - 3)/.17, (y - .66)/.12) + mid*.10 + big*.12, 0, .45); c = mix(c, stain*.42, [.20, .185, .165]); c = mix(c, cut, [.07, .072, .075]); save('floor', H, 6.0); return rgba(c)


def ceil():
    """Rough concrete with the print of boards of 15 cm, eight in the strip."""
    r = np.random.default_rng(5); w, h = 6*PX, round(1.2*PX); y, x = np.mgrid[0:h, 0:w]/PX; b = (y/.15).astype(int) % 8; cutat = r.uniform(0, 6, 8)[b]; n = b*2 + ((x - cutat) % 6 > r.uniform(2.2, 3.8, 8)[b]); fy = y % .15; d = np.minimum(fy, .15 - fy); end = np.minimum((x - cutat) % 6, 6 - (x - cutat) % 6)
    grain = smooth(r, h, w, (1.3, 55)); mid, big, fine = smooth(r, h, w, 12), smooth(r, h, w, (55, 80)), smooth(r, h, w, 1.3); H = r.uniform(-.0030, .0030, 16)[n] + grain*.00055 + mid*.0004 + (1 - step(d, .001, .004))*.0026 - pits(r, h, w, .00022, 1.5)*.003 - (1 - step(end, .001, .003))*.002
    c = np.ones((h, w, 3))*np.array([.245, .250, .262])*(1 + r.uniform(-.10, .10, 16)[n] + grain*.05 + big*.09 + mid*.04 + fine*.02)[..., None]; c = mix(c, np.clip(smooth(r, h, w, (10, 26)) - 1.7, 0, 1)*.4, [.44, .45, .45]); save('ceil', H, 6.0); return rgba(c)


def beam():
    """Painted steel, 60 cm high: the first third is the flange, with its bolts every 60 cm, the rest the web with a stiffener every 2 m."""
    r = np.random.default_rng(8); w, h = 6*PX, round(.6*PX); y, x = np.mgrid[0:h, 0:w]/PX; H = smooth(r, h, w, 40)*.0005
    for Y in (.05, .15): q = np.maximum(abs((x % .6) - .3), abs(y - Y)*1.02); H += (1 - step(np.hypot((x % .6) - .3, y - Y), .013, .015))*.007
    H += (1 - step(abs((x % 2) - 1), .006, .009))*step(y, .22, .23)*.012; H += (1 - step(abs((x % 2) - 1), .012, .022))*step(y, .22, .23)*.003; save('beam', H, 6.0)


def pipe():
    r = np.random.default_rng(9); w, h = 6*PX, round(.40*PX); y, x = np.mgrid[0:h, 0:w]/PX; save('pipe', smooth(r, h, w, 5)*.00035 + (1 - step(abs((x % 3) - 1.5), .008, .014))*.004, 6.0)
    H = np.zeros((60, w)) + smooth(r, 60, w, 6)*.0002; save('galv', H, 6.0)
    w2, h2 = 6*PX, round(.20*PX); y, x = np.mgrid[0:h2, 0:w2]/PX; rim = (abs(y - .1) > .077)*1.; bar = (1 - step(abs((x % .04) - .02), .0095, .0115))*1.; cross = (abs(y - .1) < .006)*1.; gap = (1 - step(abs((x % 1.0) - .5), .003, .005))
    save('drain', -.030*(1 - np.maximum(np.maximum(rim, bar), cross)) - gap*.012 + (1 - step(np.hypot((x % .5) - .06, abs(y - .1) - .088), .005, .007))*.002, 6.0)


def lamp():
    n = 300; y, x = np.mgrid[-1:1:n*1j, -1:1:n*1j]; d = np.hypot(x, y); a = np.arctan2(y, x); c = np.ones((n, n, 3))*np.array([.93, .97, 1])*(1.02 - .30*d**2)[..., None]
    wire = (abs(((a/(2*np.pi)*8) % 1) - .5)*2*np.pi*d/8 < .026) & (d > .16) | (abs(d - .62) < .028) | (abs(d - .16) < .035); return rgba(np.where(((d > .90) | wire)[..., None], np.array([.09, .095, .10]), c))


def items():
    CREAM, INK, RED = (206, 203, 190), (30, 33, 36), (128, 34, 28); w_, f_, c_ = wall(), floor(), ceil(); beam(); pipe()
    A, d = plate(300, 180, CREAM); d.rectangle([v*S for v in (12, 12, 288, 62)], fill=(*RED, 255)); fit(d, FONT, (26, 18, 274, 56), 'MAIN WATER', CREAM, True)
    for i, t in enumerate(('TURN RIGHT TO CLOSE', 'CLOSE BEFORE A LONG JOB', 'DO NOT HANG BAGS HERE')): fit(d, FONT, (26, 72 + i*34, 274, 97 + i*34), t, INK, True)
    metal = dict(tile='x', gather=.3, streak=.3, ground=0, grime=.6, edge=.45, fade=.16, grain=.05, chip=.06, rust=.35, run=.12); own = dict(tile='', apart=True); flat = lambda im, **k: dict(flat=True, paint=im, **k); one = lambda c: rgba(np.ones((8, 8, 3))*np.array(c))
    con = dict(chip=0, rust=0, run=0, streak=0)
    return {
     'wall': ((0, 0, W, 1000), con | dict(tile='x', paint=w_, colour=[.395, .43, .468], seed=3, grime=.30, shade=.80, edge=.18, fade=.03, ground=.16, rough=.70, grain=.16)),
     'floor': ((0, 1008, W, 410), con | dict(tile='x', paint=f_, colour=[.445, .44, .43], seed=6, grime=.30, shade=.65, edge=.16, fade=.03, ground=0, rough=.50, grain=.10)),
     'ceil': ((0, 1426, W, 200), con | dict(tile='xy', paint=c_, colour=[.245, .25, .262], seed=9, grime=.45, edge=.15, fade=.03, rough=.88, grain=.25)),
     'beam': ((0, 1634, W, 72), metal | dict(colour=[.115, .185, .265], seed=12, rough=.48, chip=.10, edge=.35, grain=.08)),
     'pipe': ((0, 1714, W, 28), metal | dict(colour=[.150, .160, .175], seed=15, rough=.44, chip=.05)),
     'galv': ((0, 1750, W, 14), metal | dict(colour=[.36, .375, .39], seed=18, metal=.3, rough=.46, chip=.02)),
     'drain': ((0, 1772, W, 50), metal | dict(colour=[.27, .275, .28], seed=21, metal=.35, rough=.42, shade=1, grime=.95, chip=.03)),
     'hatch': ((160, 206), metal | own | dict(colour=[.255, .29, .32], seed=26, chip=.05, edge=.55)), 'vent': ((240, 176), metal | own | dict(colour=[.30, .325, .345], seed=27, chip=.02, grime=.9, shade=1)),
     'switch': ((132, 180), metal | own | dict(colour=[.42, .44, .45], seed=28, chip=.03)), 'box': ((130, 130), metal | own | dict(colour=[.40, .42, .435], seed=29, chip=.03)), 'plate': ((300, 180), dict(tile='', apart=True, chip=.05, rust=.55, run=.25, grime=.35, edge=0, fade=.06, ground=0, rough=.36, streak=.3, paint=A, colour=[.80, .79, .74], seed=33)),
     'frame': ((520, 52), metal | own | dict(colour=[.135, .16, .19], seed=34, rough=.46, chip=.10)),
     'lamp': ((150, 150), flat(lamp(), rough=.35)), 'red': ((60, 60), flat(one((.40, .085, .065)), rough=.42)), 'iron': ((40, 40), flat(one((.115, .12, .13)), rough=.5)), 'black': ((40, 40), flat(one((.02, .022, .025)), rough=.9))}


if __name__ == '__main__': pack(HERE, 'CaveRoom', (W, W), items())

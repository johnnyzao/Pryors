"""Sheet of the fixed pieces, 2048 x 1024: T_PlantationFixtures_* and regions.json. python sheet.py. The painted strips are the ones of ../Objects/sheet.py.
Approved pictures: output/bairro/plantacao/imagem/conceito/{quadro,agua,escada,grelha}-1.jpg"""
import importlib.util
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent; _s = importlib.util.spec_from_file_location('furniture_sheet', HERE.parent/'Objects/sheet.py'); F = importlib.util.module_from_spec(_s); _s.loader.exec_module(F); F.HERE = HERE
from packsheet import pack, plate  # noqa: E402
W, step, noise, rgba, mix, plain, bar, save = 2048, F.step, F.noise, F.rgba, F.mix, F.plain, F.bar, F.save; ROOT = F.ROOT
BOARD, CONCRETE, IRON = [.43, .47, .44], [.40, .375, .33], [.22, .215, .21]


def door():
    """Front of the board, 74 x 112 cm: folded rim, slots, holders under the breakers."""
    k = 8; h, w = 112*k, 74*k; y, x = np.mgrid[0:h, 0:w]; X, Z = x/k - 37, 116 - y/k; e = np.minimum.reduce([X + 37, 37 - X, Z - 4, 116 - Z]); H = noise(1, h, w, 60)*.0004; c = plain(h, w, BOARD)*(1 + noise(2, h, w, 50)*.05)[..., None]
    H = H - np.exp(-((e - 2.6)/.35)**2)*.0022; c = mix(c, np.exp(-((e - 2.6)/.3)**2)*.65, [.10, .115, .105]); slot = (abs(X) < 26)*(Z > 7)*(Z < 20)*step(.32 - abs((Z % 2) - 1), 0, .25); H = H - slot*.003; c = mix(c, slot*.92, [.03, .035, .03])
    for i in range(6): a, b = (i % 3 - 1)*21, (27.2, 63.2)[i//3]; q = np.minimum(step(8.6 - abs(X - a), 0, .3), step(2.6 - abs(Z - b), 0, .3)); H = H + q*.0012; c = mix(c, q, [.33, .34, .32])
    for a, b in ((-33, 112), (33, 112), (-33, 8), (33, 8)): q = step(1.1 - np.hypot(X - a, Z - b), 0, .3); H = H + q*.002; c = mix(c, q, [.45, .45, .42])
    save('door', H, .74, 1.12); im = rgba(c)
    for i in range(6):  # blank papers, as in the approved picture
        A, g = plate(116, 34, (206, 198, 172)); a, b = (i % 3 - 1)*21, (27.2, 63.2)[i//3]; im.paste(A.resize((122, 30), Image.LANCZOS), (round((a + 37)*k - 61), round((116 - b)*k - 15)))
    return im


def skin():
    """Round body of the tank, 182 x 130 cm, front at three quarters: level marks, runs, pale lime below the tap."""
    h, w = 640, 900; y, x = np.mgrid[0:h, 0:w]; Z = 130*(1 - y/h); X = (x/w - .75)*182; H = noise(11, h, w, 40)*.0008; c = plain(h, w, F.GREEN)*(1 + noise(12, h, w, (60, 22))*.06)[..., None]
    for i in range(12): z = 24 + i*7.4; L = 5 if i % 3 == 0 else 3; q = (X > 3.4)*(X < 3.4 + L)*(abs(Z - z) < .55); c = mix(c, q*.9, [.78, .73, .60])
    worn = step(noise(15, h, w, (34, 5)) - 1.25, 0, .35)*step(noise(16, h, w, 90) + .2, 0, .5); c = mix(c, worn*.6, [.46, .50, .42]); H = H - worn*.0003; low = step(noise(17, h, w, (40, 7))*9 + 20 - Z, 0, 16) + step(noise(18, h, w, (40, 6))*7 + Z - 122, 0, 12)*.7; c = mix(c, np.clip(low, 0, 1)*.45, [.13, .15, .10])      # scratches down the side, dirt at both ends
    lime = np.exp(-((X + noise(13, h, w, 18)*1.6)/5.5)**2)*step(15 - Z, 0, 9) + step(5 - Z + noise(14, h, w, (6, 26))*1.6, 0, 5)*.55; c = mix(c, lime*.55, [.66, .67, .58]); save('skin', H, 1.82, 1.3); return rgba(c)


def blade():
    h, w = 120, 260; y, x = np.mgrid[0:h, 0:w]; c = plain(h, w, [.64, .64, .60])*(1 + noise(21, h, w, (3, 30))*.05)[..., None]; dust = step(noise(22, h, w, 14)*8 + 26 - np.minimum(y, h - 1 - y), 0, 22) + step(x - w + 60, 0, 60)*.6; c = mix(c, dust*.55, [.30, .265, .21]); c = mix(c, step(24 - x, 0, 20)*.7, [.16, .15, .13]); save('blade', noise(23, h, w, 20)*.0005, .26, .12); return rgba(c)


def shaft(up):
    """Look through the opening. up: from the room, cold day behind the bars. Down: from the yard, dark, first rungs."""
    n = 440; y, x = np.mgrid[-1:1:n*1j, -1:1:n*1j]; d = np.maximum(abs(x), abs(y)); t = .50 if up else .42; side = np.where(abs(x) > abs(y), .86, 1.) * np.where((abs(x) <= abs(y)) & (y < 0), 1.12, 1.); deep = np.clip((1/np.maximum(d, t) - 1)/(1/t - 1), 0, 1)
    c = plain(n, n, [.40, .41, .41])*(side*(1 + noise(31 + up, n, n, 9)*.10))[..., None]; c = c*(((.16 + .75*deep**1.6) if up else (.62 - .52*deep**.8))[..., None]); ring = sum(np.exp(-((deep - r)/.012)**2) for r in (.35, .72)); c = c*(1 - .5*ring)[..., None]
    ins = d < t
    if up: sky = np.array([.66, .80, .95])*(1 - .15*noise(33, n, n, 60)[..., None]*.4); bars = (abs(((x/t*4.7) % 1) - .5) < .17) | (d > t*.90); c = np.where(ins[..., None], np.where(bars[..., None], [.07, .08, .09], sky), c)
    else:
        c = np.where(ins[..., None], [.028, .03, .032], c)
        im = rgba(c); g = ImageDraw.Draw(im)
        for i in range(6): s = 1/(1 + i*.27); y0 = n/2 - n*.44*s; g.line([n/2 - n*.20*s, y0, n/2 + n*.20*s, y0], fill=tuple(int(v*(1 - i*.15)) for v in (142, 140, 130)) + (255,), width=max(2, int(11*s)))
        for q in (-1, 1): g.line([n/2 + q*n*.20, n*.06, n/2 + q*n*.20/2.35, n/2 - n*.44/2.35], fill=(118, 86, 36, 255), width=7)
        return im
    return rgba(c)


def gauge():
    h, w = 400, 40; y, x = np.mgrid[0:h, 0:w]; f = .72 + .28*np.cos(2*np.pi*(x/w - .70)); c = np.where((y > 110)[..., None], [.82, .98, 1.], [.36, .42, .42])*f[..., None]; c = np.where((abs(y - 110) < 3)[..., None], [.95, 1, 1], c); return rgba(c[::-1])                # bottom up, as lathe() reads it


def items():
    paint = dict(tile='x', gather=.35, streak=.25, ground=0, grime=.35, edge=.30, fade=.10, grain=.04, dent=2, chip=.10, rust=.5, run=.15); bare = dict(tile='x', chip=0, rust=0, run=0, ground=0, streak=0, grime=.18, dent=1.5, edge=.12, fade=.06, grain=.03); own = paint | dict(tile='', apart=True, dent=1.5); flat = lambda im, **k: dict(flat=True, paint=im, **k); R, y = {}, 0
    for n, px, high, c, seed, r, k in (('green', 100, .146, F.GREEN, 11, paint, dict(rough=.48)), ('board', 80, .25, BOARD, 17, paint, dict(rough=.5, chip=.06)), ('galv', 90, .30, [.62, .63, .61], 20, bare, dict(metal=.3, rough=.40, grime=.3)), ('ochre', 48, .16, F.OCHRE, 23, paint, dict(rough=.46, chip=.16)), ('iron', 44, .08, IRON, 27, bare, dict(metal=.3, rough=.5, grime=.4, edge=.4)), ('steel', 40, .06, F.STEEL, 35, bare, dict(metal=.25, rough=.40)), ('brass', 24, .12, F.BRASS, 32, bare, dict(metal=.35, rough=.38)), ('concrete', 40, .08, CONCRETE, 38, bare, dict(rough=.88, grain=.15, grime=.5, edge=.35))):
        R[n] = ((0, y, W, px), r | dict(paint=bar(n, px, high, c, seed), colour=c, seed=seed) | k); y += px + 8
    for n, c, m in (('green', F.GREEN, (.50, .50, .47)), ('board', BOARD, (.60, .60, .57)), ('ochre', F.OCHRE, (.50, .50, .47)), ('concrete', CONCRETE, (.58, .57, .53)), ('iron', IRON, (.40, .39, .37))): R['b_' + n] = ((0, y, W, 12), flat(F.worn(300 + y, c, m), rough=.55, metal=.1)); y += 20
    R['door'] = ((256, 388), own | dict(paint=door(), colour=BOARD, seed=41, rough=.5, chip=.03)); R['skin'] = ((540, 388), own | dict(tile='x', apart=False, paint=skin(), colour=F.GREEN, seed=42, rough=.45, chip=.08, run=.4)); R['blade'] = ((150, 70), bare | dict(tile='', paint=blade(), colour=[.47, .47, .44], seed=43, metal=.25, rough=.5))
    R['up'] = ((220, 220), flat(shaft(True), rough=.9)); R['down'] = ((300, 300), flat(shaft(False), rough=.95)); R['gauge'] = ((20, 200), flat(gauge(), rough=.2))
    for n, c, ro in (('black', [.045, .048, .045], .6), ('glass', [.62, .66, .62], .25), ('rust', [.23, .135, .085], .9), ('leaf', [.38, .24, .10], .9)): R[n] = ((24, 24), dict(flat=True, colour=c, rough=ro))
    return R


if __name__ == '__main__': pack(HERE, 'PlantationFixtures', (W, W//2), items())

"""One sheet for the furniture of the plantation, 2048 x 2048: T_PlantationProps_* and regions.json. python sheet.py
Reliefs are drawn here as heights in metres and worked by surface.py. Approved pictures: output/bairro/plantacao/imagem/conceito/{mesa,bancada,ferramentas,arrumacao}-1.jpg"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
from packsheet import pack  # noqa: E402
W = 2048; step = lambda v, a, b: (lambda t: t*t*(3 - 2*t))(np.clip((v - a)/(b - a), 0, 1))
def noise(seed, h, w, s): v = gaussian_filter(np.random.default_rng(seed).standard_normal((h, w)), s, mode='wrap'); return v/v.std()
rgba = lambda c, a=1.: Image.fromarray((np.dstack([np.clip(c, 0, 1), np.ones(c.shape[:2])*a])*255).astype('u1'), 'RGBA')
mix = lambda c, k, to: c*(1 - np.clip(k, 0, 1)[..., None]) + np.asarray(to)*np.clip(k, 0, 1)[..., None]
plain = lambda h, w, c: np.ones((h, w, 3))*np.array(c)
GREEN, OCHRE, GREY, SAGE, BLUE, ZINC, COPPER, BRASS, STEEL = [.245, .345, .245], [.66, .45, .16], [.50, .51, .49], [.51, .545, .485], [.17, .26, .36], [.55, .555, .53], [.60, .315, .20], [.58, .44, .19], [.50, .495, .47]


def save(name, H, width, height):
    H = H - H.min(); d = max(float(H.max()), 1e-5); Image.fromarray((H/d*65535 + .5).astype('u2')).save(HERE/f'maps/{name}.png'); (HERE/f'maps/{name}.json').write_text(json.dumps(dict(width_m=width, height_m=height, depth_m=d)))


def bar(name, px, high, colour, seed, slots=False, long=3.):
    """Painted or bare metal, along its length. slots: holes of a slotted upright, every 5 cm."""
    h, w = px, W; H = noise(seed, h, w, (9, 70))*.00004 + noise(seed + 1, h, w, 2)*.000008; c = plain(h, w, colour)*(1 + noise(seed + 2, h, w, (12, 60))*.05)[..., None]
    if slots:
        y, x = np.mgrid[0:h, 0:w]; p = w*.05/long; hole = step(1 - np.hypot(((x % p)/p - .5)*2.9, (y/h - .5)*4.2), 0, .22); H = H - hole*.0022; c = mix(c, hole*.92, [.03, .035, .03])
    save(name, H, long, high); return rgba(c, 1)


def zinc():
    """Table top 240 x 90: folded edge, rivets along the long sides, rings of water where the pots stand, fine scratches."""
    h, w = 480, W; y, x = np.mgrid[0:h, 0:w]; X, Y = x/w*2.4, y/h*.9; r = np.random.default_rng(5); H = noise(51, h, w, 34)*.00018 + noise(52, h, w, 3)*.00004; e = np.minimum(Y, .9 - Y); H = H - np.exp(-((e - .035)/.0022)**2)*.0007
    d = np.hypot((X % .16) - .08, e - .018); H = H + np.sqrt(np.clip(1 - (d/.0075)**2, 0, 1))*.0030; c = plain(h, w, ZINC); c = mix(c, step(1 - d/.0095, 0, .25), [.30, .30, .28]); c = mix(c, step(1 - d/.0075, 0, .25), [.66, .66, .63]); c = c*(1 + noise(53, h, w, (26, 60))*.045 + noise(54, h, w, (2, 60))*.022)[..., None]
    im = Image.new('L', (w, h)); g = ImageDraw.Draw(im)
    for _ in range(420): a, b, k, L = r.uniform(0, w), r.uniform(0, h), r.normal(0, .5), r.uniform(20, 190); g.line([a, b, a + L*np.cos(k), b + L*np.sin(k)], fill=int(r.uniform(70, 255)))
    s = gaussian_filter(np.asarray(im)/255., .5); H = H - s*.0002; c = mix(c, s*.75, [.80, .81, .78])
    for i, q in enumerate((.3, .9, 1.5, 2.1)):
        for k in range(2): R = np.hypot(X - q - r.normal(0, .012), Y - .45 - r.normal(0, .02)); v = np.exp(-((R - .125 - r.uniform(-.008, .012))/.0045)**2)*np.clip(noise(60 + i*3 + k, h, w, 22)*.5 + .5, 0, 1); c = mix(c, v*.42, [.30, .30, .27])
    c = mix(c, step(noise(71, h, w, (24, 34)), 1.1, 2.6)*.35, [.68, .69, .66]); save('zinc', H, 2.4, .9); return rgba(c)


def wood():
    """Old bench top 200 x 80: five planks, cuts, oil."""
    h, w = 430, W; y, x = np.mgrid[0:h, 0:w]; k = np.minimum(y*5//h, 4); r = np.random.default_rng(8); grain = sum(noise(80 + i, h, w, (s, 130)) for i, s in enumerate((1.2, 3, 7)))/1.7; fy = (y*5/h) % 1; joint = np.exp(-(np.minimum(fy, 1 - fy)/.022)**2)
    im = Image.new('L', (w, h)); g = ImageDraw.Draw(im)
    for _ in range(60): a, b, t, L = r.uniform(0, w), r.uniform(0, h), r.uniform(0, 3.1), r.uniform(15, 80); g.line([a, b, a + L*np.cos(t), b + L*np.sin(t)], fill=int(r.uniform(90, 255)), width=int(r.integers(1, 3)))
    cut = gaussian_filter(np.asarray(im)/255., .7); H = grain*.00022 - joint*.0022 - cut*.0009 + noise(84, h, w, 26)*.0004; tone = r.uniform(.84, 1.12, 5)[k]; c = plain(h, w, [.49, .37, .245])*(tone*(1 + grain*.10))[..., None]
    c = mix(c, step(noise(86, h, w, (12, 70)), .3, 1.6)*.55, [.64, .54, .40]); c = mix(c, step(noise(85, h, w, (30, 44)), .9, 2.0)*.60, [.13, .09, .06]); c = mix(c, cut*.6, [.22, .14, .08]); c = mix(c, joint*.8, [.09, .06, .04]); save('wood', H, 2., .8); return rgba(c)


def peg():
    h, w = 470, 960; y, x = np.mgrid[0:h, 0:w]; p = w/64; d = np.hypot((x % p) - p/2, (y % (h/31)) - h/62)/p; hole = step(.27 - d, 0, .10); H = noise(90, h, w, 40)*.0003 - hole*.0015; c = mix(plain(h, w, np.array(GREEN))*((1 + noise(91, h, w, 40)*.05)*(1.32 - .42*step(y/h, 0, .6)))[..., None], hole*.9, [.02, .03, .025]); save('peg', H, 1.96, .96); return rgba(c)


def bay():
    h = w = 200; y, x = np.mgrid[0:h, 0:w]/(h - 1.); e = np.minimum(np.minimum(x, 1 - x), np.minimum(y*1.5, 1 - y)); c = plain(h, w, SAGE)*(.74 + .30*step(e, 0, .42))[..., None]; return rgba(c)


def leaves():
    """Heap of dry leaves in a tray."""
    n = 260; r = np.random.default_rng(14); H = np.zeros((n, n)); c = plain(n, n, [.09, .10, .045]); y, x = np.mgrid[0:n, 0:n]
    for i in range(330):
        a, b, t, L = r.uniform(-8, n + 8), r.uniform(-8, n + 8), r.uniform(0, 6.3), r.uniform(15, 25); u, v = ((x - a)*np.cos(t) + (y - b)*np.sin(t))/L, (-(x - a)*np.sin(t) + (y - b)*np.cos(t))/L; half = .44*np.sqrt(np.clip(1 - u*u, 0, 1)); q = np.clip((half - abs(v))*8, 0, 1)*(abs(u) < 1); z = (i/330*.004 + .0012*(1 - abs(v)*2) - np.exp(-(v/.06)**2)*.0005)
        tone = np.array([.30, .34, .13])*r.uniform(.7, 1.25) if r.random() > .25 else np.array([.42, .36, .15])*r.uniform(.8, 1.1); c = c*(1 - q[..., None]) + tone*(1 + .35*np.exp(-(v/.07)**2) - .25*abs(v)/.44)[..., None]*q[..., None]; H = np.where(q > .5, z, H*.985)
    save('leaves', H, .36, .30); return rgba(c)


def paper():
    n = Image.new('RGB', (560, 420), (214, 203, 172)); g = ImageDraw.Draw(n); k = (70, 66, 58)
    for y in (90, 190): g.line([50, y + 60, 290, y + 60], fill=k, width=3)
    g.line([60, 130, 110, 130, 130, 100, 160, 100, 172, 130, 280, 112], fill=k, width=3); g.rectangle([70, 205, 250, 300], outline=k, width=3); g.line([70, 205, 160, 250, 250, 205], fill=k, width=2); g.rectangle([360, 60, 440, 170], outline=k, width=3); g.ellipse([375, 82, 425, 132], outline=k, width=3); g.ellipse([420, 220, 480, 280], outline=k, width=3); g.ellipse([438, 238, 462, 262], outline=k, width=2)
    for a in (60, 100, 140, 180, 220): g.line([a, 330, a + 26, 330], fill=k, width=2)
    c = np.asarray(n)/255.; h, w = c.shape[:2]; c = c*(1 + noise(101, h, w, 30)*.03)[..., None]; e = np.minimum.reduce(np.meshgrid(np.minimum(np.arange(w), w - 1 - np.arange(w)), np.minimum(np.arange(h), h - 1 - np.arange(h)))); c = mix(c, step(24 - e + noise(102, h, w, 14)*7, 0, 26)*.35, [.42, .31, .17]); c = mix(c, np.exp(-((noise(103, h, w, 48) - 1.2)/.10)**2)*.30, [.45, .33, .19])
    y, x = np.mgrid[0:h, 0:w]
    for a, b, s in ((28, 28, 1), (w - 28, 28, -1)): q = (abs((x - a) + s*(y - b)) < 62) & (abs((x - a) - s*(y - b)) < 24); c = np.where(q[..., None], c*.35 + np.array([.62, .52, .32])*.65, c)
    return rgba(c)


def cloth():
    h, w = 180, 260; y, x = np.mgrid[0:h, 0:w]; weave = np.sin(x*1.6)*np.sin(y*1.6); H = weave*.00012 + noise(111, h, w, (8, 26))*.0010; c = plain(h, w, [.40, .375, .27])*(1 + weave*.05 + noise(112, h, w, 22)*.07)[..., None]; e = np.minimum.reduce([x, y, w - 1 - x, h - 1 - y]); c = mix(c, np.exp(-((e - 7)/1.4)**2)*.4, [.22, .20, .13]); c = mix(c, step(noise(113, h, w, 18), 1.3, 2.2)*.5, [.15, .12, .08]); save('cloth', H, .4, .26); return rgba(c)


def dial():
    """Front of the scale: dark window and two knobs drawn in relief."""
    h, w = 90, 330; y, x = np.mgrid[0:h, 0:w]; box = lambda a, b, c, d, s=2.: np.minimum(step(x, a - s, a + s)*step(b - x, -s, s), step(y, c - s, c + s)*step(d - y, -s, s)); win = box(42, 214, 24, 68); rim = box(35, 221, 17, 75) - win; c = plain(h, w, [.17, .36, .27])*(1 + noise(121, h, w, 16)*.04)[..., None]; c = mix(c, rim*.9, [.42, .42, .39]); c = mix(c, win, [.025, .035, .03]); c = mix(c, win*np.exp(-((x - y*.6 - 78)/9.)**2)*.28, [.5, .56, .52]); H = noise(122, h, w, 18)*.0002 + rim*.0022 - win*.001
    for a in (258, 292): d = np.hypot(x - a, y - 46); k = step(10.5 - d, -1, 1); H = H + k*.002; c = mix(c, k, [.10, .11, .10])
    save('dial', H, .44, .12); return rgba(c)


def box():
    h, w = 130, 280; H = noise(131, h, w, 20)*.0005 + np.sin(np.arange(w)*.9)[None]*.00005; save('card', H, .32, .14); return rgba(plain(h, w, [.17, .27, .38])*(1 + noise(132, h, w, 20)*.06)[..., None])


def kraft():
    h, w = 150, 190; y, x = np.mgrid[0:h, 0:w]; fold = np.exp(-((y - 34)/2.)**2); H = noise(141, h, w, 11)*.0003 + noise(143, h, w, 1.1)*.00002 - fold*.0008; save('kraft', H, .22, .17); return rgba(mix(plain(h, w, [.57, .45, .31])*(1 + noise(142, h, w, 1.2)*.03 + noise(144, h, w, 20)*.03)[..., None], fold*.4, [.30, .20, .11]))


def tubes(rows, h, w=700):
    y, x = np.mgrid[0:h, 0:w]; f = (y/h*rows) % 1; i = (y*rows//h) + (rows == 5); c = np.where((i % 2 == (0 if rows == 5 else 1))[..., None], [1, .985, .96], [1, .50, .72]); c = np.where((abs(f - .5) > .36)[..., None], [.52, .50, .50], c)*(1 - .25*(abs(f - .5)*2)**2)[..., None]; e = np.minimum(x, w - 1 - x); return rgba(np.where((e < 14)[..., None], [.24, .25, .24], c))


def lens():
    h, w = 120, 180; y, x = np.mgrid[0:h, 0:w]; e = np.minimum.reduce([x, y, w - 1 - x, h - 1 - y]); c = plain(h, w, [.90, .94, .92])*(.90 + .10*np.cos(x*.42))[..., None]; c = c*(1 - .35*np.hypot(x/w - .5, y/h - .5))[..., None]; return rgba(np.where((e < 7)[..., None], [.10, .105, .10], c))


def disc():
    n = 220; y, x = np.mgrid[-1:1:n*1j, -1:1:n*1j]; d = np.hypot(x, y); H = noise(151, n, n, 18)*.0002 + np.sin(d*75)*.00004 - np.exp(-((d - .88)/.02)**2)*.0009; save('disc', H, .34, .34); return rgba(plain(n, n, [.53, .53, .51])*(1 + np.cos(np.arctan2(y, x)*2 + .6)*.07 + noise(152, n, n, 16)*.05)[..., None])


def tape():
    n = 110; y, x = np.mgrid[-1:1:n*1j, -1:1:n*1j]; d = np.hypot(x, y); c = plain(n, n, [.60, .42, .13])*(1 + np.sin(d*80)*.07)[..., None]; c = np.where((d < .66)[..., None], [.40, .29, .17], c); return rgba(np.where((d < .57)[..., None], [.05, .045, .04], c))


def small(kind):
    if kind == 'maker': n = Image.new('RGB', (150, 70), (32, 34, 33)); g = ImageDraw.Draw(n); g.rectangle([4, 4, 145, 65], outline=(150, 150, 140), width=2); [g.line([18, y, x, y], fill=(150, 150, 140), width=3) for y, x in ((20, 90), (34, 126), (48, 70))]; return n.convert('RGBA')
    n = Image.new('RGB', (120, 50), (118, 120, 112)); g = ImageDraw.Draw(n); g.rectangle([8, 8, 111, 41], fill=(206, 198, 172)); return n.convert('RGBA')


def worn(seed, colour, metal):
    """Strip for the bevels: paint rubbed to the metal in short runs."""
    h, w = 24, W; k = step(noise(seed, h, w, (5, 13)) + noise(seed + 1, h, w, (9, 60))*.8, .15, .9); return rgba(mix(plain(h, w, colour)*(1 + noise(seed + 2, h, w, 6)*.05)[..., None], k*.85, metal))


def items():
    m = dict(tile='x', gather=.35, streak=.25, ground=0, grime=.35, edge=.30, fade=.10, grain=.04, dent=2, chip=.10, rust=.5, run=.15); bare = dict(tile='x', chip=0, rust=0, run=0, ground=0, streak=0, grime=.18, dent=1.5, edge=.12, fade=.06, grain=.03); own = bare | dict(tile=''); flat = lambda im, **k: dict(flat=True, paint=im, **k)
    p = lambda n, px, high, c, seed, r=m, **k: ((0, k.pop('y'), W, px), r | dict(paint=bar(n, px, high, c, seed, k.pop('slots', False)), colour=c, seed=seed) | k); y = {}; at = 0
    for n, px in (('zinc', 440), ('wood', 392), ('green', 100), ('slot', 40), ('sage', 200), ('grey', 76), ('ochre', 56), ('blue', 90), ('copper', 28), ('brass', 24), ('steel', 40), ('b_green', 12), ('b_sage', 12), ('b_ochre', 12), ('b_grey', 12), ('b_blue', 12), ('b_zinc', 12)): y[n] = at; at += px + 8
    lm = lambda n, c, k=(.50, .50, .47): ((0, y['b_' + n], W, 12), flat(worn(200 + y['b_' + n], c, k), rough=.5, metal=.15))
    return {'zinc': ((0, y['zinc'], W, 440), bare | dict(tile='', paint=zinc(), colour=ZINC, seed=2, metal=.2, rough=.42)), 'wood': ((0, y['wood'], W, 392), bare | dict(tile='', paint=wood(), colour=[.49, .37, .245], seed=3, rough=.70, grain=.08)),
        'green': p('green', 100, .146, GREEN, 11, y=y['green'], rough=.48), 'slot': p('slot', 40, .05, GREEN, 14, y=y['slot'], slots=True, rough=.5), 'sage': p('sage', 200, .5, SAGE, 17, y=y['sage'], rough=.52, chip=.05), 'grey': p('grey', 76, .12, GREY, 20, y=y['grey'], rough=.46, chip=.04, rust=.2),
        'ochre': p('ochre', 56, .08, OCHRE, 23, y=y['ochre'], rough=.45, chip=.10), 'blue': p('blue', 90, .22, BLUE, 26, y=y['blue'], rough=.55, chip=.36, rust=.15, under=[.33, .33, .32], gather=.6), 'copper': p('copper', 28, .12, COPPER, 29, bare, y=y['copper'], metal=.35, rough=.38, grime=.3), 'brass': p('brass', 24, .12, BRASS, 32, bare, y=y['brass'], metal=.35, rough=.38, grime=.3),
        'steel': p('steel', 40, .06, STEEL, 35, bare, y=y['steel'], metal=.25, rough=.40, grime=.25), 'b_green': lm('green', GREEN), 'b_sage': lm('sage', SAGE), 'b_ochre': lm('ochre', OCHRE), 'b_grey': lm('grey', GREY), 'b_blue': lm('blue', BLUE), 'b_zinc': lm('zinc', ZINC, (.70, .71, .69)),
        'peg': ((560, 274), own | dict(paint=peg(), colour=GREEN, seed=41, rough=.55, chip=0, grime=.35)), 'bay': ((130, 130), flat(bay(), rough=.6)), 'leaves': ((190, 160), own | dict(paint=leaves(), colour=[.30, .34, .13], seed=43, rough=.85, shade=1)),
        'paper': ((280, 210), flat(paper(), rough=.85)), 'cloth': ((170, 116), own | dict(paint=cloth(), colour=[.40, .375, .27], seed=44, rough=.92)), 'dial': ((220, 60), own | dict(paint=dial(), colour=[.17, .36, .27], seed=45, rough=.36, chip=.03)), 'enamel': ((220, 60), own | dict(paint=bar('enamel', 90, .12, [.17, .36, .27], 47, long=.44).resize((2048, 90)), colour=[.17, .36, .27], seed=46, rough=.36, chip=.06, rust=.3)),
        'card': ((200, 92), own | dict(paint=box(), colour=[.17, .27, .38], seed=48, rough=.85, chip=.05, under=[.44, .33, .21], edge=.5)), 'kraft': ((130, 100), own | dict(paint=kraft(), colour=[.57, .45, .31], seed=49, rough=.88)), 'disc': ((140, 140), own | dict(paint=disc(), colour=[.53, .53, .51], seed=50, metal=.45, rough=.36)),
        'tubes3': ((420, 70), flat(tubes(3, 140), rough=.3)), 'tubes5': ((420, 112), flat(tubes(5, 224), rough=.3)), 'lens': ((130, 88), flat(lens(), rough=.25)), 'tape': ((70, 70), flat(tape(), rough=.7)), 'maker': ((90, 42), flat(small('maker'), rough=.5)), 'label': ((56, 24), flat(small('label'), rough=.7)),
        'band': ((24, 24), dict(flat=True, colour=[.62, .44, .15], rough=.55)), 'black': ((24, 24), dict(flat=True, colour=[.045, .048, .045], rough=.6)), 'cold': ((24, 24), dict(flat=True, colour=[.80, .95, .93], rough=.3)), 'warm': ((24, 24), dict(flat=True, colour=[1, .86, .62], rough=.3)), 'oak': ((24, 60), dict(flat=True, colour=[.43, .29, .175], rough=.6)), 'red': ((24, 24), dict(flat=True, colour=[.42, .10, .07], rough=.55)), 'navy': ((24, 24), dict(flat=True, colour=[.17, .25, .36], rough=.55))}


if __name__ == '__main__': pack(HERE, 'PlantationProps', (W, W), items())

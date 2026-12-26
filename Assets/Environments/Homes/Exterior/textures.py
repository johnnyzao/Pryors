"""Textures of the homes: two walls, two roofs and one sheet for everything else. python textures.py [Raw Smooth Old Clean Parts]
Same method as the container: height in metres first, then the worked surface of the project skill. No light is painted.
Walls repeat each 7.4 m along X and hold the whole height, 3.7 m. Roofs repeat both ways. In the sheet "Parts" the blue of ORM
says where paint takes the colour of the mesh; nothing on these homes is bare metal."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent/'propostas'))
from surfaces import P, blocks, tones, stone, tube, clay, planks, rect, edge, rgba, work  # noqa: E402
K = 1024/2.8                                                              # texels a metre along the strips of the sheet
step = lambda v, a, b: (lambda t: t*t*(3 - 2*t))(np.clip((v - a)/(b - a), 0, 1))
mix = lambda c, k, to: c*(1 - k[..., None]) + np.array(to)*k[..., None]


def write(name, maps):
    for t, v in zip(('BaseColor', 'Normal', 'ORM'), maps): Image.fromarray((np.clip(v, 0, 1)*255 + .5).astype('u1')).save(HERE/f'T_Home{name}_{t}.png', optimize=True)
    print(name, maps[0].shape[:2], 'relief', round(float(np.degrees(np.arccos(np.clip(maps[1][..., 2]*2 - 1, -1, 1))).mean()), 1), flush=True)


def cracks(p, wide, many): q = abs(p.soft(.33) + .13*p.soft(.03) + .03*p.soft(.008)); return np.clip(1 - q/wide, 0, 1)*step(p.soft(.45), many, many + .5)


def wall(old):
    p = P(7.4, 3.7, 2048, 31 if old else 47); up = 1 - p.Y/p.h
    trowel = p.soft((.05, .16))*.0016 + p.soft((.018, .05))*.0007; sand = p.soft(.0045)*.00022
    Z = p.soft(.30)*.003 + trowel*(1.5 if old else 1.3) + sand*(1.7 if old else 1.)
    if old:
        # Damp gathers in a few places and leaves the rest quiet; two old repairs, trowelled smoother and paler.
        damp = step(p.soft((.42, .60)) + .35*p.soft(.07), .75, 1.9); mend = np.zeros(p.n)
        for x, y, w, h in ((5.3, 2.5, .5, .6),): mend = np.maximum(mend, step(1.15 - np.maximum(abs(p.X - x)/w, abs(p.Y - y)/h) + .10*p.soft(.06) + .03*p.soft(.015), 0, .10))
        loose = step(p.soft(.028) + .55*p.soft(.009) + .25*p.soft(.004), 1.05, 1.25)*step(damp + .25*p.soft(.03), .55, .75); c = cracks(p, .013, .55); pits = np.clip(p.soft(.007) - 2.3, 0, 1)
        Z = Z*(1 - .6*mend) + mend*.0035 - loose*.0045 - c*.005 - pits*.004
        col = np.ones((*p.n, 3))*[.645, .605, .53]; col *= (1 + .035*p.soft(.5) + .018*p.soft((.05, .16)) + .012*p.soft(.006))[..., None]
        col = mix(col, mend*.32, [.70, .67, .60]); col = mix(col, damp*.42, [.40, .37, .31]); col = mix(col, loose*.6, [.50, .445, .36]); col = mix(col, c*.75, [.27, .245, .21])
        foot = step(.62 - up*p.h + .13*p.soft((.10, .16)) + .04*p.soft(.03), 0, .62); col = mix(col, foot*.62, [.31, .28, .22]); Z -= foot*np.clip(p.soft(.02) - .9, 0, 1)*.004
        R = dict(seed=5, tile='x', colour=[.62, .58, .51], paint=rgba(col), rough=.9, grime=.17, shade=.30, edge=.08, fade=.05, chip=0, rust=0, run=0, ground=0, streak=.35, grain=.10)
    else:
        c = cracks(p, .007, 1.15); Z -= c*.0022 + np.clip(p.soft(.006) - 2.7, 0, 1)*.002; col = np.ones((*p.n, 3))*[.90, .895, .88]
        col *= (1 + .018*p.soft(.55) + .005*p.soft((.06, .10)) + .006*p.soft(.006))[..., None]; col = mix(col, c*.40, [.52, .50, .46])
        col = mix(col, step(p.soft((.35, .5)), .6, 2.2)*.10, [.55, .53, .48]); col = mix(col, step(.22 - up*p.h + .06*p.soft(.08), 0, .3)*.2, [.5, .47, .4])
        R = dict(seed=9, tile='x', colour=[.89, .885, .87], paint=rgba(col), rough=.88, grime=.035, shade=.18, edge=.05, fade=.03, chip=0, rust=0, run=0, ground=0, streak=.35, grain=.09)
    write('Raw' if old else 'Smooth', work(Z - Z.min(), p.m, R))


def roof(old):
    base = [.50, .325, .245] if old else [.68, .355, .23]; p = P(3.52, 3.2, 1024, 12 if old else 18); p.n = 1024, 1024; p.X, p.Y = np.meshgrid((np.arange(1024) + .5)*p.m, (np.arange(1024) + .5)*3.2/1024); Z, num, cover, f = tube(p, 16, 8, 1. if old else .35)
    im = np.asarray(clay(p, num, cover, f, base, .25 if old else .10, 0))[..., :3]/255; k = step(.7*p.soft(.30) + .7*p.soft(.10) + .55*p.soft(.03) + .5*p.soft(.007) + .7*(~cover) + .5*f, 1.35 if old else 3.0, 2.5 if old else 4.2); im = mix(im, k*.8, [.27, .265, .17])
    R = dict(seed=3, tile='xy', colour=base, paint=rgba(im), grime=.62, shade=.95, edge=.22, fade=.08, rough=.85, grain=.12, chip=0, rust=0, run=0, ground=0, streak=.2)
    write('Old' if old else 'Clean', work(Z, p.m, R))


# Sheet: strips over the whole width, 2.8 m a repeat, then the pieces. x, y, width, height in pixels; metres.
STRIP = dict(slab=(256, .80), granite=(124, .34), cement=(180, .56), wood=(92, .25), azul=(154, .42), zinc=(80, .24), soffit=(160, .47), cornice=(100, .27), mouth=(44, .12), iron=(36, .10))
R_, y = {}, 4
for n, (h, m) in STRIP.items(): R_[n] = (0, y, 1024, h, 2.8, m); y += h + 8
R_ |= dict(panels=(4, y, 238, 2044 - y, .8, 2.4), boards=(250, y, 238, 2044 - y, .8, 2.4), slats=(496, y, 258, 346, .9, 1.2), planks=(762, y, 258, 346, .9, 1.2), brick=(496, y + 354, 524, 2044 - y - 354, 2.1, 1.45))


def hole(t): return 1 + .13*np.sin(2*t + .6) + .10*np.sin(3*t + 2.1) + .07*np.sin(5*t + .3) + .05*np.sin(8*t + 1.7)       # outline of the fallen render


def part(n):
    x, y, w, h, mw, mh = R_[n]; S = 2; seed = sum(map(ord, n)); p = P(mw, mh, w*S, seed); p.n = h*S, w*S; sy = mh/(h*S); p.X, p.Y = np.meshgrid((np.arange(w*S) + .5)*p.m, (np.arange(h*S) + .5)*sy); p.r = np.random.default_rng(seed)
    R = dict(seed=seed, tile='x' if w == 1024 else '', apart=w != 1024, chip=0, rust=0, run=0, ground=0, streak=.2, grain=.10, metal=0.); cube = lambda a: np.minimum(a, .5 - abs(a - .5))
    speck = lambda c, k=.06: stone(p, np.ones((*p.n, 3))*c, np.ones(p.n, bool), [0, 0, 0], k)
    G, C = [.655, .635, .60], [.64, .625, .585]; tint = [.88, .88, .88]
    if n == 'slab':                                                       # four hewn slabs, their joints filled
        q = np.array([0, .74, 1.36, 2.12, 2.8]); i = np.clip(np.searchsorted(q, p.X, 'right') - 1, 0, 3); d = np.minimum(np.minimum(p.X - q[i], q[i + 1] - p.X), p.Y + .003) - .004; on = d > 0
        Z = np.where(on, .012*edge(d, .012), 0) + on*(p.soft(.007)*.0007 + p.soft(.06)*.0012 + p.soft((.03, .012))*.0005); c = tones(p, i, G, .055, .015); im = np.asarray(stone(p, c, on, [.50, .47, .42], .055))[..., :3]/255
        im = mix(im, step(.24 - (mh - p.Y) + .06*p.soft((.06, .10)), 0, .3)*.45, [.36, .33, .27]); R |= dict(colour=G, paint=rgba(im), rough=.84, grime=.42, edge=.2, fade=.06, shade=.8)
    elif n == 'granite': Z = p.soft(.007)*.0008 + p.soft(.05)*.0011 + p.soft((.03, .012))*.0006; R |= dict(colour=G, paint=speck(G), rough=.82, grime=.30, edge=.15, fade=.07)
    elif n == 'cement':
        Z = p.soft((.03, .10))*.0011 + p.soft(.006)*.0005 - np.clip(p.soft(.006) - 2.2, 0, 1)*.003 - cracks(p, .008, 1.)*.003; c = np.ones((*p.n, 3))*C*(1 + .03*p.soft(.25))[..., None]
        c = mix(c, step(.20 - (mh - p.Y) + .06*p.soft((.06, .10)), 0, .3)*.5, [.37, .34, .28]); R |= dict(colour=C, paint=rgba(c), rough=.9, grime=.16, shade=.45, edge=.12, fade=.06)
    elif n == 'wood':
        g = p.soft((.003, .32)); b = p.soft((.016, .5)); split = np.clip(p.soft((.0022, .16)) - 1.9, 0, 1); Z = g*.0009 + b*.0016 - split*.005; W = [.405, .325, .245]
        R |= dict(colour=W, paint=rgba(mix(np.ones((*p.n, 3))*W*(1 + g*.09 + b*.08)[..., None], split*.8, [.13, .10, .075])), rough=.82, grime=.55, edge=.35, fade=.10)
    elif n == 'azul':
        a = .14; x, yy = p.X % a - a/2, p.Y % a - a/2; num = (p.X//a).astype(int)*3 + (p.Y//a).astype(int); d = a/2 - np.maximum(abs(x), abs(yy)) - .0016; r, t = np.hypot(x, yy)/a, np.arctan2(yy, x); cr = np.hypot(a/2 - abs(x), a/2 - abs(yy))/a
        tilt = np.random.default_rng(2).uniform(-1, 1, (2, 99))[:, num]; Z = np.where(d > 0, .0045*edge(d, .005) + (tilt[0]*x + tilt[1]*yy)*.012, 0) + p.soft(.03)*.0002
        ink = (r < .13 + .20*abs(np.cos(2*t))**1.6) & ~(r < .055 + .11*abs(np.cos(2*t))**2.5) | (abs(cr - .30) < .028) | (cr < .09); k = gaussian_filter(ink.astype(float), 1.4); wash = .75 + .25*np.clip(.5 + .5*p.soft(.012), 0, 1)
        c = tones(p, num, [.87, .87, .83], .022, .008); c = mix(c, k*wash, [.13, .25, .47]); R |= dict(colour=[.87, .87, .83], paint=rgba(np.where((d > 0)[..., None], c, [.58, .55, .49])), rough=.26, grime=.5, edge=0, fade=.03, grain=.015, shade=.8)
    elif n == 'zinc': Z = p.soft(.05)*.0010 - .003*(abs(p.X % .7 - .02) < .004) + .002*(abs(p.X % .7 - .02) < .018); c = np.ones((*p.n, 3))*[.565, .585, .595]*(1 + .025*p.soft((.02, .10)) + .02*p.soft(.012))[..., None]; R |= dict(colour=[.565, .585, .595], paint=rgba(c), rough=.52, grime=.25, edge=.2, fade=.04, grain=.03)
    elif n == 'soffit':                                                   # boards along the eave, a rafter each 56 cm
        k = np.minimum((p.Y/(mh/4)).astype(int), 3); d = np.minimum(p.Y - k*mh/4, (k + 1)*mh/4 - p.Y); g = p.soft((.003, .3)); raf = .045 - abs((p.X + .28) % .56 - .28); on = raf > 0; W = [.38, .30, .225]; g2 = p.soft((.25, .004))
        Z = np.where(on, .050 + .02*edge(raf, .006)*.4 + g2*.0006, .006*edge(d - .002, .006) + g*.0006); c = np.ones((*p.n, 3))*W*(1 + np.where(on, g2*.08 + .12, g*.08 + np.array([-.10, .06, -.03, .09])[k]))[..., None]; R |= dict(colour=W, paint=rgba(c), rough=.84, grime=.7, edge=.3, fade=.08, shade=.95)
    elif n in ('cornice', 'mouth'):                                       # tiles seen from the end: half rings bedded in mortar, dark inside
        lo = n == 'cornice'; a = 2.8/(12 if lo else 13); x = p.X % a - a/2; hgt = mh - p.Y; row = [(0, .175), (a/2, .035)] if lo else [(0, .008)]; Z = p.soft(.02)*.0014 + .045; M = [.74, .70, .62]; T = [.66, .355, .235]; c = np.ones((*p.n, 3))*(M if lo else T)*(1 + .05*p.soft(.02))[..., None]
        for off, foot in row:
            xx = (p.X + off) % a - a/2; r = np.hypot(xx, np.maximum(hgt - foot, 0)); up = hgt > foot; ring = up & (r < a*.45) & (r > a*.45 - .017); dark = up & (r <= a*.45 - .017); num = ((p.X + off)//a).astype(int)
            Z = np.where(ring, .058, np.where(dark, .0, Z)); c = np.where(ring[..., None], tones(p, num % 13 + 50, T, .12, .03), np.where(dark[..., None], np.array([.20, .14, .11]), c))
            if lo: Z = np.where((hgt < foot) & (hgt > foot - .022), .064, Z); c = np.where(((hgt < foot) & (hgt > foot - .022))[..., None], np.array(T)*.95, c)
        R |= dict(colour=T, paint=rgba(c), rough=.88, grime=.75, edge=.2, fade=.06, shade=1.)
    elif n == 'iron': Z = p.soft(.006)*.0006 + p.soft(.03)*.0008; R |= dict(colour=[.13, .13, .13], rough=.62, grime=.3, edge=.6, fade=.2)
    elif n == 'panels':                                                   # half a door, its other half is a mirror
        Z = np.zeros(p.n) + .02; Z -= .004*(p.X > mw - .003)
        for y0, y1 in ((.14, 1.22), (1.36, 2.12)):
            d = rect(p, .13, mw - .06, y0, y1); Z = np.where(d > 0, .024 - .020*step(d, .004, .024) + .017*step(d, .085, .125), Z)
        board = p.Y > 2.2; Z = np.where(board, .030, Z) + p.soft((.3, .004))*.00025; R |= dict(colour=tint, rough=.50, chip=.035, gather=.25, under=[.42, .33, .24], grime=.62, edge=.40, fade=.09, ground=.55, run=.12, grain=.035, shade=.9, metal=1.)
    elif n == 'slats':
        fr = np.minimum(np.minimum(p.X, mw - p.X), np.minimum(p.Y, mh - p.Y)); d = rect(p, .075, mw - .075, .075, mh - .075); mid = abs(p.Y - mh*.5) < .035; q = (p.Y % .05)/.05; Z = np.where((d > 0) & ~mid, .001 + .019*np.where(q < .86, q/.86, 0), .024*edge(fr + .001, .006)) + p.soft((.004, .2))*.0002
        R |= dict(colour=tint, rough=.50, chip=.05, gather=.35, under=[.42, .33, .24], grime=.75, edge=.42, fade=.09, ground=.25, run=.12, grain=.035, shade=.95, metal=1.)
    elif n in ('boards', 'planks'):
        k = 5 if n == 'boards' else 6; a = mw/k; i = np.minimum((p.X/a).astype(int), k - 1); d = np.minimum(p.X - i*a, (i + 1)*a - p.X); off = np.random.default_rng(6).uniform(-1, 1, k)[i]; g = p.soft((.35, .003)); b = p.soft((.45, .018)); split = np.clip(p.soft((.2, .0022)) - 2.0, 0, 1)*(d > .01)
        knot = np.zeros(p.n)
        for kx, ky in np.random.default_rng(8).uniform((.05, .1), (mw - .05, mh - .1), (4 if k == 5 else 3, 2)): r = np.hypot((p.X - kx)/.011, (p.Y - ky)/.017); knot = np.maximum(knot, np.clip(1.4 - r, 0, 1)); g += 1.6*np.exp(-r*r/9)*np.sin(r*4)
        Z = .009*edge(d - .002, .006) + off*.0016 + g*.0007 + b*.0009 - split*.005; W = [.41, .33, .25]; c = np.ones((*p.n, 3))*W*(1 + g*.075 + b*.06 + off*.11)[..., None]; c = mix(mix(c, knot*.7, [.17, .11, .075]), split*.8, [.13, .10, .075])
        R |= dict(colour=W, paint=rgba(c), rough=.80, grime=.7, edge=.35, fade=.08, ground=.5, run=0, grain=.05, shade=.95)
    elif n == 'brick':                                                    # brick laid bare, a broken rim of render round it
        Z, num, on = blocks(p, 18, 0, 0, .012, .009, .006, .2333); Z += on*(p.soft(.008)*.0008 + p.soft(.03)*.0008); c = np.asarray(stone(p, tones(p, num, [.60, .335, .235], .17, .045), on, [.62, .58, .505]))[..., :3]/255
        t = np.arctan2(p.Y - mh/2, p.X - mw/2); q = np.hypot((p.X - mw/2)/.78, (p.Y - mh/2)/.54)/hole(t) + .028*p.soft(.02) + .012*p.soft(.007); rim = step(q, .955, .985); thin = step(q, .84, .95)*(1 - rim)*step(p.soft(.05), -.2, .5)
        Z = np.maximum(Z, thin*.013)*(1 - rim) + rim*(.026 + p.soft(.01)*.0008 + p.soft((.03, .09))*.001); c = mix(c, thin*.8, [.60, .55, .46]); c = mix(c, rim, [.63, .59, .515]); R |= dict(colour=[.6, .56, .5], paint=rgba(c), rough=.9, grime=.6, edge=.15, fade=.06, shade=.95)
    if n in ('iron', 'granite'): pass
    m = work(Z - Z.min(), p.m, R); out = []
    for i, v in enumerate(m):
        if w == 1024: v = np.pad(v, ((0, 0), (64, 64), (0, 0)), 'wrap')
        v = np.dstack([np.asarray(Image.fromarray(v[..., k].astype('f4')).resize((w + 64 if w == 1024 else w, h), Image.LANCZOS)) for k in range(3)])
        if w == 1024: v = v[:, 32:32 + w]
        if i == 1: q = v*2 - 1; v = q/np.linalg.norm(q, axis=2, keepdims=True)*.5 + .5
        out.append(np.clip(v, 0, 1))
    return n, out


def parts(pool):
    A = [np.ones((2048, 1024, 3))*c for c in ((.3, .28, .25), (.5, .5, 1), (1, .8, 0))]
    for n, maps in pool.map(part, R_):
        x, y, w, h = R_[n][:4]; y0, y1, x0, x1 = y - 4, y + h + 4, max(x - 4, 0), min(x + w + 4, 1024)
        for a, v in zip(A, maps): a[y0:y1, x0:x1] = v[np.clip(np.arange(y0, y1) - y, 0, h - 1)][:, np.clip(np.arange(x0, x1) - x, 0, w - 1)]
    (HERE/'regions.json').write_text(json.dumps(R_)); write('Parts', A)


if __name__ == '__main__':
    want = sys.argv[1:] or ['Raw', 'Smooth', 'Old', 'Clean', 'Parts']
    with ProcessPoolExecutor(6) as pool:
        todo = [pool.submit(wall, n == 'Raw') for n in ('Raw', 'Smooth') if n in want] + [pool.submit(roof, n == 'Old') for n in ('Old', 'Clean') if n in want]
        if 'Parts' in want: parts(pool)
        for t in todo: t.result()

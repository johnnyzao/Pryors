"""Textures of the ranch. python textures.py [Brick Roof Wall Boards Lino Parts Props]
Height in metres first, then the worked surface of the project skill. No light is painted. Nothing here has a brand or readable text.
Tiles: Brick 2.30 x 2.34 m, Roof 3.2 x 3.2, Boards and Lino 2.4 x 2.4 repeat both ways. Wall is 4 m long and holds the whole height, 3 m.
Wall and Roof are pale on purpose: the colour of the mesh gives each room its paint and each part of the roof its wear.
Parts and Props are sheets of strips (they repeat along X) and pieces; regions.json has their places."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parents[1]/'casa-exterior/propostas'))
from surfaces import P, blocks, tones, stone, rubble, edge, rgba, work  # noqa: E402
step = lambda v, a, b: (lambda t: t*t*(3 - 2*t))(np.clip((v - a)/(b - a), 0, 1))
mix = lambda c, k, to: c*(1 - k[..., None]) + np.array(to)*k[..., None]
flat = lambda p, c: np.ones((*p.n, 3))*c
NO = dict(chip=0, rust=0, run=0, ground=0, streak=.2, edge=.12, metal=0.)


def page(w, h, W, H, seed, S=2):
    """Canvas of W x H metres for w x h final pixels, drawn S times larger."""
    p = P(W, H, w*S, seed); p.n = h*S, w*S; p.X, p.Y = np.meshgrid((np.arange(w*S) + .5)*p.m, (np.arange(h*S) + .5)*H/(h*S)); p.r = np.random.default_rng(seed); return p


def small(maps, w, h, tx, ty):
    out = []; q = 32
    for i, v in enumerate(maps):
        S = v.shape[1]//w; v = np.pad(v, ((q*S if ty else 0,)*2, (q*S if tx else 0,)*2, (0, 0)), 'wrap')
        v = np.dstack([np.asarray(Image.fromarray(v[..., k].astype('f4')).resize((w + 2*q*tx, h + 2*q*ty), Image.LANCZOS)) for k in range(3)])[q*ty:q*ty + h, q*tx:q*tx + w]
        if i == 1: n = v*2 - 1; v = n/np.linalg.norm(n, axis=2, keepdims=True)*.5 + .5
        out.append(np.clip(v, 0, 1))
    return out


def write(name, maps):
    for t, v in zip(('BaseColor', 'Normal', 'ORM'), maps): Image.fromarray((np.clip(v, 0, 1)*255 + .5).astype('u1')).save(HERE/f'T_Ranch{name}_{t}.png', optimize=True)
    print(name, maps[0].shape[:2], 'mean', maps[0].mean((0, 1)).round(3), 'relief', round(float(np.degrees(np.arccos(np.clip(maps[1][..., 2]*2 - 1, -1, 1))).mean()), 1), flush=True)


def cracks(p, wide, many): q = abs(p.soft(.33) + .13*p.soft(.03) + .03*p.soft(.008)); return np.clip(1 - q/wide, 0, 1)*step(p.soft(.45), many, many + .5)
def grain(p, up, c, k=1.):
    """Sawn wood: height and colour. up: the grain runs up the picture."""
    a = (lambda x, y: (x, y) if not up else (y, x)); g, b, s = p.soft(a(.003, .30)), p.soft(a(.016, .5)), np.clip(p.soft(a(.0022, .16)) - 1.9, 0, 1)
    return g*.0008 + b*.0012 - s*.004, mix(flat(p, c)*(1 + (g*.08 + b*.07)*k)[..., None], s*.8, np.array(c)*.35)


def brick():
    p = page(1024, 1024, 2.3, 2.34, 21); Z, num, on = blocks(p, 30, 0, 0, .010, .0075, .004, .23); Z += on*(p.soft(.006)*.0007 + p.soft(.02)*.0006)
    c = tones(p, num, [.52, .262, .195], .17, .022); dark = np.random.default_rng(4).random(9999)[num] < .16; c = np.where(dark[..., None], c*[.74, .72, .74], c)
    k_ = gaussian_filter(on.astype(float), 1)[..., None]; im = c*(1 + .06*p.soft(.0045))[..., None]*k_ + np.array([.66, .615, .55])*(1 - k_); im = mix(im, step(p.soft((.05, .10)) + .4*p.soft(.012), 1.1, 2.6)*.28, [.62, .56, .50]); im = mix(im, step(p.soft((.25, .06)), .9, 2.4)*.22, [.20, .14, .115])
    write('Brick', small(work(Z, p.m, NO | dict(seed=2, tile='xy', colour=[.47, .23, .17], paint=rgba(im), rough=.86, grime=.25, shade=.45, edge=.16, fade=.05, grain=.10)), 1024, 1024, 1, 1))


def roof():
    p = page(1024, 1024, 3.2, 3.2, 33); a, c0 = .32, .16; j = (p.Y/c0).astype(int); f = p.Y/c0 - j; x = p.X/a + .5*(j % 2) + .13*((j//2) % 3); i = np.floor(x).astype(int) % 10; u = x - np.floor(x); r = np.random.default_rng(5).uniform(-1, 1, (4, 20, 10)); k = j*10 + i
    tip = 1 - .06*(r[0][j, i] > .55)*np.clip(r[1][j, i] + .4, 0, 1) - .10*np.clip(1 - np.minimum(u, 1 - u)/.10, 0, 1)*(r[2][j, i] > .62); lie = f < tip; gap = np.minimum(u, 1 - u)*a < .0045
    Z = np.where(lie, .003 + .0062*f*(1 + .35*r[1][j, i]) + .0035*np.clip(r[3][j, i] - .45, 0, 1)*f*f*3, 0) - gap*.0035 + p.soft(.0035)*.00035
    c = tones(p, k, [.60, .455, .395], .12, .02); c *= (1 + .07*p.soft(.0035) - .10*np.clip(f - .0, 0, 1)*0)[..., None]; c = mix(c, step(p.soft((.03, .10)) + .5*p.soft(.01), .9, 2.3)*.34, [.68, .60, .54]); c = mix(c, step(p.soft((.10, .012)), 1., 2.6)*.35, [.27, .20, .17]); c = mix(c, ((~lie) | gap)*.75, [.21, .15, .13])
    lich = step(p.soft(.02) + .7*p.soft(.006), 2.0, 2.7); c = mix(c, lich*.45, [.50, .50, .36])
    write('Roof', small(work(Z, p.m, NO | dict(seed=6, tile='xy', colour=[.60, .455, .395], paint=rgba(c), rough=.92, grime=.5, shade=.9, edge=.10, fade=.05, grain=.16)), 1024, 1024, 1, 1))


def wall():
    p = page(1024, 1024, 4, 3, 41); up = 3 - p.Y; Z = p.soft(.28)*.0022 + p.soft(.09)*.0009 + p.soft(.026)*.0004 + p.soft(.0045)*.00016; c = cracks(p, .008, .75); Z -= c*.0025
    col = flat(p, [.80, .795, .775])*(1 + .03*p.soft(.5) + .012*p.soft(.09) + .008*p.soft(.006))[..., None]
    wet = step(1.05 - p.Y/.50 + .45*p.soft((.10, .13)) + .22*p.soft(.03), .75, 1.35)*step(p.soft(.36), .1, 1.4); rim = np.clip(1 - abs(wet - .32)/.22, 0, 1)*(wet > .02)
    col = mix(col, wet*.42, [.50, .42, .29]); col = mix(col, rim*.30, [.42, .33, .21]); drip = step(p.soft((.35, .009)), 1.3, 2.6)*step(1.7 - p.Y + .4*p.soft(.12), 0, 1.6); col = mix(col, drip*.28, [.42, .35, .25])
    foot = step(.55 - up + .18*p.soft((.13, .15)) + .06*p.soft(.03), 0, .60); col = mix(col, foot*.48, [.38, .33, .26]); hand = step(p.soft(.17) + .5*p.soft(.045) + .2*p.soft(.012), .8, 2.2)*np.exp(-((up - 1.45)/.75)**2); col = mix(col, hand*.46, [.45, .39, .30]); col = mix(col, c*.7, [.30, .26, .21])
    flake = step(p.soft(.05) + .45*p.soft(.012) + .2*p.soft(.004), 1.75, 1.95)*step(foot + wet, .2, .6); Z -= flake*.0022; col = mix(col, flake*.75, [.60, .57, .52]); write('Wall', small(work(Z - Z.min(), p.m, NO | dict(seed=8, tile='x', colour=[.80, .795, .775], paint=rgba(col), rough=.90, grime=.10, shade=.25, edge=.06, fade=.03, grain=.09)), 1024, 1024, 1, 0))


def boards():
    p = page(1024, 1024, 2.4, 2.4, 52); a = .15; j = (p.Y/a).astype(int); y = p.Y - j*a; r = np.random.default_rng(12); off = r.uniform(0, 2.4, 16); two = r.uniform(.8, 1.6, 16); q = (p.X + off[j]) % 2.4; first = q < two[j]; num = j*2 + first; dx = np.where(first, np.minimum(q, two[j] - q), np.minimum(q - two[j], 2.4 - q)); d = np.minimum(np.minimum(y, a - y), dx) - .0016
    g = p.soft((.0032, .35)); b = p.soft((.02, .5)); s = np.clip(p.soft((.0022, .15)) - 2., 0, 1); w = r.uniform(-1, 1, (3, 32)); Z = np.where(d > 0, .006*edge(d, .004) + w[0][num]*.0006 + g*.00035 + b*.0004 - s*.002, 0)
    nail = np.zeros(p.n)
    for k in range(16):
        for e in (0., two[k]):
            for sx in (.03, -.03):
                for ny in (.035, .115): xx = (e - off[k] + sx) % 2.4; ddx = abs(p.X - xx); ddx = np.minimum(ddx, 2.4 - ddx); nail = np.maximum(nail, np.clip(1.6 - np.hypot(ddx, p.Y - k*a - ny)/.0030, 0, 1))
    c = flat(p, [.445, .325, .225])*(1 + .16*w[1][num] + .07*g + .06*b)[..., None]*(1 + np.array([.04, 0, -.05])*w[2][num][..., None]); worn = step(p.soft((.16, .30)) + .4*p.soft((.004, .12)), .5, 2.0); c = mix(c, worn*.42, [.56, .47, .365]); stain = step(p.soft(.10) + .3*p.soft(.02), 1.5, 2.1); c = mix(c, stain*.38, [.19, .135, .10]); c = mix(c, np.clip(nail, 0, 1)*.8, [.13, .11, .10]); c = mix(c, s*.6, [.15, .10, .07]); c = mix(c, (d <= 0)*.9, [.085, .06, .045])
    write('Boards', small(work(Z - Z.min(), p.m, NO | dict(seed=4, tile='xy', colour=[.45, .33, .23], paint=rgba(c), rough=.60, grime=.5, shade=.9, edge=.22, fade=.04, grain=.03, streak=0)), 1024, 1024, 1, 1))


def lino():
    p = page(1024, 1024, 2.4, 2.4, 61); a = .4; i, j = (p.X/a).astype(int), (p.Y/a).astype(int); x, y = p.X - i*a, p.Y - j*a; d = np.minimum(np.minimum(x, a - x), np.minimum(y, a - y)) - .0018; num = j*6 + i; w = np.random.default_rng(3).uniform(-1, 1, (4, 36)); c0 = cracks(p, .012, .9)
    Z = np.where(d > 0, .0035*edge(d, .004) + (w[0][num]*(x - .2) + w[1][num]*(y - .2))*.004 + w[2][num]*.0004, 0) + p.soft(.02)*.0002 - c0*.002
    c = flat(p, [.66, .61, .495])*(1 + .055*w[3][num] + .03*p.soft(.004) + .03*p.soft(.2))[..., None]; c = mix(c, step(p.soft(.09) + .35*p.soft(.02), 1.0, 2.2)*.40, [.40, .33, .24]); c = mix(c, step(p.soft((.012, .10)), 1.7, 2.8)*.4, [.30, .26, .20]); edge_ = np.clip(1 - d/.03, 0, 1)*step(p.soft(.05), -.3, 1.2); c = mix(c, edge_*.35, [.36, .30, .22]); c = mix(c, np.maximum(c0, d <= 0)*.85, [.15, .125, .10])
    write('Lino', small(work(Z - Z.min(), p.m, NO | dict(seed=4, tile='xy', colour=[.66, .61, .5], paint=rgba(c), rough=.46, grime=.35, shade=.8, edge=.10, fade=.03, grain=.02, streak=0)), 1024, 1024, 1, 1))


# Sheets. Strips over the whole width, 2.8 m a repeat: height in pixels, metres. Pieces: width, height in pixels, metres.
STRIP = dict(stone=(276, .76), panel=(300, 1.0), soffit=(164, .45), white=(92, .25), wood=(92, .25), pale=(76, .20), tin=(88, .24), kerb=(110, .30), iron=(36, .10))
PIECE = dict(leaf=(228, 684, .8, 2.4), tarp=(500, 350, 4.0, 2.8), patch=(268, 228, 2.0, 1.7), soot=(230, 180, .9, .7), hatch=(230, 140, 1., .6), soil=(230, 74, 2.6, .8))
PSTRIP = dict(wall=(176, .70), old=(76, .20), pipe=(40, .10), rust=(96, .30), straw=(150, .45), plastic=(70, .2), cloth=(80, .20))
PPIECE = dict(gate=(1016, 570, 4.4, 2.6), board=(760, 324, 3.0, 1.3), tv=(248, 200, .75, .59), monitor=(240, 210, .48, .42), mattress=(400, 200, 1.9, .95), blanket=(300, 200, 1.4, .95), log=(130, 130, .27, .27), lid=(170, 170, 2.4, 2.4), keys=(200, 70, .45, .16), block=(200, 100, .40, .20))


def layout(strips, pieces, H):
    R, y = {}, 4
    for n, (h, m) in strips.items(): R[n] = (0, y, 1024, h, 2.8, m); y += h + 8
    todo = sorted(pieces.items(), key=lambda q: -q[1][1]); shelf = []
    for n, (w, h, mw, mh) in todo:
        for s in shelf:
            c = next((c for c in s['cols'] if c[1] >= w and s['y'] + s['h'] - c[2] >= h), None)
            if c: R[n] = (c[0], c[2], w, h, mw, mh); c[2] += h + 8; break
            if 1020 - s['x'] >= w: R[n] = (s['x'], s['y'], w, h, mw, mh); s['cols'].append([s['x'], w, s['y'] + h + 8]); s['x'] += w + 8; break
        else: R[n] = (4, y, w, h, mw, mh); shelf.append(dict(y=y, h=h, x=12 + w, cols=[[4, w, y + h + 8]])); y += h + 8
    print('sheet', y, 'of', H); assert y <= H + 4; return R


def rect(p, x0, x1, y0, y1): return np.minimum(np.minimum(p.X - x0, x1 - p.X), np.minimum(p.Y - y0, y1 - p.Y))
def rr(p, x, y, w, h, t, wob=0): c, s = np.cos(np.radians(t)), np.sin(np.radians(t)); a, b = (p.X - x)*c + (p.Y - y)*s, -(p.X - x)*s + (p.Y - y)*c; return np.minimum(w/2 - abs(a), h/2 - abs(b)), a/w + .5, b/h + .5


def draw(job):
    sheet, n, (x, y, w, h, mw, mh) = job; tile = w == 1024; seed = sum(map(ord, n)) + 7; p = page(w, h, mw, mh, seed); R = NO | dict(seed=seed, tile='x' if tile else '', apart=not tile, grain=.06); r = np.random.default_rng(seed); cl = lambda v: np.clip(v, 0, 1)
    if n == 'stone':
        # Dry field stone, four rough courses, deep dark joints. Rows meet at the top and bottom of the strip.
        Z, num, on = blocks(p, 4, .26, .52, .012, .020, .016); Z += on*(p.soft(.03)*.0028 + p.soft(.008)*.0012); c = tones(p, num, [.455, .425, .39], .20, .035); im = np.asarray(stone(p, c, on, [.20, .18, .155], .08))[..., :3]/255; im = mix(im, step(p.soft(.03) + .5*p.soft(.008), 1.3, 2.3)*.3, [.55, .53, .46]); R |= dict(colour=[.45, .42, .39], paint=rgba(im), rough=.9, grime=.6, shade=.95, edge=.22, fade=.05, grain=.14)
    elif n == 'panel':
        a = 2.8/24; i = (p.X/a).astype(int); q = p.X - i*a; d = np.minimum(q, a - q); v = r.uniform(-1, 1, (2, 24)); C = [.355, .215, .125]; Zg, c = grain(p, 1, C); Z = .007*edge(d - .0015, .008) + Zg*.45 + .0022*np.clip(1 - abs(q - a/2)/.004, 0, 1)*-1; c = c*(1 + .13*v[0][i])[..., None]; c = mix(c, step(p.soft((.35, .012)) - .3, 1., 2.6)*.35, [.52, .37, .24]); foot = step(.22 - (mh - p.Y) + .06*p.soft((.05, .08)), 0, .3); c = mix(c, foot*.5, [.20, .145, .10]); c = mix(c, step(p.soft((.05, .02)) + .3*p.soft(.006), 2.0, 2.6)*.6, [.58, .45, .31])
        R |= dict(colour=C, paint=rgba(c), rough=.52, grime=.75, shade=.95, edge=.25, fade=.05, grain=.02)
    elif n == 'soffit':
        k = np.minimum((p.Y/(mh/4)).astype(int), 3); d = np.minimum(p.Y - k*mh/4, (k + 1)*mh/4 - p.Y); C = [.50, .42, .315]; Zg, c = grain(p, 0, C); Z = .007*edge(d - .002, .006) + Zg*.7; c = c*(1 + np.array([-.10, .06, -.04, .09])[k])[..., None]; c = mix(c, step(p.soft((.05, .12)), 1.2, 2.2)*.4, [.27, .21, .155]); R |= dict(colour=C, paint=rgba(c), rough=.84, grime=.75, shade=.95, edge=.25, fade=.06)
    elif n == 'white':
        Zg, _ = grain(p, 0, [.4, .3, .2]); Z = Zg*.55 + .004; R |= dict(colour=[.80, .785, .735], rough=.58, chip=.16, gather=.12, under=[.44, .35, .25], grime=.4, shade=.6, edge=.12, fade=.09, run=.25, streak=.5, grain=.04)
    elif n == 'wood':
        C = [.285, .165, .095]; Z, c = grain(p, 0, C); c = mix(c, step(p.soft((.02, .14)), 1.1, 2.4)*.45, [.45, .30, .19]); R |= dict(colour=C, paint=rgba(c), rough=.55, grime=.4, shade=.6, edge=.32, fade=.09)
    elif n in ('pale', 'old'):
        C = [.545, .455, .335] if n == 'pale' else [.36, .295, .23]; Z, c = grain(p, 0, C, 1.3); Z *= 1.4
        for kx in r.uniform(.1, 2.7, 5): q = np.hypot((p.X - kx)/.016, (p.Y - r.uniform(.04, mh - .04))/.011); c = mix(c, cl(1.5 - q)*.7, np.array(C)*.35); Z += np.exp(-q*q/6)*np.sin(q*4)*.0008
        R |= dict(colour=C, paint=rgba(c), rough=.86, grime=.55, shade=.7, edge=.35, fade=.10)
    elif n == 'tin':
        Z = p.soft(.05)*.0009 - .003*(abs(p.X % .7 - .02) < .004) + .002*(abs(p.X % .7 - .02) < .018); R |= dict(colour=[.60, .605, .59], rough=.50, chip=.20, gather=.7, rust=.85, run=.55, grime=.3, shade=.5, edge=.2, fade=.08, grain=.03, metal=.0)
    elif n == 'kerb':
        Z = p.soft((.03, .08))*.0010 + p.soft(.006)*.0006 - np.clip(p.soft(.007) - 2.1, 0, 1)*.004 - cracks(p, .008, .9)*.003; C = [.56, .54, .50]; c = flat(p, C)*(1 + .05*p.soft(.2) + .02*p.soft(.006))[..., None]; c = mix(c, step(p.soft((.03, .06)), 1., 2.4)*.45, [.34, .31, .27]); R |= dict(colour=C, paint=rgba(c), rough=.9, grime=.3, shade=.5, edge=.15, fade=.05)
    elif n in ('iron', 'pipe'): Z = p.soft(.006)*.0004 + p.soft(.03)*.0006; R |= dict(colour=[.17, .17, .175] if n == 'iron' else [.36, .39, .40], rough=.5, chip=.18, rust=.8, grime=.3, edge=.4, fade=.12, shade=.4)
    elif n == 'leaf':                                                     # half a door, its other half is a mirror
        C = [.36, .212, .128]; Zg, c = grain(p, 1, C); Z = np.zeros(p.n) + .02 - .004*(p.X > mw - .003)
        for y0, y1 in ((.14, 1.22), (1.36, 2.14)): d = rect(p, .13, mw - .06, y0, y1); Z = np.where(d > 0, .024 - .020*step(d, .004, .022) + .017*step(d, .080, .118), Z)
        Z += Zg*.35; sun = step(p.soft((.25, .05)) + .2*p.soft((.1, .01)), .6, 2.2); c = mix(c, sun*.35, [.44, .29, .185]); kick = step(.30 - (mh - p.Y) + .10*p.soft((.05, .05)), 0, .35); c = mix(c, kick*.55, [.20, .15, .11]); scr = step(p.soft((.05, .0035)) + .6*p.soft(.05), 2.5, 3.1); c = mix(c, scr*.45, [.60, .46, .32]); R |= dict(colour=C, paint=rgba(c), rough=.50, grime=.35, shade=.55, edge=.34, fade=.07, chip=.05, gather=.3, under=[.52, .40, .27], grain=.02)
    elif n == 'tarp':                                                     # blue sheet, creased, with eyelets
        fold = lambda q, at, k: np.exp(-((q - at)/.012)**2)*k; Z = p.soft((.10, .22))*.006 + p.soft((.03, .05))*.0018 + sum(fold(p.X, v, .004*(-1)**i) for i, v in enumerate((.8, 1.6, 2.4, 3.2))) + sum(fold(p.Y, v, .004) for v in (.7, 1.4, 2.1)); weave = .0002*np.sin(p.X*2*np.pi/.014)*np.sin(p.Y*2*np.pi/.014); C = [.135, .335, .52]; c = flat(p, C)*(1 + .10*p.soft(.25) + .05*p.soft((.03, .06)))[..., None]; c = mix(c, step(p.soft((.2, .3)), .3, 2.)*.35, [.40, .53, .62]); c = mix(c, step(p.soft((.06, .03)) + .3*p.soft(.01), 1.2, 2.4)*.45, [.27, .25, .21]); hem = np.minimum(np.minimum(p.X, mw - p.X), np.minimum(p.Y, mh - p.Y)); Z += .002*(hem < .05)
        ey = np.hypot((p.X + .25) % .5 - .25, np.minimum(p.Y, mh - p.Y) - .03); c = mix(c, cl(2.2 - ey/.012)*1., [.55, .55, .52]); c = mix(c, (ey < .010)*1., [.05, .05, .05]); R |= dict(colour=C, paint=rgba(c), rough=.42, grime=.35, shade=.6, edge=.2, fade=.03, grain=.01); Z += weave
    elif n == 'patch':                                                    # corrugated sheet, half eaten by rust
        q = (p.X % .076)/.076; Z = .010*np.sin(q*2*np.pi)*.5 + .006; rust = step(p.soft((.22, .10)) + .6*p.soft(.03) + .35*p.soft(.008), -.1, .7); C = [.56, .56, .54]; c = flat(p, C)*(1 + .05*p.soft((.2, .01)))[..., None]; c = mix(c, rust*.92, [.37, .185, .10]); c = mix(c, rust*step(p.soft(.01), .3, 1.5)*.6, [.22, .115, .07]); nail = np.hypot((p.X % .304) - .038, np.minimum(abs(p.Y - .12), abs(p.Y - mh + .12))); Z += .004*cl(1.5 - nail/.008); R |= dict(colour=C, paint=rgba(c), rough=.72, grime=.5, shade=.8, edge=.15, fade=.05)
    elif n == 'soot': Z, num, on = blocks(p, 9, 0, 0, .010, .006, .004, .225); c = tones(p, num, [.17, .125, .10], .2, .02); up = 1 - p.Y/mh; c = mix(c, step(up + .15*p.soft(.08), .1, .9)*.8, [.045, .04, .038]); c = mix(c, step(.15 - up + .04*p.soft(.03), 0, .2)*.6, [.33, .31, .29]); R |= dict(colour=[.12, .09, .08], paint=rgba(c), rough=.97, grime=.5, shade=.9, edge=.05)
    elif n == 'soil': Z = p.soft(.03)*.008 + p.soft(.010)*.004; C = [.235, .165, .115]; c = flat(p, C)*(1 + .12*p.soft(.03) + .10*p.soft(.01))[..., None]; R |= dict(colour=C, paint=rgba(c), rough=.97, grime=.5, shade=.8, edge=.05)
    elif n == 'hatch':                                                    # gable vent, slats
        d = rect(p, .07, mw - .07, .07, mh - .07); q = (p.Y % .05)/.05; Z = np.where(d > 0, .002 + .020*np.where(q < .85, q/.85, 0), .024); R |= dict(colour=[.72, .70, .65], rough=.6, chip=.2, under=[.42, .34, .25], grime=.8, shade=.95, edge=.2, fade=.08, run=.3)
    # ---- props
    elif n == 'wall':                                                     # rings of the water tank
        q = (p.Y % .10)/.10; Z = .012*np.sin(q*2*np.pi)*.5 + .008; seam = abs(p.X - .06) < .035; Z = np.where(seam, Z + .003, Z); riv = np.hypot(p.X - .06, (p.Y % .10) - .05); Z += .004*cl(1.5 - riv/.008); C = [.555, .565, .555]; rust = step(p.soft((.05, .20)) + .5*p.soft(.03) + 1.6*cl(1 - (mh - p.Y)/.10) + .8*cl(1 - p.Y/.05), 1.1, 1.9); c = flat(p, C)*(1 + .05*p.soft((.05, .12)) + .03*p.soft(.01))[..., None]; c = mix(c, step(p.soft((.18, .02)), .8, 2.2)*.35, [.38, .30, .235]); c = mix(c, rust*.85, [.36, .195, .115]); R |= dict(colour=C, paint=rgba(c), rough=.60, grime=.55, shade=.75, edge=.12, fade=.04)
    elif n == 'rust': Z = p.soft(.006)*.0008 + p.soft(.03)*.0012; C = [.355, .20, .13]; c = flat(p, C)*(1 + .12*p.soft(.03) + .10*p.soft(.006))[..., None]; c = mix(c, step(p.soft(.06) + .4*p.soft(.01), .8, 1.6)*.7, [.52, .51, .48]); R |= dict(colour=C, paint=rgba(c), rough=.86, grime=.4, edge=.2)
    elif n == 'straw':                                                    # pressed straw, long stems over each other, two strings
        Z = np.zeros(p.n); c = flat(p, [.44, .345, .18]); im = Image.new('I;16', (w*2, h*2)); col = Image.new('RGB', (w*2, h*2), (70, 52, 24)); dz, dc = ImageDraw.Draw(im), ImageDraw.Draw(col); px = w*2/mw
        for q in range(5200):
            L, t, ax, ay = r.uniform(.04, .16)*px, r.normal(0, .5), r.uniform(0, w*2), r.uniform(0, h*2); ddx, ddy = L*np.cos(t)/2, L*np.sin(t)/2; v = int(9000 + 56000*q/5200*r.uniform(.6, 1)); k = r.uniform(.62, 1.12)*(.62 + .38*q/5200); cc = tuple(int(255*np.clip(s*k, 0, 1)) for s in (np.array([.80, .665, .40]) if r.random() < .75 else np.array([.70, .56, .30])))
            for o in (-w*2, 0, w*2): dz.line((ax - ddx + o, ay - ddy, ax + ddx + o, ay + ddy), v, int(r.integers(3, 6))); dc.line((ax - ddx + o, ay - ddy, ax + ddx + o, ay + ddy), cc, int(r.integers(2, 5)))
        Z = gaussian_filter(np.asarray(im).astype('f8')/65535, .8, mode='wrap')*.014; c = np.asarray(col)/255.; R |= dict(colour=[.66, .54, .32], paint=rgba(c), rough=.95, grime=.6, shade=.95, edge=.06, fade=.08, grain=.05)
    elif n == 'plastic': Z = p.soft(.0035)*.0002 + p.soft(.05)*.0002; R |= dict(colour=[.125, .125, .13], rough=.6, chip=0, grime=.2, edge=.2, fade=.12, shade=.3, grain=.03)
    elif n == 'cloth': Z = .0003*np.sin(p.X*2*np.pi/.006)*np.sin(p.Y*2*np.pi/.006) + p.soft((.02, .08))*.0015; C = [.70, .66, .57]; c = flat(p, C)*(1 + .05*p.soft(.05))[..., None]; c = mix(c, step(p.soft((.03, .08)), .8, 2.2)*.4, [.50, .42, .30]); R |= dict(colour=C, paint=rgba(c), rough=.95, grime=.3, edge=.05)
    elif n == 'gate':
        # Four sections of five pressed panels, old white paint, one push-bar. Rust from the bottom rail.
        sy = p.Y % .65; j = (p.Y/.65).astype(int); cw = mw/5; i = (p.X/cw).astype(int); d = np.minimum(np.minimum(p.X - i*cw - .09, (i + 1)*cw - .09 - p.X), np.minimum(sy - .10, .55 - sy)); Z = .016 - .010*step(d, 0, .014) + .008*step(d, .045, .062) - .010*(np.minimum(sy, .65 - sy) < .006) + p.soft((.10, .20))*.0011
        v = r.uniform(-1, 1, (4, 5)); wd = r.uniform(-1, 1, (4, 5)); Z += np.exp(-(((p.X - 1.5)/.22)**2 + ((p.Y - 2.22)/.16)**2))*-.016 + np.exp(-(((p.X - 3.3)/.15)**2 + ((p.Y - 2.35)/.10)**2))*-.010; c = flat(p, [.80, .785, .735])*(1 + .022*v[j, i] + .02*p.soft(.4))[..., None]; c = mix(c, step(p.soft((.35, .035)), .6, 2.4)*.26, [.55, .47, .36]); low = step(.42 - (mh - p.Y) + .13*p.soft((.05, .10)), 0, .5); c = mix(c, low*.60, [.43, .33, .245]); seam = cl(1 - np.minimum(sy, .65 - sy)/.010); c = mix(c, seam*.55, [.18, .16, .14])
        rs = step(p.soft((.03, .05)) + .5*p.soft(.01) + 2.2*cl(1 - (mh - p.Y)/.10) + .7*seam, 2.2, 2.9); tr = gaussian_filter(rs, (40, 2)); c = mix(c, cl(tr*2)*.35, [.48, .32, .20]); c = mix(c, rs*.9, [.35, .185, .10]); R |= dict(colour=[.80, .785, .735], paint=rgba(c), rough=.52, grime=.55, shade=.85, edge=.10, fade=.03, grain=.03)
    elif n == 'board':
        # The jobs on the office wall: street plans, blurred photos, a floor plan, red string. No readable words.
        Z = p.soft(.004)*.0006 + p.soft(.02)*.0003; C = [.60, .455, .30]; c = flat(p, C)*(1 + .07*p.soft(.004) + .05*p.soft(.12))[..., None]; c = mix(c, step(p.soft(.10), 1.1, 2.2)*.3, [.42, .30, .19]); im = Image.fromarray((cl(c)*255).astype('u1')); lay = np.zeros(p.n); k = w*2/mw; pins = []
        def paper(kind, cx, cy, pw, ph, t, tone):
            nonlocal im, lay
            W_, H_ = int(pw*k), int(ph*k); q = Image.new('RGB', (W_, H_), tone); D = ImageDraw.Draw(q); ln = tuple(int(v*.42) for v in tone)
            if kind == 'map':
                D.rectangle((0, 0, W_, H_), fill=(196, 190, 160)); xs, ys = np.cumsum(r.uniform(.10, .24, 8))*W_, np.cumsum(r.uniform(.12, .26, 8))*H_
                for a in xs: D.line((a, 0, a + W_*.06, H_), (236, 230, 208), 7)
                for a in ys: D.line((0, a, W_, a - H_*.05), (236, 230, 208), 7)
                D.line((0, H_*.75, W_*.4, H_*.6, W_, H_*.7), (120, 150, 165), 16); D.ellipse((W_*.55, H_*.22, W_*.72, H_*.22 + W_*.17), outline=(176, 34, 26), width=6)
                for a in (.33, .66): D.line((W_*a, 0, W_*a, H_), (168, 162, 134), 2)
            elif kind == 'plan':
                D.rectangle((W_*.1, H_*.12, W_*.9, H_*.88), outline=ln, width=5); D.line((W_*.45, H_*.12, W_*.45, H_*.6), ln, 4); D.line((W_*.45, H_*.6, W_*.9, H_*.6), ln, 4); D.line((W_*.1, H_*.5, W_*.3, H_*.5), ln, 4); D.line((W_*.2, H_*.95, W_*.28, H_*.7, W_*.36, H_*.4, W_*.62, H_*.4), (176, 34, 26), 6); D.line((W_*.57, H_*.34, W_*.69, H_*.46), (176, 34, 26), 6); D.line((W_*.57, H_*.46, W_*.69, H_*.34), (176, 34, 26), 6)
            elif kind == 'photo':
                D.rectangle((0, 0, W_, H_), fill=(222, 217, 200)); b = (W_*.07, H_*.07, W_*.93, H_*.84); g0 = r.integers(70, 120); D.rectangle(b, fill=(g0 + 60, g0 + 62, g0 + 60)); D.rectangle((b[0], H_*.55, b[2], b[3]), fill=(g0 - 10, g0 - 12, g0 - 14)); m = r.integers(0, 3)
                if m == 0: D.rectangle((W_*.2, H_*.2, W_*.55, H_*.6), fill=(g0 - 30,)*3); [D.rectangle((W_*(.24 + .1*a), H_*(.26 + .12*b_), W_*(.29 + .1*a), H_*(.32 + .12*b_)), fill=(g0 + 90, g0 + 84, g0 + 50)) for a in range(3) for b_ in range(2)]
                elif m == 1: D.rounded_rectangle((W_*.18, H_*.48, W_*.82, H_*.68), 14, fill=(34, 36, 40)); D.polygon([(W_*.3, H_*.48), (W_*.38, H_*.34), (W_*.64, H_*.34), (W_*.74, H_*.48)], fill=(48, 52, 58)); [D.ellipse((W_*a - 13, H_*.68 - 13, W_*a + 13, H_*.68 + 13), fill=(14, 14, 15)) for a in (.32, .69)]
                else: D.rectangle((W_*.3, H_*.3, W_*.7, H_*.72), fill=(g0 - 34, g0 - 30, g0 - 26)); D.ellipse((W_*.42, H_*.42, W_*.58, H_*.42 + W_*.16), outline=(g0 + 60,)*3, width=5)
                q = q  # square prints
            else:
                for a in range(int(H_/17)): D.line((W_*.12, 14 + a*17, W_*(.12 + r.uniform(.35, .76)), 14 + a*17), ln, 2)
            mask = Image.new('L', (W_, H_), 255); q, mask = [v.rotate(t, expand=True, resample=Image.BICUBIC) for v in (q, mask)]; at = (int(cx*k - q.width/2), int(cy*k - q.height/2)); sh = Image.new('L', im.size); sh.paste(mask, at); lay = np.maximum(lay, 0) + (np.asarray(sh) > 128)*.0016; im.paste(q, at, mask); pins.append((cx, cy - ph*.40))
        paper('map', 1.55, .60, .84, .62, -2, (0, 0, 0)); paper('plan', .62, .42, .46, .36, 4, (214, 206, 180))
        for kind, cx, cy, pw, ph, t, tone in (('photo', .22, .30, .24, .22, 7, 0), ('photo', .30, .88, .25, .23, -6, 0), ('text', .66, .92, .22, .30, 3, (222, 214, 190)), ('photo', .95, .90, .24, .22, 5, 0), ('photo', 1.02, .28, .23, .21, -7, 0), ('photo', 2.14, .30, .25, .23, 5, 0), ('text', 2.45, .36, .21, .29, -4, (208, 198, 160)), ('photo', 2.76, .30, .23, .21, 3, 0), ('photo', 2.18, .84, .24, .22, -5, 0), ('plan', 2.62, .88, .40, .34, 3, (190, 202, 206)), ('text', 1.45, 1.10, .20, .16, -8, (226, 206, 120))): paper(kind, cx, cy, pw, ph, t, tone or (0, 0, 0))
        D = ImageDraw.Draw(im)
        hub = (1.55 + .84*.135, .60 - .62*.10)
        for a in (0, 2, 4, 5, 6, 7, 9, 10): (x0, y0), (x1, y1) = (pins[a + (a > 0)] if a else pins[1]), hub; [D.line((x0*k, y0*k, (x0 + x1)/2*k, ((y0 + y1)/2 + .02)*k, x1*k, y1*k), (150, 26, 20), 4)]
        for a, b in (pins + [hub]): D.ellipse((a*k - 7, b*k - 7, a*k + 7, b*k + 7), fill=(186, 32, 24))
        Z += gaussian_filter(lay, 1.0); c = np.asarray(im)/255.; c = mix(c, step(p.soft((.08, .14)), 1., 2.6)*.25, [.42, .32, .20]); fr = np.minimum(np.minimum(p.X, mw - p.X), np.minimum(p.Y, mh - p.Y)); Z = np.where(fr < .045, .016 + p.soft((.003, .2))*.0004, Z); c = np.where((fr < .045)[..., None], np.array([.33, .20, .12])*(1 + .08*p.soft((.003, .2)))[..., None], c); R |= dict(colour=C, paint=rgba(c), rough=.88, grime=.4, shade=.7, edge=.08, fade=.02, grain=.02)
    elif n in ('tv', 'monitor'):
        tv = n == 'tv'; sc = (.06, .53, .06, .50) if tv else (.045, mw - .045, .04, .345); d = rect(p, *sc); cx, cy = (sc[0] + sc[1])/2, (sc[2] + sc[3])/2; ro = d - .03 + np.hypot(np.minimum(d, 0), 0); Z = np.where(d > 0, .004 + .012*step(d, 0, .05), .020 - .012*cl(1 - abs(d)/.02)*0) + p.soft(.004)*.0001; C = [.16, .13, .105] if tv else [.50, .48, .42]; c = flat(p, C); c = np.where((d > 0)[..., None], np.array([.42, .60, .565])*(1 + .05*np.sin(p.Y*2*np.pi/.012))[..., None], c)
        if tv:
            c = np.where((rect(p, .0, mw, .0, mh) < .02)[..., None], np.array([.30, .19, .115]), c); [None for _ in ()]
            for ky in (.10, .22): q = np.hypot(p.X - .64, p.Y - ky); Z = np.where(q < .036, .034, Z); c = np.where((q < .036)[..., None], np.array([.42, .41, .38]), c); c = np.where(((q < .034) & (abs(p.X - .64) < .004) & (p.Y < ky))[..., None], .08, c)
            g = (p.X > .59) & (p.X < .69) & (p.Y > .31) & (p.Y < .50) & ((p.Y % .014) < .006); Z = np.where(g, .008, Z); c = np.where(g[..., None], .03, c)
        else: q = (abs(p.X - mw + .07) < .012) & (abs(p.Y - .383) < .008); c = np.where(q[..., None], np.array([.20, .50, .24]), c); g = (p.X > .06) & (p.X < .2) & (p.Y > .37) & ((p.X % .012) < .005) & (p.Y < .40); Z = np.where(g, .010, Z)
        dust = step(p.soft(.05), .4, 2.2)*.10; c = mix(c, dust, [.45, .42, .37]); R |= dict(colour=C, paint=rgba(c), rough=.45, grime=.35, shade=.6, edge=.1, fade=.03, grain=.01); glass = d > .004
    elif n == 'mattress':
        q = np.maximum(abs(np.sin(p.X*np.pi/.19)), abs(np.sin(p.Y*np.pi/.19))); btn = np.hypot((p.X + .095) % .19 - .095, (p.Y + .095) % .19 - .095); Z = .012*edge(btn, .09) + p.soft(.03)*.0008; C = [.70, .665, .575]; c = flat(p, C); st = ((p.X % .06) < .012); c = np.where(st[..., None], np.array([.50, .53, .56]), c)*(1 + .04*p.soft(.02))[..., None]; c = mix(c, step(p.soft(.12) + .3*p.soft(.03), .8, 1.6)*.42, [.52, .42, .27]); R |= dict(colour=C, paint=rgba(c), rough=.95, grime=.45, shade=.7, edge=.05, fade=.04)
    elif n == 'blanket':
        Z = p.soft((.03, .14))*.006 + p.soft((.09, .05))*.005 + .0004*np.sin(p.X*2*np.pi/.008)*np.sin(p.Y*2*np.pi/.008); C = [.315, .365, .285]; c = flat(p, C)*(1 + .05*p.soft(.004) + .06*p.soft(.1))[..., None]; band = (abs(p.X - 1.20) < .03) | (abs(p.X - 1.10) < .015); c = np.where(band[..., None], np.array([.62, .56, .42]), c); R |= dict(colour=C, paint=rgba(c), rough=.97, grime=.55, shade=.8, edge=.08, fade=.05)
    elif n == 'log': q = np.hypot(p.X - mw/2, p.Y - mh/2)*(1 + .03*np.sin(3*np.arctan2(p.Y - mh/2, p.X - mw/2))); Z = np.where(q < .115, .012 + .0006*np.sin(q*2*np.pi/.011), .014) + p.soft(.003)*.0003; ang = np.arctan2(p.Y - mh/2, p.X - mw/2); ck = (abs(np.sin(ang*1.5 + .4)) < .05*(q/.115)) & (q < .108); Z -= ck*.006; c = flat(p, [.66, .52, .35])*(1 + .10*np.sin(q*2*np.pi/.011) - q*1.5)[..., None]; c = np.where((q >= .115)[..., None], np.array([.25, .19, .14]), c); c = np.where(ck[..., None], np.array([.17, .12, .08]), c); R |= dict(colour=[.6, .47, .32], paint=rgba(c), rough=.92, grime=.45, edge=.1)
    elif n == 'lid': q = np.hypot(p.X - mw/2, p.Y - mh/2); ang = np.arctan2(p.Y - mh/2, p.X - mw/2); s = abs(((ang/(2*np.pi)*12) % 1) - .5); Z = p.soft(.05)*.0015 + .010*cl(1 - (.5 - s)*q*2*np.pi/12/.03); C = [.40, .25, .175]; c = flat(p, C)*(1 + .10*p.soft(.08) + .06*p.soft(.015))[..., None]; c = mix(c, step(p.soft(.18) + .5*p.soft(.03), .5, 1.4)*.6, [.52, .51, .48]); R |= dict(colour=C, paint=rgba(c), rough=.82, grime=.5, edge=.15)
    elif n == 'keys': gx, gy = p.X % .030, p.Y % .032; d = np.minimum(np.minimum(gx, .030 - gx), np.minimum(gy, .032 - gy)); on = rect(p, .015, mw - .015, .016, mh - .016) > 0; Z = np.where(on, .008*edge(d - .002, .004), .004); c = flat(p, [.47, .455, .40]); c = np.where(on[..., None] & (d > .002)[..., None], np.array([.58, .56, .50]), c); c = np.where((on & (d <= .002))[..., None], .10, c); R |= dict(colour=[.5, .48, .43], paint=rgba(c), rough=.55, grime=.6, edge=.1)
    elif n == 'block': d = rect(p, 0, mw, 0, mh); Z = .006*edge(d, .008) + p.soft(.004)*.0009 - cl(p.soft(.006) - 1.6)*.004; C = [.53, .52, .49]; c = flat(p, C)*(1 + .05*p.soft(.004) + .06*p.soft(.06))[..., None]; c = mix(c, step(p.soft((.03, .06)), .8, 2.)*.4, [.34, .31, .27]); R |= dict(colour=C, paint=rgba(c), rough=.93, grime=.5, edge=.2)
    else: raise KeyError(n)
    m = work(Z - Z.min(), p.m, R)
    if n in ('tv', 'monitor'): m[2][..., 1] = np.where(glass, .12, m[2][..., 1])
    return n, small(m, w, h, tile, False)


def sheet(name, strips, pieces, H, pool):
    R = layout(strips, pieces, H); A = [np.ones((H, 1024, 3))*c for c in ((.3, .28, .25), (.5, .5, 1), (1, .8, 0))]
    for n, maps in pool.map(draw, [(name, n, r) for n, r in R.items()]):
        x, y, w, h = R[n][:4]; y0, y1, x0, x1 = max(y - 4, 0), min(y + h + 4, H), max(x - 4, 0), min(x + w + 4, 1024)
        for a, v in zip(A, maps): a[y0:y1, x0:x1] = v[np.clip(np.arange(y0, y1) - y, 0, h - 1)][:, np.clip(np.arange(x0, x1) - x, 0, w - 1)]
    f = HERE/'regions.json'; J = json.loads(f.read_text()) if f.exists() else {}; J[name] = R; f.write_text(json.dumps(J)); write(name, A)


if __name__ == '__main__':
    TILES = dict(Brick=brick, Roof=roof, Wall=wall, Boards=boards, Lino=lino); want = sys.argv[1:] or [*TILES, 'Parts', 'Props']
    with ProcessPoolExecutor(6) as pool:
        todo = [pool.submit(f) for n, f in TILES.items() if n in want]
        if 'Parts' in want: sheet('Parts', STRIP, PIECE, 2048, pool)
        if 'Props' in want: sheet('Props', PSTRIP, PPIECE, 2048, pool)
        for t in todo: t.result()

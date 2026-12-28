"""Works many height maps and packs them into one sheet with regions.json. Used by the sheet.py of a piece:

    from packsheet import pack, plate, fit
    pack(HERE, 'LiftProps', (1024, 2048), {'door': ((170, 743), dict(colour=...))}, fixed={'zero': (x, y)})

An entry is (width, height) in pixels, placed on its own, or (x, y, width, height). The recipe is the one of surface.py; "flat": True
skips the height map and paints a plain or given picture. A strip with "tile" starting by x must be as wide as the sheet.
"""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from surface import read, work
S, PAD = 3, 4


def plate(w, h, bg): im = Image.new('RGBA', (w*S, h*S), (*bg, 255)); return im, ImageDraw.Draw(im)


def fit(d, font, box, text, fill, middle=False):
    """One line of text that fills the box, sizes in sheet pixels."""
    x0, y0, x1, y1 = [v*S for v in box]; f = lambda k: ImageFont.truetype(str(font), k); q = lambda k: d.textbbox((0, 0), text, font=f(k)); k = 6
    while q(k + 1)[2] - q(k + 1)[0] < x1 - x0 and q(k + 1)[3] - q(k + 1)[1] < y1 - y0: k += 1
    b = q(k); d.text(((x0 + x1 - b[0] - b[2])/2 if middle else x0 - b[0], (y0 + y1 - b[1] - b[3])/2), text, font=f(k), fill=(*fill, 255))


def place(items, W, H):
    R = {n: v[0] for n, v in items.items() if len(v[0]) == 4}; free = [(max((r[1] + r[3] + 2*PAD for r in R.values()), default=0))]
    todo = sorted(((n, *v[0]) for n, v in items.items() if len(v[0]) == 2), key=lambda q: -q[2]); shelves = []     # shelves with columns
    top = free[0]
    for n, w, h in todo:
        for s in shelves:                                   # below something shorter in the same shelf
            c = next((c for c in s['cols'] if c[1] >= w and s['y'] + s['h'] - c[2] >= h), None)
            if c: R[n] = (c[0], c[2], w, h); c[2] += h + 2*PAD; break
            if W - s['x'] >= w and s['h'] >= h: R[n] = (s['x'], s['y'], w, h); s['cols'].append([s['x'], w, s['y'] + h + 2*PAD]); s['x'] += w + 2*PAD; break
        else: R[n] = (0, top, w, h); shelves.append(dict(y=top, h=h, x=w + 2*PAD, cols=[[0, w, top + h + 2*PAD]])); top += h + 2*PAD
    assert top - 2*PAD <= H, f'the sheet needs {top - 2*PAD} of {H}'; print('SHEET used', top - 2*PAD, 'of', H); return R


def one(job):
    folder, name, size, recipe = job
    w, h = size; recipe = dict(recipe)
    if recipe.pop('flat', False):
        c = recipe['paint'].convert('RGB').resize((w, h), Image.LANCZOS) if 'paint' in recipe else None
        c = np.asarray(c)/255 if c else np.ones((h, w, 3))*recipe['colour']
        return [c, np.ones((h, w, 3))*(.5, .5, 1), np.ones((h, w, 3))*(1, recipe.get('rough', .5), recipe.get('metal', 0))]
    if 'colour' not in recipe and hasattr(recipe.get('paint'), 'convert'): recipe['colour'] = list(np.asarray(recipe['paint'].convert('RGB')).mean((0, 1))/255)      # a label brings its own colour
    H, m = read(folder/f'maps/{name}.png'); k = max(1, H.shape[1]/(w*2.2))                       # twice the final size is enough
    if k > 1: H, m = np.asarray(Image.fromarray(H.astype('f4')).resize((round(H.shape[1]/k), round(H.shape[0]/k)), Image.BOX)).astype('f8'), m*k
    maps = work(H, m, recipe); out = []; wrap = recipe.get('tile', 'x').startswith('x')
    for i, v in enumerate(maps):
        if wrap: v = np.pad(v, ((0, 0), (v.shape[1]//4,)*2, (0, 0)), 'wrap')       # scale a tile together with its neighbours
        v = np.dstack([np.asarray(Image.fromarray(v[..., k].astype('f4')).resize((w + w//4*2 if wrap else w, h), Image.LANCZOS)) for k in range(3)])
        if wrap: v = v[:, w//4:w//4 + w]
        if i == 1: n = v*2 - 1; v = n/np.linalg.norm(n, axis=2, keepdims=True)*.5 + .5
        out.append(np.clip(v, 0, 1))
    return out


def pack(folder, family, size, items):
    folder, (W, H) = Path(folder), size; R = place(items, W, H); A = [np.ones((H, W, 3))*c for c in ((.2, .2, .2), (.5, .5, 1), (1, .6, 0))]
    with ProcessPoolExecutor(6) as pool: done = list(pool.map(one, [(folder, n, R[n][2:], items[n][1]) for n in items]))      # call pack under if __name__ == '__main__'
    for n, maps in zip(items, done):
        x, y, w, h = R[n]; y0, y1, x0, x1 = max(y - PAD, 0), min(y + h + PAD, H), max(x - PAD, 0), min(x + w + PAD, W)   # borders carried outwards
        for a, v in zip(A, maps): a[y0:y1, x0:x1] = v[np.clip(np.arange(y0, y1) - y, 0, h - 1)][:, np.clip(np.arange(x0, x1) - x, 0, w - 1)]
    for t, a in zip(('BaseColor', 'Normal', 'ORM'), A): Image.fromarray((a*255 + .5).astype('u1')).save(folder/f'T_{family}_{t}.png', optimize=True)
    (folder/'regions.json').write_text(json.dumps(R)); return R

"""PRYORS finish on the level parts of the R-38. python parts.py [folder]
One sheet on the Skin map, and the mask of what takes paint on the map of the look. The sheets of the gun are not touched.
The long barrel covers the name printed on the gun, so the whole name goes again on its lower block, both sides."""
import sys, json, numpy as np, cv2
from pathlib import Path
from PIL import Image, ImageFilter
R = Path(__file__).resolve().parents[6]; H = Path(__file__).resolve().parent; L = H.parents[1] / 'Levels'; O = Path(sys.argv[1]) if len(sys.argv) > 1 else H
sys.path[:0] = [str(R / '.agents/skills/pryors-weapons/scripts')]
import skin_uv
src = (R / 'output/weapon-skins/pryors-bundle/extend.py').read_text(encoding='utf-8')
ns = {'np': np, 'Image': Image, 'ROOT': R, 'cv': cv2}; exec(src[src.index('def sample('):src.index('def extend(')], ns)   # the approved recipe, read as it is
recipe = json.loads((R / 'output/weapon-skins/pryors-bundle/R38/recipe.json').read_text())
p = json.load(open(L / 'skin.json')); pos, side, group = skin_uv.places(p); on = side >= 0; q = pos[on] * 100; s = side[on]; g = group[on]; names = list(skin_uv.SIDES); parts = list(p['box'])
box = np.array(list(p['box'].values())) * 100; lo, hi = box[g, 0], box[g, 1]; half = (hi[:, 1] - lo[:, 1]) / 2; edge = half - np.abs(q[:, 1] - (hi[:, 1] + lo[:, 1]) / 2)
I = lambda n: s == names.index(n); P = lambda n: g == parts.index(n)
# the picture turns over the edges: the top and the bottom go on from the side they touch
x, y = q[:, 0].copy(), q[:, 1]; z = q[:, 2].copy(); left = np.where(I('left'), True, np.where(I('right'), False, y < 0))
z[I('top')] += edge[I('top')]; z[I('bottom')] -= edge[I('bottom')]
for n, k in (('front', 1), ('back', -1)): x[I(n)] += k * edge[I(n)]
ART = {k: np.asarray(Image.open(R / f'output/car-skins-study/mulligan-skins/fontes/side-{k}.png').convert('RGB')) for k in ('left', 'right')}
def art(k, u, v): return ns['sample'](ART[k], np.clip(u / 1500, 0, 1), np.clip(v / 500, 0, 1))   # places counted on a picture 1500 x 500
INK = np.array([22, 19, 17.])
def runs(x, down, seed, origins, spread, depth, long, count=6):
    """ink over the edge down=0 and its runs, in centimetres, as on the body"""
    r = np.random.default_rng(seed); near = np.zeros(len(x))
    for o in origins: near = np.maximum(near, np.clip((spread * 1.25 - np.abs(x - o)) * 6, 0, 1))
    line = depth + .12 * np.sin(x * 2.3 + seed) + .07 * np.sin(x * 5.1); k = np.clip((line - down) * 16 + .5, 0, 1) * near
    for o in origins:
        for j in range(count):
            c = o + r.uniform(-spread, spread); w = r.uniform(.035, .13); e = depth + r.uniform(.3, 1) * long; dx = x - c + .02 * np.sin(3 * down + j)
            k = np.maximum(k, np.clip((w - np.hypot(dx, np.maximum(down - e, 0))) * 30 + .5, 0, 1)); k = np.maximum(k, np.clip((w * 1.2 - np.hypot(dx, down - e)) * 28 + .5, 0, 1))
    return k
# barrel and weight: one wall. The breach opens where they meet the frame and closes on clean plaster towards the muzzle
long = P('barrel') | P('weight'); coat = np.zeros((len(q), 3)); ink = np.zeros(len(q)); S = 58
u = (x - 11.75) * S
for m, k in ((left, 'left'), (~left, 'right')):
    m = m & long
    coat[m] = art('left', 118 + u[m], 330 - (z[m] - 4) * S) if k == 'left' else art('right', 1296 - u[m], 400 - (z[m] - 4) * S)
    ink[m] = runs(x[m], 8.75 - z[m], 41 if k == 'left' else 57, (16.6, 21.3, 25.) if k == 'left' else (15.8, 19.9, 24.4), .62, .5, 2.6)
rib = P('weight') | (long & (q[:, 2] > 8.3)); ink[rib] = 0        # the sighting rib and the short weight stay pale, the ink starts under the rib
# sight: plaster cracked on its wall, ink from its upper edge
m = P('optic')
for k in ('left', 'right'):
    a = m & (left if k == 'left' else ~left); coat[a] = art(k, (300 if k == 'left' else 1130) + (x[a] - 4.7) * 46 * (1 if k == 'left' else -1), 300 - (z[a] - 8.4) * 46); ink[a] = runs(x[a], 11.7 - z[a], 23, (9.3,), .4, .35, 1.3, 5)
m = P('catch'); coat[m] = ns['paint'](np.stack([x, np.where(left, -1, 1), z], 1)[m].astype('f4'), recipe)[0]
coat *= .95; coat += (INK - coat) * ink[:, None]
logo = np.asarray(Image.open(R / 'Assets/Interface/Brand/LogoDark.png').convert('RGBA')); LX, LZ, LW = 20.4, 4.98, 4.35
for k, sign in (('left', 1), ('right', -1)):
    m = P('barrel') & I(k) & (q[:, 2] < 6.1); a = .5 + sign * (q[m, 0] - LX) / LW; b = .5 + (LZ - q[m, 2]) / (LW * logo.shape[0] / logo.shape[1])
    clean = np.clip((.80 - ((a - .5) ** 4 + (b - .5) ** 4) ** .25) * 3.2, 0, 1)[:, None] * .9; c = coat[m]; c += (np.array([215, 209, 198.]) - c) * clean
    ok = (a > 0) & (a < 1) & (b > 0) & (b < 1); k4 = ns['sample'](logo[..., :3], np.clip(a, 0, 1), np.clip(b, 0, 1)); al = ns['sample'](np.repeat(logo[..., 3:], 3, 2), np.clip(a, 0, 1), np.clip(b, 0, 1))[:, :1] / 255 * ok[:, None]
    coat[m] = c + (k4 - c) * al
sheet = np.full((1024, 1024, 4), 40.); sheet[..., 3] = 0; sheet[on, :3] = coat; sheet[on, 3] = 255
_, near = cv2.distanceTransformWithLabels((~on).astype('u1'), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)   # the far mips must not pull in the empty sheet
where = np.zeros(near.max() + 1, 'i8'); where[near[on]] = np.flatnonzero(on); sheet = sheet.reshape(-1, 4)[where[near]]
Image.fromarray(np.clip(sheet, 0, 255).astype('u1')[::-1]).save(O / 'T_R38_Parts_Skin.png')
# blued steel and aluminium take paint; bare steel, openings and the dot do not. The edges are painted too, worn through here and there
rng = np.random.default_rng(4)
def cloud(n, b):
    f = np.asarray(Image.fromarray((rng.random((n, n)) * 255).astype('u1')).resize((1024, 1024), 3).filter(ImageFilter.GaussianBlur(b)), 'f4'); return f.argsort(axis=None).argsort().reshape(f.shape) / f.size
f, e = cloud(340, .8), cloud(40, 4); m = np.zeros((1024, 1024)); m[:512] = 1; m[512:896, :512] = 1; m *= 1 - .55 * np.clip((f - .9975) * 900, 0, 1)
m[512:896, 896:] = 1 - .8 * np.clip((e[512:896, 896:] * .7 + f[512:896, 896:] * .3 - .74) * 9, 0, 1)
Image.fromarray((m * 255).astype('u1')).save(O / 'T_R38_Parts_SkinMask.png'); print('PAINTED', on.mean().round(2))

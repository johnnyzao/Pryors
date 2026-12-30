"""PRYORS finish on the G-200 level parts: the steel box and the vented jacket. python parts.py [out folder]
 one sheet on the Skin map, and the mask of what takes paint on the map of the look. The sheets of the gun are not touched."""
import sys, json, numpy as np, cv2
from pathlib import Path
from PIL import Image, ImageFilter
R = next(p for p in Path(__file__).resolve().parents if (p / '.agents').is_dir()); O = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent).resolve()
sys.path[:0] = [str(R / '.agents/skills/pryors-weapons/scripts')]
import skin_uv
src = (R / 'output/weapon-skins/pryors-bundle/extend.py').read_text(encoding='utf-8'); ns = dict(np=np, Image=Image, ROOT=R, cv=cv2)
exec(src[src.index('def sample('):src.index('def extend(')], ns)   # the approved wall and its sampling
p = json.load(open(R / 'Assets/Equipment/Weapons/G200/Levels/skin.json')); pos, side, group = skin_uv.places(p); on = side >= 0; q = pos[on] * 100; s = side[on]; g = group[on]
names = list(skin_uv.SIDES); parts = list(p['box']); I = lambda n: s == names.index(n); box = np.array(list(p['box'].values())) * 100
ART = {k: np.asarray(Image.open(R / f'output/car-skins-study/mulligan-skins/fontes/side-{k}.png').convert('RGB')) for k in ('left', 'right')}
art = lambda k, x, y: ns['sample'](ART[k], np.clip(x / 1500, 0, 1), np.clip(y / 500, 0, 1))   # places counted on a picture 1500 x 500
INK = np.array([22, 19, 17.]); ease = lambda a, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((a - lo) / (hi - lo), 0, 1))
def runs(x, down, seed, origins, spread, depth, long, count=6):
    r = np.random.default_rng(seed); line = depth + .22 * np.sin(x * 2.3 + seed) + .12 * np.sin(x * 5.1); near = np.min([abs(x - o) for o in origins], 0); k = np.clip((line - down) * 16 + .5, 0, 1) * np.clip((spread * 1.15 - near) * 9, 0, 1)
    for o in origins:
        for j in range(count):
            c = o + r.uniform(-spread, spread); w = r.uniform(.05, .2); e = depth + r.uniform(.5, 1) * long; dx = x - c + .03 * np.sin(2.1 * down + j)
            k = np.maximum(k, np.clip((w - np.hypot(dx, np.maximum(down - e, 0))) * 24 + .5, 0, 1)); k = np.maximum(k, np.clip((w * 1.12 - np.hypot(dx, down - e)) * 22 + .5, 0, 1))
    return k
coat = np.full((len(q), 3), 40.); cover = np.zeros(len(q))

# The box. The left side is the wall of the receiver coming down, the right side its long crack. The drawing is
# folded round the corners: d counts from the left side over the front, the back and the bottom to the right side.
B = g == parts.index('box'); lo, hi = box[parts.index('box')]
x, y, z = q[B].T; f = {n: I(n)[B] for n in names}; lid = z > 4.41
# where one face hands over to the next, half way round each corner (build.py): counted from there, the drawing folds without a jump
X0, X1, W = np.where(lid, 14.295, 14.566), np.where(lid, 33.455, 33.234), np.where(lid, 5.355, 5.084)
W = np.where(f['bottom'], 5.3, np.where(f['top'], 5.75, W)); d = np.maximum(y + W, 0); e = np.maximum(W - y, 0)
down = np.where(f['bottom'], 9.55 + np.minimum(d, e), -z)   # plain wall, one piece over the foot
round_ = np.where(f['back'], -d, np.where(f['front'], X1 - X0 + d, x - X0))
plain = art('right', np.where(f['right'], 1000 - (x - X0) * 20, 300 + round_ * 20), 190 + down * 12)
# left: the break of the receiver comes down behind the latch and turns over the rear edge. Every join lies where both are pale
u, v = 1412 - round_ * 21, np.where(f['top'], 190 - d * 21, 200 + (6.7 - z) * 21)
k = (f['left'] | f['back'] | f['front'] | f['top']) * (1 - ease(u, 1478, 1499)) * ease(u, 1010, 1080) * (1 - ease(v, 440, 492)) * np.where(f['top'], 1 - ease(d, 4.6, 6.), 1.)
c = plain * (1 - k[:, None]) + art('left', u, v) * k[:, None]
# right: the long crack of the receiver
u, v = 142 + (x - 21) * 20, 185 + (6.7 - z) * 15
k = f['right'] * ease(u, 2, 40) * (1 - ease(u, 230, 300)); c = c * (1 - k[:, None]) + art('right', u, v) * k[:, None]
# a second break on the lower front corner of the right side, over the three edges that meet there
along = np.where(f['front'], -e, X1 - x); drop = np.where(f['bottom'], -9.55 - e, z); reach = np.where(f['back'] | f['left'] | f['top'], 0., 1.)
u, v = 112 + along * 21, 205 + (-5.6 - drop) * 21
k = reach * ease(u, 4, 26) * (1 - ease(u, 330, 420)) * ease(v, 4, 36) * (1 - ease(v, 415, 470)); c = c * (1 - k[:, None]) + art('left', u, v) * k[:, None]
ink = np.where(f['right'], runs(x, 6.7 - z, 41, (15.9, 29.4), 1.1, .5, 6.6), 0) + np.where(f['left'], runs(x, 6.7 - z, 57, (30.6,), 1.1, .5, 7.2), 0) + np.where(f['front'], runs(y, 6.7 - z, 63, (-2.2, 3.2), 1.1, .5, 6.), 0)
c = c + (INK - c) * np.clip(ink, 0, 1)[:, None]
# shade where the pressed steel folds: under the lid, under each rib and at the foot
wall_ = ~(f['top'] | f['bottom']); sh = np.ones(len(x)); sh -= .34 * wall_ * np.exp(-np.maximum(0, 4.4 - z) / .35) * (z < 4.42)
ls = f['left'] | f['right']; inside = ls & (x > 15.7) & (x < 32.1)
for r in (-7.4, -4.7, -2., .7): t = r - .55 - z; sh -= .30 * inside * np.exp(-np.maximum(0, t) / .22) * (t > -.06); sh += .05 * inside * (abs(z - r - .4) < .14)
sh -= .16 * wall_ * ease(-z, 8.6, 9.9); coat[B] = c * .93 * sh[:, None]
bare = ls & (((x > 22.2) & (x < 25.6) & (z > -1.) & (z < 1.4)) | (np.hypot(x - 18.45, z - 7.12) < .5)); cover[B] = ~bare   # the button of the latch and the pin of the lever stay steel, the latch is steel already

# The jacket, unrolled: the wall breaks at the front sight and the ink runs from the top, both ways round
S = g == parts.index('shield'); x, y, z = q[S].T; z = z - 11.136; RAD = 2.22; f = {n: I(n)[S] for n in names}; tb = f['top'] | f['bottom']; lr = f['left'] | f['right']
yy = np.where(lr, np.where(f['left'], -1, 1) * np.sqrt(np.maximum(RAD ** 2 - z ** 2, 0)), y); zz = np.where(tb, np.where(f['top'], 1, -1) * np.sqrt(np.maximum(RAD ** 2 - y ** 2, 0)), z)
down = RAD * np.arccos(np.clip(zz / np.maximum(np.hypot(yy, zz), 1e-3), -1, 1))
c = art('left', 165 + (x - 59.6) * 52, 30 + down * 47)
k = runs(x, down, 71, (63.4, 66.2), .8, .5, 4.4); coat[S] = (c + (INK - c) * k[:, None]) * .93; cover[S] = 1

sheet = np.full((1024, 1024, 4), 40.); sheet[..., 3] = 0; sheet[on, :3] = coat; sheet[on, 3] = cover * 255
_, near = cv2.distanceTransformWithLabels((~on).astype('u1'), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)   # the far mips must not pull in the empty sheet
where = np.zeros(near.max() + 1, 'i8'); where[near[on]] = np.flatnonzero(on); sheet = sheet.reshape(-1, 4)[where[near]]
Image.fromarray(np.clip(sheet, 0, 255).astype('u1')[::-1]).save(O / 'T_G200_Parts_Skin.png')
# olive and parkerised steel take paint; bright steel, the latch button and the openings stay bare. The olive edges wear through here and there
rng = np.random.default_rng(4)
def cloud(n, b): a = np.asarray(Image.fromarray((rng.random((n, n)) * 255).astype('u1')).resize((1024, 1024), 3).filter(ImageFilter.GaussianBlur(b)), 'f4'); return a.argsort(axis=None).argsort().reshape(a.shape) / a.size
fine, soft = cloud(340, .8), cloud(40, 4); m = np.zeros((1024, 1024)); m[:, :704] = 1; m *= 1 - .55 * np.clip((fine - .9975) * 900, 0, 1)
m[:, 832:896] = 1 - .8 * np.clip((soft[:, 832:896] * .7 + fine[:, 832:896] * .3 - .74) * 9, 0, 1)
Image.fromarray((m * 255).astype('u1')).save(O / 'T_G200_Parts_SkinMask.png'); print('PAINTED', on.mean().round(2))

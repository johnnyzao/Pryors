"""Sheet of the G-200 level parts, 1024: olive paint, parkerised steel, bright steel, their worn edges and black.
python paint.py <this folder>. The layout is shared with build.py (PATCH, counted from the bottom)."""
import sys, numpy as np
from PIL import Image
out = sys.argv[1] + '/textures/T_G200_Parts_'; N = 1024; rng = np.random.default_rng(200)
def noise(scale):
    a = np.array(Image.fromarray(rng.random((max(2, N // scale),) * 2).astype('f4')).resize((N, N), Image.BICUBIC)); return (a - a.min()) / (a.max() - a.min())
soft, mid, fine = noise(120) * .6 + noise(36) * .4, noise(10), noise(2)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-6), 1 / 2.4) - .055)
base, orm, height = np.zeros((N, N, 3)), np.ones((N, N, 3)), np.zeros((N, N))
# x0, x1, y0, y1 from the top, linear colour, roughness, metal, grain
ROWS = [(0, 704, 384, 1024, (.066, .064, .040), .60, .0, .35), (0, 704, 0, 384, (.030, .031, .034), .52, .6, .2), (704, 832, 0, 1024, (.055, .057, .062), .42, .85, .12),
        (832, 896, 0, 1024, (.066, .064, .040), .55, .0, .1), (896, 960, 512, 1024, (.075, .077, .082), .40, .85, .05), (896, 960, 0, 512, (.12, .124, .132), .32, .9, .05), (960, 1024, 0, 1024, (.004, .004, .004), .95, 0, 0)]
for x0, x1, y0, y1, c, r, m, g in ROWS:
    s = (slice(y0, y1), slice(x0, x1)); w = (1 + .42 * (soft[s] - .5) + .16 * (mid[s] - .5) + .10 * (fine[s] - .5))[..., None]
    base[s] = np.array(c) * (w if g else 1); orm[s] = np.stack([np.ones_like(soft[s]), np.clip(r + bool(g) * (.20 * (soft[s] - .5) + .08 * (mid[s] - .5)), 0, 1), np.full_like(soft[s], m)], -1); height[s] = g * (.6 * fine[s] + .4 * mid[s])
def bare(mask, k, metal=.85):  # paint gone down to steel, amount k
    a = (np.clip(mask, 0, 1) * k)[..., None]; base[:] = base * (1 - a) + np.array((.17, .168, .165)) * a; orm[..., 1:] = orm[..., 1:] * (1 - a) + np.array((.38, metal)) * a
yy, xx = np.mgrid[:N, :N]
bare(np.where((xx >= 832) & (xx < 896), (mid * .55 + noise(5) * .45 - .52) * 9, 0), .85)  # olive edges wear in broken runs
for _ in range(120):  # small chips in the paint
    x, y = rng.integers(8, 690), rng.integers(392, 1012); k, q = rng.integers(1, 3), rng.integers(1, 5); s = (slice(y, y + k), slice(x, x + q)); base[s] = (.15, .148, .145); orm[s][..., 1:] = (.42, .8)
for _ in range(26):  # dry scratches, mostly along the box
    x, y, l, t = rng.integers(20, 560), rng.integers(400, 1000), rng.integers(20, 110), rng.normal(0, .18)
    for i in range(l):
        a, b = int(x + i), int(y + i * t)
        if a < 700 and 388 < b < 1020: base[b, a] = base[b, a] * .55 + np.array((.11, .108, .10)) * .45
gy, gx = np.gradient(height); n = np.dstack([-gx * .9, gy * .9, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
save = lambda a, k: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(out + k + '.png')
save(srgb(base), 'BaseColor'); save(orm, 'ORM'); save(n * .5 + .5, 'Normal'); print('PAINTED')

"""Sheet of the R-880 level parts, 1024: gunmetal, bright steel, aluminium, dark steel, their worn edges, black, the red dot and the shell.
python paint.py <weapon levels folder>. The layout is shared with build.py (PATCH)."""
import sys, numpy as np
from PIL import Image, ImageFilter
out = sys.argv[1] + '/textures/T_R880_Parts_'
N = 1024
rng = np.random.default_rng(880)
def noise(scale):
    a = Image.fromarray(rng.random((max(2, N // scale),) * 2).astype('f4')).resize((N, N), Image.BICUBIC)
    a = np.array(a); return (a - a.min()) / (a.max() - a.min())
soft, mid, fine = noise(90) * .6 + noise(30) * .4, noise(10), noise(2)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-6), 1 / 2.4) - .055)
base, orm, height = np.zeros((N, N, 3)), np.ones((N, N, 3)), np.zeros((N, N))
# x0, x1, y0, y1, linear colour, roughness, metal, grain
ROWS = [(0, 512, 256, 1024, (.088, .092, .099), .38, .9, .12), (0, 512, 0, 256, (.16, .165, .172), .34, .93, .1), (512, 1024, 512, 1024, (.085, .09, .10), .40, .85, .12), (512, 768, 0, 512, (.045, .047, .052), .36, .9, .1),
        (768, 832, 0, 512, (.20, .207, .22), .32, .92, .05), (832, 896, 0, 512, (.145, .152, .165), .34, .9, .05), (896, 960, 0, 512, (.12, .124, .132), .30, .9, .05),
        (960, 1024, 0, 256, (.004, .004, .004), .95, 0, 0), (960, 1024, 384, 512, (.85, .012, .01), .35, 0, 0), (960, 1024, 320, 384, (.115, .010, .008), .55, 0, 0), (960, 1024, 256, 320, (.42, .24, .085), .32, 1, 0)]
for x0, x1, y0, y1, c, r, m, g in ROWS:
    s = (slice(y0, y1), slice(x0, x1)); w = (1 + .28 * (soft[s] - .5) + .12 * (fine[s] - .5))[..., None]
    base[s] = np.array(c) * (w if g else 1); orm[s] = np.stack([np.ones_like(soft[s]), np.clip(r + bool(g) * (.18 * (soft[s] - .5) + .08 * (mid[s] - .5)), 0, 1), np.full_like(soft[s], m)], -1)
    height[s] = g * (.6 * fine[s] + .4 * mid[s])
# a few small chips, as on the approved gun, away from the borders
for _ in range(70):
    x, y = rng.integers(8, 760 if rng.random() < .5 else 500), rng.integers(8, 1016); k = rng.integers(1, 3)
    if x > 500 and x < 524 or y > 500 and y < 524: continue
    s = (slice(y, y + k), slice(x, x + k + rng.integers(0, 3))); base[s] = np.minimum(base[s] * 2.6, .3); orm[s][..., 1] = .45
gy, gx = np.gradient(height); n = np.dstack([-gx * .9, gy * .9, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
save = lambda a, k: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(out + k + '.png')
save(srgb(base), 'BaseColor'); save(orm, 'ORM'); save(n * .5 + .5, 'Normal'); print('PAINTED')

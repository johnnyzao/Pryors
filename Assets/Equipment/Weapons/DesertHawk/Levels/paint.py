"""Sheet of the Desert Hawk level parts, 1024: dark steel, brushed steel, their worn edges, black, lens and the red dot.
python paint.py <weapon levels folder>. The layout is shared with build.py (PATCH). The brushing runs across the sheet."""
import sys, numpy as np
from PIL import Image
out = sys.argv[1] + '/textures/T_DesertHawk_Parts_'
N = 1024
rng = np.random.default_rng(8)
def noise(across, up):
    a = Image.fromarray(rng.random((max(2, N // up), max(2, N // across))).astype('f4')).resize((N, N), Image.BICUBIC)
    a = np.array(a); return (a - a.min()) / (a.max() - a.min())
soft, brush, fine = noise(90, 90) * .6 + noise(30, 30) * .4, noise(170, 3) * .5 + noise(60, 2) * .5, noise(2, 2)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-6), 1 / 2.4) - .055)
base, orm, height = np.zeros((N, N, 3)), np.ones((N, N, 3)), np.zeros((N, N))
# x0, x1, y0, y1 from the top, linear colour, roughness, metal, brushing
ROWS = [(0, 1024, 512, 1024, (.072, .072, .076), .42, .9, .35), (0, 640, 0, 512, (.335, .35, .375), .28, 1, 1.), (640, 704, 0, 512, (.125, .127, .134), .34, .92, .15), (704, 768, 0, 512, (.46, .475, .50), .24, 1, .3),
        (768, 832, 256, 512, (.004, .004, .004), .95, 0, 0), (832, 896, 256, 512, (.10, .004, .004), .08, 0, 0), (896, 960, 256, 512, (.85, .012, .01), .35, 0, 0)]
for x0, x1, y0, y1, c, r, m, g in ROWS:
    s = (slice(y0, y1), slice(x0, x1)); w = (1 + g * .20 * (brush[s] - .5) + (g > 0) * .08 * (soft[s] - .5))[..., None]
    base[s] = np.array(c) * w; orm[s] = np.stack([np.ones_like(soft[s]), np.clip(r + (g > 0) * (.10 * (soft[s] - .5) + .10 * (brush[s] - .5) + .03 * (fine[s] - .5)), 0, 1), np.full_like(soft[s], m)], -1)
    height[s] = g * .5 * brush[s] + (g > 0) * .06 * fine[s]
gy, gx = np.gradient(height); n = np.dstack([-gx * .5, gy * .5, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
save = lambda a, k: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(out + k + '.png')
save(srgb(base), 'BaseColor'); save(orm, 'ORM'); save(n * .5 + .5, 'Normal'); print('PAINTED')

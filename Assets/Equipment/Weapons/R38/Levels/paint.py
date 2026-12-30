"""Sheet of the R-38 level parts, 1024: blued steel, black aluminium, bare steel, their worn edges, black and the red dot.
python paint.py. The layout is shared with build.py (PATCH)."""
from pathlib import Path
import numpy as np
from PIL import Image
OUT = Path(__file__).resolve().parent / 'textures'
N = 1024
rng = np.random.default_rng(38)
def noise(across, along=None):
    along = along or across
    a = Image.fromarray(rng.random((max(2, N // across), max(2, N // along))).astype('f4')).resize((N, N), Image.BICUBIC)
    a = np.array(a); return (a - a.min()) / (a.max() - a.min())
soft, mid, fine, streak = noise(110) * .6 + noise(36) * .4, noise(11), noise(2), noise(2, 200) * .6 + noise(4, 90) * .4
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-6), 1 / 2.4) - .055)
base, orm, height = np.zeros((N, N, 3)), np.ones((N, N, 3)), np.zeros((N, N))
# x0, x1, y0, y1 from the top, linear colour, roughness, metal, brushed, grain, wear
ROWS = [(0, 1024, 0, 512, (.058, .062, .078), .34, .92, 1, .10, .0), (0, 512, 512, 896, (.019, .019, .021), .52, .35, .25, .16, .0), (512, 896, 512, 896, (.112, .107, .10), .38, 1, 1, .10, .0),
        (896, 960, 512, 896, (.058, .062, .078), .33, .95, 0, .05, .62), (960, 1024, 512, 896, (.028, .028, .030), .46, .5, 0, .05, .3), (896, 960, 896, 1024, (.112, .107, .10), .32, 1, 0, .05, .5),
        (0, 128, 896, 1024, (.005, .005, .006), .9, 0, 0, 0, 0), (128, 192, 896, 1024, (.85, .012, .01), .35, 0, 0, 0, 0),
        (192, 896, 896, 1024, (.058, .062, .078), .34, .92, 1, .10, .0)]  # the plain tube: blued too, but no finish paints it
for x0, x1, y0, y1, c, r, m, b, g, wear in ROWS:
    s = (slice(y0, y1), slice(x0, x1)); on = bool(g)
    w = (1 + on * (.22 * (soft[s] - .5) + b * .42 * (streak[s] - .5) + .08 * (fine[s] - .5)))[..., None]
    q = (wear * np.clip((mid[s] * .55 + soft[s] * .45 - .34) / .22, 0, 1))[..., None]
    base[s] = np.array(c) * w * (1 - q) + np.array((.30, .295, .285)) * q
    orm[s] = np.stack([np.ones_like(soft[s]), np.clip(r + on * (.12 * (soft[s] - .5) + .08 * b * (streak[s] - .5)), 0, 1), np.full_like(soft[s], m)], -1)
    height[s] = g * fine[s] + .12 * b * streak[s]
# short scratches along the metal and a few chips, away from the borders
for _ in range(90):
    x, y, k = rng.integers(10, 930), rng.integers(8, 500), rng.integers(6, 60); s = (slice(y, y + 1), slice(x, min(x + k, 1014))); base[s] = base[s] * .55 + .10; orm[s][..., 1] = .30
for _ in range(34):
    x, y, k = rng.integers(10, 1000), rng.integers(8, 500), rng.integers(1, 3); s = (slice(y, y + k), slice(x, x + k + rng.integers(0, 3))); base[s] = np.minimum(base[s] * 3.2, .3); orm[s][..., 1] = .36
gy, gx = np.gradient(height); n = np.dstack([-gx * .8, gy * .8, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
save = lambda a, k: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(OUT / f'T_R38_Parts_{k}.png')
save(srgb(base), 'BaseColor'); save(orm, 'ORM'); save(n * .5 + .5, 'Normal'); print('PAINTED')

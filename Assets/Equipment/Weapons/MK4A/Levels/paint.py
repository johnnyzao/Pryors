"""Sheet of the MK4-A level parts, 1024: steel, aluminium, polymer, their worn edges, glass, black, red dot, copper and brass.
python paint.py <weapon levels folder>. The layout is shared with build.py (PATCH)."""
import sys, numpy as np
from PIL import Image
out = sys.argv[1] + '/textures/T_MK4A_Parts_'
N = 1024
rng = np.random.default_rng(4)
def noise(sx, sy=None):
    a = Image.fromarray(rng.random((max(2, N // (sy or sx)), max(2, N // sx))).astype('f4')).resize((N, N), Image.BICUBIC)
    a = np.array(a); return (a - a.min()) / (a.max() - a.min())
soft, mid, fine = noise(90) * .6 + noise(30) * .4, noise(10), noise(2)
chip = noise(26) * .55 + noise(9) * .45
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-6), 1 / 2.4) - .055)
base, orm, height = np.zeros((N, N, 3)), np.ones((N, N, 3)), np.zeros((N, N))
STEEL, ALU, POLY = (.066, .067, .070), (.080, .082, .087), (.034, .033, .033)
# x0, x1, y0, y1, linear colour, roughness, metal, relief, worn colour of an edge
ROWS = [(0, 512, 0, 1024, STEEL, .40, .9, .22, None), (512, 1024, 512, 1024, ALU, .45, .85, .2, None), (512, 768, 0, 512, POLY, .60, 0, .5, None),
        (768, 832, 0, 512, STEEL, .36, .9, 0, (.34, .34, .35)), (832, 896, 0, 512, ALU, .38, .88, 0, (.24, .245, .26)), (896, 960, 0, 512, POLY, .55, 0, 0, (.085, .083, .08)),
        (960, 1024, 0, 128, (.050, .075, .095), .08, 0, 0, None), (960, 1024, 128, 192, (.004, .004, .004), .95, 0, 0, None), (960, 1024, 192, 256, (.85, .012, .01), .35, 0, 0, None),
        (960, 1024, 256, 384, (.36, .14, .07), .34, 1, 0, None), (960, 1024, 384, 512, (.42, .24, .085), .30, 1, 0, None)]
for x0, x1, y0, y1, c, r, m, g, worn in ROWS:
    s = (slice(y0, y1), slice(x0, x1)); c = np.array(c); plain = x0 == 960
    w = np.ones_like(soft[s]) if plain else 1 + .22 * (soft[s] - .5) + .10 * (fine[s] - .5)
    col = c * w[..., None]
    height[s] = g * (.6 * fine[s] + .4 * mid[s])
    rough = np.full_like(soft[s], r) if plain else np.clip(r + .16 * (soft[s] - .5) + .07 * (mid[s] - .5), 0, 1); metal = np.full_like(soft[s], m)
    if worn: # uneven: bare only where the noise says so
        k = .8 * np.clip((chip[s] - .36) / .30, 0, 1); col = col * (1 - k[..., None]) + np.array(worn) * k[..., None]; rough = rough * (1 - k) + .36 * k; metal = metal * (1 - k) + (0 if c[0] == POLY[0] else .9) * k
    base[s] = col; orm[s] = np.stack([np.ones_like(rough), rough, metal], -1)
# small chips and hairline scratches in steel and aluminium, as on the approved gun
for _ in range(260):
    a = rng.random() < .62; x, y = (rng.integers(8, 500), rng.integers(8, 1010)) if a else (rng.integers(520, 1010), rng.integers(520, 1010)); k = rng.integers(1, 3)
    s = (slice(y, y + k), slice(x, x + k + rng.integers(0, 4))); base[s] = .24 + .16 * rng.random(); orm[s][..., 1] = .36; orm[s][..., 2] = .9
for _ in range(44):
    a = rng.random() < .62; x, y, l, t = rng.integers(50, 440) if a else rng.integers(560, 960), rng.integers(50, 960) if a else rng.integers(560, 960), rng.integers(12, 46), rng.random() * 3.14
    for i in range(l):
        u, v = int(x + i * np.cos(t)), int(y + i * np.sin(t)); base[v, u] = base[v, u] * .5 + .10; orm[v, u, 1] = .36
gy, gx = np.gradient(height); n = np.dstack([-gx * .9, gy * .9, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
save = lambda a, k: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(out + k + '.png')
save(srgb(base), 'BaseColor'); save(orm, 'ORM'); save(n * .5 + .5, 'Normal'); print('PAINTED')

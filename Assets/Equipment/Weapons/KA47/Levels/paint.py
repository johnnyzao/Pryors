"""Sheet of the KA-47 level parts, 1024: black enamel, steel and walnut, their worn edges, black, red dot and coated glass.
python paint.py <weapon levels folder>. The layout is shared with build.py (PATCH)."""
import sys, numpy as np
from PIL import Image
out = sys.argv[1] + '/textures/T_KA47_Parts_'
N = 1024
rng = np.random.default_rng(47)
def noise(sx, sy=None):
    a = Image.fromarray(rng.random((max(2, N // (sy or sx)), max(2, N // sx))).astype('f4')).resize((N, N), Image.BICUBIC)
    a = np.array(a); return (a - a.min()) / (a.max() - a.min())
soft, mid, fine = noise(90) * .6 + noise(30) * .4, noise(10), noise(2)
grain = noise(9, 200) * .5 + noise(4, 90) * .3 + noise(40, 300) * .2   # walnut, running along the tall side
chip = noise(26) * .55 + noise(9) * .45
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-6), 1 / 2.4) - .055)
base, orm, height = np.zeros((N, N, 3)), np.ones((N, N, 3)), np.zeros((N, N))
ENAMEL, STEEL, WOOD = (.0145, .0145, .015), (.044, .044, .045), (.105, .043, .023)
# x0, x1, y0, y1, linear colour, roughness, metal, relief, worn colour of an edge
ROWS = [(0, 512, 0, 1024, ENAMEL, .42, .25, .35, None), (512, 768, 0, 512, STEEL, .36, .85, .15, None), (512, 768, 512, 1024, WOOD, .50, 0, .7, None),
        (768, 832, 0, 512, ENAMEL, .40, .30, 0, (.19, .19, .19)), (832, 896, 0, 512, STEEL, .32, .88, 0, (.34, .34, .34)), (896, 960, 0, 512, WOOD, .52, 0, 0, (.20, .095, .055)),
        (960, 1024, 0, 256, (.10, .013, .010), .08, 0, 0, None), (960, 1024, 256, 384, (.85, .012, .01), .35, 0, 0, None), (960, 1024, 384, 512, (.004, .004, .004), .95, 0, 0, None)]
for x0, x1, y0, y1, c, r, m, g, worn in ROWS:
    s = (slice(y0, y1), slice(x0, x1)); c = np.array(c); plain = x0 == 960
    w = np.ones_like(soft[s]) if plain else 1 + .22 * (soft[s] - .5) + .10 * (fine[s] - .5)
    col = c * w[..., None]
    if c[0] == WOOD[0]: k = np.clip((grain[s] - .34) / .36, 0, 1)[..., None]; col = col * (.60 + .75 * k); height[s] = g * (.8 * grain[s] + .2 * fine[s])
    else: height[s] = g * (.6 * fine[s] + .4 * mid[s])
    rough = np.full_like(soft[s], r) if plain else np.clip(r + .16 * (soft[s] - .5) + .07 * (mid[s] - .5), 0, 1); metal = np.full_like(soft[s], m)
    if worn: # uneven: bare only where the noise says so
        k = np.clip((chip[s] - .43) / .10, 0, 1); col = col * (1 - k[..., None]) + np.array(worn) * k[..., None]; rough = rough * (1 - k) + .36 * k; metal = metal * (1 - k) + (0 if c[0] == WOOD[0] else .9) * k
    base[s] = col; orm[s] = np.stack([np.ones_like(rough), rough, metal], -1)
# small chips and hairline scratches in the enamel and the steel, as on the approved gun
for _ in range(110):
    a = rng.random() < .75; x, y = rng.integers(8, 500) if a else rng.integers(524, 756), rng.integers(8, 1010 if a else 500); k = rng.integers(1, 3)
    s = (slice(y, y + k), slice(x, x + k + rng.integers(0, 4))); base[s] = .15; orm[s][..., 1] = .40; orm[s][..., 2] = .9
for _ in range(26):
    x, y, l, t = rng.integers(40, 440), rng.integers(40, 960), rng.integers(12, 46), rng.random() * 3.14
    for i in range(l):
        p, q = int(x + i * np.cos(t)), int(y + i * np.sin(t))
        if 4 < p < 506 and 4 < q < 1018: base[q, p] = base[q, p] * .5 + .035; orm[q, p, 1] = .38
gy, gx = np.gradient(height); n = np.dstack([-gx * .9, gy * .9, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
save = lambda a, k: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(out + k + '.png')
save(srgb(base), 'BaseColor'); save(orm, 'ORM'); save(n * .5 + .5, 'Normal'); print('PAINTED')

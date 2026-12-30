"""Sheet of the LB-6 level parts, 1024: barrel steel, clamp steel, black enamel, olive, their worn edges, bolts, brass, copper and black.
python paint.py <this folder>. The layout is shared with build.py (PATCH, counted from the bottom)."""
import sys, numpy as np
from PIL import Image
out = sys.argv[1] + '/textures/T_LB6_Parts_'; N = 1024; rng = np.random.default_rng(66)
def noise(scale):
    a = np.array(Image.fromarray(rng.random((max(2, N // scale),) * 2).astype('f4')).resize((N, N), Image.BICUBIC)); return (a - a.min()) / (a.max() - a.min())
soft, mid, fine, chip = noise(110) * .6 + noise(34) * .4, noise(10), noise(2), noise(15) * .5 + noise(6) * .5
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-6), 1 / 2.4) - .055)
base, orm, height = np.zeros((N, N, 3)), np.ones((N, N, 3)), np.zeros((N, N))
STEEL, CLAMP, ENAMEL, OLIVE = (.084, .086, .098), (.052, .053, .056), (.030, .030, .033), (.098, .105, .063)
# x0, x1, y0, y1 from the bottom, linear colour, roughness, metal, grain, worn colour of an edge
ROWS = [(0, 384, 0, 512, STEEL, .42, .95, .08, None), (0, 384, 512, 1024, CLAMP, .42, .88, .12, None), (384, 768, 0, 512, ENAMEL, .47, .30, .15, None), (768, 896, 0, 1024, OLIVE, .62, 0, .30, None),
        (384, 432, 512, 1024, ENAMEL, .44, .35, 0, (.24, .235, .225)), (432, 480, 512, 1024, (.13, .132, .145), .34, .95, 0, None), (480, 528, 512, 1024, CLAMP, .40, .9, 0, (.36, .355, .35)), (528, 576, 512, 1024, OLIVE, .58, 0, 0, (.22, .215, .20)),
        (576, 672, 512, 1024, (.27, .275, .285), .36, .95, .04, None), (672, 720, 512, 1024, (.42, .24, .085), .30, 1, 0, None), (720, 768, 512, 1024, (.36, .14, .07), .34, 1, 0, None), (896, 1024, 0, 1024, (.004, .004, .004), .95, 0, 0, None)]
for x0, x1, y0, y1, c, r, m, g, worn in ROWS:
    s = (slice(N - y1, N - y0), slice(x0, x1)); flat = c[0] < .01
    w = np.ones_like(soft[s]) if flat else 1 + .26 * (soft[s] - .5) + .12 * (mid[s] - .5) + .10 * (fine[s] - .5); col = np.array(c) * w[..., None]
    rough = np.full_like(w, r) if flat else np.clip(r + .16 * (soft[s] - .5) + .07 * (mid[s] - .5), 0, 1); metal = np.full_like(w, m)
    if worn:  # uneven: bare only where the noise says so
        k = np.clip((chip[s] - .45) / .10, 0, 1) * .85; col = col * (1 - k[..., None]) + np.array(worn) * k[..., None]; rough = rough * (1 - k) + .36 * k; metal = metal * (1 - k) + .9 * k
    base[s] = col; orm[s] = np.stack([np.ones_like(w), rough, metal], -1); height[s] = g * (.6 * fine[s] + .4 * mid[s])
def fleck(x, y, w, h, c, r=.38, m=.9): s = (slice(N - y - h, N - y), slice(x, x + w)); base[s] = c; orm[s][..., 1:] = (r, m)
for _ in range(150):  # small chips in the clamp and the enamel, a few in the olive
    q = rng.random(); w, h = int(rng.integers(1, 5)), int(rng.integers(1, 3))
    if q < .55: fleck(int(rng.integers(8, 370)), int(rng.integers(520, 1012)), w, h, (.20, .198, .195))
    elif q < .9: fleck(int(rng.integers(392, 756)), int(rng.integers(8, 500)), w, h, (.16, .158, .152))
    else: fleck(int(rng.integers(776, 884)), int(rng.integers(8, 1010)), w, h, (.17, .165, .155))
gy, gx = np.gradient(height); n = np.dstack([-gx * .9, gy * .9, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
save = lambda a, k: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(out + k + '.png')
save(srgb(base), 'BaseColor'); save(orm, 'ORM'); save(n * .5 + .5, 'Normal'); print('PAINTED')

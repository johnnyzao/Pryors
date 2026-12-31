"""Sheet of the T-45 level parts, 1024. python paint.py [folder]. The layout is in shape.py."""
import sys, os, numpy as np
from PIL import Image, ImageFilter
sys.dont_write_bytecode = True; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from shape import *
out = (sys.argv[1] if len(sys.argv) > 1 else HERE) + '/textures/T_T45_Parts_'; N = 1024; rng = np.random.default_rng(45)
TAU = 2 * math.pi
def noise(sx, sy=None):
    a = Image.fromarray(rng.random((max(2, N // (sy or sx)), max(2, N // sx))).astype('f4')).resize((N, N), Image.BICUBIC); a = np.array(a); return (a - a.min()) / (a.max() - a.min())
soft, mid, fine = noise(90) * .6 + noise(30) * .4, noise(10), noise(2)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-6), 1 / 2.4) - .055)
base, orm, height = np.zeros((N, N, 3)), np.ones((N, N, 3)), np.zeros((N, N))
MAT = dict(face=((.060, .064, .075), .42, .84, .16), blued=((.060, .064, .075), .40, .86, .14), dark=((.036, .037, .041), .46, .85, .14), blued_e=((.150, .152, .158), .34, .95, .05),
           dark_e=((.105, .105, .106), .38, .95, .05), leather=((.021, .0115, .0072), .53, 0, .9), leather_e=((.060, .034, .020), .60, 0, .4), cord=((.115, .085, .054), .82, 0, .6), hole=((.004, .004, .004), .95, 0, 0))
def area(k): x, y, w, h = PATCH[k]; return slice(N - y - h, N - y), slice(x, x + w)
for k, (c, r, m, g) in MAT.items():
    s = area(k); w = (1 + .30 * (soft[s] - .5) + .12 * (fine[s] - .5))[..., None]; base[s] = np.array(c) * (w if g else 1)
    orm[s] = np.stack([np.ones_like(soft[s]), np.clip(r + bool(g) * (.18 * (soft[s] - .5) + .09 * (mid[s] - .5)), 0, 1), np.full_like(soft[s], m)], -1); height[s] = g * (.6 * fine[s] + .4 * mid[s])
def tint(s, a, colour, rough=None):
    a = np.clip(a, 0, 1)[..., None]; base[s] = base[s] * (1 - a) + np.array(colour) * a
    if rough is not None: orm[s][..., 1] = orm[s][..., 1] * (1 - a[..., 0]) + rough * a[..., 0]
def grid(k, at, dens):
    x, y, w, h = PATCH[k]; Y, X = np.mgrid[0:h, 0:w]; return at[0] + (X + .5 - w / 2) / dens, at[1] - (Y + .5 - h / 2) / dens
# front cover of the drum: worn ring, shade round the hub and beside the eight ribs
s = area('face'); X, Z = grid('face', (0, 0), FACE); r = np.hypot(X, Z) / K; an = np.arctan2(Z, X); patchy = np.clip((mid[s] * .6 + soft[s] * .8 - .48) * 2.4, 0, 1)
line = lambda d, w: np.exp(-(d / w) ** 2); shade = .6 * line(r - 3.08, .12) + .55 * line(r - 3.82, .10) + .65 * line(r - 1.58, .12)
for i in range(8):
    t = TAU * i / 8 + .39; a, b = X * math.cos(t) + Z * math.sin(t), -X * math.sin(t) + Z * math.cos(t); shade += .5 * line(np.maximum(0, abs(b) / K - .26), .10) * ((a / K > 1.65) & (a / K < 3.1))
for q in (3.22, 3.68, 4.28): tint(s, .8 * patchy * line(r - q, .035), (.34, .33, .315), .32)
base[s] *= (1 - .55 * np.clip(shade, 0, 1))[..., None]; orm[s][..., 0] = 1 - .6 * np.clip(shade, 0, 1); orm[s][..., 1] += .07 * np.clip(shade, 0, 1)
base[s] *= (1 + .05 * np.sin(r * 59 + 2 * mid[s]) * (r < 3.1))[..., None]
def scratches(k, n, long, colour, lo, hi):
    s = area(k); h, w = base[s].shape[:2]; a = np.zeros((h * 2, w * 2), 'u1'); from PIL import ImageDraw; im = Image.fromarray(a); d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y, t, l = rng.uniform(0, w * 2), rng.uniform(0, h * 2), rng.uniform(-.7, .7) + (rng.random() < .3) * 1.5, rng.uniform(6, long); d.line((x, y, x + l * math.cos(t), y + l * math.sin(t)), fill=int(rng.uniform(lo, hi)), width=2 if rng.random() < .3 else 1)
    a = np.array(im.resize((w, h), Image.LANCZOS)) / 255.; tint(s, a, colour, .34 if k != 'leather' else .66)
scratches('face', 60, 46, (.27, .265, .25), 50, 190); scratches('blued', 34, 40, (.27, .265, .25), 40, 170); scratches('dark', 20, 26, (.2, .2, .19), 40, 150)
for k in ('face', 'blued', 'dark'):   # small chips, away from the borders
    x, y, w, h = PATCH[k]
    for _ in range(int(w * h / 5200)):
        i, j = rng.integers(8, w - 12) + x, N - y - h + rng.integers(8, h - 12); q = rng.integers(1, 3); c = (slice(j, j + q), slice(i, i + q + rng.integers(0, 3))); base[c] = np.minimum(base[c] * 3.2, .32); orm[c][..., 1] = .36
# worn, uneven bright edges
for k in ('blued_e', 'dark_e'): s = area(k); base[s] *= (.42 + .95 * np.clip(mid[s] * .7 + soft[s] * .7 - .2, 0, 1))[..., None]
# leather: grain, rubbed edges, the closed seam under the cord, eyelet shade and one row of stitches at the front
s = area('leather'); X, Z = grid('leather', BOOT_AT, LEATHER); pore = np.abs(noise(5) - .5)[s] * 2; crease = 1 - np.clip(np.abs(noise(16)[s] - .5) * 9, 0, 1); height[s] += -.42 * (pore < .16) - .10 * crease
rub = np.clip((soft[s] - .42) * 2.2, 0, 1); tint(s, .30 * rub, (.074, .043, .026), .44)
front = (X + 22.6) * BOOT_FRONT[1][0] + Z * BOOT_FRONT[1][2]; rear = -((X + 32.85) * -1 + (Z + 1.7) * -.085)
for d in (-front, rear): tint(s, .55 * line(d - .05, .14), (.085, .050, .030), .5); base[s] *= (1 - .35 * line(d - .32, .10))[..., None]
gap = np.where((X > -31.7) & (X < -23.3), abs(Z - seam(X)), 9); tint(s, line(gap, .10), (.004, .003, .003), .9); height[s] -= 5 * line(gap, .14)
for x in HOLES:
    for k in (-1, 1): d = np.hypot(X - x, Z - seam(x) - k * .95); base[s] *= (1 - .5 * line(d - .34, .09))[..., None]; tint(s, d < .22, (.004, .003, .003), .9)
for i in range(len(HOLES) - 1):   # the cord is painted too, for the far levels without its own mesh
    for g in (-1, 1):
        ax, az, bx, bz = HOLES[i], seam(HOLES[i]) + g * .95, HOLES[i + 1], seam(HOLES[i + 1]) - g * .95; l = math.hypot(bx - ax, bz - az); t = np.clip(((X - ax) * (bx - ax) + (Z - az) * (bz - az)) / l / l, 0, 1); d = np.hypot(X - ax - t * (bx - ax), Z - az - t * (bz - az))
        base[s] *= (1 - .5 * line(np.maximum(0, d - .12), .10))[..., None]; tint(s, d < .125, (.115, .085, .054), .8)
row = np.exp(-((-front - .78) / .055) ** 2); on = ((Z / .52) % 1 < .62); tint(s, row * on, (.115, .085, .054), .8); height[s] -= 3 * np.exp(-((-front - .78) / .10) ** 2) * (~on); height[s] += 2 * row * on
w = area('cord'); jj, ii = np.mgrid[0:base[w].shape[0], 0:64]; base[w] *= (1 - .45 * (np.sin((jj + ii * 1.4) * .55) > .35))[..., None]; height[w] += .8 * np.sin((jj + ii * 1.4) * .55)
gy, gx = np.gradient(np.array(Image.fromarray(height.astype('f4')).filter(ImageFilter.GaussianBlur(.6)) if False else height)); n = np.dstack([-gx * .8, gy * .8, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
save = lambda a, k: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(out + k + '.png')
save(srgb(base), 'BaseColor'); save(orm, 'ORM'); save(n * .5 + .5, 'Normal'); print('PAINTED')

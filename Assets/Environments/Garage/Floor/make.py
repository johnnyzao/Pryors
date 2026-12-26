"""Garage floor: one slab of power-floated concrete, 3.5 x 3.333 m, and one map of the whole 14 x 20 m floor. No picture generated.
python make.py    T_GarageFloor_* 1024 x 1024 (joints on the border) and T_GarageFloorMarks: R oil and rubber, G painted line, B broad tone"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, zoom
N = 1024; W, H = 3.5, 10/3; r = np.random.default_rng(12); ss = lambda a, b, x: (lambda t: t*t*(3 - 2*t))(np.clip((x - a)/(b - a), 0, 1))
Y, X = np.mgrid[:N, :N].astype('f4'); X = (X + .5)/N*W; Y = (Y + .5)/N*H; px = W/N


def n(s, shape=(N, N), mode='wrap'):
    k = max(1, int(s/px/6)); v = gaussian_filter(r.standard_normal((shape[0]//k + 1, shape[1]//k + 1)), s/px/k, mode=mode); v = zoom(v, k, order=1)[:shape[0], :shape[1]] if k > 1 else v[:shape[0], :shape[1]]; return ((v - v.mean())/v.std()).astype('f4')


def slab():
    fine, grain, mid, cloud = n(.0028), n(.0065), n(.035), n(.16)
    edge = np.minimum(np.minimum(X, W - X), np.minimum(Y, H - Y)); e = edge + .0011*n(.012) - .004*ss(1.7, 2.6, n(.018))*ss(.03, .0, edge)      # joint 8 mm, the corners of the slabs slightly broken
    joint = ss(.0068, .0032, e); lip = ss(.016, .006, e)*(1 - joint)
    swirl = np.zeros((N, N), 'f4')                                                       # passes of the power float: wide faint arcs
    for _ in range(26):
        cx, cy, R = r.uniform(-.3, W + .3), r.uniform(-.3, H + .3), r.uniform(.35, .55); d = np.hypot(X - cx, Y - cy); a = np.arctan2(Y - cy, X - cx); a0 = r.uniform(-np.pi, np.pi); swirl += np.exp(-((d - R)/.05)**2)*ss(-.2, .9, np.cos(a - a0))*r.choice([-1, 1])*r.uniform(.5, 1.)
    dots = np.zeros((N, N), 'f4')
    for m, count, size in ((1., 420, .0022), (.8, 60, .0038)):                           # pores, in loose groups
        g = r.random((count*6, 2)); keep = cloud[(g[:, 1]*N).astype(int), (g[:, 0]*N).astype(int)] > r.normal(.3, .5, len(g)); g = g[keep][:count]
        for u, v in g:
            x, y = u*N, v*N; R = size/px*r.uniform(.6, 1.3); i, j = int(y), int(x); s = np.s_[max(0, i - 4):i + 5, max(0, j - 4):j + 5]; yy, xx = np.mgrid[s[0].start:min(N, i + 5), s[1].start:min(N, j + 5)]; dots[s] = np.maximum(dots[s], m*np.clip(R + .5 - np.hypot(xx + .5 - x, yy + .5 - y), 0, 1))
    h = .00020*fine + .00022*grain + .00035*mid + .00012*swirl - .0011*dots - .0050*joint - .0012*lip
    c = np.ones((N, N, 3), 'f4')*np.array([.560, .552, .530]); v = 1 + .006*cloud + .020*mid + .022*grain + .030*fine + .018*swirl; c *= v[..., None]
    c = c*(1 - .38*dots[..., None]) ; c = c + (np.array([.67, .65, .61]) - c)*(.40*lip*ss(-.6, 1.2, mid))[..., None]
    sand = ss(2.0, 2.8, n(.0032)); c = c + (np.array([.74, .72, .67]) - c)*(.35*sand)[..., None]; c = c + (np.array([.45, .43, .40]) - c)*(.35*ss(2.1, 2.9, n(.0032)))[..., None]
    c = c + (np.array([.42, .40, .365]) - c)*(.35*ss(.06, .008, edge)*ss(-.4, 1.2, n(.03)))[..., None]; c = c + (np.array([.195, .185, .17]) - c)*joint[..., None]
    gy, gx = np.gradient(h, px*H/W, px); nm = np.dstack([-gx, gy, np.ones_like(gx)]); nm /= np.linalg.norm(nm, axis=2, keepdims=True)                             # OpenGL
    ao = 1 - .75*joint - .45*dots - .17*ss(.2, 2., -grain); rough = .60 - .055*swirl - .012*cloud + .035*grain + .03*mid + .22*dots + .30*joint
    return c, nm*.5 + .5, np.dstack([ao, np.clip(rough, .40, .96), np.zeros_like(ao)])


def marks():
    """Seen from above: image x = X of the plot, from the drive inwards; image y = Y. Centre of the lift 5, 3.33; hoist 12.15, 9.9."""
    L, D = 14, 20; y, x = np.mgrid[:N, :N].astype('f4'); x = (x + .5)/N*L; y = (y + .5)/N*D
    def m(s): v = gaussian_filter(r.standard_normal((N, N)), (s*N/D, s*N/L)); return ((v - v.mean())/v.std()).astype('f4')
    fine, mid, big, huge = m(.035), m(.14), m(.55), m(1.5); wob = lambda a, b: np.hypot((x - a) + .06*mid, (y - b) + .06*m(.14)); dark = np.zeros((N, N), 'f4')
    for a, b, q, k in ((4.40, 9.95, .34, .75), (4.78, 10.28, .15, .85), (4.66, 3.22, .26, .60), (4.2, 16.85, .27, .50), (12.05, 9.75, .28, .55), (12.45, 10.35, .13, .75), (11.7, 11.75, .24, .40), (5.2, 3.75, .07, .7), (4.05, 10.6, .05, .8), (12.7, 9.5, .05, .8), (4.9, 16.4, .06, .6)):
        d = wob(a, b); dark = np.maximum(dark, min(1, k*1.25)*(.45*ss(q*1.25, q*.60, d) + .55*ss(q*.85, q*.45, d))*(1 + .10*fine))
        for _ in range(5): t, u = r.uniform(0, 6.28), q*r.uniform(1.2, 2.1) + .05; dark = np.maximum(dark, k*.8*ss(.035, .012, np.hypot(x - a - u*np.cos(t), y - b - u*np.sin(t))))
    wheel = np.zeros((N, N), 'f4')
    for b in (10/3, 10, 50/3):
        for s in (-.78, .78): d = abs(y - b - s - .05*np.sin(x*.9 + b)); wheel = np.maximum(wheel, ss(.16, .07, d)*(.62 + .20*mid + .12*fine)*ss(8.6, 6.4, x + .3*big))
    dark = np.clip(np.maximum(dark, .30*np.clip(wheel, 0, 1)), 0, 1)
    line = np.zeros((N, N), 'f4')
    for b in (20/3, 40/3): line = np.maximum(line, ss(.056, .040, abs(y - b))*ss(1.19, 1.21, x)*ss(8.81, 8.79, x))
    line *= np.clip(.90 + .10*mid - .75*ss(1.2, 2.2, mid + .5*fine) - .35*ss(3.0, 1.2, x)*ss(-.5, 1., mid), 0, 1)
    ix, iy = np.minimum((x/3.5).astype(int), 3), np.minimum((y/(10/3)).astype(int), 5); tone = r.uniform(-1, 1, (6, 4))[iy, ix]; tone = .5 + .11*tone + .085*huge + .070*big + .045*m(.22) - .05*ss(9, 0, x)
    return np.dstack([dark, line, np.clip(tone, 0, 1)])


if __name__ == '__main__':
    save = lambda a, n: Image.fromarray((np.clip(a, 0, 1)*255 + .5).astype('u1')).save(n)
    for a, t in zip(slab(), ('BaseColor', 'Normal', 'ORM')): save(a, f'T_GarageFloor_{t}.png')
    save(marks(), 'T_GarageFloorMarks.png')

"""Height maps drawn with numpy, metres. Image axes: x to the right, y down from the top edge. Same files as height.py of the skill."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE = Path.cwd()


class Panel:
    def __init__(s, name, w, h, px, seed=1):
        s.name, s.w, s.h, s.m = name, w, h, w/px; s.r = np.random.default_rng(seed); n = round(h/w*px)
        s.X, s.Y = np.meshgrid((np.arange(px) + .5)*s.m, (np.arange(n) + .5)*s.m); s.H = np.zeros((n, px))

    def soft(s, size, wrap='xy'):
        size = np.array(size if np.iterable(size) else (size, size))/s.m
        v = gaussian_filter(s.r.standard_normal(s.H.shape), size, mode='wrap'); return v/v.std()

    @staticmethod
    def edge(d, b): t = np.clip(d/max(b, 1e-6), 0, 1); return np.sqrt(1 - (1 - t)**2)          # round shoulder

    def rect(s, x0, x1, y0, y1): return np.minimum(np.minimum(s.X - x0, x1 - s.X), np.minimum(s.Y - y0, y1 - s.Y))

    def up(s, x0, x1, y0, y1, z, b=.003, base=0):
        """Raised block: base outside is untouched, inside at least z."""
        d = s.rect(x0, x1, y0, y1); s.H = np.where(d > 0, np.maximum(s.H, base + (z - base)*s.edge(d, b)), s.H)

    def cut(s, x0, x1, y0, y1, z, b=.003):
        d = s.rect(x0, x1, y0, y1); s.H = np.where(d > 0, s.H - z*s.edge(d, b), s.H)

    def groove(s, axis, at, width, z):
        q = abs((s.X if axis == 'x' else s.Y) - at); s.H -= z*np.clip(1 - (q/(width/2))**2, 0, 1)

    def disc(s, x, y, r, z, b=.002, add=True):
        d = r - np.hypot(s.X - x, s.Y - y); s.H = np.where(d > 0, s.H + z*s.edge(d, b), s.H)

    def ring(s, x, y, r, t, z): s.H += z*np.clip(1 - ((np.hypot(s.X - x, s.Y - y) - r)/(t/2))**2, 0, 1)

    def save(s):
        H = s.H - s.H.min(); d = max(H.max(), 1e-5); Image.fromarray((H/d*65535).astype('u2')).save(HERE/f'maps/{s.name}.png')
        (HERE/f'maps/{s.name}.json').write_text(json.dumps(dict(width_m=s.w, height_m=s.h, depth_m=float(d))))

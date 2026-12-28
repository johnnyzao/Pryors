"""Shared by viver/sheet.py and trabalho/sheet.py: noise, cloth, wood and small pictures. Run from the folder of the sheet."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import distance_transform_edt, gaussian_filter
CAVE = Path(__file__).resolve().parent; ROOT = CAVE.parents[1]; HERE = Path.cwd()
sys.path[:0] = [str(CAVE), str(ROOT/'.agents/skills/pryors-3d-assets/scripts')]
from packsheet import pack, plate, fit, S  # noqa: E402,F401
from relevo import Panel  # noqa: E402,F401
FONT = ROOT/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf'; rng = np.random.default_rng(23)
def soft(s, h, w): v = gaussian_filter(rng.standard_normal((h, w)), s, mode='wrap'); return v/v.std()
def rgba(c): return Image.fromarray((np.dstack([np.clip(c, 0, 1), np.ones(c.shape[:2])])*255).astype('u1'), 'RGBA')
def mix(c, k, to): k = np.clip(k, 0, 1)[..., None]; return c*(1 - k) + np.asarray(to)*k
def field(h, w, c, big=.06, mid=.03, fine=.015): return np.ones((h, w, 3))*np.array(c)*(1 + soft(h/5, h, w)*big + soft(h/28, h, w)*mid + soft(1.2, h, w)*fine)[..., None]
def wood(h, w, c, up=False, k=1.): a, b = ((90, 1.4), (150, 9)) if up else ((1.4, 90), (9, 150)); return np.ones((h, w, 3))*np.array(c)*(1 + k*(soft(a, h, w)*.09 + soft(b, h, w)*.09))[..., None]
def cloth(h, w, c, k=1.): return np.ones((h, w, 3))*np.array(c)*(1 + k*((soft((.7, 6), h, w) + soft((6, .7), h, w))*.035 + soft((h/7, w/7), h, w)*.05))[..., None]
def wear(c, k, to, s=5): h, w = k.shape; return mix(c, k*(1 + .55*soft(s, h, w)), to)
def grid(h, w): return np.mgrid[0:h, 0:w]/np.array([h - 1, w - 1])[:, None, None]
def rim(y, x, e=.02): return np.exp(-np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))/e)
def one(c): return rgba(np.ones((8, 8, 3))*np.array(c))
def threads(p, k=1., t=.004): p.H += k*.00016*(np.sin(p.X/t*2*np.pi)*np.sin(p.Y/t*2*np.pi) + .6*p.soft((.001, .02)) + .6*p.soft((.02, .001)))
def grain(p, z=.0002, up=True): p.H += p.soft((.12, .0016) if up else (.0016, .12))*z
def hide(p, k=1.): p.H += k*(p.soft(.0022)*.00022 - np.clip(p.soft((.03, .0018)) - 1.5, 0, 1)*.0009 - np.clip(p.soft((.0018, .03)) - 1.6, 0, 1)*.0009 + p.soft((.05, .05))*.0016)
def seam(p, axis, at, r=.005): d = (p.X if axis == 'x' else p.Y) - at; p.H += .0040*np.sqrt(np.clip(1 - (d/r)**2, 0, 1)) - .0035*np.exp(-((abs(d) - r*1.4)/.003)**2)
def screws(p, P, r=.006, z=.0018): [p.disc(x, y, r, z) for x, y in P]
MATTE = dict(rust=0, run=0, streak=0, ground=0, chip=0, tile='', apart=True, edge=.05, fade=.02, grain=.05, grime=.22, shade=.55, rough=.92)
METAL = dict(tile='', apart=True, streak=.3, ground=.05, run=.12, rust=.4, chip=.12, gather=.6, grime=.45, edge=.5, fade=.06, grain=.05, shade=.8, rough=.46)
WOOD = MATTE | dict(rough=.62, edge=.3, fade=.06, grime=.5, shade=.7)

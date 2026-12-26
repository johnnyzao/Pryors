"""Paints the leaves and bark of the street plants. python textures.py"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

D = Path(__file__).parent
N, SS = 512, 2
W = N*SS
rgb = lambda h: tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
mix = lambda a, b, t: tuple(int(x+(y-x)*t) for x, y in zip(a, b))


def leaf(im, x, y, a, long, wide, colour):
    """One pointed leaf from its stem, with a lit and a shaded half."""
    d = ImageDraw.Draw(im)
    ca, sa = math.cos(a), math.sin(a)
    at = lambda t, s: (x+ca*long*t-sa*wide*s, y+sa*long*t+ca*wide*s)
    half = [(t, math.sin(math.pi*t**.8)*.5) for t in np.linspace(0, 1, 9)]
    for side, tone in ((1, 1.1), (-1, .88)):
        c = tuple(min(255, int(v*tone)) for v in colour)
        d.polygon([at(t, side*s) for t, s in half]+[at(1, 0), at(0, 0)], fill=c+(255,))
    d.line([at(.05, 0), at(.9, 0)], fill=mix(colour, (225, 230, 190), .3)+(255,), width=max(1, int(wide*.07)))


def tile(name, dark, light, count, long, wide, up, seed):
    """Dense leaves that repeat on both sides."""
    r = random.Random(seed)
    im = Image.new('RGBA', (W, W), mix(dark, (0, 0, 0), .35)+(255,))
    for i in range(count):
        depth = i/count
        x, y = r.uniform(0, W), r.uniform(0, W)
        a = (-math.pi/2+r.gauss(0, .45)) if up else r.uniform(0, math.tau)
        tone = mix(dark, light, min(1, max(0, depth*.75+r.uniform(-.2, .25))))
        for ox in (-W, 0, W):
            for oy in (-W, 0, W):
                if -W*.3 < x+ox < W*1.3 and -W*.3 < y+oy < W*1.3:
                    leaf(im, x+ox, y+oy, a, W*long, W*wide, tone)
    im.resize((N, N), Image.LANCZOS).convert('RGB').save(D/name)


def bark(name, seed=4):
    g = np.random.default_rng(seed)
    n = g.random((N, N))
    f = np.fft.fft2(n)
    ky, kx = np.meshgrid(np.fft.fftfreq(N)*N, np.fft.fftfreq(N)*N, indexing='ij')
    v = np.real(np.fft.ifft2(f/np.power(1+(ky/3)**2+(kx/14)**2, 1.1)))
    v = (v-v.min())/(v.max()-v.min())
    ridge = np.clip(np.abs(v-.5)*5, 0, 1)
    a, b = np.array(rgb('4a3727')), np.array(rgb('8b6e52'))
    Image.fromarray((a+(b-a)*ridge[..., None]).astype('uint8')).save(D/name)


if __name__ == '__main__':
    dark, light = rgb('3f5630'), rgb('86a35a')
    pine, pinelight = rgb('2b4029'), rgb('587a48')
    tile('T_Plant_Leaf.png', dark, light, 2600, .062, .031, False, 3)
    tile('T_Plant_Pine.png', pine, pinelight, 2600, .085, .016, True, 5)
    bark('T_Plant_Bark.png')

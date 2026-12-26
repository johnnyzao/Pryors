"""Paint the PRYORS keys, direction Ink: one strip for every key prompt. PryorsKeyArt.cpp holds the same measures.

Row 1: the key with running paint, then the key that is held. Row 2: the stroke under a held key. The ends of a key are fixed
and its middle stretches, so the edges repeat every KEY units and long keys show no seam."""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur, gaussian_filter1d as blur1

TARGET = Path(__file__).resolve().parents[1] / "Assets/Interface/HUD/Keys/T_KeyInk.png"
INK, BONE = np.array((15, 13, 12.)), np.array((226, 220, 208.))
KEY, PAD, LINE = 38, 16, 72     # height of a key, room for paint and shadow, width of the stroke
PIXELS, FINE = 2, 4             # pixels per unit in the file, and how much finer it is painted
Q = PIXELS * FINE


def noise(seed, size, soft, period=KEY):
    v = blur1(np.random.default_rng(seed).standard_normal(period * Q), soft * Q, mode="wrap")
    return np.resize(v / np.abs(v).max(), size)


def field(w, h):
    y, x = np.mgrid[0:(h + 2 * PAD) * Q, 0:(w + 2 * PAD) * Q].astype(float)
    return x / Q - PAD, y / Q - PAD


def finish(d, soft, power):
    """Bone paint over a soft dark edge that keeps the key readable on pale walls."""
    a = np.clip(d * Q + .5, 0, 1)
    a = a.reshape(a.shape[0] // FINE, FINE, a.shape[1] // FINE, FINE).mean((1, 3))
    shade = np.clip(blur(a, soft * PIXELS) * power, 0, 1)
    out = a + shade * (1 - a)
    rgb = (BONE * a[..., None] + INK * (shade * (1 - a))[..., None]) / np.maximum(out, 1e-4)[..., None]
    return np.dstack([np.where(out[..., None] > .002, rgb, INK), out * 255]).round().astype(np.uint8)


def key(drips):
    w, h = 2 * KEY, KEY
    x, y = field(w, h)
    rows, cols = x.shape
    top = 1 + noise(3, cols, 5) + .35 * noise(4, cols, 1)
    low = h - 1.2 + 1.1 * noise(5, cols, 5) + .35 * noise(6, cols, 1)
    left = .6 + 1.2 * noise(7, rows, 5) + .4 * noise(8, rows, 1)
    right = w - .8 + 1.3 * noise(9, rows, 5) + .4 * noise(10, rows, 1)
    d = np.minimum.reduce([y - top[None], low[None] - y, x - left[:, None], right[:, None] - x, (x + y - 3.2) * .7])
    for cx, run, radius in ((7, 8, 1.5), (w - 10, 4.5, 1.25), (w - 6.5, 9.5, 1.)) if drips else ():
        neck = radius * (1 - .35 * np.clip((y - h + 2) / 5, 0, 1)) + 2.6 * np.exp(-np.clip(y - h + 2, 0, None) / 1.3)
        d = np.maximum(d, np.where((y > h - 3) & (y < h + run), neck - np.abs(x - cx), -9))
        d = np.maximum(d, radius * 1.08 - np.hypot(x - cx, (y - h - run) * .7))
    return finish(d, 1.6, 1.18)


def stroke():
    x, y = field(LINE, 4)
    u = np.clip(x / LINE, 0, 1)
    thick = 2 * np.clip(u * 9, 0, 1) ** .5 * np.clip((1 - u) * 5, 0, 1) ** .6
    d = np.where((x > 0) & (x < LINE), thick - np.abs(y - 2 - .4 * noise(31, x.shape[1], 9, LINE)[None]), -9)
    cx = LINE * .3
    d = np.maximum(d, np.where((y > 2) & (y < 9), .95 - np.abs(x - cx), -9))
    d = np.maximum(d, 1.15 - np.hypot(x - cx, (y - 9) * .7))
    return finish(d, 1.6, 1.18)


sheet = np.zeros((256, 512, 4), np.uint8)
sheet[..., :3] = INK
for picture, left, top in ((key(True), 0, 0), (key(False), 216, 0), (stroke(), 0, 140)):
    h, w = picture.shape[:2]
    sheet[top:top + h, left:left + w] = picture
Image.fromarray(sheet).save(TARGET, optimize=True)
print(TARGET, key(True).shape, stroke().shape)

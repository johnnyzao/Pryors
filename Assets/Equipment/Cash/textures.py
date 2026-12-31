"""Paints the maps shared by the cash bundle and the pile of five: python Assets/Equipment/Cash/textures.py

The printed face is the approved note, Assets/Interface/Menu/Drum/T_Note.png, whole and never stretched.
"""
from pathlib import Path
import cv2, numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter
H = Path(__file__).resolve().parent; N = 1024
NOTE, LONG, SHORT, RUBBER = (8, 8, 1016, 592), (8, 604, 1016, 754), (8, 766, 592, 916), (604, 766, 1016, 916)  # x0, y0, x1, y1
q = np.random.default_rng(412)
col = np.full((N, N, 3), (.66, .62, .55)); hgt = np.zeros((N, N)); rough = np.full((N, N), .86)


def part(b): return slice(b[1], b[3]), slice(b[0], b[2])


note = cv2.imread(str(H.parents[1] / 'Interface/Menu/Drum/T_Note.png'), -1).astype(float) / 255
note = cv2.cvtColor(note.astype('f4'), cv2.COLOR_BGRA2RGBA)
_, (r, c) = distance_transform_edt(note[..., 3] < .98, return_indices=True); face = note[r, c, :3]  # paper reaches the corners
face = cv2.resize(face, (1008, 584), interpolation=cv2.INTER_AREA)
OFF, LEAN = -9.8, -.10  # millimetres, the place of the rubber band in bundle.py
def press(x): return 1 - .5 * np.exp(-(np.maximum(0, np.abs(x) - 1.5) / 1.5) ** 2)


yy, xx = np.mgrid[.5:-.5:584j, -.5:.5:1008j]
col[part(NOTE)] = face * press(xx * 120.7 - OFF - yy * 70 * LEAN)[..., None]
hgt[part(NOTE)] = gaussian_filter(face.mean(2), 1.2) * .6


def sheets(b, width, band):
    """The cut edge of about a hundred notes: uneven lines, some darker, some sticking out."""
    h, w = b[3] - b[1], b[2] - b[0]; line = np.repeat(q.normal(0, 1, (h // 2 + 1, 1)), 2, 0)[:h]
    wave = gaussian_filter(q.normal(0, 1, (h, w)), (.7, 45)); wave /= wave.std(); stain = gaussian_filter(q.normal(0, 1, (h, w)), (14, 40)); stain /= stain.std()
    v = np.clip(.60 + .10 * line + .085 * wave + .035 * stain, .2, .86); gaps = gaussian_filter((q.random((h, w)) < .0018).astype(float), (.6, 26)); v *= 1 - np.clip(gaps * 16, 0, .55)
    if band: v = v * press(np.linspace(-.5, .5, w) * width - OFF + 35 * LEAN)[None]
    v = v * np.interp(np.arange(h), (0, 5, h - 6, h - 1), (.8, 1, 1, .72))[:, None]
    col[part(b)] = v[..., None] * (1.05, .985, .87); hgt[part(b)] = .5 * line + .5 * wave


sheets(LONG, 120.7, True); sheets(SHORT, 70, False)
h, w = RUBBER[3] - RUBBER[1], RUBBER[2] - RUBBER[0]; long = gaussian_filter(q.normal(0, 1, (h, w)), (3, 60)); long /= long.std(); dots = gaussian_filter(q.normal(0, 1, (h, w)), 1.1); dots /= dots.std()
t = np.clip(1 + .018 * long + .03 * dots, .7, 1.2) * np.interp(np.arange(h), (0, 22, h - 23, h - 1), (.72, 1, 1, .72))[:, None]
col[part(RUBBER)] = t[..., None] * (.80, .47, .15); hgt[part(RUBBER)] = .06 * long + .12 * dots; rough[part(RUBBER)] = .5

gy, gx = np.gradient(hgt); nrm = np.stack((-gx * .55, gy * .55, np.ones_like(hgt)), 2); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)  # OpenGL
rm = np.zeros((N, N, 3)); rm[..., 0] = 1; rm[..., 1] = rough
known = np.zeros((N, N), bool)
for b in (NOTE, LONG, SHORT, RUBBER): known[part(b)] = True
_, (r, c) = distance_transform_edt(~known, return_indices=True)
for name, a in (('BaseColor', col), ('Normal', nrm * .5 + .5), ('RM', rm)):
    a = (np.clip(a[r, c], 0, 1) * 255 + .5).astype('u1'); cv2.imwrite(str(H / f'T_CashStack_{name}.png'), a[..., ::-1])
print('CASH_MAPS', N)

"""Refits the two KA-47 finishes to the thin gun: python skins.py <folder with the sheets of the wide gun> <weapon folder>
The UV did not change, so a drawing on the side became 16% flatter. The sheet is bent the other way on the stock only:
the letters and the car get their proportions back, and the plain paint around them takes up the difference. The outline of the chart stays."""
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

OLD, GUN = Path(sys.argv[1]), Path(sys.argv[2])
N = 2048


def ease(points):
    """Source pixel of every pixel of the sheet, smooth and always growing. points: (pixel on the new sheet, pixel on the old one)."""
    a, b = np.array(points, float).T
    d = np.diff(b) / np.diff(a)
    m = np.r_[1, 2 * d[:-1] * d[1:] / (d[:-1] + d[1:]), 1]
    t = np.arange(N, dtype=float)
    i = np.clip(np.searchsorted(a, t, 'right') - 1, 0, len(a) - 2)
    h = a[i + 1] - a[i]
    s = np.clip((t - a[i]) / h, 0, 1)
    out = (2 * s**3 - 3 * s**2 + 1) * b[i] + (s**3 - 2 * s**2 + s) * h * m[i] + (3 * s**2 - 2 * s**3) * b[i + 1] + (s**3 - s**2) * h * m[i + 1]
    out = np.where((t < a[0]) | (t > a[-1]), t, out)
    assert (np.diff(out) > .2).all()
    return out


def bend(name, folder, rows, columns=None):
    old = np.asarray(Image.open(OLD / name))
    y, x = ease(rows), ease(columns) if columns else np.arange(N, dtype=float)
    my, mx = np.meshgrid(y, x, indexing='ij')
    new = cv2.remap(old, mx.astype('f4'), my.astype('f4'), cv2.INTER_LANCZOS4)
    keep = np.ones((N, N), bool)
    keep[8:612, 66:744] = False   # the chart of the stock
    new[keep] = old[keep]
    Image.fromarray(new).save(GUN / folder / name)
    print(name, 'changed', round(float((new != old).any(-1).mean()), 3))


# The two words sit between pixels 166 and 552 along the stock. They keep the front end of the word near the grip.
for sheet in ('T_KA47_BaseColor.png', 'T_KA47_ORM.png'):
    bend(sheet, 'Skins/Pryors', [(8, 8), (215, 162), (544, 554), (612, 612)])
# The car runs into the butt, so it is shortened by 7% and made 11% taller.
side = [(66, 66), (112, 122), (352, 338), (398, 398)]
other = [(398, 398), (446, 460), (692, 682), (744, 744)]
for sheet in ('T_Getaway.png', 'T_GetawayORM.png'):
    bend(sheet, 'Getaway', [(8, 8), (190, 162), (600, 602), (612, 612)], side + other[1:])

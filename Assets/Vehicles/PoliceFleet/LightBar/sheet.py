"""Draw the sheet of the roof light bar: python -B Assets/Vehicles/PoliceFleet/LightBar/sheet.py
One quarter of the bar is drawn and used four times. 18 pixels per cm. Rows: side of the lens, top, housing, feet."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).resolve().parent
SIZE, PX, UP = 1024, 18., 2
n = SIZE * UP
yy, xx = (np.mgrid[:n, :n] + .5) / UP
s, v = xx / PX, yy / PX  # cm along the bar from its middle, cm down the sheet
base = np.zeros((n, n, 3))
base[:] = 9, 10, 12
rough, metal, height, shade = np.full((n, n), .62), np.zeros((n, n)), np.zeros((n, n)), np.ones((n, n))
rng = np.random.default_rng(7)


def box(a, b, c, d, soft=.12):
    """1 inside, soft at the border. a..b along the bar, c..d down the sheet, in cm."""
    e = np.minimum(np.minimum(s - a, b - s), np.minimum(v - c, d - v))
    return np.clip(e / soft + .5, 0, 1)


def paint(mask, colour):
    base[:] += mask[..., None] * (np.array(colour, float) - base)


# lens, side: v 0..7. The drawing starts at the top edge of the lens
LENS = box(-9, 99, -9, 7.0)
paint(LENS, (5, 30, 118))
rough[LENS > .5] = .13
depth = np.clip((v - .3) / 6, 0, 1)
base *= 1 - .28 * (LENS * depth)[..., None]
#         from, to, how bright the reflector behind the lens is
CELLS = [(-3.4, 3.4, 1.), (4.6, 13.0, .3), (14.2, 21.6, .95), (22.8, 30.2, .95), (33.0, 40.0, .9), (41.4, 47.6, .55), (49., 62., .95)]
for a, b, light in CELLS:
    pocket = box(a, b, 1.3, 6.0)
    paint(pocket * .85, (4, 20, 84))
    face = box(a + .5, b - .5, 1.75, 5.55)
    t = np.clip((v - 1.75) / 3.8, 0, 1)
    tone = np.stack([20 + 62 * light * (1 - .55 * t), 66 + 100 * light * (1 - .5 * t), 172 + 80 * light * (1 - .3 * t)], -1)
    base += face[..., None] * .9 * (tone - base)
    lines = (np.cos(2 * np.pi * (v - 1.75) / .62) > .55) * face  # steps of the reflector
    base *= 1 - .16 * lines[..., None]
    for k in range(max(1, round((b - a) / 2.4))):  # the light sources
        at = a + (b - a) * (k + .5) / max(1, round((b - a) / 2.4))
        spot = np.exp(-(((s - at) / .42) ** 2 + ((v - 3.65) / .5) ** 2) ** 2)
        paint(spot * (.35 + .6 * light), (178, 214, 255))
    height -= pocket * .05
flute = np.cos(2 * np.pi * s / .55) * box(-9, 99, .9, 6.4, .5)
base *= 1 + .035 * flute[..., None]
height += .010 * flute
seam = box(31.45, 31.85, -9, 7.0) + box(-.16, .16, -9, 7.0)
paint(np.clip(seam, 0, 1), (3, 8, 26))
height -= .10 * np.clip(seam, 0, 1)
rim = box(-9, 99, 6.35, 7.0)
paint(rim * .6, (4, 18, 72))

# lens, top: v 8..20, from the edge to the middle line
TOP = box(-9, 99, 8, 20.5)
paint(TOP, (7, 40, 142))
rough[TOP > .5] = .16
for a, b, light in CELLS:
    lid = box(a, min(b, 47.), 9.2, 16.2, .5)
    base += lid[..., None] * .5 * (np.array([10 + 14 * light, 50 + 28 * light, 160 + 30 * light]) - base)
spine = box(-9, 99, 17.4, 20.5, .4)
paint(spine * .55, (4, 24, 96))
rib = box(-9, 44, 16.9, 17.3, .15)
height += .05 * rib
seam = np.clip(box(31.45, 31.85, 8, 20.5) + box(-.16, .16, 8, 20.5), 0, 1)
paint(seam, (3, 8, 26))
height -= .10 * seam

# housing: v 22..26. Bright strip under the lens, black below
HOUSE = box(-9, 99, 22, 27)
paint(HOUSE, (13, 14, 16))
rough[HOUSE > .5] = .48
strip = box(-9, 99, 22.1, 22.75, .06)
paint(strip, (150, 153, 158))
metal[strip > .5], rough[strip > .5] = 1, .34
groove = box(-9, 99, 22.75, 22.95, .06)
paint(groove, (3, 3, 4))
height -= .06 * groove
for at in (8, 24, 38):  # screws
    d = np.hypot(s - at, v - 24.4)
    head = np.clip((.36 - d) / .06 + .5, 0, 1)
    paint(head, (92, 95, 99))
    metal[head > .5], rough[head > .5] = 1, .38
    slot = head * np.clip((.06 - abs(s - at)) / .04 + .5, 0, 1)
    paint(slot, (8, 8, 9))
    shade *= 1 - .5 * np.clip((.55 - d) / .2, 0, 1) * (1 - head)
    height += .05 * head

# feet: v 29..40, rubber with a pad line at the bottom
FEET = box(-9, 99, 29, 41)
paint(FEET, (11, 12, 13))
rough[FEET > .5] = .7
for q in (31.5, 33.2):
    line = box(-9, 99, q, q + .18, .08)
    height -= .05 * line
    paint(line, (4, 4, 5))

# fine wear: gloss only, no scratches on the lens
grain = gaussian_filter(rng.standard_normal((n, n)), 3)
rough += .10 * grain / grain.std() * .25 * np.where(rough > .3, 1, .12)
base *= 1 + (.03 * grain / grain.std() * (rough > .3))[..., None]
gy, gx = np.gradient(gaussian_filter(height, 1.2), 1 / (PX * UP))
normal = np.stack([-gx, gy, np.ones_like(gx)], -1)  # OpenGL: green up
normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
save = lambda a, name: Image.fromarray(a.clip(0, 255).round().astype("u1")).resize((SIZE, SIZE), Image.BOX).save(HERE / f"T_PoliceLightBar_{name}.png")
save(base, "BaseColor")
save(normal * 127.5 + 127.5, "Normal")
save(np.stack([shade, rough.clip(.05, 1), metal], -1) * 255, "ORM")
print("sheet", SIZE)

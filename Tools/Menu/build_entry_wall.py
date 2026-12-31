"""Pictures of the menu opening: the cell wall, the paint of the logo, the crowbar and the number.

    python Tools/Menu/build_entry_wall.py

Reads the masks of the approved preview (.runtime/previews/pryors-entrada-01, whose fontes-arte/preparar.py takes them from
Assets/Interface/Brand) and writes Assets/Interface/Menu/Entry and Source/Pryors/UI/PryorsIntroPaint.inl.
Nothing is redrawn here: it only changes size and packing for the engine.
"""
from pathlib import Path
import json
import re

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as N

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / '.runtime/previews/pryors-entrada-01'
OUT = ROOT / 'Assets/Interface/Menu/Entry'
W, H = 1572, 672


def read(name):
    return np.asarray(Image.open(SRC / 'arte' / name).convert('RGB'))


def save(name, a):
    Image.fromarray(a).save(OUT / f'{name}.png')
    print(name, a.shape, a.dtype)


def fit(a, w, h):
    return np.asarray(Image.fromarray(a).resize((w, h), Image.LANCZOS))


# Powers of two, so the engine can keep smaller copies. The shader works in shares of the picture.
wall = read('parede.jpg')
save('T_EntryWall', fit(wall, 2048, 1024))
save('T_EntryPainted', fit(read('aprovada.jpg'), 2048, 1024))
save('T_EntryInk', fit(read('tinta.png'), 2048, 1024))
save('T_EntryMarks', read('riscos.png'))
# The light that falls on the wall, without its texture: linear, in square root to keep the dark.
light = (wall / 255.) ** 2.2
soft = cv2.resize(cv2.GaussianBlur(light, (0, 0), 9), (128, 64), interpolation=cv2.INTER_AREA)
save('T_EntryLight', (np.sqrt(np.clip(soft, 0, 1)) * 255 + .5).astype('uint8'))
# When the brush reaches each point, and to which run of paint it belongs. One texel per point of the logo.
order = np.fromfile(SRC / 'arte/chegada.bin', '<u2').reshape(H, W)
cv2.imwrite(str(OUT / 'T_EntryOrder.png'), order)
runs = np.fromfile(SRC / 'arte/ids.bin', 'u1').reshape(H, W)
save('T_EntryRuns', runs)

# Crowbar: its colour, and in the alpha the distance to its outline, 32 points of the logo to each side.
bar = json.loads((SRC / 'arte/barra.json').read_text())
a, b, c, d = bar['uv']
pad = 34
x0, y0, x1, y1 = a - pad, b - pad, c + pad, d + pad
S = 4
shape = np.zeros(((y1 - y0) * S, (x1 - x0) * S), 'uint8')
points = np.array([[(x - x0) * S, (y - y0) * S] for x, y in bar['c']])
cv2.fillPoly(shape, [np.round(points * 16).astype(int)], 255, shift=4)
inside = shape > 127
far = (N.distance_transform_edt(inside) - N.distance_transform_edt(~inside)) / S
colour = np.asarray(Image.open(SRC / 'arte/barra.png').convert('RGB').resize(((c - a) * 2, (d - b) * 2), Image.LANCZOS))
colour = np.pad(colour, ((pad * 2,) * 2, (pad * 2,) * 2, (0, 0)), 'edge')
rgba = np.dstack([fit(colour, 512, 1024), np.clip(cv2.resize(far, (512, 1024), interpolation=cv2.INTER_AREA) * 127.5 / 32 + 127.5, 0, 255).astype('uint8')])
save('T_EntryBar', rgba)
print('bar box', x0, y0, x1, y1)

# The number, scratched by hand: the strokes of cena.js, eleven cells of 74 units.
def strokes(path):
    """Lines of a path with M, L and C, all absolute."""
    out, at = [], None
    for kind, body in re.findall(r'([MLC])([^MLC]*)', path):
        v = np.array([float(n) for n in re.findall(r'-?[\d.]+', body)]).reshape(-1, 2)
        if kind == 'M':
            out.append([v[0]])
            at, v = v[0], v[1:]
        if kind == 'C':
            for p, q, r in v.reshape(-1, 3, 2):
                t = np.linspace(0, 1, 40)[1:, None]
                out[-1] += list((1 - t) ** 3 * at + 3 * t * (1 - t) ** 2 * p + 3 * t * t * (1 - t) * q + t ** 3 * r)
                at = r
        else:
            for p in v:
                out[-1].append(p)
                at = p
    return [np.array(line) for line in out]


text = (SRC / 'cena.js').read_text(encoding='utf8')
text = text[text.index('const MAO={'):text.index('};for(const k in MAO)')]
hand = {k.strip("'"): v for k, v in re.findall(r"('%'|\d):'(M[^']+)'", text)}
Z, CELL = 4, 74
sheet = np.zeros((141 * Z, 11 * CELL * Z), 'uint8')
for i, k in enumerate('0123456789%'):
    for line in strokes(hand[k]):
        dots = (line + [3 + i * CELL, 18.3]) * Z
        cv2.polylines(sheet, [np.round(dots * 16).astype(int)], False, 255, int(9.5 * Z), cv2.LINE_AA, 4)
rng = np.random.default_rng(7)
for _ in range(5200):
    x, y, z = rng.integers(sheet.shape[1]), rng.integers(sheet.shape[0]), rng.uniform(.4, 1.9) * Z
    p = sheet[y:y + int(z) + 1, x:x + int(z * 2) + 1]
    p[:] = (p * (1 - rng.uniform(0, .7))).astype('uint8')
save('T_EntryNumber', cv2.resize(sheet, (1024, 128), interpolation=cv2.INTER_AREA))

# Dust: one soft dot.
y, x = np.mgrid[:64, :64]
dot = np.clip(1 - np.hypot(x - 31.5, y - 31.5) / 31.5, 0, 1) ** 1.6
save('T_EntryDust', np.dstack([np.full((64, 64, 3), 255, 'uint8'), (dot * 255).astype('uint8')]))

data = json.loads((SRC / 'arte/pingos.json').read_text())
real = lambda v: f'{float(v):.6g}' + ('f' if '.' in f'{float(v):.6g}' else '.f')
rows = ',\n'.join('    ' + ', '.join('{' + ', '.join(real(p[k]) for k in 'xyhrn') + '}' for p in data['p'][i:i + 4])
                  for i in range(0, len(data['p']), 4))
(ROOT / 'Source/Pryors/UI/PryorsIntroPaint.inl').write_text(f'''// Written by Tools/Menu/build_entry_wall.py from the approved logo. Do not edit by hand.
// Runs of paint in points of the logo: middle, top, length, half width, and the share of the painting at which each one starts.
// 1 is the blow of the crowbar.
struct FPaintRun {{ float X, Top, Long, Half, Born; }};
constexpr FPaintRun PaintRuns[] = {{
{rows}}};
// Where the brush starts each of the six letters, and the end of the last one.
constexpr float LetterFrom[] = {{{', '.join(real(v) for v in data['letras'])}}};
''')
print('runs', len(data['p']), 'letters', data['letras'])

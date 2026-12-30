"""Every inventory icon shows the same shadow at its size in the grid.

Run: python -B Tests/icon_shadow.py
"""
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT / 'Assets/Interface/Inventory/V3'
SIZES = json.loads((V3 / 'sizes.json').read_text(encoding='utf-8'))
shadow = (V3 / 'shadow.cjs').read_text(encoding='utf-8')
DRAWN = {k.strip("'"): float(v) for k, v in re.findall(r"('?\w+'?):([\d.]+)", re.search(r'const drawn=\{(.*?)\}', shadow)[1])}
ONE_CELL = 37.2  # Longest side of a one-cell item, in pixels, with a cell of 70.
guns = dict(re.findall(r"'?([\w -]+)'?:'(\w+)'", ' '.join(re.findall(r'(?:const guns=|Object\.assign\(guns,)(\{.*?\})', (V3 / 'build.cjs').read_text(encoding='utf-8')))))
levels = re.findall(r"'([^']+)':\d+", re.search(r'const levels=\{(.*?)\}', (V3 / 'build.cjs').read_text(encoding='utf-8'))[1])
guns.update({f'{gun} L{n}': f'{guns[gun]}_L{n}' for gun in levels for n in range(3)})

# The sizes follow the footprints of the game.
heists = (ROOT / 'Source/Pryors/Gameplay/Heists/TierTwo.h').read_text(encoding='utf-8')
found = re.findall(r'\{\d+, HEIST_TEXT\("([^"]+)"\),\s*\d+, (\d), (\d), \d\}', heists)
assert len(found) > 20
for name, w, h in found:
    assert SIZES[name] == f'{w}x{h}', (name, SIZES[name], w, h)

entries = json.loads((V3 / 'textures.json').read_text(encoding='utf-8')) + json.loads((V3 / 'trials.json').read_text(encoding='utf-8'))
bad, seen = [], {}
for e in entries:
    if 'item' not in e:  # The level strokes are a mark, not an item.
        continue
    seen.setdefault(e['item'], e)
    if '/Hotbar/' in e['target'] or e['target'].endswith('_Trial'):
        seen[e['item']] = e
for item, e in seen.items():
    size = SIZES[item]
    drawn = size if isinstance(size, (int, float)) else DRAWN[size]
    source = ROOT / f'Assets/Equipment/Weapons/Icons2D/cutouts/{guns[item]}.png' if item in guns else V3 / f'Originals/{item}.png'
    art = Image.open(source).convert('RGBA').getchannel('A')
    k = 432 / max(art.size)
    art = np.asarray(art.resize((round(art.width * k), round(art.height * k)), Image.LANCZOS)) >= 96
    alpha = np.asarray(Image.open(V3 / e['file']).convert('RGBA'))[..., 3] / 255.
    # The opaque drawing and its rim give the scale: the crop is the one of the one-cell shadow.
    pad = np.pad(art, 70)
    d = nd.distance_transform_edt(~pad)
    q = np.full_like(d, 1e5)
    q[16:, 2:] = d[:-16, :-2]
    full = 1 - (1 - np.clip(9.57 - d, 0, 1)) * (1 - .92 * np.exp(-np.maximum(0, d - 6.9) ** 2 / 95.6)) * (1 - .9 * np.exp(-np.maximum(0, q - 5.2) ** 2 / 382.2))
    ys, xs = np.where(full * 255 > 4)
    crop = pad[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    s = 1 if e.get('framed') else min(alpha.shape[1] / crop.shape[1], alpha.shape[0] / crop.shape[0])
    w, h = min(alpha.shape[1], round(crop.shape[1] * s)), min(alpha.shape[0], round(crop.shape[0] * s))
    mask = np.zeros(alpha.shape, bool)
    y, x = (alpha.shape[0] - h) // 2, (alpha.shape[1] - w) // 2
    mask[y:y + h, x:x + w] = np.asarray(Image.fromarray(crop).resize((w, h)))
    step = ONE_CELL * drawn / (432 * s)  # Screen pixels in one pixel of the texture.
    away = nd.distance_transform_edt(~mask) * step
    ring = (away > 0) & (away < 16)
    bins = np.round(away[ring] / step * 2).astype(int)
    count = np.bincount(bins)
    used = count > 0
    at = np.arange(len(count))[used] * step / 2 - step / 2
    mean = np.bincount(bins, alpha[ring])[used] / count[used]
    steps = np.arange(0, 14, .25)
    curve = np.interp(steps, at, mean)
    reach = steps[np.argmax(curve < .1)]
    strength = np.interp(1, at, mean)
    if not (3.25 <= reach <= 4.25 and strength >= .75):
        bad.append((item, float(reach), round(float(strength), 2)))
assert not bad, bad
print(f'ICON_SHADOW PASS {len(seen)} icons with the same shadow')

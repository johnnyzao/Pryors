"""Check Porto's two imported charts against the points used by the game."""
import hashlib
import re
from pathlib import Path

from PIL import Image

root = Path(__file__).resolve().parents[1]
game = root / 'Source/Pryors/Gameplay'
maps = (game / 'PryorsMaps.cpp').read_text(encoding='utf8')
span, west, north = map(int, re.search(r'FChart Twin\{(\d+),(-?\d+),(\d+),', maps).groups())
data = (game / 'PryorsTwinData.h').read_text(encoding='utf8')
points = []
for group in ('Entries', 'Loot', 'Sites', 'Shops', 'Quays', 'Parking'):
    rows = data.split(f'Twin{group}[]={{')[1].split('};')[0]
    for row in rows.strip().splitlines():
        _, x, y, *_ = row.split(',')
        points.append((group, float(x), float(y)))
for kind in ('Chart', 'Mini'):
    name = 'PortoGaia' + kind
    src = root / f'Assets/Interface/HUD/{name}.png'
    package = root / f'Content/Pryors/Art/HUD/{name}.uasset'
    # Unreal stores the source file fingerprint in its import metadata.
    digest = hashlib.md5(src.read_bytes()).hexdigest().encode()
    assert digest in package.read_bytes().lower(), f'Reimport {name} with -PortoCharts'
    with Image.open(src) as image:
        assert image.width * 368 == image.height * 480
        for group, x, y in points:
            u = (100 * y - west) / span
            v = (north - 100 * x) / span
            pixel = round(u * image.width), round(v * image.width)
            assert 0 <= pixel[0] < image.width and 0 <= pixel[1] < image.height, (group, x, y)
            r, g, b, a = image.getpixel(pixel)
            assert a and b - r < 60, (name, group, x, y, pixel)
    print(f'PASS {name}: source matches package, {len(points)} positions on land or bridge')

"""Verify Porto's six terrain patches and placements without loading the editor."""
import math
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from Tools import porto_squares as squares
from Tools import porto_square_north, porto_square_south


def check(site, triangles):
    module = porto_square_north if site <= 3 else porto_square_south
    expected = [3850, 2695, 2695, 2700, 2695, 2695][site-1]
    area = 0
    objects = []

    def face(key, points):
        nonlocal area
        assert all(math.isfinite(x) for p in points for x in p)
        path = root / 'Content/Pryors' / (squares.MATERIALS[key]+'.uasset')
        assert path.is_file(), path
        signed = sum(p[0]*q[1]-p[1]*q[0] for p, q in zip(points, points[1:]+points[:1]))
        assert signed >= -1e-8, (site, key, signed)
        area += signed/2

    def place(kind, x, y, z, yaw, size):
        assert all(math.isfinite(n) for n in (x, y, z, yaw))
        assert (min(size) if kind == 'Box' else size) > 0
        objects.append(kind)

    if site <= 3:
        w, h = (35, 27.5) if site == 1 else (27.5, 24.5)
        module._paving(site, triangles, face, w, h)
    else:
        module._paving(site, triangles, face)
    assert abs(area-expected) < .001, (site, area)
    module.build(site, triangles, lambda *args: None, place)
    assert objects.count('Bench') == [4,5,6,0,0,0][site-1]
    assert objects.count('Bollard') == (17 if site == 1 else 0)
    assert objects.count('StreetLamp') == (6 if site <= 3 else 0)
    assert sum(objects.count(k) for k in ('Oak','Olive','Cork')) == [0,5,10,8,11,6][site-1]
    print(f'Square {site}: {area:.1f} m2, {len(objects)} placements')


if __name__ == '__main__':
    for site, _, _, triangles in squares.sites():
        check(site, triangles)

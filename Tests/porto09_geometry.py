"""Verify the Porto 09 interchange without launching the editor."""
import gzip
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'Assets/Maps/PortoGaia/Porto09'


def check():
    with gzip.open(SOURCE / 'geometry.json.gz', 'rt') as stream:
        data = json.load(stream)
    assert set(data['groups']) == {'Hall', 'Joinery', 'Apron', 'Aliados'}
    triangles = 0
    for group, slots in data['groups'].items():
        for material, rows in slots.items():
            assert rows and len(rows) % 3 == 0
            for i in range(0, len(rows), 3):
                a, b, c = rows[i:i+3]
                assert all(math.isfinite(x) for x in a+b+c)
                area = (b[3]-a[3])*(c[4]-a[4]) - (c[3]-a[3])*(b[4]-a[4])
                assert abs(area) > 1e-8, (group, material, i)
                if group in ('Hall', 'Joinery'):
                    assert all(abs(p[0]) <= 1700 and abs(p[1]) <= 1000 for p in (a,b,c))
                triangles += 1
    assert triangles < 55000
    boxes = data['boxes']
    assert 'Joinery' not in boxes
    steps = sorted((row for row in boxes['Hall'] if abs(row[4]-.35)<1e-6),key=lambda row:-row[1])
    assert len(steps) == 7
    for i, row in enumerate(steps):
        assert math.isclose(row[2]+row[5]/2, .1*(i+1))
        assert math.isclose(row[1], 9.6-.35*i)
    strips = boxes['Aliados']
    assert len(strips) == 28 and all(6.6 <= row[3] <= 8 for row in strips)
    assert math.isclose(sum(row[4] for row in strips), math.hypot(6,41))
    for row in strips:
        assert math.isclose(row[0]*41, row[1]*6)
    print(f'PASS Porto09: {triangles} triangles, finite UVs, footprint, steps and avenue')


if __name__ == '__main__':
    check()

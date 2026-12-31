"""Check the refrigerator door seams and wear layers directly in the exported FBX files."""
from pathlib import Path
import struct
import zlib
import numpy as np

ROOT = Path(__file__).resolve().parents[1] / 'Assets/Environments/Homes'


def triangles(path):
    data = path.read_bytes()

    def array(key, dtype):
        offset = data.index(key) + len(key)
        count, compressed, length = struct.unpack_from('<III', data, offset)
        raw = data[offset + 12:offset + 12 + length]
        return np.frombuffer(zlib.decompress(raw) if compressed else raw, dtype=dtype, count=count)

    points = array(b'\x08Verticesd', '<f8').reshape(-1, 3)
    indices = array(b'PolygonVertexIndexi', '<i4')
    ends = np.flatnonzero(indices < 0)
    indices = np.where(indices < 0, ~indices, indices)
    return points[[[indices[i], indices[k - 1], indices[k]]
                   for i, j in zip(np.r_[0, ends[:-1] + 1], ends) for k in range(i + 2, j + 1)]]


def overlaps(a, b):
    # A shared edge is fine. A positive area on both sides of every separating axis is not.
    for shape in (a, b):
        for x, y in zip(shape, np.roll(shape, 1, axis=0)):
            dx, dy = y - x
            if np.hypot(dx, dy) < 1e-8:
                return False
            axis = np.array([-dy, dx]) / np.hypot(dx, dy)
            u, v = a @ axis, b @ axis
            if min(u.max(), v.max()) - max(u.min(), v.min()) < .00001:
                return False
    return True


def check(name, lod, axis, depth, left, right, bottom, top):
    folder = 'Third/fbx' if 'Access' in name else 'Kitchen/bays'
    mesh = triangles(ROOT / folder / f'SM_{name}_LOD{lod}.fbx')
    horizontal = 1 - axis
    x, z = mesh[:, :, horizontal].mean(1), mesh[:, :, 2].mean(1)
    mask = ((abs(mesh[:, :, axis] - depth) < .004).all(1) &
            (np.ptp(mesh[:, :, axis], axis=1) < .00001) &
            (left < x) & (x < right) & (bottom < z) & (z < top))
    faces = mesh[mask]
    if name != 'ThirdPatina' or lod < 2:
        assert len(faces) >= 4, (name, lod)
    if name.endswith(('Fridge', 'Split')):
        # Each of the two doors and the strip between them must still be present.
        panels = faces[np.ptp(faces[:, :, horizontal], axis=1) > .55, :, 2]
        bounds = sorted(set((round(float(p.min()), 4), round(float(p.max()), 4)) for p in panels))
        assert len(bounds) == 3 and bounds[0][1] == bounds[1][0] and bounds[1][1] == bounds[2][0], (name, lod, bounds)
    for i, a in enumerate(faces):
        for b in faces[:i]:
            if abs(a[0, axis] - b[0, axis]) < .0001:
                assert not overlaps(a[:, [horizontal, 2]], b[:, [horizontal, 2]]), (name, lod, a, b)
    print(name, lod, len(faces), 'faces OK')


def check_entry_mat():
    import json
    folder = ROOT / "Dressing/Sets"
    rule = json.loads((folder / "prop.json").read_text())["meshes"]["_Mat"]
    assert rule["lod_screen"] == [1., .72, .19]
    package = ROOT.parents[2] / "Content/Pryors/Environments/Homes/Dressing" / (rule["asset_name"] + ".uasset")
    assert package.is_file(), package
    for level, count in enumerate((180, 36, 12)):
        mesh = triangles(folder / "fbx" / f"SM_HomeSet_Mat_L{level}.fbx")
        assert len(mesh) == count
        assert np.allclose(np.ptp(mesh.reshape(-1, 3), axis=0)[:2], [1.18, .63], atol=.0001)
        # Thin horizontal ribs may only appear at close range.
        ribs = (np.ptp(mesh[:, :, 0], axis=1) > 1.) & (np.ptp(mesh[:, :, 1], axis=1) < .008) & (mesh[:, :, 2].min(1) > .022)
        assert bool(ribs.any()) == (level == 0), level


if __name__ == '__main__':
    check_entry_mat()
    for level in range(3):
        check('ThirdFridge', level, 0, -19.54257, 6.21, 6.87, .14, 1.81)
        check('SecondFridge', level, 1, 10.3, -13.7, -13, .14, 1.81)
        check('BrickSplit', level, 1, 18.005, 3.6, 4.3, .14, 1.81)
        check('ThirdPatina', level, 0, -19.538, 6.2, 6.87, .14, 1.81)
        check('ThirdAccess_BanditMarks', level, 1, 1.995, -20.4, -14, -.1, 1.3)

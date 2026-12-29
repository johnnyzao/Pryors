"""Verify the frozen Sturm against its repair, including the game's face and skin indexing rules."""
import argparse
import hashlib
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools/Atelier/CarBody"))
from fvc import read


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def corners(path):
    data = path.read_bytes()
    assert data[:4] == b"FVS1"
    levels, = struct.unpack_from("<I", data, 4)
    assert levels == 4
    counts = []
    pos = 8
    for level in range(levels):
        length, = struct.unpack_from("<I", data, pos)
        counts.append(length)
        pos += 4 + 4*length
    assert pos == len(data)
    return counts


def decisions(data):
    # See ReadGeometry in PryorsFleetMeshes.cpp. The same face-level decisions
    # must be taken before and after the repair for each original FVS triplet.
    tri = data.reshape(-1, 3, 8)
    a, b, c = tri[:, :, :3].transpose(1, 0, 2)
    face = np.cross(c-a, b-a)
    tiny = (face*face).sum(1) < np.float32(1.e-6)
    reverse = (face*tri[:, :, 3:6].sum(1)).sum(1) < 0
    return np.stack((tiny, reverse))


def verify(old_file, new_file, count):
    old, new = map(read, (old_file, new_file))
    assert list(old) == list(new)
    positions = [[], []]
    changed = moved = 0
    for part in old:
        (p, source), (q, target) = old[part], new[part]
        assert p.tobytes() == q.tobytes() and len(source) == len(target)
        for (src, a), (dst, b) in zip(source, target):
            assert src == dst and a.shape == b.shape and np.isfinite(b).all()
            assert a[:, 6:].tobytes() == b[:, 6:].tobytes()
            positions[0].append(a[:, :3] + p)
            positions[1].append(b[:, :3] + q)
            if part != "Body" or src != "paint" or "Bay" in new_file.name:
                assert a.tobytes() == b.tobytes()
                continue
            assert np.array_equal(decisions(a), decisions(b))
            changed += int((a[:, 3:6] != b[:, 3:6]).any(1).sum())
            moved += int((a[:, :3] != b[:, :3]).any(1).sum())
    old_pos, new_pos = map(np.vstack, positions)
    assert len(old_pos) == len(new_pos) == count
    # Every old shared point must still coincide. Two points may not collapse
    # onto a single new point either, including across independent sections.
    a, ix = np.unique(old_pos, axis=0, return_inverse=True)
    b, iy = np.unique(new_pos, axis=0, return_inverse=True)
    assert len(a) == len(b) == len(np.unique(np.c_[ix.ravel(), iy.ravel()], axis=0))
    displacement = np.linalg.norm(old_pos-new_pos, axis=1)
    assert displacement.max() < .14002 and np.array_equal(old_pos[:, 0], new_pos[:, 0])
    assert np.array_equal(old_pos.min(0), new_pos.min(0))
    assert np.array_equal(old_pos.max(0), new_pos.max(0))
    if "Bay" in new_file.name:
        assert digest(old_file) == digest(new_file)
    return dict(skin_corners=count, normal_corners_changed=changed, position_corners_changed=moved,
                max_shift_mm=float(10*displacement.max()), original=digest(old_file), result=digest(new_file))


def shoulder(path):
    """Sample the outer shoulder at 90 cm, where the highlight used to break."""
    faces = dict(read(path)["Body"][1])["paint"].reshape(-1, 3, 8).astype(float)
    # Intersect a lateral ray with the x-z projection and take the driver's side.
    faces = faces[(faces[:, :, 2].min(1) <= 90) & (faces[:, :, 2].max(1) >= 90)]
    a, b, c = faces[:, :, [0, 2]].transpose(1, 0, 2)
    u, v = b-a, c-a
    det = u[:, 0]*v[:, 1] - u[:, 1]*v[:, 0]
    det[abs(det) < 1e-8] = np.nan
    samples = []
    for x in range(-115, -96):
        d = [x, 90] - a
        j = (d[:, 0]*v[:, 1] - d[:, 1]*v[:, 0])/det
        k = (d[:, 1]*u[:, 0] - d[:, 0]*u[:, 1])/det
        weights = np.c_[1-j-k, j, k]
        hit = (weights >= -1e-8).all(axis=1)
        points = np.einsum("ij,ijk->ik", weights[hit], faces[hit])
        normal = points[points[:, 1].argmin(), 3:6]
        samples.append(normal / np.linalg.norm(normal))
    return np.linalg.norm(np.diff(samples, n=2, axis=0), axis=1).max()


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--fleet", type=Path, default=ROOT / "Content/Pryors/Fleet")
    args = parser.parse_args()
    report = {}
    for base in ("lambo", "lamboBay"):
        skin = ROOT / "Content/Pryors/Fleet" / (base + ".fvs")
        report[skin.name] = digest(skin)
        for suffix, count in zip(("", "LOD1", "LOD2", "LOD3"), corners(skin)):
            name = base + suffix + ".fvc"
            report[name] = verify(args.source / name, args.fleet / name, count)
            print(name, count, "skin corners, max shift", round(report[name]["max_shift_mm"], 4), "mm")
    assert report["lambo.fvc"]["normal_corners_changed"] > 0
    old = shoulder(args.source / "lambo.fvc")
    new = shoulder(args.fleet / "lambo.fvc")
    print("Shoulder normal second difference per cm squared", old, new)
    assert new < old * .5, "Rear shoulder still breaks the reflection"
    print("PASS all levels, parts, slots, pivots, UVs, shared positions, extents and skin indexing")


if __name__ == "__main__":
    run()

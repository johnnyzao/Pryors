"""Check the light game files of a car with its own atlas: python -B Tests/car_light.py lambo [--fleet FOLDER]

Same parts, hinges and outside as the undressed car, lamps on both sides in every level, texture in its place and the triangle budget.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import label
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools/Atelier/CarBody"))
from fvc import plain, read  # noqa: E402

BUDGET = {"": 42000, "LOD1": 28000, "LOD2": 13000, "LOD3": 9000}
OFF = {"": .45, "LOD1": 1.5, "LOD2": 4., "LOD3": 7.}  # cm that 99.5 % of the painted skin may move
SLOTS = {"paint", "window", "glass", "rubber", "LampRun", "LampHead", "LampTail", "LampBrake", "LampReverse", "Bay272A30"}


def dots(p, step=2.):
    """Points on the faces, and the side each looks to."""
    n = np.cross(p[:, 2] - p[:, 0], p[:, 1] - p[:, 0])
    size = np.linalg.norm(p - np.roll(p, 1, 1), axis=2).max(1)
    out, way = [], []
    for k in np.unique(np.clip(np.ceil(size / step), 1, 40).astype(int)):
        pick = np.clip(np.ceil(size / step), 1, 40).astype(int) == k
        i, j = np.array([(i, j) for i in range(k + 1) for j in range(k + 1 - i)]).T / k
        q = p[pick]
        out.append((q[:, None, 0] + i[None, :, None] * (q[:, 1] - q[:, 0])[:, None] + j[None, :, None] * (q[:, 2] - q[:, 0])[:, None]).reshape(-1, 3))
        way.append(np.repeat(n[pick], len(i), 0))
    return np.vstack(out), np.vstack(way)


def away(points, faces):
    """Distance from each point to the nearest place on the faces."""
    a, b, c = faces[None, :, 0], faces[None, :, 1], faces[None, :, 2]
    n = np.cross(b - a, c - a)
    n = n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
    out = []
    for q in np.array_split(points, max(1, len(points) // 100)):
        q = q[:, None]
        height = ((q - a) * n).sum(2)
        inside = np.ones(height.shape, bool)
        best = np.full(height.shape, np.inf)
        for u, v in ((a, b), (b, c), (c, a)):
            e = v - u
            inside &= (np.cross(e, q - u) * n).sum(2) >= 0
            t = np.clip(((q - u) * e).sum(2) / np.maximum((e * e).sum(2), 1e-12), 0, 1)
            best = np.minimum(best, np.linalg.norm(q - u - t[..., None] * e, axis=2))
        out.append(np.where(inside, abs(height), best).min(1))
    return np.concatenate(out)


def covered(points, faces):
    """Points of the side with a face straight in front of them, such as the pillar behind a closed door."""
    side = np.sign(points[:, 1])[:, None]
    a, b, c = (faces[None, :, k][..., [0, 2]] for k in range(3))
    q = points[:, None][..., [0, 2]]
    turn = lambda u, v: (v - u)[..., 0] * (q - u)[..., 1] - (v - u)[..., 1] * (q - u)[..., 0]
    s = np.stack([turn(b, c), turn(c, a), turn(a, b)])
    whole = s.sum(0)
    inside = ((s >= 0).all(0) | (s <= 0).all(0)) & (abs(whole) > 1e-6)
    depth = np.einsum("kij,jk->ij", s, faces[:, :, 1]) / np.where(inside, whole, 1)
    return (inside & (depth * side > abs(points[:, 1])[:, None] + .1)).any(1)


def shut_lines(near, far, coat, room=.8):
    """How far the edges of doors, bonnet and boot lid moved away from their place in a simplified level: (cm, part, place) of the worst."""
    body = ("Body", "Hood", "Front-1", "Front1", "Rear-1", "Rear1", "Boot")
    faces = lambda parts, n: np.concatenate([v[:, :3].reshape(-1, 3, 3) + parts[n][0] for k, v in parts[n][1] if k == "paint"]).astype(float)
    def edge_points(n):  # corners of the coloured skin that look outwards
        v = np.concatenate([v for k, v in near[n][1] if k == "paint"]).reshape(-1, 3, 8)
        p = v[:, :, :3] + near[n][0]
        at = (v[:, :, 6:].mean(1) * len(coat)).astype(int).clip(0, len(coat) - 1)
        c = p.mean(1) - [0, 0, 70]
        out = (v[:, :, 3:6].mean(1) * c / np.array([220, 80, 50.]) ** 2).sum(1) > 0
        return np.unique(p[(coat[at[:, 1], at[:, 0]] > 128) & out].reshape(-1, 3).round(2), axis=0).astype(float)
    old = {n: edge_points(n) for n in body}
    found = []
    for n in body:
        others = np.vstack([old[k] for k in body if k != n])
        edge = old[n][cKDTree(others).query(old[n], distance_upper_bound=room)[0] < room]
        edge = edge[~covered(edge, np.concatenate([faces(near, k) for k in body if k != n]))]
        d = away(edge, faces(far, n))
        found += [(float(x), n, p.round().astype(int).tolist()) for x, p in zip(d, edge)]
    return sorted(found, reverse=True)


def outside(parts, coat, step=1.):
    """The car seen from above, both sides and both ends, one point per cm: 1 coloured skin, 0 other faces of the drawn texture, -1 anything else."""
    p, kind = [], []
    for n, (pivot, sections) in parts.items():
        for k, v in sections:
            t = v.reshape(-1, 3, 8).astype(float)
            p.append(t[:, :, :3] + pivot)
            at = (t[:, :, 6:].mean(1) * len(coat)).astype(int).clip(0, len(coat) - 1)
            kind.append((coat[at[:, 1], at[:, 0]] > 128).astype(int) if k == "paint" and not n.startswith("Roda_") else np.full(len(t), -1))
    p, kind, views = np.concatenate(p), np.concatenate(kind), []
    for axis, way in ((2, 1), (1, 1), (1, -1), (0, 1), (0, -1)):
        u, v = [k for k in range(3) if k != axis]
        q, high = p[:, :, [u, v]] / step + [260, 260], p[:, :, axis] * way
        a, b, c = q[:, 0], q[:, 1], q[:, 2]
        whole = (b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]
        depth, seen = np.full((520, 520), -1e9), np.full((520, 520), -1)
        low, top = np.ceil(q.min(1)).astype(int), np.floor(q.max(1)).astype(int)
        for f in np.flatnonzero((abs(whole) > 1e-6) & (low <= top).all(1)):
            x, y = np.arange(low[f, 0], top[f, 0] + 1)[:, None], np.arange(low[f, 1], top[f, 1] + 1)[None]
            s = ((x - a[f, 0]) * (c[f, 1] - a[f, 1]) - (y - a[f, 1]) * (c[f, 0] - a[f, 0])) / whole[f]
            t = ((b[f, 0] - a[f, 0]) * (y - a[f, 1]) - (b[f, 1] - a[f, 1]) * (x - a[f, 0])) / whole[f]
            z = high[f, 0] + s * (high[f, 1] - high[f, 0]) + t * (high[f, 2] - high[f, 0])
            box = np.s_[low[f, 0]:top[f, 0] + 1, low[f, 1]:top[f, 1] + 1]
            new = (s >= 0) & (t >= 0) & (s + t <= 1) & (z > depth[box])
            depth[box][new], seen[box][new] = z[new], kind[f]
        views.append(seen)
    return np.array(views)


def come_through(near, far):
    """cm2 of the coloured skin, away from its edges, where a simplified level shows another sheet: (size, view, two coordinates of its middle) of each patch, the largest first."""
    core = near == 1
    for axis in (1, 2):
        core = core & np.roll(near == 1, 2, axis) & np.roll(near == 1, -2, axis)
    found = []
    for bad, name in zip(core & (far == 0), ("above", "right", "left", "front", "rear")):
        spots, count = label(bad, np.ones((3, 3)))
        found += [(int((spots == k).sum()), name, (np.argwhere(spots == k).mean(0) - 260).round().astype(int).tolist()) for k in range(1, count + 1)]
    return sorted(found, reverse=True)


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("car")
    a.add_argument("--fleet", type=Path, default=ROOT / "Content/Pryors/Fleet")
    a = a.parse_args()
    name = a.car.capitalize()
    atlas = {k: Image.open(ROOT / f"Assets/Vehicles/{name}/Atlas/T_{name}_{k}.png") for k in ("Base", "Normal", "Mask")}
    sizes = {i.size for i in atlas.values()}
    assert len(sizes) == 1 and atlas["Base"].mode == atlas["Mask"].mode == "RGBA" and atlas["Normal"].mode == "RGB", "atlas"
    size = sizes.pop()[0]
    assert size <= 2048, "no 4K textures"
    coat = np.asarray(atlas["Base"])[..., 3]
    full = {f: read(plain(a.car) / f"{a.car}{f}.fvc") for f in ("", "Bay")}
    skin = lambda parts, own: np.vstack([v[:, :3].reshape(-1, 3, 3) + pv for n, (pv, s) in parts.items() for k, v in s if own(n, k, v)]).astype(float)
    before = skin({**{"Bay" + n: v for n, v in full["Bay"].items() if n in ("Boot", "Hood")}, **full[""]}, lambda n, k, v: k == "paint" and not n.startswith("Roda_"))
    for level, most in BUDGET.items():
        now = {f: read(a.fleet / f"{a.car}{f}{level}.fvc") for f in ("", "Bay")}
        total, lamps, painted = 0, {}, []
        for f in now:
            assert list(now[f]) == list(full[f]), (level, f, list(now[f]))
            for n, (pivot, sections) in now[f].items():
                np.testing.assert_allclose(pivot, full[f][n][0], atol=.001, err_msg=n)
                # a face of the other side would swing with the wrong hinge (mirrors open with the doors, so only the struts are held to it)
                if n.startswith(("base", "rod")):
                    box = lambda part: np.vstack([v[:, :3] for _, v in part[1]])
                    a_, b_ = box(full[f][n]), box(now[f][n])
                    assert (b_.min(0) > a_.min(0) - .5).all() and (b_.max(0) < a_.max(0) + .5).all(), (level, n, "faces of another part")
                assert len({k for k, _ in sections}) == len(sections) <= 40
                radius = {}
                for k, v in sections:
                    assert k in SLOTS, k
                    assert np.isfinite(v).all() and len(v) % 3 == 0 and len(v)
                    np.testing.assert_allclose(np.linalg.norm(v[:, 3:6], axis=1), 1, atol=.01, err_msg=f"{level} {n} {k}")
                    uv = v[:, 6:]
                    assert (uv == -1).all() if k in ("window", "glass") else ((uv >= 0) & (uv <= 1)).all(), (level, n, k)
                    total += len(v) // 3
                    radius[k] = np.hypot(v[:, 0], v[:, 2]).max()
                    if k.startswith("Lamp"):
                        lamps.setdefault(k, set()).update(np.sign(v[:, 1] + pivot[1]).astype(int))
                    if k == "paint" and not n.startswith("Roda_"):
                        p = v[:, :3].reshape(-1, 3, 3) + pivot
                        at = (uv.reshape(-1, 3, 2).mean(1) * size).astype(int).clip(0, size - 1)
                        painted.append(p[coat[at[:, 1], at[:, 0]] > 128].astype(float))
                if n.startswith("Roda_"):
                    assert abs(radius["rubber"] - pivot[2]) < .01 + OFF[level] / 4, (level, n, radius)
                    assert radius["paint"] + 1 < radius["rubber"], (level, n, radius)
        assert total <= most, (level, total)
        assert set(lamps) == {k for k in SLOTS if k.startswith("Lamp")} and all({-1, 1} <= s for s in lamps.values()), (level, lamps)
        painted = np.vstack(painted)
        old, new = dots(before), dots(painted)
        worst = []
        for (p, _), (q, _) in ((new, old), (old, new)):
            worst.append(np.percentile(cKDTree(q).query(p[:: max(1, len(p) // 60000)])[0], 99.5))
        # points stand up to 2 cm apart: two copies of one surface already measure about 1 cm
        print(f"{level or 'LOD0':5} {total:6} triangles, paint {len(painted):5}, away from the full car {worst[0]:.2f} cm, full car away from it {worst[1]:.2f} cm")
        assert worst[0] < 1.2 + OFF[level], (level, worst)
        assert worst[1] < 1.6 + OFF[level] * (1 if not level else 1.5), (level, worst)
        ends = [np.array([every.min((0, 1)), every.max((0, 1))]) for every in (skin({**x[""], **{"Bay" + n: v for n, v in x["Bay"].items()}}, lambda *_: True) for x in (full, now))]
        if level in ("LOD2", "LOD3"):
            patches = come_through(seen, outside(now[""], coat))
            print("      other sheets through the coloured skin, cm2:", sum(x[0] for x in patches), patches[:3])
            moved = shut_lines(reference, now[""], coat)
            print(f"      shut lines moved {moved[0][0]:.2f} cm at most, {moved[len(moved) // 100][0]:.2f} for 99 %", moved[:3])
            if "FAR_SHUT" in (ROOT / f"Tools/Atelier/CarBody/cars/{a.car}/look.py").read_text(encoding="utf8"):  # accepted cars from before it are only measured
                assert moved[0][0] < 1, (level, "a door, the bonnet or the boot lid opens a gap from far away", moved[:5])
                assert not patches or patches[0][0] <= 25, (level, "a dark sheet comes through the paint", patches[:5])
        elif not level:
            reference, seen = now[""], outside(now[""], coat)
        off = abs(ends[0] - ends[1]).max()
        assert off < .3 + OFF[level], (level, "outline", off)
    print("PASS", a.car, "light files, atlas", size)


if __name__ == "__main__":
    main()

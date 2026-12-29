"""Fit the Sturm shoulder and roof rail to the original drawn panels and transfer to the installed levels.

Run on a fresh game_car.py fleet before installation. Writes only to a new output directory.
"""
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "Tools/Atelier/CarBody"))
from fvc import read, write

R = 2 ** -.5
AXES = np.array([[1., 0., 0.], [0., R, R], [0., -R, R]])


def smooth(a, b, x):
    s = np.clip((x-a)/(b-a), 0., 1.)
    return s*s*(3.-2.*s)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1.e-12)


def zone(data, pillar, fit):
    x, y, z, nx, ny, nz = data.T
    if pillar:
        # Only the painted blue roof rail, bounded by the windscreen trim and door seal.
        return (smooth(12, 31, x)*smooth(103, 87, x)*smooth(43, 52, -y)*smooth(79, 84, z)
                * smooth(.65, 1., nz-ny))
    # Leave the intake shoulder, wheel return, rear crease and engine pocket alone.
    # The rear corner of the triangular trim at (-104, 93) separates two layers.
    wake = smooth(94., 92.5, z) + (1-smooth(94., 92.5, z))*smooth(-103., -114., x)
    if fit:
        wake = np.where((x > -104.) & (z > 93.01), 0., 1.)
    top = smooth(100., 94., z) if fit else smooth(96., 92., z)
    # A separate, rising panel above the rear wheel meets the shoulder along a
    # sharp crease. Its downward normal fan must not be averaged into the arch.
    if not fit:
        rising = smooth(-132., -121., x)*smooth(-106., -113., x)*smooth(.31, .48, -ny)
        top *= 1. - smooth(91.5, 92.5, z)*smooth(0., -.08, nx)*rising
    return (smooth(-204, -181, x)*smooth(-72., -95., x)*smooth(58., 73., z)*top
            *smooth(67., 77., -y)*smooth(.82, 1.05, nz-ny)*smooth(.0, .22, -ny)*wake)


def reference(pillar):
    # The game no longer has the original trim slots. Recover membership from
    # the full-resolution panels, keeping distinct normal fans at a shared point.
    pivot, sections = read(ROOT / "Assets/Vehicles/Lambo/Plain/lambo.fvc")["Body"]
    assert not pivot.any()
    data = dict(sections)["Bay182037" if pillar else "paint"][:, :6].astype(float)
    data = np.unique(data[data[:, 1] < 0], axis=0)
    return data[zone(data, pillar, True) > 0.]


def fit_patch(q, source, pillar):
    """Local height fit in a 45-degree section. Fit positions and both first derivatives together."""
    p = source[:, :3] @ AXES.T
    n = source[:, 3:6] @ AXES.T
    target = q[:, :3] @ AXES.T
    scale = np.array([14., 6.]) if pillar else np.array([11., 6.5])
    # The rail runs diagonally in the section. Follow the run of its centreline.
    skew = -.425 if pillar else 0.
    corrected = []
    for pos in target:
        rel = p - pos
        x = rel[:, 0] / scale[0]
        z = (rel[:, 1] - skew * rel[:, 0]) / scale[1]
        distance = x*x + z*z
        keep = distance < 10.
        x, z = x[keep], z[keep]
        v = rel[keep, 2]
        h = n[keep]
        sx = -(h[:, 0] + skew*h[:, 1])/h[:, 2] * scale[0]
        sz = -h[:, 1]/h[:, 2] * scale[1]
        a = np.ones_like(x)
        o = np.zeros_like(x)
        basis = np.c_[a,x,z,x*x,x*z,z*z,x*x*x,x*x*z,x*z*z,z*z*z]
        dx = np.c_[o,a,o,2*x,z,o,3*x*x,2*x*z,z*z,o]
        dz = np.c_[o,o,a,o,x,2*z,o,x*x,2*x*z,3*z*z]
        # Do not let a tightly sampled seam dominate the much wider adjacent panels.
        w = np.exp(-.5 * distance[keep])
        derivative = .18 if pillar else .24
        design = np.vstack([basis, derivative*dx, derivative*dz])
        rhs = np.r_[v, derivative*sx, derivative*sz]
        reg = np.diag([.001,.001,.001,.005,.005,.005,.1,.1,.1,.1])
        for iteration in range(3):
            left = design.T * np.tile(w, 3)
            b = np.linalg.solve(left @ design + reg, left @ rhs)
            # Huber weighting reduces outliers near the triangular intake and the rail foot.
            residual = np.linalg.norm((design @ b - rhs).reshape(3, -1), axis=0)
            w = np.exp(-.5 * distance[keep]) / np.maximum(1., residual/.55)
        du, dv = b[1:3]/scale
        normal = unit(np.array([skew*dv-du, -dv, 1.]) @ AXES)
        corrected.append(np.r_[b[0], normal])
    result = np.asarray(corrected)
    if pillar:
        # The rail has only three longitudinal rows. A local fit over the two
        # occasional intermediate vertices creates a tooth where those rows meet.
        # Use a continuous, ruled normal field across the full width of the rail.
        def rails(points):
            x, y, z = points[:, :3].T
            u = (x - 65.) / 40.
            v = (z + y + .68*(x - 65.) - 30.) / 14.
            return np.c_[np.ones_like(u), u, u*u, u*u*u, v, v*u, v*u*u]
        a = rails(source)
        weight = np.ones(len(a))
        for _ in range(5):
            co = np.linalg.lstsq(a * weight[:, None], source[:, 3:6] * weight[:, None], rcond=None)[0]
            weight = 1. / np.maximum(1., np.linalg.norm(unit(a @ co) - source[:, 3:6], axis=1)/.035)
        result[:, 1:] = unit(rails(q) @ co)
    return result


def correct(data, source, pillar, adjacent):
    # Compute one answer for both halves, then reflect it back into place.
    work = data[:, :6].astype(float)
    sign = np.where(work[:, 1] > 0., -1., 1.)
    work[:, 1] *= sign
    work[:, 4] *= sign
    weight = zone(work, pillar, False)
    ids = np.flatnonzero(weight > 0.)
    scale = np.array([1.,1.,1.,2.,2.,2.])
    dist = cKDTree(source * scale).query(work[ids] * scale)[0]
    ids = ids[dist < .025]
    if not len(ids):
        return {}
    q, inverse = np.unique(work[ids], axis=0, return_inverse=True)
    fitted = fit_patch(q, source, pillar)[inverse.ravel()]
    # Only interior vertices move. Preserve creases, the outer ring, and points
    # meeting a slot that owns a different surface, down to the last stored bit.
    key, faces = np.unique(data[:, :3], axis=0, return_inverse=True)
    faces = faces.ravel()
    pinned = np.ones(len(data), bool)
    pinned[ids] = False
    lock = np.bincount(faces, weights=pinned, minlength=len(key)) > 0
    edges = np.sort(faces.reshape(-1,3)[:, [0,1,1,2,2,0]].reshape(-1,2),axis=1)
    edges, degree = np.unique(edges, axis=0, return_counts=True)
    lock[edges[degree != 2].ravel()] = True
    lock |= adjacent.query(key, distance_upper_bound=.05)[0] < .05
    spacing = np.full(len(key), np.inf)
    np.minimum.at(spacing, edges.ravel(), np.repeat(np.linalg.norm(key[edges[:,0]] - key[edges[:,1]], axis=1), 2))
    triangles = key[faces.reshape(-1, 3)].astype(float)
    area = np.linalg.norm(np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0]), axis=1)
    span = np.linalg.norm(triangles-np.roll(triangles,1,1), axis=2).max(1)
    np.minimum.at(spacing, faces, np.repeat(area / np.maximum(span, 1.e-9), 3))
    allowed = np.minimum(.14, spacing * .035)
    allowed[lock] = 0.
    # Simplification may leave a thinner triangle on just one side. Apply the
    # tighter displacement limit to both sides wherever a reflected pair exists.
    mirrored = key.copy()
    mirrored[:, 1] = abs(mirrored[:, 1])
    pairs, indexes = np.unique(mirrored, axis=0, return_inverse=True)
    indexes = indexes.ravel()
    limits = np.full(len(pairs), np.inf)
    np.minimum.at(limits, indexes, allowed)
    move = fitted[:, 0] * weight[ids]
    paired = indexes[faces[ids]]
    sums = np.bincount(paired, weights=move, minlength=len(pairs))
    avg = sums / np.maximum(1, np.bincount(paired, minlength=len(pairs)))
    move = np.clip(avg, -limits, limits)[paired]
    delta = move[:, None] * AXES[2]
    delta[:, 1] *= sign[ids]
    data[ids, :3] += delta
    before = work[ids, 3:6]
    target = fitted[:, 1:]
    angles = np.arccos(np.clip((target*before).sum(1), -1., 1.))
    blend = weight[ids] * np.minimum(1., np.radians(16.) / np.maximum(1.e-9, angles))
    result = unit(before + blend[:, None] * (target - before))
    angle = np.degrees(np.arccos(np.clip((result*before).sum(1), -1., 1.)))
    result[:, 1] *= sign[ids]
    data[ids, 3:6] = result
    return dict(corners=len(ids), moved=int(np.count_nonzero(move)), unique=len(q),
                max_cm=float(abs(move).max()), max_degrees=float(angle.max()), median_degrees=float(np.median(angle)))


def check(a, b):
    assert np.isfinite(b).all() and np.array_equal(a[:, 6:], b[:, 6:])
    assert np.max(abs(np.linalg.norm(b[:, 3:6],axis=1) - 1.)) < 1.e-5
    def cross(data):
        t = data.reshape(-1,3,8).astype(float)
        p = t[:, :, :3]
        normal = np.cross(p[:,2]-p[:,0],p[:,1]-p[:,0])
        flip = (normal*t[:, :, 3:6].sum(1)).sum(1) < 0
        return normal, flip
    old, of = cross(a)
    new, nf = cross(b)
    dot = (unit(old)*unit(new)).sum(1)
    change = np.any(a.reshape(-1,3,8) != b.reshape(-1,3,8),axis=(1,2))
    print("changed faces", change.sum(), "min orientation", dot[change].min(), "winding changes", (of != nf).sum())
    assert not (of != nf).any() and dot[change].min() > .98
    _, va = np.unique(a[:, :3], axis=0, return_inverse=True)
    _, vb = np.unique(b[:, :3], axis=0, return_inverse=True)
    assert len(np.unique(np.c_[va.ravel(),vb.ravel()], axis=0)) == len(np.unique(va)) == len(np.unique(vb))


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.resolve()
    if source == (ROOT / "Content/Pryors/Fleet").resolve():
        parser.error("Use the untreated fleet from a fresh build, never polish installed levels twice")
    dest = args.out.resolve()
    if not dest.is_relative_to((ROOT / "output").resolve()) or dest.exists():
        parser.error("Choose a new folder under output/")
    dest.mkdir(parents=True)
    refs = {tag:reference(tag == "rail") for tag in ("shoulder","rail")}
    results = {}
    for suffix in ("", "LOD1", "LOD2", "LOD3"):
        filename = f"lambo{suffix}.fvc"
        parts = read(source / filename)
        data = dict(parts["Body"][1])["paint"]
        before = data.copy()
        bay = f"lamboBay{suffix}.fvc"
        others = [v[:, :3] + pv for group in (parts, read(source / bay))
                  for pv, slots in group.values() for _, v in slots if v is not data]
        adjacent = cKDTree(np.vstack(others))
        detail = {tag:correct(data, ref, tag == "rail", adjacent) for tag, ref in refs.items()}
        print(filename, detail, flush=True)
        check(before, data)
        write(dest / filename, parts)
        results[filename] = detail
        (dest / bay).write_bytes((source / bay).read_bytes())
    (dest / "changes.json").write_text(json.dumps(results, indent=2)+"\n")
    print("PASS",dest)


if __name__ == "__main__":
    run()

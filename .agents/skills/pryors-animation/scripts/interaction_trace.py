"""Audit one continuous probe trace in the moving target's local coordinates."""
import argparse
import json
from pathlib import Path

import numpy as np


def numbers(values, shape, name):
    a = np.asarray(values)
    if a.shape != shape or a.dtype.kind not in "iuf" or not np.isfinite(a).all():
        raise ValueError(f"{name}: expected finite numbers of shape {shape}")
    return a.astype(float)


def passage(points, opening):
    # Clip each linear segment to the rim slab expanded by probe radius.
    x, y, thickness, radius, depth = numbers(opening, (5,), "opening")
    h = thickness / 2 + radius
    if min(x, y) <= radius or min(thickness, radius) < 0 or depth <= h:
        raise ValueError("Invalid opening, radius or depth")
    misses = np.zeros(len(points))
    for i, (p, q) in enumerate(zip(points, points[1:]), 1):
        if min(p[2], q[2]) > h or max(p[2], q[2]) < -h:
            continue
        d = q - p
        span = [0, 1] if d[2] == 0 else np.clip((np.array([-h, h]) - p[2]) / d[2], 0, 1)
        # Maximum absolute offset on a clipped line occurs at an endpoint.
        for t in span:
            excess = np.abs(p[:2] + t * d[:2]) + radius - [x, y]
            misses[i] = max(misses[i], *excess)
    if points[0, 2] <= h or points[-1, 2] <= h:
        raise ValueError("Round trip must start and finish above the expanded rim")
    return misses, np.maximum(0, depth + points[:, 2].min())


def audit(data):
    rows = data["frames"]
    if not isinstance(rows, list) or len(rows) < 3:
        raise ValueError("Need at least three frames")
    n = len(rows)

    def column(key, *shape):
        return numbers([row[key] for row in rows], (n, *shape), key)

    times = column("t")
    dt = np.diff(times)
    if np.any(dt <= 0):
        raise ValueError("Times must increase strictly")
    actual = column("actual", 3)
    correction = actual - column("base", 3)
    speed = np.diff(correction, axis=0) / dt[:, None]
    accel = np.diff(speed, axis=0) / ((dt[1:] + dt[:-1]) / 2)[:, None]
    metrics = {
        "path_cm": np.linalg.norm(actual - column("goal", 3), axis=1),
        "ik_cm": np.linalg.norm(correction, axis=1),
        "speed_cm_s": np.linalg.norm(speed, axis=1),
        "accel_cm_s2": np.linalg.norm(accel, axis=1),
    }
    for key in ("wrist_deg", "elbow_cm", "reach_ratio", "orientation_deg"):
        if any(key in row for row in rows):
            values = column(key)
            if np.any(values < 0):
                raise ValueError(f"Negative {key}")
            metrics[key] = values
    if "opening" in data:
        metrics["rim_cm"], shortfall = passage(actual, data["opening"])
        depth = np.zeros(n)
        depth[actual[:, 2].argmin()] = shortfall
        metrics["depth_shortfall_cm"] = depth
    limits = dict(data["limits"])
    if "opening" in data:
        limits.update(rim_cm=0, depth_shortfall_cm=0)
    if metrics.keys() != limits.keys():
        raise ValueError(f"Limits must match {list(metrics)} (rim and depth automatic)")
    report = {}
    for key, values in metrics.items():
        limit = float(numbers(limits[key], (), key))
        if limit < 0 or not np.isfinite(values).all():
            raise ValueError(f"Invalid limit or overflow for {key}")
        offset = n - len(values)
        failed = np.flatnonzero(values > limit + 1e-9)
        report[key] = dict(peak=float(values.max()), limit=limit,
                           worst=int(values.argmax()) + offset,
                           first=int(failed[0]) + offset if failed.size else None)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    args = parser.parse_args()
    try:
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            report = audit(json.loads(args.trace.read_text(encoding="utf-8-sig")))
    except (OSError, KeyError, TypeError, ValueError, ArithmeticError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))
    return int(any(item["first"] is not None for item in report.values()))


if __name__ == "__main__":
    raise SystemExit(main())

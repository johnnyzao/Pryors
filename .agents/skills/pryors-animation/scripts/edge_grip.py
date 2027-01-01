"""Check an edge grip in centimetres. Supply NPZ arrays indexed by frame, sample, xyz.
Each body file contains hand_l, thumb_01_l through thumb_03_l, thumb_tip_l,
and similarly index, middle, ring, pinky and the opposite hand. Y points out.
Use skinned surface samples, including triangle interiors near edges.
"""
import argparse
from pathlib import Path
import numpy as np


def check(path, frames, half, print_half, tolerance):
    worst, first = {}, {}
    def reject(group, key, distances, limit):
        by_frame = np.max(distances, axis=1)
        bad = np.flatnonzero(by_frame > limit)
        if bad.size:
            first.setdefault(group, []).append((int(bad[0]), key))
        worst[group] = max(worst.get(group, (-np.inf, '')), (float(by_frame.max()), key))

    with np.load(path, allow_pickle=False) as data:
        for side in ('l', 'r'):
            for digit in ('hand', 'thumb', 'index', 'middle', 'ring', 'pinky'):
                for segment in (('',) if digit == 'hand' else ('_01', '_02', '_03', '_tip')):
                    key = digit + segment + '_' + side
                    points = data[key]
                    if (points.ndim != 3 or points.shape[::2] != (frames, 3)
                            or not points.shape[1] or not np.isfinite(points).all()):
                        raise ValueError(f'{path} incomplete trace for {key}')
                    q = np.abs(points) - half
                    sdf = np.linalg.norm(q.clip(min=0), axis=-1) + q.max(axis=-1).clip(max=0)
                    reject('penetration', key, -sdf, tolerance)
                    x, y, z = points.transpose(2, 0, 1)
                    if digit == 'hand':
                        edge = np.hypot(abs(x - (half[0] if side == 'l' else -half[0])),
                                        (abs(y) - half[1]).clip(min=0))
                        reject('palm gap', key, np.hypot(edge, q[..., 2].clip(min=0)).min(1, keepdims=True), .35)
                    if digit != 'thumb':
                        reject('print overlap', key, np.minimum(print_half - abs(x), np.minimum(y, half[2]-abs(z))), 0)
                    if segment == '_tip':
                        depth = (y if digit != 'thumb' else -y) - half[1]
                        reject('wrong face', key, -depth, tolerance)
                        gap = np.sqrt(depth**2 + q[..., 0].clip(min=0)**2 + q[..., 2].clip(min=0)**2)
                        reject('pad gap', key, gap.min(1, keepdims=True), .25)
    for group, (peak, key) in worst.items():
        print(path.stem, group, key, round(peak, 4), 'cm', min(first[group]) if group in first else 'PASS')
    return not first


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('traces', nargs='+', type=Path)
    p.add_argument('--frames', required=True, type=int)
    p.add_argument('--size', required=True, nargs=3, type=float)
    p.add_argument('--print-width', type=float, default=0)
    args = p.parse_args()
    if args.frames < 1 or not all(0 < n < np.inf for n in args.size) or not 0 <= args.print_width < args.size[0]:
        p.error('Invalid dimensions or frame count')
    results = [check(path, args.frames, np.array(args.size)/2, args.print_width/2, .02) for path in args.traces]
    raise SystemExit(0 if all(results) else 1)

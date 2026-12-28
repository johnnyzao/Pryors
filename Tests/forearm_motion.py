"""Measure frame-to-frame forearm or hand motion in grip_wrist.py skin captures.

Use --baseline with a matching capture root and optionally --overrides for
selected replacement baseline captures. A case reset is not a movement.
"""
import argparse
import csv
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from grip_wrist import frames, topology


def measure(folder, bone='lowerarm'):
    bones = topology(folder)[0]
    indices = [bones[bone + '_' + side] for side in 'rl']
    data = {}
    last = None
    for case, age, _, _, pose in frames(folder):
        current = Rotation.from_matrix(pose[indices, :3].transpose(0, 2, 1))
        if last is not None and case == last[0] and 0 < age - last[1] < .018:
            angles = np.rad2deg((last[2].inv() * current).magnitude())
            for side, angle in zip('rl', angles):
                data.setdefault((case, side), []).append((float(angle), age))
        last = case, age, current
    if not data:
        raise ValueError(f'No consecutive samples in {folder}')
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--bone', choices=('lowerarm', 'hand'), default='lowerarm')
    parser.add_argument('--overrides', type=Path)
    parser.add_argument('--limit', type=float, default=20., help='Degrees per 60 Hz frame')
    parser.add_argument('--csv', type=Path)
    args = parser.parse_args()
    rows = []
    for folder in sorted(args.folder.glob('s[01]d[0-8]')):
        samples = measure(folder, args.bone)
        reference = {}
        if args.baseline:
            root = args.overrides if args.overrides and (args.overrides / folder.name).is_dir() else args.baseline
            reference = measure(root / folder.name, args.bone)
            if set(samples) != set(reference):
                raise ValueError(f'Case mismatch in {folder}')
        for (case, side), values in samples.items():
            peak, age = max(values)
            previous = reference.get((case, side), [])
            rows.append((folder.name, case, side, len(values), round(peak, 3), round(age, 4),
                         sum(a > args.limit for a, _ in values),
                         round(max(previous)[0], 3) if previous else '',
                         sum(a > args.limit for a, _ in previous) if previous else ''))
    if not rows:
        raise ValueError('No captures found')
    if args.csv:
        with args.csv.open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(('capture', 'case', 'side', 'steps', 'peak', 'seconds', 'over', 'prior_peak', 'prior_over'))
            writer.writerows(rows)
    worst = max(rows, key=lambda row: row[4])
    count = sum(row[6] for row in rows)
    print(f'{len(rows)} {args.bone} cases, {count} above {args.limit} degrees, worst {worst}')
    print('PRYORS_TEST', 'FAIL' if count else 'PASS', 'forearm_motion')
    raise SystemExit(int(count > 0))


if __name__ == '__main__':
    main()

"""Audit firearm transitions on the skin captured by grip_wrist.py run.

Use --extra=-PoseTransitions --cases idle low low_walk aim reload for the
capture. Run this script on the resulting directory with numpy and libigl.
Depth is an estimate on open meshes. Inspect the reported frame and local
coordinates to distinguish butt contact from the receiver or handguard.
"""
import argparse
import csv
from pathlib import Path

import igl
import numpy as np

from carry_grip import MODELS
from finger_contacts import geometry
from grip_wrist import frames, matrix, topology


SEGMENTS = ('lowerarm_r', 'upperarm_r', 'lowerarm_l', 'upperarm_l')


def peaks(folder, design, rear_x=None, violations=None, limit=1.2):
    index, _, weights, _ = topology(folder)
    name = 'SM_' + MODELS[design]
    vertices, faces = geometry(folder / f'prop_{name}.txt')
    parts = []
    for arm in SEGMENTS:
        bone, side = arm.split('_')
        bones = [i for key, i in index.items() if key.startswith(bone + '_') and key.endswith('_' + side)]
        indices = np.flatnonzero(np.isin(weights, bones))
        if not len(indices):
            raise ValueError(f'No skin vertices for {arm} in {folder}')
        parts.append(indices)
    ids = np.concatenate(parts)
    groups = np.repeat(np.arange(len(parts)), list(map(len, parts)))
    tree = igl.AABB()
    scale = None
    samples, points, counts = [], [], {}
    for case, age, items, skin, _ in frames(folder):
        if name not in items:
            continue  # Holstered or hidden by the gesture.
        prop = items[name]
        if scale is None:
            scale = prop[7:]
            model = vertices * scale
            tree.init(model, faces)
            low, high = model.min(0), model.max(0)
        elif not np.allclose(scale, prop[7:]):
            raise ValueError(f'Changing scale in {folder} at {case} {age}')
        local = (skin[ids] - prop[:3]) @ matrix(*prop[3:7]).T
        near = np.all((local >= low) & (local <= high), axis=1)
        if rear_x is not None:
            near &= local[:, 0] < rear_x
        counts[case] = counts.get(case, 0) + 1
        if near.any():
            points.append(local[near])
            samples.append((case, age, groups[near]))
    if not counts:
        raise ValueError(f'No equipped {name} in {folder}')
    result = {(case, arm): (0., None, None, None, None) for case in counts for arm in SEGMENTS}
    if points:
        cloud = np.vstack(points)
        # Repeated poses use a 1/30 cm grid, at most 0.029 cm from a sample.
        keys, inverse = np.unique(np.rint(cloud * 30).astype(np.int32), axis=0, return_inverse=True)
        queries = keys.astype(float) / 30
        distances = np.sqrt(tree.squared_distance(model, faces, queries)[0])
        winding = igl.fast_winding_number(model, faces, queries)
        if not np.isfinite(distances).all() or not np.isfinite(winding).all():
            raise ValueError(f'Invalid geometry in {folder}')
        depth = (distances * (np.abs(winding) > .5))[inverse.ravel()]
        start = 0
        for case, age, labels in samples:
            if violations is not None:
                # Count a frame once even if both arms are inside the mesh.
                peak = start + depth[start:start + len(labels)].argmax()
                if depth[peak] > limit:
                    violations.append((case, age, SEGMENTS[labels[peak - start]], depth[peak], *cloud[peak]))
            for part in np.unique(labels):
                subset = start + np.flatnonzero(labels == part)
                peak = subset[depth[subset].argmax()]
                key = case, SEGMENTS[part]
                if depth[peak] > result[key][0]:
                    result[key] = depth[peak], age, *cloud[peak]
            start += len(labels)
    for (case, arm), data in result.items():
        yield case, counts[case], arm, *data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--weapons', type=int, nargs='+', choices=range(len(MODELS)), default=range(len(MODELS)))
    parser.add_argument('--sexes', type=int, nargs='+', choices=(0, 1), default=(0, 1))
    parser.add_argument('--csv', action='store_true')
    parser.add_argument('--rear-x', type=float, help='Only inspect points behind this local X in cm, e.g. -7')
    parser.add_argument('--limit', type=float, default=1.2, help='Report frames above this penetration in cm')
    args = parser.parse_args()
    rows = []
    failures = []
    for body in args.sexes:
        for design in args.weapons:
            folder = args.folder / f's{body}d{design}'
            violations = []
            records = list(peaks(folder, design, args.rear_x, violations, args.limit))
            failures.extend((body, MODELS[design], *record) for record in violations)
            worst = max(records, key=lambda row: row[3])
            print(folder.name, MODELS[design], 'peak', round(worst[3], 3), 'cm', worst[0], worst[2],
                  len(violations), 'frames above', args.limit, 'cm', flush=True)
            rows.extend((body, MODELS[design], *record) for record in records)
    if args.csv:
        prefix = 'arm_contacts' if args.rear_x is None else 'rear_contacts'
        with (args.folder / (prefix + '_frames.csv')).open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(('sex', 'model', 'case', 'seconds', 'segment', 'depth_cm', 'x', 'y', 'z'))
            writer.writerows(failures)
        with (args.folder / (prefix + '.csv')).open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(('sex', 'model', 'case', 'visible_frames', 'segment', 'depth_cm', 'seconds', 'x', 'y', 'z'))
            writer.writerows(rows)


if __name__ == '__main__':
    main()

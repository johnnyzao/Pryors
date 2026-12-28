"""Screen drawn finger vertices against equipped firearm triangles, in cm.

Run on the per-body folders from grip_wrist.py run --cases idle run sprint aim aim_fwd.
Requires numpy, scipy and libigl. Use --csv under the capture folder to save details.
Open prop meshes can give ambiguous winding numbers. Confirm flags with skin.py
and the native close-ups. A passing depth does not prove a natural finger curl.
"""
import argparse
import csv
from pathlib import Path

import igl
import numpy as np

from carry_grip import CASES, MODELS
from grip_wrist import frames, matrix, topology


DIGITS = ('thumb', 'index', 'middle', 'ring', 'pinky')


def geometry(path):
    vertices, triangles = [], []
    for line in path.read_text().splitlines():
        kind, *xyz = line.split()
        if kind == 'v':
            vertices.append(xyz)
        elif kind == 'f':
            triangles.append(xyz)
    if not vertices or not triangles:
        raise ValueError(f'No triangles in {path}')
    return np.asarray(vertices, float), np.asarray(triangles, np.int64)


def contacts(folder, design):
    name = 'SM_' + MODELS[design]
    index, _, dominant, _ = topology(folder)
    vertices, faces = geometry(folder / f'prop_{name}.txt')
    masks = {}
    for side in 'rl':
        for digit in DIGITS:
            ids = [index[f'{digit}_0{joint}_{side}'] for joint in (1, 2, 3)]
            mask = np.flatnonzero(np.isin(dominant, ids))
            if not len(mask):
                raise ValueError(f'No skin vertices for {digit}_{side} in {folder}')
            masks[side, digit] = mask

    tree = igl.AABB()
    scale = None
    counts = {case + suffix: 0 for case in CASES for suffix in ('', '_l')}
    for case, age, items, skin, _ in frames(folder):
        if case not in counts:
            continue
        counts[case] += 1
        prop = items[name]
        if scale is None:
            scale = prop[7:]
            model = vertices * scale
            tree.init(model, faces)
        elif scale != prop[7:]:
            raise ValueError(f'Changing scale in {folder} at {case} {age}')
        main = 'l' if case.endswith('_l') else 'r'
        sides = [main]
        if case.startswith('aim'):
            sides.append('l' if main == 'r' else 'r')
        for side in sides:
            parts = [masks[side, digit] for digit in DIGITS]
            local = (skin[np.concatenate(parts)] - prop[:3]) @ matrix(*prop[3:7]).T
            yield case, age, side == main, parts, local, model, faces, tree
    if not all(counts.values()):
        raise ValueError(f'Incomplete capture {folder}: {counts}')


def measure(batch):
    model, faces, tree = batch[0][-3:]
    # Quantisation moves a point by at most 0.018 cm. Reuse repeated contacts.
    points = np.concatenate([row[4] for row in batch])
    keys, inverse = np.unique(np.rint(points * 50).astype(np.int32), axis=0, return_inverse=True)
    points = keys.astype(float) / 50
    distances = np.sqrt(tree.squared_distance(model, faces, points)[0])
    distances[np.abs(igl.fast_winding_number(model, faces, points)) > .5] *= -1
    samples = distances[inverse.ravel()]
    start = 0
    for case, age, main, parts, *_ in batch:
        for digit, part in zip(DIGITS, parts):
            segment = samples[start:start + len(part)]
            start += len(part)
            if not np.isfinite(segment).all():
                raise ValueError(f'Invalid distance at {case} {age}')
            yield case, age, 'main' if main else 'support', digit, max(0., -segment.min()), max(0., segment.min())


def rows(folder, design):
    batch = []
    for row in contacts(folder, design):
        batch.append(row)
        if len(batch) == 100:
            yield from measure(batch)
            batch.clear()
    if batch:
        yield from measure(batch)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--csv', action='store_true', help='Save finger_contacts.csv with the captures')
    parser.add_argument('--weapons', type=int, nargs='+', choices=range(len(MODELS)), default=range(len(MODELS)))
    parser.add_argument('--sexes', type=int, nargs='+', choices=(0, 1), default=(0, 1))
    args = parser.parse_args()
    failed = False
    details = []
    for sex in args.sexes:
        for design in args.weapons:
            folder = args.folder / f's{sex}d{design}'
            samples = list(rows(folder, design))
            worst = max(samples, key=lambda row: row[4])
            failed |= bool(worst[4] > 1.2)
            print(folder.name, MODELS[design], 'peak', round(worst[4], 3), 'cm', *worst[:4], flush=True)
            if args.csv:
                details.extend((sex, MODELS[design], *row) for row in samples)
    if args.csv:
        with (args.folder / 'finger_contacts.csv').open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(('sex', 'model', 'case', 'seconds', 'role', 'digit', 'depth_cm', 'gap_cm'))
            writer.writerows(details)
    print('PRYORS_TEST', 'FAIL' if failed else 'PASS', 'finger_contacts')
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())

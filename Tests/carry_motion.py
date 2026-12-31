"""Check 60 Hz TestZone -PoseTransitions -PoseEveryFrame -PoseSkin captures.

Use -PoseLayerAB -CarryLayers -PoseCatalog -PoseGait -PoseKit=0 to test the
gameplay layer on all firearms. Add -PoseWeapon=N for an individual run.
"""
import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

import grip_wrist
from carry_grip import MODELS

ACTIONS = ('run', 'sprint', 'walk', 'aim', 'aim_fwd', 'taps')


def frames(folder):
    bones, *_ = grip_wrist.topology(folder)
    models = {'SM_' + name for name in MODELS}
    for case, age, parts, _, matrices in grip_wrist.frames(folder):
        if case.removesuffix('_l') not in ACTIONS:
            continue
        model, = models.intersection(parts)
        hand = bones['hand_l' if case.endswith('_l') else 'hand_r']
        yield model, case, age, parts[model], matrices[hand].copy()


def angles(rot):
    return np.degrees((rot[1:] * rot[:-1].inv()).magnitude())


def measure(folder, models):
    groups = defaultdict(list)
    for model, case, age, pose, hand in frames(folder):
        if model in models:
            groups[model, case].append((age, pose, hand))
    for (model, case), rows in groups.items():
        time, pose, hand = map(np.array, zip(*rows))
        valid = np.isclose(np.diff(time), 1/60, atol=.0001)
        if len(time) != 132 or time[0] > .02 or time[-1] < 2.19 or not valid.all():
            raise ValueError(f'{folder}: incomplete 60 Hz sequence for {model} {case}')
        gun = Rotation.from_quat(pose[:, 3:7])
        wrist = Rotation.from_matrix(hand[:, :3].transpose(0, 2, 1))
        relative = wrist.inv() * gun
        distance = wrist.inv().apply(pose[:, :3] - hand[:, 3])
        turn = angles(gun)
        steady = time[1:] > 1.
        # Taps have no steady hold. Include every reversal in the peak.
        start = time[1:] <= (2.25 if case.startswith('taps') else .6)
        yield (model, case, float(turn[start].max()), float(turn[steady].max()),
               float(angles(relative)[steady].max()),
               float(np.linalg.norm(np.diff(distance, axis=0), axis=1)[steady].max()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', type=Path, nargs='+')
    parser.add_argument('--weapon', choices=MODELS, action='append', help='limit to these firearms (repeatable)')
    args = parser.parse_args()
    expected = {('SM_' + name, action + side)
                for name in (args.weapon or MODELS)
                for action in ACTIONS for side in ('', '_l')}
    failures = []
    print('model case start_deg late_deg wrist_deg wrist_cm')
    for folder in args.folders:
        for model, case, start, late, angle, distance in measure(folder, {'SM_' + name for name in (args.weapon or MODELS)}):
            expected.discard((model, case))
            values = start, late, angle, distance
            print(model, case, *(round(x, 4) for x in values))
            # Aim uses its own timing. During steady gait the gun is rigid
            # in wrist space, with the same tolerances as carry_grip.
            if not np.isfinite(values).all():
                failures.append((model, case, 'non-finite sample'))
            if not case.startswith('aim') and start > 12.1:
                failures.append((model, case, 'handoff'))
            if not case.startswith('taps') and (angle > 1. or distance > .1):
                failures.append((model, case, 'grip'))
            if case.startswith('sprint') and late > 6.:
                failures.append((model, case, 'sprint'))
    if expected or failures:
        raise SystemExit(f'FAIL missing={sorted(expected)} failures={failures}')
    print('PASS armed gait')

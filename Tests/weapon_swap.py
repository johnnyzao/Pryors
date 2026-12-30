"""A weapon swapped for another goes away as any other and the elbow never twists or jumps.

python Tests/weapon_swap.py
Runs the inventory's gesture, FPryorsMotionPlayer and the arm layers of UPryorsBodyMesh together, all cut from the game's own
source (Tests/Motion/Swap.cpp), standing, walking, running and sprinting, with the 13 weapons, both bodies and both
shoulders. Until the next weapon comes out, the arm must do what it does when the same weapon is simply put away. Swapped
again and again, it must stay close to the plain draws and stows and never jump. It does not open the game.
Added after the elbow twisted behind the back between a long gun and a pistol in the sprint.
"""
import os
import random
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "Motion"))
import cut
import hand_before_weapon
import native

PISTOLS = (1, 8, 9)
GUNS = tuple(i for i in range(13) if i not in PISTOLS)
PAIRS = [(g, 1) for g in GUNS] + [(p, 0) for p in PISTOLS] + [(1, g) for g in GUNS[1:]] + [(0, 8), (5, 9), (0, 4), (11, 3), (1, 8)]
PACES = {"standing": 0, "walking": 120, "running": 400, "sprinting": 570}
SHOULDER = ("right shoulder", "left shoulder")
# How far from the plain stow, in centimetres and degrees. The legs of a stow at a walk change halfway, and with them the lean.
LIKE = (("elbow", 4., "cm"), ("hand", 3., "cm"), ("forearm", 9., "degrees"), ("weapon", 6., "degrees"))
# At 60 a second the elbow never moves about the shoulder, nor the upper arm turns, this much more than in the plain draws
# and stows of the two weapons.
STEP, TURN = 3., 6.
# Elbow and hand together, in cm: how far from any pose of the plain draws, stows and carries of the two weapons.
APART = 11.5
# Plain draws and stows of each weapon to compare with, each on another step of the stride.
PLAIN = 8
UPPER, ELBOW, HAND, SIZE = 13, 20, 27, 55


def build(folder, edits=None):
    exe, skeleton = native.build("Swap.cpp", folder, cut.swap(edits)), Path(folder) / "skeleton.bin"
    hand_before_weapon.skeleton(skeleton)
    with open(skeleton, "ab") as file:
        file.write(np.array(native.takes()["partners"], "<i4").tobytes())
    return exe


def run(exe, sequences, body, side):
    """Frames of each sequence: second, weapon shown, share of the gesture, rise, stride, then place and turn of the weapon and
    of the upper arm, forearm and hand, of the arm of the weapon and of the free one."""
    text = subprocess.run([exe, exe.parent / "skeleton.bin", str(body), str(side)], input="".join(f"x;{s}\n" for s in sequences),
                          capture_output=True, text=True, check=True).stdout
    rows = np.array(text.split(), float).reshape(-1, SIZE)
    return np.split(rows, np.searchsorted(rows[:, 0], np.arange(1, len(sequences))))


def steps(speed, *changes, rest=1.1):
    return ";".join(f"{at:.3f},{speed},{design}" for at, design in changes) + f";{changes[-1][0] + rest:.3f},{speed},{changes[-1][1]}"


def arm(rows):
    return np.concatenate([rows[:, ELBOW:ELBOW + 3] - rows[:, UPPER:UPPER + 3], rows[:, HAND:HAND + 3] - rows[:, UPPER:UPPER + 3]], 1)


def swaps(exe, body, side, pairs):
    """One swap, beside the same weapon put away on the same step."""
    wanted = [(a, b, pace, at) for a, b in pairs for pace in PACES for at in (.5, .66)]
    lines = [line for a, b, pace, at in wanted for line in
             (steps(PACES[pace], (0, a), (at, b)), steps(PACES[pace], (0, a), (at, -1)), steps(PACES[pace], (0, -1), (at, b)))]
    found, out = run(exe, lines, body, side), []
    for index, (a, b, pace, at) in enumerate(wanted):
        swap, stow, draw = found[3 * index:3 * index + 3]
        who = f"{native.NAMES[a]} to {native.NAMES[b]}, {native.BODY[body]}, {pace}, {SHOULDER[side]}"
        if not np.isfinite(swap).all() or b not in swap[:, 2]:
            out.append((1e3, f"{who}: the next weapon never came out"))
            continue
        both = (swap[:, 1] >= at - .001) & (swap[:, 2] == a) & (stow[:, 2] == a)
        one, two = swap[both], stow[both]
        away = np.linalg.norm(arm(one).reshape(-1, 2, 3) - arm(two).reshape(-1, 2, 3), axis=2)
        far = (away[:, 0], away[:, 1], native.angle(one[:, ELBOW + 3:ELBOW + 7], two[:, ELBOW + 3:ELBOW + 7]), native.angle(one[:, 9:13], two[:, 9:13]))
        worst = max(((v.max() / limit, f"{who}: the {part} is {v.max():.1f} {unit} from the plain stow, {one[v.argmax(), 1] - at:.2f} s after the key")
                     for (part, limit, unit), v in zip(LIKE, far)))
        if worst[0] > 1:
            out.append(worst)
        out += jumps(swap, (stow, draw), who)
    return out


def pace_of(rows):
    """Most the elbow moves about the shoulder, in cm, and the upper arm turns, in degrees, in one frame. And when."""
    elbow = np.linalg.norm(np.diff(arm(rows)[:, :3], axis=0), axis=1)
    turn = native.angle(rows[1:, UPPER + 3:UPPER + 7], rows[:-1, UPPER + 3:UPPER + 7])
    return [(v.max(), rows[v.argmax() + 1, 1]) for v in (elbow, turn)]


def jumps(rows, plain, who):
    most, usual = pace_of(rows), np.max([[v for v, _ in pace_of(some)] for some in plain], 0)
    return [(v / (known + more), f"{who}: the {what} {v:.1f} {unit} in one frame at {at:.2f} s, {known:.1f} in the plain draw and stow")
            for (v, at), known, more, what, unit in zip(most, usual, (STEP, TURN), ("elbow jumps", "upper arm turns"), ("cm", "degrees")) if v > known + more]


def again(exe, body, side, pairs):
    """The keys of two weapons pressed over and over, at any moment of the gesture."""
    dice, out, lines, wanted = random.Random(7), [], [], []
    for a, b in pairs:
        for pace, speed in PACES.items():
            wanted.append((a, b, pace))
            lines += [steps(speed, (0, x), (.4, -1), (1.15 + i * .057, (a, b)[i % 2])) for x in (a, b) for i in range(PLAIN)]
            for _ in range(2):
                at, keys = .3, [(0, a)]
                for i in range(12):
                    keys.append((at, (b, a)[i % 2]))
                    at += dice.choice((.07, .12, .2, .28, .36, .5))
                lines.append(steps(speed, *keys))
    found, each = run(exe, lines, body, side), 2 * PLAIN + 2
    for index, (a, b, pace) in enumerate(wanted):
        some = found[each * index:each * index + each]
        plain = np.concatenate([arm(rows) for rows in some[:-2]])
        for rows in some[-2:]:
            who = f"{native.NAMES[a]} and {native.NAMES[b]} over and over, {native.BODY[body]}, {pace}, {SHOULDER[side]}"
            out += jumps(rows, some[:-2], who)
            off = np.sqrt(((arm(rows)[:, None] - plain[None]) ** 2).sum(2).min(1))
            if off.max() > APART:
                out.append((off.max() / APART, f"{who}: the arm is {off.max():.1f} cm from every plain draw and stow at {rows[off.argmax(), 1]:.2f} s"))
    return out


def faults(edits=None, pairs=PAIRS):
    """What went wrong, worst first. edits puts an old mistake back, for proof.py."""
    with tempfile.TemporaryDirectory(prefix="weapon-swap-") as folder:
        exe = build(folder, edits)
        jobs = [(look, body, side, pairs[part::3]) for look in (swaps, again) for body in (0, 1) for side in (0, 1) for part in range(3) if pairs[part::3]]
        with ThreadPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
            return [text for _, text in sorted(sum(pool.map(lambda job: job[0](exe, *job[1:]), jobs), []), reverse=True)]


if __name__ == "__main__":
    found = faults()
    print("\n".join(found[:20]))
    print(f"Weapon swap {'failed' if found else 'OK'}: {len(PAIRS)} pairs, {len(PACES)} paces, two bodies, both shoulders, {len(found)} faults")
    sys.exit(bool(found))

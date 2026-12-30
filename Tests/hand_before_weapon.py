"""The free hand never takes a long gun that is still upright from the sprint.

python Tests/hand_before_weapon.py
Compiles FPryorsMotionPlayer from the game's own source and drives it through sprints, jumps, stops, falls and crouches,
one after the other and at random, with the long guns and both bodies. While the free hand is on the handguard the barrel
must be down across the chest. It does not open the game. Added after the hand rose past the head in a long fall.
"""
import random
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "Motion"))
import cut
import native

DESIGNS = (0, 2, 3, 4, 5, 6, 7, 11, 12)
# Share of the hand on the handguard, and how far up the barrel points (1 is vertical), that must not meet.
HELD, UPRIGHT = .5, .5
# No higher than this over the base of the head, in centimetres, once the hand starts for the weapon.
HIGH = -8.
# Seconds, then ground speed, jump, crouch and how far below the floor of the landing is.
CASES = {
    "sprint, run": "0,570,0,0,0;.2,400,0,0,0;1.6,400,0,0,0",
    "sprint, stop": "0,570,0,0,0;.2,0,0,0,0;1.6,0,0,0,0",
    "sprint, crouch": "0,570,0,0,0;.2,60,0,1,0;1.6,60,0,1,0",
    "sprint, run, walk at once": "0,570,0,0,0;.2,400,0,0,0;.45,120,0,0,0;1.6,120,0,0,0",
    "sprint jump, stop": "0,570,0,0,0;.2,570,1,0,0;.6,0,0,0,0;2.4,0,0,0,0",
    "sprint jump, crouch": "0,570,0,0,0;.2,570,1,0,0;.6,0,0,1,0;2.4,0,0,1,0",
    "sprint jump, run, jump": "0,570,0,0,0;.2,570,1,0,0;.9,400,0,0,0;1.35,400,1,0,0;2.8,400,0,0,0",
    "sprint jump to lower ground": "0,570,0,0,0;.2,570,1,0,500;2.8,570,0,0,0",
    "sprint jump to lower ground, stop": "0,570,0,0,0;.2,570,1,0,500;.6,0,0,0,0;3,0,0,0,0",
}


def cases():
    dice, out = random.Random(4), dict(CASES)
    for i in range(150):
        at, line = 0., [f"0,{dice.choice((0, 120, 400, 570, 570))},0,0,0"]
        for _ in range(9):
            at += dice.choice((.08, .15, .3, .5, .95))
            jump = dice.random() < .4
            low = not jump and dice.random() < .15
            line.append(f"{at:.2f},{dice.choice((0, 120, 400, 570, 570))},{int(jump)},{int(low)},{dice.choice((0, 0, 0, 250, 600)) if jump else 0}")
        out[f"random {i}"] = ";".join(line + [f"{at + 1:.2f},0,0,0,0"])
    return out


def skeleton(path):
    head = native.takes()
    out = struct.pack("<i", len(head["bones"]))
    for name, parent in zip(head["bones"], head["parents"]):
        out += struct.pack("<i", len(name)) + name.encode() + struct.pack("<i", parent)
    out += np.array(head["refs"], "<f4").tobytes()
    out += b"".join(np.array(head["grips"][str(design)], "<f4").tobytes() for design in range(13))
    Path(path).write_bytes(out)


def faults(edits=None, designs=DESIGNS):
    """What went wrong, one line for each weapon, body and sequence. edits puts an old mistake back, for proof.py."""
    wanted = cases()
    lines = "".join(f"{name};{steps}\n" for name, steps in wanted.items())
    with tempfile.TemporaryDirectory(prefix="hand-before-weapon-") as folder:
        exe = native.build("HoldChange.cpp", folder, cut.player(edits))
        skeleton(Path(folder) / "skeleton.bin")

        def one(job):
            text = subprocess.run([exe, Path(folder) / "skeleton.bin", *map(str, job)], input=lines, capture_output=True, text=True, check=True).stdout
            rows, out = np.array(text.split(), float).reshape(-1, 5), []
            who = f"{native.NAMES[job[0]]} {native.BODY[job[1]]}"
            if not np.isfinite(rows).all() or len(np.unique(rows[:, 0])) != len(wanted):
                return [f"{who}: the motion player gave no pose"]
            for index, name in enumerate(wanted):
                _, at, share, up, height = rows[rows[:, 0] == index].T
                early, high = (share > HELD) & (up > UPRIGHT), (share > .05) & (height > HIGH)
                if early.any():
                    out.append(f"{who}, {name}: the free hand is on the upright weapon at {at[early.argmax()]:.2f} s, for {early.sum()} frames")
                elif high.any():
                    out.append(f"{who}, {name}: the free hand rises to the head at {at[high.argmax()]:.2f} s")
            return out

        with ThreadPoolExecutor(6) as pool:
            return sum(pool.map(one, [(design, body) for design in designs for body in (0, 1)]), [])


if __name__ == "__main__":
    found = faults()
    print("\n".join(found[:20]))
    print(f"Hand before weapon {'failed' if found else 'OK'}: {len(DESIGNS)} long guns, two bodies, {len(cases())} sequences, {len(found)} faults")
    sys.exit(bool(found))

"""The draw, the aim and the still hold of every weapon, asked to the game's own code.

python Tests/weapon_motion.py [--approve]
Compiles PryorsGesture10.h, PryorsWeaponRoom.inl and PryorsLeapHold.inl with Tests/Motion/WeaponRules.cpp and checks:
  aim    behind the sights the barrel points at the target and the weapon keeps the approved height, crouched too
  clocks nothing jumps while aiming, changing pace or crouching, at 60 and at 144 frames a second
  draw   the weapon comes out in one movement and keeps the way it started, whatever the sprint does meanwhile
  hold   the sprint and its jump share one still hold, and the way between it and the strides ends at zero
and that every number is the one approved on 29 December 2026. It does not open the game.
--approve writes the new numbers: only after the user has approved them.
"""
import argparse
import lzma
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "Motion"))
import cut
import native

APPROVED = native.FIXTURES / "WeaponMotion.xz"
PACE = ("standing", "walking", "running", "sprinting", "crouched", "crouched walk", "crouched step to the side")
KINDS = {"carry": "carried", "draw": "drawn", "stow": "put away", "raise": "raised to the sights", "lower": "lowered from the sights",
         "reload": "reloaded", "bolt": "worked at the bolt"}
VALUES = ("elbow", "ahead", "out", "up", "yaw", "pitch", "roll")
# Centimetres the hand may leave the approved height behind the sights. The sprint raises the weapon from the hip.
HEIGHT = {3: 2.5}
LEVEL = 1.7
# Largest step at 60 frames a second: hand in cm, elbow and weapon in degrees. The last three never let go of the sights.
CLOCKS = {0: (7.5, 21, 19), 1: (9, 26, 22), 2: (1.2, 12, .01), 3: (1.7, 7, .01), 4: (8.2, 26, 17), 5: (.5, 4, .01)}
CASES = ("raising and lowering", "raising and letting go halfway", "standing, walking and standing behind the sights",
         "stepping to the side behind the sights", "raising and lowering while stepping to the side", "standing up and crouching behind the sights")
SIDE = .06


def ask(edits=None):
    with tempfile.TemporaryDirectory(prefix="weapon-motion-") as folder:
        exe = native.build("WeaponRules.cpp", folder, cut.pieces(edits))
        text = subprocess.run([exe], capture_output=True, text=True, check=True).stdout
    return [(left.split(), [float(v) for v in right.split()]) for left, right in (line.split(" |") for line in text.splitlines())]


def who(design, body):
    return f"{native.NAMES[int(design)]} {native.BODY[int(body)]}"


def rules(rows):
    out, clips = [], defaultdict(list)
    for (kind, *key), v in rows:
        if kind == "raise" and key[3] == "20" or kind == "lower" and key[3] == "0":
            pace = int(key[2])
            if max(map(abs, v[4:])) > .01:
                out.append(f"{who(*key[:2])} {PACE[pace]}: behind the sights the barrel is off the target, yaw {v[4]:.1f} pitch {v[5]:.1f} roll {v[6]:.1f}")
            if abs(v[3]) > HEIGHT.get(pace, LEVEL):
                out.append(f"{who(*key[:2])} {PACE[pace]}: behind the sights the weapon is {abs(v[3]):.1f} cm too {'high' if v[3] > 0 else 'low'}")
        elif kind == "clock":
            for value, limit, what in zip(v, CLOCKS[int(key[1])], ("hand jumps {:.1f} cm", "elbow jumps {:.0f} degrees", "weapon turns {:.0f} degrees")):
                if value > limit:
                    out.append(f"{who(*key[2:4])}, {CASES[int(key[1])]} at {key[0]} fps: the {what.format(value)} in a frame, at most {limit:g}")
        elif kind == "leap" and key[4] in ("0", "20") and not (key[2] == "3" and key[4] == "20") and max(map(abs, v)) > .001:
            out.append(f"{who(*key[:2])}: the way to the still hold does not end at zero")
        elif kind == "hold" and max(abs(np.linalg.norm(np.reshape(v, (12, 4)), axis=1) - 1)) > .001:
            out.append(f"{who(*key[:2])}: no still hold for the sprint and the jump")
        elif kind == "clip":
            clips[tuple(map(int, key[:4]))].append(v)
    for (rate, design, case, pace), v in clips.items():
        # time, model, visible, active, hold, raised, lift, takeover, keys out, pace, closed, bare
        v = np.array(v)
        name = f"{('long gun', 'pistol')[design]} {('drawn', 'put away', 'taking the place of another', 'drawn and put back')[case]}" \
               f"{(', sprinting', ', sprint starting halfway', ', sprint ending halfway')[pace - 1] if pace else ''} at {rate} fps"
        way = {0: 1, 1: -1}.get(case)
        if way:
            for column, what in ((4, "hand reaches the holster"), (5, "weapon is raised"), (6, "weapon is lifted"), (8, "arm leaves the keys")):
                if (np.diff(v[:, column]) * way).min() < -1e-3:
                    out.append(f"{name}: the {what} and goes back: two movements instead of one")
            if (np.diff(v[:, 11]) != 0).sum() != 1:
                out.append(f"{name}: legs and torso change more than once")
        if case == 0:
            first = int(np.argmax(v[:, 2] > 0))
            if v[first, 4] < .97:
                out.append(f"{name}: the weapon shows before the hand is at the holster")
            done = int(np.argmax(v[:, 5] >= 1))
            if np.ptp(v[:done, 9]) > 1e-3:
                out.append(f"{name}: the draw changes its way halfway, and the weapon comes out twice")
    return out


def table(rows):
    """Each kind of row as one block, in the order the program prints them."""
    kinds = defaultdict(list)
    for (kind, *_), v in rows:
        kinds[kind].append(v)
    return {kind: np.array(v) for kind, v in kinds.items() if kind != "clock"}


def scale(kind):
    return 10000 if kind == "hold" else 1000 if kind == "clip" else 100


def compare(rows):
    known, out = dict(np.load(lzma.open(APPROVED), allow_pickle=False)), []
    now, names = table(rows), defaultdict(list)
    for (kind, *key), _ in rows:
        names[kind].append(key)
    if set(now) != set(known) or any(now[k].shape != known[k].shape for k in now):
        return ["weapons, bodies or questions changed. The approved numbers no longer match"]
    for kind, new in now.items():
        off = np.abs(new - known[kind] / scale(kind))
        limit = .0011 if kind == "hold" else .02 if kind == "clip" else SIDE
        seen = set()
        for row in np.flatnonzero((off > limit).any(1)):
            key, worst = names[kind][row], int(off[row].argmax())
            if kind == "clip":
                name, what = f"{('long gun', 'pistol')[int(key[1])]} gesture, case {key[2]} pace {key[3]} at {key[0]} fps", f"changed at {new[row][0]:.2f} s"
            elif kind == "hold":
                name, what = who(*key), "has another hold in the sprint or the jump"
            else:
                state = PACE[int(key[2])] + " " + KINDS[kind] if kind in KINDS else {"leap": "on the way to the still hold"}.get(kind) or \
                    f"{'crouched ' if key[2] == '1' else ''}{'at a glass' if kind == 'glass' else 'round the side'}"
                name, what = f"{who(*key[:2])} {state}", f"{VALUES[worst]} is {new[row][worst]:.1f}, approved {known[kind][row][worst] / scale(kind):.1f}"
            if name not in seen:
                out.append(f"{name}: {what}")
            seen.add(name)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--approve", action="store_true")
    rows = ask()
    failures = rules(rows)
    if parser.parse_args().approve:
        if failures:
            print("\n".join(failures[:40]))
            return 1
        with lzma.open(APPROVED, "wb", preset=9 | lzma.PRESET_EXTREME) as file:
            np.savez(file, **{kind: np.round(v * scale(kind)).astype("<i2") for kind, v in table(rows).items()})
        print(f"Approved: {APPROVED.relative_to(native.ROOT)}, {APPROVED.stat().st_size // 1000} kB")
        return 0
    failures += compare(rows)
    print("\n".join(failures[:40] + ([f"and {len(failures) - 40} more"] if len(failures) > 40 else [])) or
          f"Weapon motion OK: {len(native.NAMES)} weapons, both bodies, {len(rows)} answers")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())

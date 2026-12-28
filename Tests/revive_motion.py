"""Checks the clips of the assisted recovery: layout, both copies, seams between them and smooth joints.

python Tests/revive_motion.py
Reads Motion/Downed. It does not open the game.
"""
import math
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "Content/Pryors/Motion/Downed"
SOURCE = ROOT / "Assets/Characters/Motion/Downed"
# The last seconds of the crouched finish repeat while the helper stays there (RestLoop in PryorsDownClip.h).
REST = 2 * math.pi / 1.9
LENGTHS = dict(rest=7.5, revive_patient=5, revive_stand=5, revive_low=5, rise_helped=3.33, help_stand=.82, help_low=3.4 + REST)
# Largest turn of one joint between two samples at 60 Hz, in degrees.
STEP = 30


def read(path):
    data = path.read_bytes()
    magic, version, bones, frames, rate, length = struct.unpack_from("<IIIIff", data)
    if (magic, bones, rate) != (0x42475245, 88, 60) or version not in (2, 3):
        raise SystemExit(f"{path.name}: bad header")
    at = 24
    names = []
    for _ in range(bones):
        size = struct.unpack_from("<H", data, at)[0]
        names.append(data[at + 2:at + 2 + size].decode())
        at += 2 + size
    rows = np.frombuffer(data, "<f4", offset=at).reshape(frames, 10 + bones * (4 if version == 2 else 7)).astype(float)
    return names, length, rows


def turns(a, b):
    """Degrees between the joints of two rows, or of two blocks of rows."""
    a, b = (x[..., 4:-6].reshape(*x.shape[:-1], -1, 4) for x in (a, b))
    return np.degrees(2 * np.arccos(np.clip(np.abs((a * b).sum(-1)), 0, 1)))


def at_time(rows, seconds):
    k = min(int(seconds * 60), len(rows) - 2)
    f = seconds * 60 - k
    return rows[k] * (1 - f) + rows[k + 1] * f


def main():
    failures, clips = [], {}
    base = read(GAME / "downed.bin")[0]
    for body in "fm":
        for stem, wanted in LENGTHS.items():
            name = f"{stem}_{body}"
            if (GAME / f"{name}.bin").read_bytes() != (SOURCE / f"{name}.bin").read_bytes():
                failures.append(f"{name}: the two copies differ")
            names, length, rows = clips[name] = read(GAME / f"{name}.bin")
            if names != base:
                failures.append(f"{name}: other bones than downed.bin, which shares its map in the game")
            if abs(length - wanted) > 1e-3:
                failures.append(f"{name}: {length:.3f} s, expected {wanted:.3f}")
            worst = turns(rows[1:], rows[:-1]).max()
            if not np.isfinite(rows).all() or worst > STEP:
                failures.append(f"{name}: a joint turns {worst:.0f} degrees in one sample")
        rows = {stem: clips[f"{stem}_{body}"][2] for stem in LENGTHS}
        low = rows["help_low"]
        for what, a, b in (
                ("rest loop", rows["rest"][0], rows["rest"][-1]),
                ("patient to rise", rows["revive_patient"][-1], rows["rise_helped"][0]),
                ("standing helper to finish", rows["revive_stand"][-1], rows["help_stand"][0]),
                ("crouched helper to finish", rows["revive_low"][-1], low[0]),
                ("crouched breathing loop", at_time(low, LENGTHS["help_low"] - REST), at_time(low, LENGTHS["help_low"]))):
            turn, shift = turns(a, b).max(), math.dist(a[1:4], b[1:4])
            print(f"{'Raven' if body == 'f' else 'Hush':5} {what:26} {turn:5.2f} degrees {shift:5.2f} cm")
            if turn > 2 or shift > .5:
                failures.append(f"{body}: {what} jumps {turn:.1f} degrees, {shift:.1f} cm")
    print("\n".join(failures) or "Revive clips: ok")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())

"""The reload clips the game reads: whole, for every weapon, body and stance, with a hand that never jumps.

    python -B Tests/reload_clip.py
"""
import struct
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
GAME, SOURCE = ROOT / "Content/Pryors/Motion/Reload.bin", ROOT / "Assets/Characters/Motion/Reload.bin"
# Magazines of their own shape and an empty GR-12 (PryorsReloadClip::EVariant).
VARIANTS = {0: 3, 6: 6, 7: 2}
PUMP, CYLINDER = 2, 9

data = GAME.read_bytes()
assert data == SOURCE.read_bytes(), "the two copies differ: run Tools/Atelier/BakeReload.py"
assert data[:4] == b"RLD1"
version, count = struct.unpack_from("<2i", data, 4)
assert version == 1
at = 12 + 4 * 41 * 4
seen, worst = {}, 0.
for _ in range(count):
    design, variant, body, low, frames, parts = struct.unpack_from("<6i", data, at)
    numbers = np.frombuffer(data, "<f4", 79, at + 24)
    width = 105 + 16 * parts
    keys = np.frombuffer(data, "<i2", frames * width, at + 24 + 316).reshape(frames, width).astype(float)
    at += 24 + 316 + 2 * frames * width
    name = (design, variant, "Raven" if body == 0 else "Hush", "crouched" if low else "standing")
    assert np.isfinite(numbers).all() and 0 < numbers[1] <= frames / 60 + .01, name
    # The hand, where it is told: beside the weapon or beside the body.
    near = keys[1:, 14] / 32000
    step = [np.linalg.norm(np.diff(keys[:, c:c + 3] / 50, axis=0), axis=1) * .6 for c in (0, 7)]
    speed = (near * step[0] + (1 - near) * step[1]).max()
    worst = max(worst, speed)
    assert speed < 7.5, f"{name}: the hand jumps at {speed:.1f} m/s"
    for first in (3, 10, 15, *range(29, 105, 4)):
        q = keys[:, first:first + 4] / 32000
        assert abs(np.linalg.norm(q, axis=1) - 1).max() < .01 and (q[1:] * q[:-1]).sum(1).min() > .5, f"{name}: a turn is broken at column {first}"
    shown = keys[:, 105 + 15 * parts] > .5
    if design not in (PUMP, CYLINDER):
        gone = np.nonzero(~shown)[0]
        assert shown[0] and shown[-1] and len(gone) and (np.diff(gone) == 1).all(), f"{name}: the magazine is out more than once"
    seen.setdefault((design, variant), set()).add((body, low))
assert at == len(data), "bytes left over"
wanted = {(d, v) for d in range(13) for v in range(VARIANTS.get(d, 1))}
assert set(seen) == wanted, set(seen) ^ wanted
for take, cases in seen.items():
    assert cases == {(0, 0), (0, 1), (1, 0), (1, 1)}, (take, cases)
print(f"{count} clips, 13 weapons, fastest hand {worst:.1f} m/s")

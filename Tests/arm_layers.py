"""Weapon and arms on screen, frame by frame, with the game's own last layers over recorded strides.

python Tests/arm_layers.py [--approve]
Cuts the end of UPryorsBodyMesh::FinalizeBoneTransform out of the source (Tests/Motion/cut.py), compiles it and runs the
draw, the stow, the carry, the sights, the bolt and the gestures at a lock, the Terminal and a glass, with the 13 weapons, both bodies and both
shoulders. The weapon, the hands and the elbows must be where they were approved on 29 December 2026.
It does not open the game. --approve writes the new places: only after the user has approved them.
"""
import argparse
import lzma
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "Motion"))
import cut
import native

APPROVED = native.FIXTURES / "ArmLayers.xz"
PARTS = (("weapon", 0, True), ("right hand", 7, True), ("left hand", 14, True), ("right elbow", 21, False), ("left elbow", 24, False))
PACE = {"0": "standing", "2": "running", "3": "sprinting", "c": "crouched"}
SHOULDER = ("right shoulder", "left shoulder", "right shoulder, second pass", "left shoulder, second pass")
# The second pass of ArmLayers.cpp: the sights and the bolt, or the wrist at its limit in the sprint.
# How far from the approved place, in centimetres and degrees, before it counts as another animation.
NEAR, TURN = .35, 1.5
# At 60 a second no weapon turns, moves or shakes more than this between frames, in any take.
SPIN, SLIDE, SHAKE = 21., 11.5, 17.
# Carried at a steady pace, the tip never leaves its curve by more than this from one frame to the next. A pistol swings
# with the arm in the sprint, a long gun is held still.
STEADY = {True: 2.3, False: 1.6}
# One approved frame in three is kept. The rules above read them all.
EVERY = 3
SCALE = np.array([1] + ([50] * 3 + [8000] * 4) * 3 + [50] * 6)


def layers(edits=None, designs=range(13), head=None):
    """Rows of ArmLayers.cpp for each weapon: take, shoulder, frame, shown, then the 27 numbers of PARTS."""
    head = head or native.takes()
    with tempfile.TemporaryDirectory(prefix="arm-layers-") as folder:
        exe = native.build("ArmLayers.cpp", folder, cut.pieces(edits))

        def one(design):
            some = [take for take in head["takes"] if take["design"] == design]
            path = Path(folder) / f"{design}.bin"
            native.feed(head, some, path)
            text = subprocess.run([exe, path], capture_output=True, text=True, check=True).stdout
            return some, np.array(text.split(), float).reshape(-1, 31)

        with ThreadPoolExecutor(6) as pool:
            return dict(zip(designs, pool.map(one, designs)))


def pack(rows):
    """One approved frame in EVERY, as whole numbers."""
    return np.round(rows[rows[:, 2] % EVERY == 0][:, 3:] * SCALE).astype("<i2")


def named(some, row):
    take = some[int(row[0])]
    return f"{native.NAMES[take['design']]} {native.BODY[take['body']]}, {take['name']} {PACE[take['pace']]}, {SHOULDER[int(row[1])]}"


def rules(found):
    """What must hold in any animation, approved or not."""
    out = []
    for some, rows in found.values():
        for index, take in enumerate(some):
            for side in range(4):
                r = rows[(rows[:, 0] == index) & (rows[:, 1] == side)]
                if not len(r):
                    continue
                name, shown = named(some, r[0]), r[:, 3] > 0
                if not np.isfinite(r).all():
                    out.append(f"{name}: a bone went to nowhere")
                    continue
                place, turn = r[:, 4:7], r[:, 7:11]
                both, three = shown[1:] & shown[:-1], shown[2:] & shown[1:-1] & shown[:-2]
                tip = place + native.turned(turn, np.tile([40., 0, 0], (len(r), 1)))
                bend = np.where(three, np.linalg.norm(tip[2:] - 2 * tip[1:-1] + tip[:-2], axis=1), 0)
                for what, values, limit, unit in (
                        ("turns", np.where(both, native.angle(turn[1:], turn[:-1]), 0), SPIN, "degrees"),
                        ("moves", np.where(both, np.linalg.norm(place[1:] - place[:-1], axis=1), 0), SLIDE, "cm"),
                        ("shakes", bend, STEADY[take["design"] in (1, 8, 9)] if take["name"] == "none" and side < 2 else SHAKE, "cm")):
                    if values.max() > limit:
                        out.append(f"{name}: the weapon {what} {values.max():.1f} {unit} in one frame at {take['track'][int(values.argmax()) + 1][0]:.2f} s, at most {limit:g}")
    return out


def compare(found):
    approved, new, old, names, keys = np.load(lzma.open(APPROVED)), [], [], [], []
    for design, (some, rows) in found.items():
        now, known = pack(rows), np.cumsum(approved[str(design)], 1, dtype=np.int64).T
        if known.shape != now.shape:
            return [f"{native.NAMES[design]}: {len(now)} frames, {len(known)} approved. The recorded takes changed"]
        new.append(now / SCALE)
        old.append(known / SCALE)
        for row in rows[rows[:, 2] % EVERY == 0]:
            keys.append((design, int(row[0]), int(row[1])))
            names.append((some, row))
    new, old, keys, worst = np.concatenate(new), np.concatenate(old), np.array(keys), {}

    def note(index, text, size):
        key = tuple(keys[index])
        if size > worst.get(key, (0,))[0]:
            some, row = names[index]
            worst[key] = size, f"{named(some, row)}: {text} at {some[int(row[0])]['track'][int(row[2])][0]:.2f} s"

    for i in np.flatnonzero(new[:, 0] != old[:, 0]):
        note(i, "the weapon " + ("shows" if new[i, 0] else "is gone"), 1e3)
    both = (new[:, 0] > 0) & (old[:, 0] > 0)
    for part, at, turns in PARTS:
        there = both if part == "weapon" else np.ones(len(new), bool)
        far = np.where(there, np.linalg.norm(new[:, at + 1:at + 4] - old[:, at + 1:at + 4], axis=1), 0)
        for i in np.flatnonzero(far > NEAR):
            note(i, f"the {part} is {far[i]:.1f} cm from its approved place", far[i] / NEAR)
        if turns:
            unit = [v[:, at + 4:at + 8] / np.maximum(np.linalg.norm(v[:, at + 4:at + 8], axis=1, keepdims=True), 1e-9) for v in (new, old)]
            off = np.where(there, native.angle(*unit), 0)
            for i in np.flatnonzero(off > TURN):
                note(i, f"the {part} is turned {off[i]:.0f} degrees from its approved place", off[i] / TURN)
    return [text for _, text in sorted(worst.values(), reverse=True)]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--approve", action="store_true")
    found = layers()
    failures = rules(found)
    if parser.parse_args().approve:
        if failures:
            print("\n".join(failures[:40]))
            return 1
        with lzma.open(APPROVED, "wb", preset=9 | lzma.PRESET_EXTREME) as file:
            np.savez(file, **{str(design): np.diff(pack(rows).T.astype(np.int64), axis=1, prepend=0).astype("<i2") for design, (_, rows) in found.items()})
        print(f"Approved: {APPROVED.relative_to(native.ROOT)}, {APPROVED.stat().st_size // 1000} kB")
        return 0
    failures += compare(found)
    print("\n".join(failures[:40] + ([f"and {len(failures) - 40} more"] if len(failures) > 40 else [])) or
          f"Arm layers OK: {sum(len(some) for some, _ in found.values())} takes, both shoulders, {sum(len(r) for _, r in found.values())} frames")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())

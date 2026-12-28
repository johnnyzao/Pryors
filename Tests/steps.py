"""Checks Step.bin and Leap.bin: layout, seams, smooth joints, a planted foot that does not slide and the jump's times."""
import math
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "Content/Pryors/Motion"
SOURCE = ROOT / "Assets/Characters/Motion"
CODE = ROOT / "Source/Pryors"
BODY = ("Raven", "Hush")
WAYS = ("forward", "back", "left", "right", "forward left", "forward right", "back left", "back right")
# Largest turn of one joint between two samples at 60 Hz, in degrees.
STEP = 30


def angle(a, b):
    return math.degrees(2 * math.acos(min(1, abs(sum(x * y for x, y in zip(a, b))))))


def read(name, magic, count, header):
    data = (GAME / name).read_bytes()
    assert data == (SOURCE / name).read_bytes(), f"{name}: the two copies differ"
    found, version, tracks, clips, rate = struct.unpack_from("<4sIIIf", data)
    assert (found, version, clips, rate) == (magic, 1, count, 60), f"{name}: bad header"
    at, names = 20, []
    for _ in range(tracks):
        size = struct.unpack_from("<H", data, at)[0]
        names.append(data[at + 2:at + 2 + size].decode())
        at += 2 + size
    width, out = 5 + 4 * tracks, []
    for _ in range(count):
        head = struct.unpack_from(header, data, at)
        at += struct.calcsize(header)
        duration, frames = struct.unpack_from("<fi", data, at)
        at += 8
        rows = [struct.unpack_from(f"<{width}f", data, at + 4 * width * i) for i in range(frames)]
        at += 4 * width * frames
        assert abs(rows[-1][0] - duration) < 1e-4 and duration <= 5 and frames <= 302, f"{name}: wrong duration"
        out.append((head, duration, rows))
    assert at == len(data), f"{name}: bytes left over"
    return names, out


def turns(names, rows):
    return max((angle(a[5 + 4 * k:9 + 4 * k], b[5 + 4 * k:9 + 4 * k]), n)
               for a, b in zip(rows, rows[1:]) for k, n in enumerate(names))


def main():
    failures = []
    rules = (CODE / "Gameplay/Equipment/PryorsFpsRules.h").read_text("utf-8")
    sprint, aim, walk, run = map(int, re.search(
        r"Mode==1 \? (\d+)\.f : Mode==2 \? (\d+)\.f : Mode==3 \? (\d+)\.f : (\d+)\.f", rules).groups())
    if aim != walk:
        failures.append(f"aiming moves at {aim} cm/s, its steps are the slow ones at {walk}")
    names, steps = read("Step.bin", b"STEP", 96, "<iiiif")
    for i, ((body, hands, pace, way, speed), duration, rows) in enumerate(steps):
        name = f"{BODY[body]} {('grenade', 'long gun', 'pistol')[hands]} {('slow', 'fast')[pace]} {WAYS[way]}"
        if ((body * 3 + hands) * 2 + pace) * 8 + way != i:
            failures.append(f"{name}: out of order")
        # Hush's legs are his own on a driver 2% shorter.
        if not .97 < speed / (walk, run)[pace] <= 1.0001:
            failures.append(f"{name}: planted at {speed:.0f} cm/s")
        worst = turns(names, rows)
        if worst[0] > STEP:
            failures.append(f"{name}: {worst[1]} turns {worst[0]:.0f} degrees in one sample")
        if max(angle(rows[0][5 + 4 * k:9 + 4 * k], rows[-1][5 + 4 * k:9 + 4 * k]) for k in range(len(names))) > .5 \
                or math.dist(rows[0][1:4], rows[-1][1:4]) > .1:
            failures.append(f"{name}: the loop does not close")
    names, leaps = read("Leap.bin", b"LEAP", 24, "<iiiifffff")
    character = (CODE / "Gameplay/PryorsCharacter.cpp").read_text("utf-8")
    air = 2 * float(re.search(r"JumpZVelocity = (\d+)", character)[1]) / 980
    for i, ((body, hands, pace, support, touch, commit, *phase), duration, rows) in enumerate(leaps):
        name = f"{BODY[body]} {('empty', 'long gun', 'pistol')[hands]} jump {('standing', 'walk', 'run', 'sprint')[pace]}"
        if (body * 3 + hands) * 4 + pace != i:
            failures.append(f"{name}: out of order")
        if abs(touch - air) > .001 or not touch < commit < duration - .15 or not all(0 <= p <= 1 for p in phase):
            failures.append(f"{name}: wrong times")
        if support and hands != 1:
            failures.append(f"{name}: a support hand without a long gun")
        worst = turns(names, rows)
        if worst[0] > STEP:
            failures.append(f"{name}: {worst[1]} turns {worst[0]:.0f} degrees in one sample")
    print("\n".join(failures) or f"Steps OK: {len(steps)} steps, {len(leaps)} jumps, aim {aim} cm/s")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())

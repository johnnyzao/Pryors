"""Checks Stride.bin and RunWide.bin: layout, seams, smooth joints and the paces the game moves at."""
import math
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "Content/Pryors/Motion/Stride.bin"
SOURCE = ROOT / "Assets/Characters/Motion/Stride.bin"
WIDE = "RunWide.bin"  # The run from PryorsLocomotion::WideRun up.
LOCOMOTION = ROOT / "Source/Pryors/Gameplay/PryorsLocomotion.h"
RULES = ROOT / "Source/Pryors/Gameplay/Equipment/PryorsFpsRules.h"
GAITS = ("walk", "run", "sprint")
MADE = dict(walk=120, run=251, sprint=510)  # The speed each clip was made at. The game plays it faster, at its own pace.
PLAYER = ROOT / "Source/Pryors/Visuals/Characters/PryorsMotionPlayer.cpp"
# Largest turn of one joint between two samples at 60 Hz, in degrees.
STEP = 30


def angle(a, b):
    dot = abs(sum(x * y for x, y in zip(a, b)))
    return math.degrees(2 * math.acos(min(1, dot)))


def wide(names, low, high, run, sprint_from):
    """The longer steps: the run reaches its pace on them, and neither run slips where one takes over from the other."""
    data, failures = (GAME.parent / WIDE).read_bytes(), []
    if data != (SOURCE.parent / WIDE).read_bytes():
        failures.append(f"{WIDE}: the two copies differ")
    if struct.unpack_from("<4sIIIf", data) != (b"WIDE", 1, len(names), 6, 60):
        return [f"{WIDE}: bad header"]
    at, width = 20, 5 + 4 * len(names)
    for name in names:
        size = struct.unpack_from("<H", data, at)[0]
        if data[at + 2:at + 2 + size].decode() != name:
            return [f"{WIDE}: the tracks are not the ones of Stride.bin"]
        at += 2 + size
    text = LOCOMOTION.read_text("utf-8")
    start = float(re.search(r"WideRun=([\d.]+)f", text).group(1))
    cadence = float(re.search(r"Speed<=450\.f \? Speed\*([\d.]+)f", text).group(1))
    for index in range(6):
        body, hands, speed, duration, frames = struct.unpack_from("<iiffi", data, at)
        at += 20
        name = f"{('Raven', 'Hush')[index // 3]} {('empty', 'long gun', 'pistol')[index % 3]} wide run"
        if (body, hands) != (index // 3, index % 3):
            failures.append(f"{name}: out of order")
        for pace, made in ((run, speed), (sprint_from, speed), (start - 15, speed), (start, MADE["run"])):
            if not low - .03 <= pace / made <= high:
                failures.append(f"{name}: the feet slip at {pace:.0f} cm/s")
        if abs(cadence * speed * duration - 1) > .01:
            failures.append(f"{name}: PryorsLocomotion::Cadence has another stride")
        rows = [struct.unpack_from(f"<{width}f", data, at + 4 * width * i) for i in range(frames)]
        at += 4 * width * frames
        worst = max((angle(a[5 + 4 * k:9 + 4 * k], b[5 + 4 * k:9 + 4 * k]), names[k])
                    for a, b in zip(rows, rows[1:]) for k in range(len(names)))
        seam = max(angle(rows[0][5 + 4 * k:9 + 4 * k], rows[-1][5 + 4 * k:9 + 4 * k]) for k in range(len(names)))
        if worst[0] > STEP:
            failures.append(f"{name}: {worst[1]} turns {worst[0]:.0f} degrees in one sample")
        if seam > .5 or math.dist(rows[0][1:4], rows[-1][1:4]) > .1:
            failures.append(f"{name}: the loop does not close")
        if abs(rows[-1][0] - duration) > 1e-4:
            failures.append(f"{name}: wrong duration")
    return failures + ([f"{WIDE}: bytes left over"] if at != len(data) else [])


def main():
    data = GAME.read_bytes()
    failures = []
    if data != SOURCE.read_bytes():
        failures.append("the two copies differ")
    magic, version, tracks, count, rate = struct.unpack_from("<4sIIIf", data)
    if (magic, version, count, rate) != (b"STRD", 2, 22, 60):
        raise SystemExit("bad header")
    at, names = 20, []
    for _ in range(tracks):
        size = struct.unpack_from("<H", data, at)[0]
        names.append(data[at + 2:at + 2 + size].decode())
        at += 2 + size
    pace = re.search(r"Mode==1 \? (\d+)\.f : Mode==2 \? (\d+)\.f : Mode==3 \? (\d+)\.f : (\d+)\.f", RULES.read_text("utf-8"))
    sprint, aim, walk, run = map(int, pace.groups())
    speeds = dict(walk=walk, run=run, sprint=sprint)
    player = PLAYER.read_text("utf-8-sig")
    enter = dict(zip(GAITS, (0, *map(float, re.search(r"RunFrom=(\d+)\., SprintFrom=(\d+)\.;", player).groups()))))
    low, high = map(float, re.search(r"FMath::Clamp\(Ratio,\.4,2\.1\) : FMath::Clamp\(Ratio,([\d.]+),([\d.]+)\)", player).groups())
    if not walk <= aim < run < sprint:
        failures.append("paces out of order")
    for name, pace_ in (*speeds.items(), ("aim", aim)):
        gait = max((g for g in GAITS if pace_ > enter[g]), key=lambda g: enter[g])
        if name in GAITS and gait != name:
            failures.append(f"{name}: {pace_} cm/s plays the {gait}")
        if not low <= pace_ / MADE[gait] <= high:
            failures.append(f"{name}: the feet slip, {pace_ / MADE[gait]:.2f} times the {gait} clip")
    width = 5 + 4 * tracks
    for index in range(18):
        body, hands, slot, speed, duration, frames = struct.unpack_from("<iiiffi", data, at)
        at += 24
        name = f"{('Raven', 'Hush')[body]} {('empty', 'long gun', 'pistol')[hands]} {GAITS[slot - 1]}"
        if (body, hands, slot) != (index // 9, index // 3 % 3, index % 3 + 1):
            failures.append(f"{name}: out of order")
        if speed != MADE[GAITS[slot - 1]]:
            failures.append(f"{name}: planted at {speed:.0f} cm/s, it was made at {MADE[GAITS[slot - 1]]}")
        rows = [struct.unpack_from(f"<{width}f", data, at + 4 * width * i) for i in range(frames)]
        at += 4 * width * frames
        worst = max((angle(a[5 + 4 * k:9 + 4 * k], b[5 + 4 * k:9 + 4 * k]), names[k])
                    for a, b in zip(rows, rows[1:]) for k in range(tracks))
        seam = max(angle(rows[0][5 + 4 * k:9 + 4 * k], rows[-1][5 + 4 * k:9 + 4 * k]) for k in range(tracks))
        if worst[0] > STEP:
            failures.append(f"{name}: {worst[1]} turns {worst[0]:.0f} degrees in one sample")
        if seam > .5 or math.dist(rows[0][1:4], rows[-1][1:4]) > .1:
            failures.append(f"{name}: the loop does not close")
        if abs(rows[-1][0] - duration) > 1e-4:
            failures.append(f"{name}: wrong duration")
    # The standing arms: a long gun and a pistol for each body, one pose held.
    for index in range(4):
        body, hands, slot, speed, duration, frames = struct.unpack_from("<iiiffi", data, at)
        at += 24
        name = f"{('Raven', 'Hush')[body]} {('long gun', 'pistol')[hands - 1]} standing"
        if (body, hands, slot, speed, frames) != (index // 2, index % 2 + 1, 0, 0, 2):
            failures.append(f"{name}: out of order")
        rows = [struct.unpack_from(f"<{width}f", data, at + 4 * width * i) for i in range(frames)]
        at += 4 * width * frames
        if rows[0][1:] != rows[1][1:]:
            failures.append(f"{name}: it moves")
        for k in range(tracks):
            if abs(math.hypot(*rows[0][5 + 4 * k:9 + 4 * k]) - 1) > 1e-3:
                failures.append(f"{name}: {names[k]} is not a rotation")
    if at != len(data):
        failures.append("bytes left over")
    failures += wide(names, low, high, run, enter["sprint"])
    print("\n".join(failures) or f"Stride OK: {count} clips, walk {walk}, run {run}, sprint {sprint}, aim {aim} cm/s")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())

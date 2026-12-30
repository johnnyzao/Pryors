"""Checks Step.bin, StepWide.bin and Leap.bin: layout, seams, smooth joints, a planted foot that does not slide and the jump's times."""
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
# The same for the wide steps. They play at their own speed. The fast ones turn a joint up to 33 degrees when sped up to 400.
WIDE_STEP = 33
# How far a joint above the hips may be from the fast step, in degrees: the two are sampled at different moments.
UPPER = 2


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


def holds():
    """The still arms of the jump: one row per long gun and body, unit rotations, and ways only for weapons with one."""
    failures = []
    code = CODE / "Visuals/Characters"
    text = (code / "PryorsLeapHold.inl").read_text("utf-8")
    table, ways = text.split("constexpr FWay Ways[]={")
    rows = re.findall(r"\{(\d+),([01]), (\{\{.*?\}\}),\s*(\{\{.*?\}\})\}, //", table, re.S)
    found = [(int(d), int(b)) for d, b, _, _ in rows]
    carried = {int(d) for d in re.findall(r"^        \{(\d+), [01], 1, ", (code / "PryorsCarryHands.inl").read_text("utf-8")
                                         + (code / "PryorsTrialHands.inl").read_text("utf-8"), re.M)} - {1, 8, 9}
    if sorted(found) != sorted((d, b) for d in carried for b in (0, 1)):
        failures.append(f"jump holds: {sorted(found)} for the long guns {sorted(carried)}")
    for design, body, both, dash in rows:
        for part, count in ((both, 8), (dash, 4)):
            turns_ = re.findall(r"\{([-\d.,]+)\}", part)
            if len(turns_) != count or any(abs(math.hypot(*map(float, t.split(","))) - 1) > .001 for t in turns_):
                failures.append(f"jump hold {design} {BODY[int(body)]}: bad rotations")
    rooms = re.search(r"Rooms\[\]=\{(.*?)\n    \};", text, re.S)
    for design, body in re.findall(r"^        \{(\d+),([01]), ", rooms[1] if rooms else "", re.M):
        if (int(design), int(body)) not in found:
            failures.append(f"sprint room {design} {BODY[int(body)]}: no hold")
    middle = re.search(r"Middle\[2\]\[2\]\[4\]=(.*?), Sway\[2\]=\{([\d.]+),([\d.]+)\};", text)
    turns_ = re.findall(r"\{([-\d.,]+)\}", middle[1]) if middle else []
    if len(turns_) != 4 or any(abs(math.hypot(*map(float, t.split(","))) - 1) > .001 for t in turns_):
        failures.append("sprint hold: bad middle of the shoulder")
    if not middle or not all(0 <= float(share) <= 1 for share in middle.groups()[1:]):
        failures.append("sprint hold: bad sway")
    for design, body in re.findall(r"^        \{(\d+),([01]),[0-3],[01], ", ways, re.M):
        if (int(design), int(body)) not in found:
            failures.append(f"jump way {design} {BODY[int(body)]}: no hold")
    return failures


def blend(rows, seconds):
    """The sample at a time between two of them. Short way round for every rotation."""
    i = min(int(seconds * 60), len(rows) - 2)
    x = min(1, (seconds - rows[i][0]) / (rows[i + 1][0] - rows[i][0]))
    out = [p + (q - p) * x for p, q in zip(rows[i], rows[i + 1])]
    for k in range(5, len(out), 4):
        size = math.hypot(*out[k:k + 4])
        out[k:k + 4] = [v / size for v in out[k:k + 4]]
    return out


def wide(names, steps, high, run):
    """The fast steps at the full pace of the run: only the hips and the legs differ from the fast ones of Step.bin."""
    failures = []
    tracks, clips = read("StepWide.bin", b"STPW", 48, "<iiif")
    if tracks != names:
        return ["StepWide.bin: the tracks are not the ones of Step.bin"]
    legs = ("pelvis", "thigh_", "calf_", "foot_", "ball_")
    upper = [k for k, n in enumerate(names) if not n.startswith(legs)]
    start = float(re.search(r"WideRun=([\d.]+)f", (CODE / "Gameplay/PryorsLocomotion.h").read_text("utf-8"))[1])
    for i, ((body, hands, way, speed), duration, rows) in enumerate(clips):
        name = f"{BODY[body]} {('grenade', 'long gun', 'pistol')[hands]} wide {WAYS[way]}"
        if (body * 3 + hands) * 8 + way != i:
            failures.append(f"{name}: out of order")
        if not .97 < speed / 400 <= 1.0001:
            failures.append(f"{name}: planted at {speed:.0f} cm/s")
        if not .4 <= (start - 15) / speed or run / speed > high:
            failures.append(f"{name}: the feet slip")
        worst = turns(names, rows)
        if worst[0] > WIDE_STEP:
            failures.append(f"{name}: {worst[1]} turns {worst[0]:.0f} degrees in one sample")
        if max(angle(rows[0][5 + 4 * k:9 + 4 * k], rows[-1][5 + 4 * k:9 + 4 * k]) for k in range(len(names))) > .5 \
                or math.dist(rows[0][1:4], rows[-1][1:4]) > .1:
            failures.append(f"{name}: the loop does not close")
        _, length, fast = steps[((body * 3 + hands) * 2 + 1) * 8 + way]
        for share in range(0, 20):
            a, b = blend(rows, share / 20 * duration), blend(fast, share / 20 * length)
            far = max((angle(a[5 + 4 * k:9 + 4 * k], b[5 + 4 * k:9 + 4 * k]), names[k]) for k in upper)
            if far[0] > UPPER:
                failures.append(f"{name}: {far[1]} is {far[0]:.0f} degrees from the fast step")
                break
    return failures


def main():
    failures = []
    rules = (CODE / "Gameplay/Equipment/PryorsFpsRules.h").read_text("utf-8")
    sprint, aim, walk, run = map(int, re.search(
        r"Mode==1 \? (\d+)\.f : Mode==2 \? (\d+)\.f : Mode==3 \? (\d+)\.f : (\d+)\.f", rules).groups())
    made = (120, 251)  # The speed the slow and the fast steps were made at.
    player = (CODE / "Visuals/Characters/PryorsMotionPlayer.cpp").read_text("utf-8-sig")
    fast = float(re.search(r"RunFrom=(\d+)\.", player)[1])
    high = float(re.search(r"FMath::Clamp\(V\.Size2D\(\)/Source,\.4,([\d.]+)\)", player)[1])
    for name, pace in (("walking", walk), ("aiming", aim), ("running", run)):
        # Hush's steps are up to 3% slower.
        if pace / (.97 * made[pace > fast]) > high:
            failures.append(f"{name}: the feet slip at {pace} cm/s")
    names, steps = read("Step.bin", b"STEP", 96, "<iiiif")
    for i, ((body, hands, pace, way, speed), duration, rows) in enumerate(steps):
        name = f"{BODY[body]} {('grenade', 'long gun', 'pistol')[hands]} {('slow', 'fast')[pace]} {WAYS[way]}"
        if ((body * 3 + hands) * 2 + pace) * 8 + way != i:
            failures.append(f"{name}: out of order")
        # Hush's legs are his own on a driver 2% shorter.
        if not .97 < speed / made[pace] <= 1.0001:
            failures.append(f"{name}: planted at {speed:.0f} cm/s")
        worst = turns(names, rows)
        if worst[0] > STEP:
            failures.append(f"{name}: {worst[1]} turns {worst[0]:.0f} degrees in one sample")
        if max(angle(rows[0][5 + 4 * k:9 + 4 * k], rows[-1][5 + 4 * k:9 + 4 * k]) for k in range(len(names))) > .5 \
                or math.dist(rows[0][1:4], rows[-1][1:4]) > .1:
            failures.append(f"{name}: the loop does not close")
    failures += wide(names, steps, high, run)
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
    failures += holds()
    print("\n".join(failures) or f"Steps OK: {len(steps)} steps, 48 wide steps, {len(leaps)} jumps, aim {aim} cm/s")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())

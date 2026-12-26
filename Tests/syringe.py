"""Measure both wrists in a 4 s ERGB v2 or v3 syringe clip using the study rig bind pose.

Obtain the bind pose with Tools/Atelier/Gesture11Ref.py or use the equivalent
reference exported by the GASP baker. World rotations use Unreal's XYZW order.
"""
import argparse
import json
import math
from pathlib import Path
import struct
import sys

import numpy as np


HEADER = struct.Struct("<4sIIIff")
CONTACTS = 6
ROOT = Path(__file__).resolve().parents[1]
CLIPS = ROOT / "Assets/Characters/Motion/Downed"


def read_clip(path):
    data = path.read_bytes()
    magic, version, bones, frames, hz, duration = HEADER.unpack_from(data)
    if version not in (2, 3) or (magic, bones, frames, hz, duration) != (b"ERGB", 88, 241, 60., 4.):
        raise ValueError(f"{path.name}: expected ERGB v2 or v3, 88 bones, 241 frames at 60 Hz")
    names = []
    pos = HEADER.size
    for _ in range(bones):
        length, = struct.unpack_from("<H", data, pos)
        pos += 2
        if not 0 < length < 128 or pos + length > len(data):
            raise ValueError(f"{path.name}: invalid bone name")
        names.append(data[pos:pos + length].decode("ascii"))
        pos += length

    width = 4 + bones * 4 + CONTACTS + (bones * 3 if version == 3 else 0)
    if len(set(names)) != bones or (len(data) - pos) != width * frames * 4:
        raise ValueError(f"{path.name}: duplicated bone name or invalid frame length")
    values = np.frombuffer(data, dtype="<f4", offset=pos).reshape(frames, width).astype(float)
    if not np.all(np.isfinite(values)):
        raise ValueError(f"{path.name}: non-finite frame value")
    times = np.arange(frames) / hz
    if not np.allclose(values[:, 0], times, atol=1e-5, rtol=0):
        raise ValueError(f"{path.name}: invalid frame times")
    if version == 3:
        offsets = values[:, 4 + bones * 4 + CONTACTS:].reshape(frames, bones, 3)
        for i, name in enumerate(names):
            if not name.startswith(("index_", "middle_", "ring_", "pinky_", "thumb_")) and np.any(offsets[:, i]):
                raise ValueError(f"{path.name}: unexpected translation on {name}")
    pose = values[:, 4:4 + bones * 4].reshape(frames, bones, 4)
    if not np.allclose(np.linalg.norm(pose, axis=2), 1., atol=1e-3, rtol=0):
        raise ValueError(f"{path.name}: invalid quaternion length")
    return names, times, pose


def mul(a, b):
    av, aw = a[:3], a[3]
    bv, bw = b[:3], b[3]
    return np.r_[aw * bv + bw * av + np.cross(av, bv), aw * bw - av @ bv]


def inverse(q):
    return q * [-1, -1, -1, 1]


def rotate(q, v):
    cross = 2 * np.cross(q[:3], v)
    return v + q[3] * cross + np.cross(q[:3], cross)


def unit(v):
    norm = np.linalg.norm(v)
    if not np.isfinite(norm) or norm < 1e-8:
        raise ValueError("Degenerate direction in the bind pose")
    return v / norm


def wrap(degrees):
    return (degrees + 180.) % 360. - 180.


def angles(side, pose, names, bind):
    forearm, hand, middle, thumb = (
        f"{bone}_{side}" for bone in ("lowerarm", "hand", "middle_01", "thumb_01")
    )
    if bind[hand]["parent"] != forearm:
        raise ValueError(f"Unexpected parent of {hand}: {bind[hand]['parent']}")
    forearm_ref, hand_ref, middle_ref, thumb_ref = (
        np.array(bind[n]["position"], float) for n in (forearm, hand, middle, thumb)
    )
    axis = unit(hand_ref - forearm_ref)
    h0 = unit(middle_ref - hand_ref)
    palm = unit(np.cross(axis, thumb_ref - hand_ref))
    across = unit(np.cross(palm, axis))
    qforearm, qhand = (unit(np.array(bind[b]["world"], float)) for b in (forearm, hand))

    for track in pose[:, names.index(hand)]:
        # Bind-space delta of the hand with the motion of the forearm factored out.
        delta = mul(mul(qforearm, unit(track)), inverse(qhand))
        h = rotate(delta, h0)
        flex = math.atan2(h @ across, h @ axis) - math.atan2(h0 @ across, h0 @ axis)
        deviation = math.asin(np.clip(h @ palm, -1., 1.)) - math.asin(np.clip(h0 @ palm, -1., 1.))
        twist = 2 * math.atan2(delta[:3] @ axis, delta[3])
        bend = math.acos(np.clip(axis @ h, -1., 1.))
        yield [wrap(math.degrees(v)) for v in (flex, deviation, twist, bend)]


def driver_bind():
    raw = json.loads((ROOT / "Tools/Atelier/Downed/source/movimento.json").read_text())
    bind = {}
    for bone, parent, point in zip(raw["bones"], raw["parents"], raw["ref"]):
        bind[bone] = {"world": unit(np.array(point[3:])), "position": np.array(point[:3]), "parent": parent}
        if parent in bind:
            delta = bind[bone]["position"] - bind[parent]["position"]
            bind[bone]["offset"] = rotate(inverse(bind[parent]["world"]), delta)
    return bind


def driver_angles(side, pose, names, bind):
    """SK_Model_F uses local X for forearm twist and local Z and Y for wrist swing."""
    hand, forearm = "hand_" + side, "lowerarm_" + side
    ref = mul(inverse(bind[forearm]["world"]), bind[hand]["world"])
    rest = 2 * math.atan2(ref[0], ref[3])
    for q in pose[:, names.index(hand)]:
        q = unit(q if q[3] >= 0 else -q)
        twist = unit(q * [1, 0, 0, 1])
        swing = mul(q, inverse(twist))
        axis_length = np.linalg.norm(swing[:3])
        angle = 2 * math.atan2(axis_length, swing[3])
        factor = angle / axis_length if axis_length > 1e-8 else 2
        roll = 2 * math.atan2(twist[0], twist[3]) - rest
        yield [wrap(math.degrees(x)) for x in (-swing[2] * factor, swing[1] * factor, roll, angle)]


def check_elbow(pose, names, bind, driver=False):
    """A bent arm can satisfy the flexion limit while the forearm spins around its axis."""
    upper, lower, hand = "upperarm_r", "lowerarm_r", "hand_r"
    # Rua_M visible bind plane, cross(elbow - shoulder, wrist - elbow) converted
    # to UE axes. The study rig drives it but has a different rest-plane normal.
    hinge = unit(np.array([.79454812, .05739366, -.60448264]))
    axis = {n: rotate(inverse(np.array(bind[n]["world"])), hinge) for n in (upper, lower)}
    if driver:
        axis = {n: np.array([0., 0., 1.]) for n in (upper, lower)}
    chain = []
    bone = lower
    while bone in names:
        chain.append(names.index(bone))
        bone = bind[bone]["parent"]
    errors, steps, bends = [], [], []
    previous = None
    for frame in pose:
        local = unit(frame[names.index(lower)])
        errors.append(math.degrees(math.acos(np.clip(axis[upper] @ rotate(local, axis[lower]), -1., 1.))))
        arm = unit(np.array(bind[lower]["offset"]))
        fore = rotate(local, unit(np.array(bind[hand]["offset"])))
        bends.append(math.degrees(math.acos(np.clip(arm @ fore, -1., 1.))))
        world = np.array([0., 0., 0., 1.])
        for k in reversed(chain):
            world = mul(world, frame[k])
        world = unit(world)
        if previous is not None:
            steps.append(math.degrees(2 * math.acos(min(1., abs(previous @ world)))))
        previous = world
    print(f"  elbow: flexion {max(bends):.3f}, hinge mismatch {max(errors):.3f}, "
          f"forearm step {max(steps):.3f} degrees")
    # Regression thresholds for the approved 60 Hz take, including the downed seams.
    return max(bends) > 145 or max(errors) > 1 or max(steps) > 15


def check(path, bind, expected_names):
    names, times, pose = read_clip(path)
    driver = HEADER.unpack_from(path.read_bytes())[1] == 3
    if driver:
        bind = driver_bind()
    if names != expected_names:
        raise ValueError(f"{path.name}: bone list differs from syringe.bin")
    contact = (times >= 1.35) & (times <= 3.0)
    failed = False
    print(f"{path.name}: {len(times)} poses a 60 Hz")
    if path.name == "syringe_gasp.bin":
        failed |= check_elbow(pose, names, bind, driver)
        grip = np.fromfile(path.with_name("syringe_gasp_grip.bin"), "<f4").reshape(241, 7)
        if not np.isfinite(grip).all() or not np.allclose(np.linalg.norm(grip[:, 3:], axis=1), 1., atol=1e-4):
            raise ValueError("Invalid hand-relative grip track")
    for side in "rl":
        measure = driver_angles if driver else angles
        values = np.array(list(measure(side, pose, names, bind)))
        # Only the right hand delivers the injection. The grounded palm needs extension.
        support = (75., 25., 95.)
        if driver:
            failed |= bool(np.any(values[:, 0] < -70.0001))
        for window, mask, limits in (
            ("contacto", contact, support if driver and side == "l" else (25., 15., 95.)),
            ("resto", ~contact, support if driver else (45., 25., 95.)),
        ):
            results = []
            for axis, name in enumerate(("flexÃ£o", "desvio", "pronaÃ§Ã£o", "Ã¢ngulo antebraÃ§o-mÃ£o")):
                samples = np.abs(values[mask, axis])
                worst = int(samples.argmax())
                limit = limits[axis] if axis < len(limits) else math.inf
                bad = int(np.count_nonzero(samples > limit + 1e-4))
                failed |= bad > 0
                suffix = f" ({bad} fora de Â±{limit:g}Â°)" if bad else ""
                results.append(f"{name} {samples[worst]:.2f}Â° aos {times[mask][worst]:.3f}s{suffix}")
            print(f"  punho {side} / {window}: " + ", ".join(results))
    print(f"PRYORS_TEST {'FAIL' if failed else 'PASS'} syringe_wrists {path.name}")
    return failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default=ROOT / "Tools/Atelier/StudyRig.json",
                        type=Path, help="Skeleton reference of the studies, as JSON")
    parser.add_argument("clips", nargs="*", type=Path, default=[CLIPS / "syringe_gasp.bin"])
    args = parser.parse_args()
    try:
        bind = json.loads(args.ref.read_text(encoding="utf-8-sig"))
        old_names, _, _ = read_clip(CLIPS / "syringe.bin")
        results = [check(path, bind, old_names) for path in args.clips]
        return int(any(results))
    except (OSError, ValueError, KeyError, struct.error) as error:
        print(f"PRYORS_TEST FAIL syringe_wrists: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

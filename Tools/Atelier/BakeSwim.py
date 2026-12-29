"""Retarget the two approved Quaternius surface loops for Raven and Hush.

python -B Tools/Atelier/BakeSwim.py [--check]
Requires NumPy and SciPy. SwimSource.json is produced by BakeSwimSource.py.
Both outputs already use SK_Model_F. Do not pass them through RetargetDriver.
"""
import argparse
import json
from pathlib import Path
import struct
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as Rotation

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "Assets/Characters/Motion"
GAME = ROOT / "Content/Pryors/Motion"
TAKES = ("Swim_Idle_Loop", "Swim_Fwd_Loop")
WATER = 147.  # Mesh origin 92 cm under the capsule centre, centre 55 cm under water.
HZ = 60
BIND = json.loads((ROOT / "Tools/Atelier/StudyRig.json").read_text())
JOINTS = json.loads((ASSETS / "SwimJoints.json").read_text())
SOURCE = json.loads((ASSETS / "SwimSource.json").read_text())


def tracks():
    data = (GAME / "Gesture11.bin").read_bytes()
    magic, version, count = struct.unpack_from("<4sII", data)
    if (magic, version, count) != (b"G11B", 1, 25):
        raise ValueError("Unexpected driver")
    offset, result = 20, []
    for _ in range(count):
        size, = struct.unpack_from("<H", data, offset)
        result.append(data[offset+2:offset+2+size].decode("ascii"))
        offset += 2 + size
    return result, data[20:offset]


NAMES, HEADER = tracks()


def unit(v):
    return v / np.maximum(1.e-9, np.linalg.norm(v, axis=-1, keepdims=True))


def dot(a, b):
    return np.sum(a * b, axis=-1)


def arc(start, end):
    a, b = unit(start), unit(end)
    return Rotation.from_quat(np.column_stack((np.cross(a, b), 1. + dot(a, b))))


def angle_about(axis, a, b):
    return np.arctan2(dot(axis, np.cross(a, b)), dot(a, b) - dot(axis, a) * dot(axis, b))


def turn(axis, radians):
    return Rotation.from_rotvec(axis * radians[:, None])


def smooth(values, width):
    return gaussian_filter1d(values, width, axis=0, mode="wrap")


def sample(take):
    """Resample the closed FBX cycle, retaining its original period and clock."""
    data = np.asarray(SOURCE["clips"][take])
    n = len(data) - 1
    count = round(n * HZ / SOURCE["fps"])
    if np.max(abs(data[0, :-12] - data[-1, :-12])) > .05:
        raise ValueError("Open source loop")
    data[-1] = data[0]
    rows = CubicSpline(np.arange(n+1), data, bc_type="periodic")(np.arange(count) * n / count)
    points = {k: rows[:, i*3:i*3+3] for i, k in enumerate(SOURCE["joints"])}
    rotations = [Rotation.from_quat(block) for block in np.split(rows[:, -12:], 3, axis=1)]
    return points, rotations


def distribute(rot, prefix, names, start, end, shares):
    step = (start.inv() * end).as_rotvec()
    for name, share in zip(names, shares):
        rot[prefix + name] = start * Rotation.from_rotvec(share * step)


def fit(body, action):
    """Map directions, never FBX lengths, and share motion across the longer spine."""
    take = TAKES[action]
    src, (hips, chest, head) = sample(take)
    base = {n: np.array(p) for n, p in JOINTS[body].items()}
    n = len(src["pelvis"])
    if action:
        # Lift the gaze on the glide without extending the neck beyond the
        # capture. The torso and legs stay on the same axis.
        lift = Rotation.from_euler("x", 5., degrees=True)
        hips, chest, head = (lift * q for q in (hips, chest, head))
        src = {k: lift.apply(p) for k, p in src.items()}
    delta = {"pelvis": hips, "head": head}
    distribute(delta, "spine_0", "12345", hips, chest, [.10, .27, .50, .76, 1.])
    distribute(delta, "neck_0", "12", chest, head, [.44, .80])
    for side in "lr":
        sign = 1 if side == "l" else -1

        def bone(key):
            return key + "_" + side

        def axis(a, b):
            return unit(base[bone(b)] - base[bone(a)])

        def motion(a, b):
            return unit(src[bone(b)] - src[bone(a)])

        # Scapular motion starts with the reach. The source clavicles point
        # backwards on the bind frame, so follow elevation and protraction
        # of the upper arm in chest space rather than copying their offsets.
        upper = motion("upperarm", "lowerarm")
        fore = motion("lowerarm", "hand")
        if action:
            # At the glide the longer fingers meet. During recovery the hand
            # sweeps over the opening knee. Widen the stroke from the shoulder
            # and lead the wrist outside the thigh before it folds underneath.
            phase = np.arange(n) / n
            def window(center, radius):
                distance = abs((phase - center + .5) % 1. - .5)
                return .5 + .5 * np.cos(np.pi * np.minimum(1., distance / radius))
            glide, sweep = window(.235, .20), window(.8125, .15)
            upper[:, 0] += sign * (.10 * glide + .20 * sweep)
            fore[:, 0] += sign * (.035 * glide + .26 * sweep)
            upper, fore = unit(upper), unit(fore)
        reach = chest.inv().apply(upper)
        yaw = sign * (4. + 13. * reach[:, 1] + 5. * reach[:, 2])
        rise = -sign * (8. + 15. * reach[:, 2])
        collar = chest * Rotation.from_euler("zy", np.column_stack((yaw, rise)), degrees=True)
        delta[bone("clavicle")] = collar
        u0, v0 = axis("upperarm", "lowerarm"), axis("lowerarm", "hand")
        arm = collar * arc(u0, collar.inv().apply(upper))
        # Fade out the pole as the arm straightens. Its direction is unstable
        # at extension, while the forearm direction remains fully defined.
        bend = np.clip((1. - dot(upper, fore)) / .22, 0., 1.)
        twist = angle_about(upper, arm.apply(v0), fore)
        twist = smooth(np.clip(sign * twist, -1.12, 1.38) * bend, 2.) * sign
        arm = arm * turn(u0, twist)
        lower = arc(arm.apply(v0), fore) * arm
        delta[bone("upperarm")] = arm
        delta[bone("lowerarm")] = lower

        # Transfer the paddle plane from the outer knuckles. Leave the wrist
        # near neutral while carrying pronation on the forearm's long axis.
        span = axis("pinky_01", "index_01")
        paddle = motion("pinky_01", "index_01")
        roll = angle_about(fore, lower.apply(span), paddle)
        roll = smooth(np.clip(roll, -1.40, 1.40), 2.)
        wrist = lower * turn(v0, roll)
        h0 = axis("hand", "middle_01")
        catch = arc(h0, wrist.inv().apply(motion("hand", "middle_01"))).as_rotvec()
        delta[bone("hand")] = wrist * Rotation.from_rotvec(.45 * catch)

        # The frog kick opens at the hips and the knees drive the return.
        # Derive thigh rotation from the shin pole with a damped straight leg.
        th0, sh0 = axis("thigh", "calf"), axis("calf", "foot")
        thigh, shin = motion("thigh", "calf"), motion("calf", "foot")
        leg = hips * arc(th0, hips.inv().apply(thigh))
        bend = np.clip((1. - dot(thigh, shin)) / .18, 0., 1.)
        twist = angle_about(thigh, leg.apply(np.array([0., -1., 0.])), shin)
        leg = leg * turn(th0, smooth(np.clip(twist, -.65, .65) * bend, 1.6))
        calf = arc(leg.apply(sh0), shin) * leg
        delta[bone("thigh")] = leg
        delta[bone("calf")] = calf
        # Limits refer to the target foot, whose resting angle is different.
        f0 = axis("foot", "ball")
        foot = calf.inv().apply(motion("foot", "ball"))
        neutral = np.arctan2(-f0[2], f0[1])
        flex = np.arctan2(-foot[:, 2], foot[:, 1])
        flex = smooth(np.clip(flex - neutral, -.31, .84), 1.3) + neutral
        neutral = np.arcsin(f0[0])
        side_angle = smooth(np.clip(np.arcsin(foot[:, 0]) - neutral, -.32, .32), 1.3) + neutral
        direction = np.column_stack((np.sin(side_angle), np.cos(side_angle) * np.cos(flex),
                                     -np.cos(side_angle) * np.sin(flex)))
        delta[bone("foot")] = delta[bone("ball")] = calf * arc(f0, direction)

    # Keep the source's breathing and the stroke's lift at the same waterline
    # for both bodies. In the FBX, treading water and swimming use different
    # origins. Register the mouth to the surface, then leave all joints free.
    pelvis = src["pelvis"] - src["pelvis"].mean(axis=0)
    pelvis[:, 1] += -12. if action else -2.
    pelvis[:, 2] *= .65
    # The follower mesh contributes its bind inverse, while the component
    # transforms and therefore the length of the spine come from SK_Model_F.
    driver = JOINTS["F"]
    current = pelvis.copy()
    for name in NAMES[1:9]:
        parent = BIND[name]["parent"]
        current += delta[parent].apply(np.subtract(driver[name], driver[parent]))
    mouth = current + head.apply([0., 11. if body == "F" else 12., -1.])
    pelvis[:, 2] += WATER + (3. if action else 6.) - mouth[:, 2].min()

    # Each skin has its own joints, but both use the same local driver axes.
    world = {k: delta[k] * Rotation.from_quat(BIND[k]["world"]) for k in NAMES}
    world["root"] = Rotation.from_quat(BIND["root"]["world"])
    local = np.stack([(world[BIND[k]["parent"]].inv() * world[k]).as_quat() for k in NAMES], axis=1)
    for i in range(1, n):
        local[i, dot(local[i], local[i-1]) < 0] *= -1
    if np.min(np.abs(dot(local, np.roll(local, 1, axis=0)))) < np.cos(np.radians(15.)):
        raise ValueError(f"{body} {take}: abrupt joint rotation")
    rows = np.column_stack((np.arange(n) / HZ, pelvis, np.zeros(n), local.reshape(n, -1)))
    rows = np.vstack([rows, rows[0]])
    rows[-1, 0] = n / HZ
    print(f"{body} {take}: {n+1} samples, {n/HZ:.3f}s, pelvis Z {pelvis[:, 2].min():.1f}..{pelvis[:, 2].max():.1f}")
    return rows.astype("<f4")


def bake():
    data = bytearray(struct.pack("<4sIIIf", b"SWIM", 1, len(NAMES), 4, HZ) + HEADER)
    for index, body in enumerate("FM"):
        for action in (0, 1):
            rows = fit(body, action)
            if not np.all(np.isfinite(rows)):
                raise ValueError("Non-finite swim data")
            data += struct.pack("<iifi", index, action, rows[-1, 0], len(rows)) + rows.tobytes()
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare both copies without writing")
    parser.add_argument("--output", type=Path, help="Bake a single isolated copy instead")
    args = parser.parse_args()
    outputs = [args.output] if args.output else [ASSETS / "Swim.bin", GAME / "Swim.bin"]
    blob = bake()
    for output in outputs:
        if args.check:
            if output.read_bytes() != blob:
                raise SystemExit(f"Out of date: {output}")
        else:
            output.write_bytes(blob)
    print("Swim bank verified" if args.check else f"Baked {len(blob)} bytes")

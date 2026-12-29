"""Verify the shipped SWIM samples and cross-fades on both sets of joints."""
import argparse
import json
import struct
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Assets/Characters/Motion"
MOTION = ROOT / "Content/Pryors/Motion"


def read_bank(path):
    data = path.read_bytes()
    assert struct.unpack_from("<4sIIIf", data) == (b"SWIM", 1, 25, 4, 60.)
    cursor, names = 20, []
    for _ in range(25):
        size, = struct.unpack_from("<H", data, cursor)
        cursor += 2
        names.append(data[cursor:cursor + size].decode("ascii"))
        cursor += size
    assert data[20:cursor] == (MOTION / "Gesture11.bin").read_bytes()[20:cursor]
    clips = []
    for index in range(4):
        body, action, duration, count = struct.unpack_from("<iifi", data, cursor)
        cursor += 16
        assert (body, action) == divmod(index, 2)
        assert count == round(duration * 60) + 1 and count > 2
        rows = np.frombuffer(data, "<f4", count * 105, cursor).reshape(count, 105)
        cursor += rows.nbytes
        assert np.isfinite(rows).all()
        assert np.allclose(rows[:, 0], np.arange(count) / 60)
        assert np.allclose(rows[0, 1:], rows[-1, 1:])
        q = rows[:, 5:].reshape(count, 25, 4)
        assert np.allclose(np.linalg.norm(q, axis=2), 1., atol=1e-5)
        assert np.min(abs((q[:-1] * q[1:]).sum(axis=2))) > np.cos(np.radians(15))
        clips.append(rows[:-1].astype(float))
    assert cursor == len(data)
    return names, clips


def check(path):
    names, clips = read_bank(path)
    rig = json.loads((ROOT / "Tools/Atelier/StudyRig.json").read_text())
    joints = json.loads((SOURCE / "SwimJoints.json").read_text())
    for body, key in enumerate("FM"):
        idle, stroke = clips[2*body:2*body+2]
        period = int(np.lcm(len(idle), len(stroke)))
        # All relative phases that the common server clock can reach.
        ticks = np.arange(period)
        a, b = idle[ticks % len(idle)], stroke[ticks % len(stroke)]
        qa, qb = (r[:, 5:].reshape(period, 25, 4) for r in (a, b))
        dot = (qa * qb).sum(axis=2, keepdims=True)
        qb = np.where(dot < 0, -qb, qb)
        # Both skins follow the complete transforms of the Raven leader mesh.
        base = {n: np.array(p) for n, p in joints["F"].items()}
        low, high = 1e6, -1e6
        for weight in np.linspace(0, 1, 21):
            # FTransform::BlendWith uses shortest-path normalized linear interpolation.
            q = qa * (1.-weight) + qb * weight
            q /= np.linalg.norm(q, axis=2, keepdims=True)
            xyz = {"pelvis": a[:, 1:4]*(1.-weight) + b[:, 1:4]*weight}
            world = {"root": Rotation.from_quat(rig["root"]["world"])}
            for i, name in enumerate(names):
                parent = rig[name]["parent"]
                world[name] = world[parent] * Rotation.from_quat(q[:, i])
                if name != "pelvis":
                    offset = base[name] - base[parent]
                    local = Rotation.from_quat(rig[parent]["world"]).inv().apply(offset)
                    xyz[name] = xyz[parent] + world[parent].apply(local)
            head = world["head"] * Rotation.from_quat(rig["head"]["world"]).inv()
            mouth = xyz["head"] + head.apply([0., 11.+body, -1.])
            depth = mouth[:, 2] - 147.  # 92 cm mesh offset plus 55 cm immersion
            low, high = min(low, depth.min()), max(high, depth.max())
            if weight == 1:
                span = np.linalg.norm(xyz["hand_l"] - xyz["hand_r"], axis=1)
                assert np.ptp(span) > 25
        print(f"{key}: {period*21} poses, mouth above surface {low:.2f}..{high:.2f} cm")
        assert low >= 2.99, "mouth clearance below the calibrated 3 cm margin"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bank", type=Path, default=MOTION / "Swim.bin")
    args = parser.parse_args()
    check(args.bank)

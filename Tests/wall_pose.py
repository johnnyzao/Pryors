"""The pose of a raised weapon beside a wall, with the game's own code over recorded aims and without opening the game.

python Tests/wall_pose.py
Walks up to a wall and back with the 13 weapons, both bodies, standing and crouched, level and 35 degrees up and down.
The weapon goes across the chest with the muzzle low and the arms down. On a long gun the left hand lets go before its arm
twists and takes hold again further out. Approved by the player on 30 December 2026.
"""
import lzma
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "Motion"))
import cut
import native

CODE = native.ROOT / "Source/Pryors/Visuals/Characters"
PISTOLS = (1, 8, 9)
HZ, PACE, NEAR, FAR = 60, 200., 40., 190.


def headers(wall=None):
    body = (CODE / "PryorsBodyMesh.cpp").read_text("utf-8-sig")
    name = "PryorsBodyMesh.cpp"
    at = cut.find(body, "    void Reach(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FLimb& Limb,", name)
    start = body.rfind("template", 0, at)
    return {"Turn.inl": cut.function(body, "    void TransformBranch(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,int32 Root,", name),
            "Reach.inl": body[start:at] + cut.function(body[at:], "    void Reach(", name),
            "Wall.inl": wall or (CODE / "PryorsWallHold.inl").read_text("utf-8-sig")}


def aims():
    """The recorded aims: weapon, body, crouched, barrel, muzzle from the weapon, the weapon and every bone in component space."""
    with np.load(lzma.open(native.FIXTURES / "WallAims.xz")) as file:
        head, rows = file["head"], file["rows"] / np.array([50.] * 3 + [16000.] * 4)
    rows[..., 3:] /= np.linalg.norm(rows[..., 3:], axis=-1, keepdims=True)
    return [dict(design=int(h[0]), body=int(h[1]), low=int(h[2]), barrel=h[3], muzzle=h[4:7], rows=r) for h, r in zip(head, rows)]


def pitched(rows, bones, parents, degrees):
    """The trunk above spine_05 leans with the sight."""
    root = bones.index("spine_05")
    under = {root}
    for bone, parent in enumerate(parents):
        if parent in under:
            under.add(bone)
    half, out = np.radians(degrees) / 2, rows.copy()
    lean = np.array([np.sin(half), 0, 0, np.cos(half)])
    for i in [0] + [bone + 1 for bone in under]:
        out[i, :3] = rows[root + 1, :3] + native.turned(lean, rows[i, :3] - rows[root + 1, :3])
        out[i, 3:] = native.times(lean, rows[i, 3:])
    return out


def walk():
    """Distance to the wall in every frame: up to it, still, back, and still again."""
    way = np.arange(FAR, NEAR, -PACE / HZ)
    return np.concatenate([way, np.full(60, NEAR), way[::-1], np.full(30, FAR)])


def rooms(wall, reach, pitch):
    """SightRoom as PryorsRig.cpp gives it: 600 cm/s closer, 240 cm/s back."""
    drawn, out = 0., []
    for goal in np.maximum(0, reach - (wall / np.cos(np.radians(pitch)) - 4)):
        drawn += np.clip(goal - drawn, -240. / HZ, 600. / HZ)
        out.append(reach - drawn)
    return np.array(out)


def run(cases, wall=None, folder=None):
    """Adds the frames of each case: in, loose, holding off, other arm, weapon, pose and the arm that never lets go."""
    head = native.takes()
    bones, parents = head["bones"], head["parents"]
    with tempfile.TemporaryDirectory(prefix="wall-pose-") as temporary:
        folder = Path(temporary)
        exe = native.build("WallPose.cpp", folder, headers(wall))

        def part(index):
            some, out = cases[index::6], [struct.pack("<i", len(bones))]
            for bone, parent in zip(bones, parents):
                out.append(struct.pack("<i", len(bone)) + bone.encode() + struct.pack("<i", parent))
            out += [np.array(head["refs"][:7 * len(bones)], "<f4").tobytes(), struct.pack("<i", len(some))]
            for case in some:
                frames = np.stack([case["room"], case["shoot"], case["may"]], 1)
                out.append(struct.pack("<2i5f", case["design"], len(frames), case["low"], case["pitch"], case["barrel"], case["reach"], 1 / HZ))
                out += [case["aim"].astype("<f4").tobytes(), frames.astype("<f4").tobytes()]
            source, result = folder / f"{index}.bin", folder / f"{index}.out"
            source.write_bytes(b"".join(out))
            subprocess.run([exe, source, result], check=True)
            rows, at = np.fromfile(result, "<f4").reshape(-1, 12 + 7 * (len(bones) + 7)), 0
            for case in some:
                case["out"] = rows[at:at + len(case["room"])]
                at += len(case["room"])
            assert at == len(rows)

        with ThreadPoolExecutor(6) as pool:
            list(pool.map(part, range(6)))
    return bones


def cases(pitches=(0, -35, 35)):
    head, out, wall = native.takes(), [], walk()
    for aim in aims():
        reach = aim["barrel"] + (48 if aim["design"] in PISTOLS else 38)
        for pitch in pitches:
            out.append(dict(aim, pitch=pitch, reach=reach, wall=wall, room=rooms(wall, reach, pitch), shoot=np.ones(len(wall)),
                            may=np.ones(len(wall)), aim=pitched(aim["rows"], head["bones"], head["parents"], pitch) if pitch else aim["rows"]))
    return out


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def between(a, b):
    return np.degrees(np.arccos(np.clip((unit(a) * unit(b)).sum(-1), -1, 1)))


def twist(top, fore, hand, index, pinky):
    """Turn of the hand about the forearm, from the plane of the elbow, in degrees."""
    along = unit(hand - fore)
    flat = lambda v: v - along * (v * along).sum(-1, keepdims=True)
    up, knuckles = unit(flat(fore - top)), flat(index - pinky)
    return np.degrees(np.arctan2((np.cross(along, up) * knuckles).sum(-1), (up * knuckles).sum(-1)))


def check(case, bones):
    out, name = case["out"], f"{native.NAMES[case['design']]} {native.BODY[case['body']]} {'crouched' if case['low'] else 'standing'} {case['pitch']:+d}"
    faults, said = [], {}
    if not np.isfinite(out).all():
        return [f"{name}: a bone went to nowhere"], said
    long_gun = case["design"] not in PISTOLS
    drawn, loose, off = out[:, 0], out[:, 1], out[:, 2] > 0
    other, gun, pose, held = out[:, 3:12].reshape(-1, 3, 3), out[:, 12:19], out[:, 19:-42].reshape(len(out), -1, 7), out[:, -42:].reshape(-1, 6, 7)
    at = lambda bone: pose[:, bones.index(bone), :3]
    need = lambda good, text: None if good else faults.append(f"{name}: {text}")
    still = slice(int((FAR - NEAR) / PACE * HZ) + 45, int((FAR - NEAR) / PACE * HZ) + 60)

    muzzle = gun[:, :3] + native.turned(gun[:, 3:], np.tile(case["muzzle"], (len(gun), 1)))
    past = muzzle[:, 1] - case["wall"]
    said["past"] = past[still].max()
    need(said["past"] < 7, f"the muzzle ends {said['past']:.1f} cm past the wall")
    if case["pitch"] <= 0:
        said["elbow"] = (at("upperarm_r") - at("lowerarm_r"))[still, 2].min()
        need(said["elbow"] > 15, f"the firing elbow is only {said['elbow']:.0f} cm under the shoulder")
    need(muzzle[still, 2].max() < at("upperarm_r")[still, 2].min(), "the muzzle ends above the shoulder")
    ahead = native.turned(gun[:, 3:], np.tile([1., 0, 0], (len(gun), 1)))
    step = np.degrees(np.linalg.norm(np.diff(ahead, axis=0), axis=1))
    said["turn"], said["hand"] = step.max(), np.linalg.norm(np.diff(at("hand_r"), axis=0), axis=1).max()
    need(said["turn"] < 16 and said["hand"] < 5, f"the weapon jumps {said['turn']:.0f} degrees and {said['hand']:.1f} cm in one frame")
    need(np.abs(pose[-1] - pose[0]).max() < .02, "the aim does not come back whole")
    need(np.abs(np.linalg.norm(at("hand_l") - at("lowerarm_l"), axis=1) / np.linalg.norm(at("hand_l") - at("lowerarm_l"), axis=1)[0] - 1).max() < .01, "the forearm stretches")

    if not long_gun:
        need(loose.max() == 0, "a pistol lets go")
        return faults, said
    need(loose[still].min() == 1, "the left hand never lets go")
    need(np.diff(off.astype(int)).clip(0).sum() == 1, "the left hand hesitates")
    if off.any():
        said["lets go"], said["holds again"] = case["wall"][np.argmax(off)], case["wall"][len(off) - np.argmax(off[::-1])]
        need(said["holds again"] >= said["lets go"], "it takes hold closer than it lets go")
    top, fore, hand, middle, index, pinky = (held[:, i, :3] for i in range(6))
    turn = twist(top, fore, hand, index, pinky)
    turn = np.abs((turn - turn[0] + 180) % 360 - 180)
    holding = loose == 0
    said["twist"], said["wrist"] = turn[holding].max(), between(hand - fore, middle - hand)[holding].max()
    need(said["twist"] < 34, f"the left forearm twists {said['twist']:.0f} degrees while it holds")
    said["slip"] = np.linalg.norm(np.diff(at("hand_l"), axis=0), axis=1).max()
    need(said["slip"] < (13 if case["pitch"] > 0 else 7.5), f"the left hand jumps {said['slip']:.1f} cm in one frame")
    drop = unit(at("hand_l") - at("upperarm_l"))[still]
    need(drop[:, 2].max() < -.85, "the loose arm does not hang")
    mirrored = unit(other[:, 2] - other[:, 0])[still]
    need(np.abs(mirrored - drop * [-1, 1, 1]).max() < .06, "the loose arm differs on the left shoulder")
    return faults, said


def main():
    found = cases()
    # The support hand comes back for its work on the weapon, and with the sights down.
    work = [dict(case, may=(np.arange(len(case["room"])) < 95).astype(float)) for case in found if case["pitch"] == 0 and case["design"] not in PISTOLS]
    lower = [dict(case, shoot=np.clip((95 - np.arange(len(case["room"]))) / 12, 0, 1)) for case in found if case["pitch"] == 0]
    bones, failures, worst = run(found + work + lower), [], {}
    for case in found:
        faults, said = check(case, bones)
        failures += faults
        for key, value in said.items():
            worst.setdefault((case["design"] in PISTOLS, key), []).append(value)
    for case in work:
        if case["out"][95 + 25:, 1].max() > 0 or case["out"][94, 1] < 1:
            failures.append(f"{native.NAMES[case['design']]}: the left hand does not come back to work the weapon")
    for case in lower:
        if case["out"][95 + 25:, 1].max() > 0 or np.abs(case["out"][-1, 19:-42] - case["out"][0, 19:-42]).max() > .02:
            failures.append(f"{native.NAMES[case['design']]}: lowering the weapon beside the wall leaves something behind")
    print("\n".join(f"  {'pistols' if pistol else 'long guns'} {key}: {min(v):.1f} to {max(v):.1f}" for (pistol, key), v in worst.items()))
    print("\n".join(failures[:40]) or f"Wall pose OK: {len(found)} walks up to the wall and back, {len(work) + len(lower)} with the hand called back")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())

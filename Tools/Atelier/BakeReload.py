"""Bakes the approved reload study into Content/Pryors/Motion/Reload.bin and its copy in Assets/Characters/Motion.

The study is output/reload-animation, that stays out of Git: one folder per weapon and case, standing and crouched, for
Raven (f) and Hush (m), 60 poses a second. Every number is told in frames that a pose gives by itself (the weapon, the
pelvis on its level, the chest), so the clip follows the body wherever it is. PryorsReloadClip.cpp reads the file.

    python -B Tools/Atelier/BakeReload.py            writes both copies
    python -B Tools/Atelier/BakeReload.py --check    compares without writing
"""
import os
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "output" / "reload-animation"
sys.path.insert(0, str(STUDY))

import numpy as np
from scipy.ndimage import binary_closing, binary_opening, gaussian_filter1d
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
import mao as study
from braco import tor as twist_about, eixo as frame, un as unit

OUT = [ROOT / "Content/Pryors/Motion/Reload.bin", ROOT / "Assets/Characters/Motion/Reload.bin"]
inverse = np.linalg.inv
# In the order of WeaponDesigns::Designs, with the length of the reload in the study.
LENGTHS = dict(MK4A=2.3, PX9S=2.2, R880=3.6, AWX=2.8, KA47=2.4, MX7=2.6, GR12=2.3, VX9=2.3, DesertHawk=2.3, R38=2.5, T45=2.4, LB6=2.4, G200=5.)
# Design, variant (PryorsReloadClip::EVariant), folder, length standing and crouched.
TAKES = [(i, 0, name, length, length) for i, (name, length) in enumerate(LENGTHS.items())] + [
    (0, 1, "MK4A/mw", 2.18, 2.3), (0, 2, "MK4A/esq", 2.18, 2.3), (7, 1, "VX9/mw", 2., 2.3),
    (6, 1, "GR12/vazia", 2.3, 2.3), (6, 2, "GR12/direito", 2.3, 2.3), (6, 3, "GR12/direito/vazia", 2.3, 2.3)]
# The charging handle of the GR-12 is out of reach over the left shoulder. Its empty reload is the empty take until the drum
# is in and then the way home of the usual one, that many frames later: variant, the two takes.
SHORT = [(4, 1, 0), (5, 3, 2)]
SEATED, LATER = 87, 10
BONES = ("upperarm", "lowerarm", "hand", "clavicle", "upperarm_twist_01", "upperarm_twist_02", "lowerarm_twist_02", "lowerarm_twist_01")
FINGERS = [f + s for f in ("index", "middle", "ring", "pinky") for s in ("_metacarpal", "_01", "_02", "_03")] + ["thumb_01", "thumb_02", "thumb_03"]
PLACE, TURN = [50.] * 3 + [32000.] * 4, [32000.] * 4


def level(right, up):
    x = unit(right)
    z = unit(up - np.sum(up * x, -1, keepdims=True) * x)
    return np.stack([x, np.cross(z, x), z], -1)


def body_frames(pose, ix):
    at = lambda bone: pose[:, ix(bone), :3, 3]
    chest = level(at("clavicle_r") - at("clavicle_l"), at("neck_01") - (at("clavicle_r") + at("clavicle_l")) / 2)
    pelvis = np.zeros((len(pose), 4, 4))
    pelvis[:, 3, 3] = 1
    pelvis[:, :3, :3] = level(at("thigh_r") - at("thigh_l"), at("spine_01") - at("pelvis"))
    pelvis[:, :3, 3] = at("pelvis")
    return chest, pelvis


def place(m):
    turn = Rotation.from_matrix(m[..., :3, :3].reshape(-1, 3, 3)).as_quat().reshape(m.shape[:-2] + (4,))
    return np.concatenate([m[..., :3, 3], turn], -1)


def continuous(q):
    q = q.copy()
    for i in range(1, len(q)):
        side = np.sign((q[i] * q[i - 1]).sum(-1, keepdims=True))
        q[i] *= np.where(side == 0, 1, side)
    return q


def rest(body):
    b = study.Body(body)
    out = {}
    for side in ("_l", "_r"):
        at = lambda bone: b.bind[b.ix[bone + side]]
        u, f = unit(at("lowerarm") - at("upperarm")), unit(at("hand") - at("lowerarm"))
        out[side] = dict(u=u, f=f, z=unit(np.cross(u, f)), turn={k: b.R[b.ix[k + side]] for k in BONES})
    return out


def arm(pose, ix, side, at_rest):
    """Where the elbow points, the turn of the wrist and the turn the shoulder cannot take, in degrees."""
    at = lambda bone: pose[:, ix(bone + side), :3, 3]
    turn = lambda bone: pose[:, ix(bone + side), :3, :3]
    shoulder, elbow, wrist = at("upperarm"), at("lowerarm"), at("hand")
    u, f, way = unit(elbow - shoulder), unit(wrist - elbow), unit(wrist - shoulder)
    out = unit((elbow - shoulder) - np.sum((elbow - shoulder) * way, -1, keepdims=True) * way)
    hinge = np.cross(out, way)
    high = frame(u, hinge) @ frame(at_rest["u"], at_rest["z"]).T
    low = frame(f, hinge) @ frame(at_rest["f"], at_rest["z"]).T
    wrist_turn, _ = twist_about(np.swapaxes(low, 1, 2) @ turn("hand") @ at_rest["turn"]["hand"].T, at_rest["f"])
    collar = turn("clavicle") @ at_rest["turn"]["clavicle"].T
    shoulder_turn, _ = twist_about(np.swapaxes(collar, 1, 2) @ high, at_rest["u"])
    wrist_turn = np.degrees(np.unwrap(np.radians(wrist_turn)))
    if abs(np.median(wrist_turn)) > 180:
        wrist_turn -= 360 * np.sign(np.median(wrist_turn))
    return out, wrist_turn, shoulder_turn - np.clip(shoulder_turn, -35, 45)


def fall(design, seen, magazine, pelvis, mesh, parts):
    """The old magazine as it leaves the hand: seconds, speed and spin, along the thighs and level with the ground."""
    out = np.zeros(8)
    if design in ("R880", "R38"):
        return out
    on = np.nonzero(seen[:, 1] > 0)[0]
    piece = magazine[on]
    points = mesh[np.unique(parts["mag"])]
    path = (piece @ np.append((points.min(0) + points.max(0)) / 2, 1))[:, :3]
    t = np.arange(len(on)) / 60
    first = min(6, len(on) - 1)
    air = path[:, 2] > 4
    air[first:] &= t[first:] < .45
    speed = np.linalg.lstsq(t[air, None], (path - path[0])[air] + np.array([0, 0, 490.]) * t[air, None] ** 2, rcond=None)[0][0]
    last = min(8, len(piece) - 1)
    spin = Rotation.from_matrix(piece[last, :3, :3] @ piece[0, :3, :3].T).as_rotvec() * 60 / last
    x = pelvis[on[0], :3, 0] * [1, 1, 0]
    x /= np.linalg.norm(x)
    ground = np.stack([x, np.cross([0, 0, 1.], x), [0, 0, 1.]], 1)
    out[:] = [on[0] / 60, 1, *(ground.T @ speed), *(ground.T @ spin)]
    return out


def bake(take):
    index, variant, folder, standing, crouched, body, low = take
    name = ("agachado/" if low else "") + folder
    if not (STUDY / name / f"data_{body}.js").exists():
        return None
    data = study.ler(name, body)
    before, pose = data["M"]
    seen, bones = data["show"][1], study.NOMES[body]
    ix, n, frames, at_rest = bones.index, len(bones), len(pose), rest(body)
    # Raven's crouched double magazine and drum were approved on the longer clock.
    length = crouched if low else standing
    weapon, hand = pose[:, n], pose[:, ix("hand_l")]
    chest, pelvis = body_frames(pose, ix)
    in_weapon, in_pelvis = inverse(weapon) @ hand, inverse(pelvis) @ hand

    mesh, parts = study.arma(folder)
    points = mesh[np.unique(np.r_[parts["body"].ravel(), parts["mag"].ravel()])][::7]
    x = np.clip((cKDTree(points).query(in_weapon[:, :3, 3] + in_weapon[:, :3, 0] * 7)[0] - 7) / 18, 0, 1)
    near = gaussian_filter1d(1 - x * x * (3 - 2 * x), 2.5, mode="nearest")

    turn = lambda m, bone: m[:, ix(bone), :3, :3]
    collar = Rotation.from_matrix(np.swapaxes(chest, 1, 2) @ turn(pose, "clavicle_l") @ np.swapaxes(turn(before, "clavicle_l"), 1, 2) @ chest).as_quat()
    elbows = []
    for side in ("_l", "_r"):
        out, wrist, extra = arm(pose, ix, side, at_rest[side])
        elbows.append(np.concatenate([np.einsum("fji,fj->fi", chest, out), wrist[:, None] / 100, extra[:, None] / 100], 1))

    # The arms and the fingers keep the lengths they were approved with.
    at = lambda bone: pose[:, ix(bone), :3, 3]
    lengths = [np.median(np.linalg.norm(at(a + s) - at(b + s), axis=1)) for s in ("_l", "_r") for a, b in (("upperarm", "lowerarm"), ("lowerarm", "hand"))]
    twists = []
    for s in ("_l", "_r"):
        for a, b, bone in (("upperarm", "lowerarm", "upperarm_twist_01"), ("upperarm", "lowerarm", "upperarm_twist_02"),
                           ("lowerarm", "hand", "lowerarm_twist_02"), ("lowerarm", "hand", "lowerarm_twist_01")):
            along = at(b + s) - at(a + s)
            twists.append(np.median(np.sum((at(bone + s) - at(a + s)) * along, 1) / np.sum(along * along, 1)))
    parent = {}
    for f in ("index", "middle", "ring", "pinky", "thumb"):
        last = "hand"
        for bone in ([f + "_metacarpal"] if f != "thumb" else []) + [f"{f}_0{k}" for k in (1, 2, 3)]:
            parent[bone] = last
            last = bone
    fingers = np.stack([Rotation.from_matrix(np.swapaxes(turn(pose, parent[b] + "_l"), 1, 2) @ turn(pose, b + "_l")).as_quat() for b in FINGERS], 1)
    offsets = np.stack([np.median((inverse(pose[:, ix(parent[b] + "_l")]) @ pose[:, ix(b + "_l")])[:, :3, 3], 0) for b in FINGERS]).ravel()

    # What the hand carries: against the hand while it is held, against the weapon otherwise.
    pieces = [n + 2, n + 3] if folder == "R880" else [n + 2]
    on_weapon, on_hand, held = [], [], []
    for j, k in enumerate(pieces):
        a, b = inverse(weapon) @ pose[:, k], inverse(hand) @ pose[:, k]
        still = np.linalg.norm(np.diff(b[:, :3, 3], axis=0), axis=1) < .12
        moves = np.linalg.norm(np.diff(a[:, :3, 3], axis=0), axis=1) > .02
        grip = np.r_[still, still[-1:]] & (seen[:, j] > 0) & np.r_[moves, moves[-1:]]
        grip = binary_opening(binary_closing(grip, iterations=2), iterations=2)
        on_weapon.append(place(a))
        on_hand.append(place(b))
        held.append(gaussian_filter1d(grip.astype(float), 1., mode="nearest"))
    count = len(pieces)

    def even(m):
        m = m.copy()
        m[..., 3:] = continuous(m[..., 3:])
        return m

    tracks = [(even(place(in_weapon)), PLACE), (even(place(in_pelvis)), PLACE), (near[:, None], [32000.]), (continuous(collar), TURN),
              (elbows[0], [10000.] * 5), (elbows[1], [10000.] * 5), (continuous(fingers), TURN * len(FINGERS)),
              (even(np.stack(on_weapon, 1)), PLACE * count), (even(np.stack(on_hand, 1)), PLACE * count),
              (np.stack(held, 1), [32000.] * count), ((seen[:, :count] > 0).astype(float), [1.] * count)]
    keys = np.round(np.concatenate([v.reshape(frames, -1) for v, _ in tracks], 1) * np.concatenate([s for _, s in tracks]))
    assert np.abs(keys).max() < 32768, name
    # Until when it differs from the pose the game had by itself.
    apart = np.linalg.norm((inverse(weapon) @ before[:, ix("hand_l")])[:, :3, 3] - in_weapon[:, :3, 3], axis=1)
    far = np.nonzero(apart > .3)[0]
    home = (far[-1] + 1) / 60 if len(far) else frames / 60
    head = struct.pack("<6i", index, variant, "fm".index(body), int(low), frames, count)
    numbers = np.array([length, home, *fall(folder, seen, pose[:, n + 3], pelvis, mesh, parts), *lengths, *twists, *offsets], "<f4")
    return head + numbers.tobytes() + keys.astype("<i2").tobytes()


def short(variant, empty, usual):
    """Two baked takes in one. The hands are 6 mm apart where they meet; the elbows need longer to go from one to the other."""
    head, size = 24, 79 * 4
    frames, count = struct.unpack_from("<2i", empty, 16)
    read = lambda clip: np.frombuffer(clip, "<i2", offset=head + size).reshape(frames, -1).astype(float)
    a, b = read(empty), read(usual)
    b = np.concatenate([b[LATER:], np.repeat(b[-1:], LATER, 0)])
    turns = [3, 10, 15, *range(29, 105, 4), 108, 115]
    for c in turns:
        flip = (a[SEATED, c:c + 4] * b[SEATED, c:c + 4]).sum() < 0
        b[:, c:c + 4] *= -1 if flip else 1
    def share(first, last):
        x = np.clip((np.arange(frames) - first) / (last - first), 0, 1)[:, None]
        return x * x * (3 - 2 * x)
    whole, elbows = share(SEATED - 4, SEATED + 4), share(SEATED - 14, SEATED + 14)
    keys = a + (b - a) * whole
    keys[:, 19:29] = (a + (b - a) * elbows)[:, 19:29]
    keys[:, -1] = np.where(np.arange(frames) < SEATED, a[:, -1], b[:, -1])
    for c in turns:
        keys[:, c:c + 4] *= 32000 / np.linalg.norm(keys[:, c:c + 4], axis=1, keepdims=True)
    numbers = np.frombuffer(empty, "<f4", 79, head).copy()
    numbers[1] = struct.unpack_from("<f", usual, head + 4)[0] - LATER / 60
    return struct.pack("<2i", 6, variant) + empty[8:head] + numbers.tobytes() + np.round(keys).astype("<i2").tobytes()


def main():
    todo = [(*take, body, low) for take in TAKES for low in (0, 1) for body in "fm"]
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        made = list(pool.map(bake, todo))
    clips = [clip for clip in made if clip]
    of = {(take[0], take[1], *take[5:]): clip for take, clip in zip(todo, made)}
    clips += [short(v, of[6, e, b, low], of[6, u, b, low]) for v, e, u in SHORT for low in (0, 1) for b in "fm"]
    out = [b"RLD1", struct.pack("<2i", 1, len(clips))]
    for body in "fm":
        for side in rest(body).values():
            out.append(np.concatenate([side["u"], side["f"], side["z"]] + [Rotation.from_matrix(side["turn"][k]).as_quat() for k in BONES]).astype("<f4").tobytes())
    whole = b"".join(out + clips)
    if "--check" in sys.argv:
        for path in OUT:
            assert path.read_bytes() == whole, f"{path.relative_to(ROOT)} is not what the study gives"
        print(f"{len(clips)} clips, both copies match the study")
        return
    for path in OUT:
        path.write_bytes(whole)
    print(f"{len(clips)} clips, {len(whole) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()

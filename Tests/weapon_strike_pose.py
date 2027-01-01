"""Combat weapon strike pose audit over all 13 weapons, both bodies, both shoulders, standing, walking and crouched.

python Tests/weapon_strike_pose.py [--out output/golpe-arma/pose_audit.txt]
Compiles the game's actual PryorsSmash + FinalizeBoneTransform layers (via Tests/Motion/cut.py) and measures:
- Weapon against own body clearance (torso capsule pelvis..spine_05 and head sphere)
- Elbow flexion limits (0..145 deg)
- Wrist limits (flexion -70..75, deviation +-25, twist +-95 deg): every excursion is compared against the exact same
  instant of Content/Pryors/Motion/Strike.bin AND against an explicit allowlist of pre-existing Strike.bin peaks.
  Anything new or worse than Strike.bin (added by playback, blends, mirroring or spine lean) fails the test.
- Continuity of blends in/out (weapon frame-to-frame move, turn <= 48 deg/frame for all weapons, shake, arm length,
  return to live pose)
- Spine pitch lean (+30 up, -45 down) and refused-strike blend-out continuity.
"""
import argparse, math, struct, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "Motion"))
import cut, native

ROOT = native.ROOT
START = 0.20
CONTACT = 0.30
DURATION = 0.75
TOTAL = 1.25
PISTOLS = {1, 8, 9}
TURN_LIMIT_DEG = 48.0
P_SWAP = np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]], float)  # Unreal (X,Y,Z) -> anatomia (x,z,y)

# Pre-existing wrist excursions already present in Content/Pryors/Motion/Strike.bin (do not edit Strike.bin;
# the player decided hands will be fitted once at the end after all thin weapons close).
# Key: (weapon_design, body [0=Raven, 1=Hush], aim [0=stand, 1=crouch]) -> (max_abs_dev_deg, max_abs_twist_deg).
# Any case not listed here must stay within 25 deg deviation and 95 deg twist; any listed case that worsens fails.
STRIKE_BIN_WRIST_ALLOWLIST = {
    (0, 0, 0): (21.1, 96.9),   # MK4-A Raven stand
    (0, 0, 1): (38.7, 102.3),  # MK4-A Raven crouch
    (0, 1, 0): (29.7, 103.0),  # MK4-A Hush stand
    (0, 1, 1): (39.8, 96.8),   # MK4-A Hush crouch
    (1, 0, 0): (30.6, 76.1),   # PX9-S Raven stand
    (2, 0, 0): (26.6, 99.3),   # R-880 Raven stand
    (2, 0, 1): (42.2, 102.2),  # R-880 Raven crouch
    (2, 1, 0): (37.9, 95.8),   # R-880 Hush stand
    (2, 1, 1): (37.0, 86.5),   # R-880 Hush crouch
    (3, 0, 0): (25.1, 103.0),  # AWX Raven stand
    (3, 0, 1): (40.2, 87.2),   # AWX Raven crouch
    (3, 1, 0): (25.9, 103.5),  # AWX Hush stand
    (3, 1, 1): (31.3, 103.0),  # AWX Hush crouch
    (4, 0, 1): (30.0, 102.2),  # KA-47 Raven crouch
    (4, 1, 0): (31.6, 92.0),   # KA-47 Hush stand
    (4, 1, 1): (36.7, 94.3),   # KA-47 Hush crouch
    (5, 0, 0): (20.5, 98.1),   # MX7 Raven stand
    (5, 0, 1): (41.8, 100.4),  # MX7 Raven crouch
    (5, 1, 0): (33.1, 72.9),   # MX7 Hush stand
    (5, 1, 1): (31.8, 75.1),   # MX7 Hush crouch
    (6, 0, 0): (28.2, 102.6),  # GR-12 Raven stand
    (6, 0, 1): (30.0, 103.3),  # GR-12 Raven crouch
    (6, 1, 0): (47.6, 101.7),  # GR-12 Hush stand
    (6, 1, 1): (47.1, 96.8),   # GR-12 Hush crouch
    (7, 0, 0): (27.2, 102.9),  # VX-9 Raven stand
    (7, 0, 1): (16.5, 101.3),  # VX-9 Raven crouch
    (7, 1, 0): (42.0, 96.3),   # VX-9 Hush stand
    (7, 1, 1): (46.2, 81.5),   # VX-9 Hush crouch
    (8, 0, 0): (31.6, 92.0),   # Desert Hawk Raven stand
    (8, 0, 1): (25.4, 86.5),   # Desert Hawk Raven crouch
    (8, 1, 0): (25.4, 76.7),   # Desert Hawk Hush stand
    (9, 0, 0): (33.0, 92.1),   # R-38 Raven stand
    (9, 0, 1): (25.4, 86.6),   # R-38 Raven crouch
    (9, 1, 0): (25.4, 76.7),   # R-38 Hush stand
    (10, 0, 1): (37.8, 54.5),  # T-45 Raven crouch
    (10, 1, 0): (44.2, 36.6),  # T-45 Hush stand
    (10, 1, 1): (45.0, 33.1),  # T-45 Hush crouch
    (11, 0, 0): (27.7, 103.9), # LB-6 Raven stand
    (11, 0, 1): (17.8, 103.2), # LB-6 Raven crouch
    (11, 1, 0): (32.0, 99.2),  # LB-6 Hush stand
    (11, 1, 1): (42.7, 100.5), # LB-6 Hush crouch
    (12, 0, 0): (25.3, 83.1),  # G-200 Raven stand
    (12, 0, 1): (33.5, 103.5), # G-200 Raven crouch
    (12, 1, 0): (32.1, 84.8),  # G-200 Hush stand
    (12, 1, 1): (46.6, 90.5),  # G-200 Hush crouch
}


def q_to_mat(q):
    x, y, z, w = q / max(np.linalg.norm(q), 1e-9)
    return np.array([
        [1 - 2*(y*y + z*z), 2*(x*y - z*w),     2*(x*z + y*w)],
        [2*(x*y + z*w),     1 - 2*(x*x + z*z), 2*(y*z - x*w)],
        [2*(x*z - y*w),     2*(y*z + x*w),     1 - 2*(x*x + y*y)],
    ], float)


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else np.zeros_like(v)


def angle_deg(a, b):
    return math.degrees(math.acos(float(np.clip(unit(a) @ unit(b), -1.0, 1.0))))


def quat_from_mat(R):
    t = np.trace(R)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2.0
        w = s / 4.0
        v = np.array([(R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s])
    else:
        i = int(np.argmax(np.diag(R)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = math.sqrt(1.0 + R[i, i] - R[j, j] - R[k, k]) * 2.0
        q = [0.0, 0.0, 0.0]
        q[i] = s / 4.0
        q[j] = (R[j, i] + R[i, j]) / s
        q[k] = (R[k, i] + R[i, k]) / s
        w = (R[k, j] - R[j, k]) / s
        v = np.array(q)
    return (v, w) if w >= 0 else (-v, -w)


def twist_deg(R, axis):
    v, w = quat_from_mat(R)
    return math.degrees(2.0 * math.atan2(float(v @ unit(axis)), w))


def seg_dist(p, a, b):
    d = b - a
    q = float(d @ d)
    t = float(np.clip(((p - a) @ d) / q, 0.0, 1.0)) if q > 1e-9 else 0.0
    return float(np.linalg.norm(p - (a + d * t)))


def load_strike_bin():
    data = (ROOT / "Content/Pryors/Motion/Strike.bin").read_bytes()
    assert data[:4] == b"STRK", "Unexpected Strike.bin header"
    off = 4
    ver, count, fingers, total, hz, before = struct.unpack_from("<IIIIff", data, off)
    off += 24
    assert ver == 1
    moving = count - 1
    bones = []
    for i in range(count + fingers):
        (ln,) = struct.unpack_from("<H", data, off)
        off += 2
        nm = data[off:off + ln].decode("ascii")
        off += ln
        if i != moving:
            bones.append(nm)
    takes = {}
    blows = {}
    for _ in range(total):
        weapon, body, aim, frames, bx, by, bz = struct.unpack_from("<IIIIfff", data, off)
        off += 28
        num = fingers + frames * (moving + 2)
        raw = np.frombuffer(data, dtype="<i2", count=num * 7, offset=off).reshape(num, 7)
        off += num * 14
        takes[(weapon, body, aim)] = (frames, raw)
        fi = min(frames - 1, round(before * hz))
        wrow = raw[fingers + fi * (moving + 2) + moving + 1]
        wp = wrow[:3].astype(float) * 0.01
        wR = q_to_mat(wrow[3:].astype(float))
        blows[(weapon, body, aim)] = wR.T @ (np.array([bx, by, bz], float) - wp)
    return hz, before, moving, fingers, {b: i for i, b in enumerate(bones)}, takes, blows


def combat_after(is_pistol, age):
    if is_pistol:
        speed = 0.85
        lead, tail = 0.34, 0.48
        if age <= CONTACT:
            u = max(0.0, min(1.0, age / CONTACT))
            a = speed * CONTACT - lead
            return -lead * (1.0 - u) - a * u * (1.0 - u)
        v = max(0.0, min(1.0, (age - CONTACT) / (DURATION - CONTACT)))
        b = tail - speed * (DURATION - CONTACT)
        return tail * v + b * v * (v - 1.0)
    lead, tail = 0.38, 0.50
    if age <= CONTACT:
        u = max(0.0, min(1.0, age / CONTACT))
        s0, s1 = 0.45, 1.65
        h = ((s0 + s1 - 2.0) * u + (3.0 - 2.0 * s0 - s1)) * u * u + s0 * u
        return -lead * (1.0 - h)
    v = max(0.0, min(1.0, (age - CONTACT) / (DURATION - CONTACT)))
    t_h = max(0.0, min(1.0, (v - 0.06) / (0.18 - 0.06)))
    hold = t_h * t_h * (3.0 - 2.0 * t_h)
    eased = v * v * (3.0 - 2.0 * v)
    return tail * (0.015 * v + 0.985 * hold * eased)


def decode_q(row):
    q = row[3:].astype(float)
    return q / max(np.linalg.norm(q), 1e-9)


def nlerp(qa, qb, t):
    if qa @ qb < 0:
        qb = -qb
    q = qa * (1.0 - t) + qb * t
    return q / max(np.linalg.norm(q), 1e-9)


def low_walk():
    """Forward crouch loop, in the same local space as Gesture11::ReadClip."""
    data = (ROOT / "Content/Pryors/Motion/CrouchGASP.bin").read_bytes()
    magic, version, count, clips, hz = struct.unpack_from("<4If", data)
    assert (magic, version, hz) == (0x4C534147, 1, 60)
    pos, names = 20, []
    for _ in range(count):
        size, = struct.unpack_from("<H", data, pos)
        pos += 2
        names.append(data[pos:pos + size].decode())
        pos += size
    for _ in range(clips):
        key, speed, duration, frames = struct.unpack_from("<iffi", data, pos)
        pos += 16
        width = 5 + count * 4
        clip = np.frombuffer(data, "<f4", frames * width, pos).reshape(frames, width)
        if key == 8:
            return names, clip[:-1]
        pos += clip.nbytes
    raise ValueError("Missing forward crouch loop")


def local_pose(head, poses):
    result = poses.copy()
    for i, parent in enumerate(head["parents"]):
        if parent >= 0:
            inv = poses[:, parent, 3:] * [-1, -1, -1, 1]
            result[:, i, :3] = native.turned(inv, poses[:, i, :3] - poses[:, parent, :3])
            result[:, i, 3:] = native.times(inv, poses[:, i, 3:])
    return result


def compose(head, local):
    result = local.copy()
    for i, parent in enumerate(head["parents"]):
        if parent >= 0:
            q = result[:, parent, 3:]
            result[:, i, :3] = result[:, parent, :3] + native.turned(q, local[:, i, :3])
            result[:, i, 3:] = native.times(q, local[:, i, 3:])
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="", help="Optional path to save full summary")
    args = ap.parse_args()

    hz_s, before_s, moving_s, fingers_s, sidx, stakes, sblows = load_strike_bin()
    swidth = moving_s + 2

    pistol_base = np.load(native.FIXTURES / "pistol_baseline.npz", allow_pickle=False)
    if len(pistol_base.files) != 48:
        raise ValueError("Expected 48 frozen pistol cases")
    head = native.takes()
    tracks, low_clip = low_walk()
    selected = []
    # For every weapon (13) and body (2), gather standing ("0"), walking/running ("2"), and crouched ("c").
    # For all 10 long guns, also gather crouched walking ("cw") and crouched pitch +30 / -30.
    for design in range(13):
        for body in (0, 1):
            for pace in ("0", "2", "c"):
                base = next((t for t in head["takes"] if t["design"] == design and t["body"] == body and t["pace"] == pace and t["name"] == "none"), None)
                if base is None:
                    base = next(t for t in head["takes"] if t["design"] == design and t["body"] == body and t["pace"] == pace)
                hz = base["hz"]
                frames = round(TOTAL * hz)
                if pace == "2":
                    idx = np.arange(frames) % len(base["poses"])
                    poses = base["poses"][idx]
                else:
                    poses = np.tile(base["poses"][:1], (frames, 1, 1))
                track = [[i / hz, 1.0, 0.0, 1.0, 1.0] for i in range(frames)]
                selected.append(base | {"kind": "C", "name": f"strike {pace}", "events": [["s", START, 0.0]], "frames": frames, "poses": poses, "track": track})
            holds = selected[-3:]
            if design not in PISTOLS:
                cbase = next((t for t in head["takes"] if t["design"] == design and t["body"] == body and t["pace"] == "c" and t["name"] == "none"), None)
                if cbase is None:
                    cbase = next(t for t in head["takes"] if t["design"] == design and t["body"] == body and t["pace"] == "c")
                chz = cbase["hz"]
                cframes = round(TOTAL * chz)
                cposes = np.tile(cbase["poses"][:1], (cframes, 1, 1))
                ctrack = [[i / chz, 1.0, 0.0, 1.0, 1.0] for i in range(cframes)]
                # Drive the legs from the actual crouched stride under the recorded armed upper body.
                walk = local_pose(head, cposes)
                sample = low_clip[np.arange(cframes) % len(low_clip)]
                for i, bone in enumerate(tracks):
                    if bone.startswith(("thigh_", "calf_", "foot_", "ball_")):
                        walk[:, head["bones"].index(bone), 3:] = sample[:, 5+4*i:9+4*i]
                walked = compose(head, walk)
                assert np.ptp(walked[:, head["bones"].index("foot_l"), 1]) > 1
                selected.append(cbase | {"kind": "C", "name": "strike cw", "pace": "cw", "events": [["s", START, 0.0]], "frames": cframes, "poses": walked, "track": ctrack})
                selected.append(cbase | {"kind": "C", "name": "crouch pitch +30", "pace": "c", "events": [["s", START, 30.0]], "frames": cframes, "poses": cposes, "track": ctrack})
                selected.append(cbase | {"kind": "C", "name": "crouch pitch -30", "pace": "c", "events": [["s", START, -30.0]], "frames": cframes, "poses": cposes, "track": ctrack})
                # Change stance or start and stop during the same blow. Blend in parent space.
                stand, run = [local_pose(head, t["poses"]) for t in holds[:2]]
                times = np.arange(frames) / hz
                request = (times >= START + .10) & (times < START + .45)
                low, values = 0., []
                for pressed in request:
                    low = min(1., low + 5/hz) if pressed else max(0., low - 5/hz)
                    values.append(low)
                blend = np.array(values)
                for pace, dest, pitch in (("stance", local_pose(head, cposes), -30.), ("speed", run, 0.)):
                    dest = dest.copy()
                    dest[:, :, 3:] *= np.where((stand[:, :, 3:] * dest[:, :, 3:]).sum(-1, keepdims=True) < 0, -1, 1)
                    mixed = stand + (dest - stand) * blend[:, None, None]
                    mixed[:, :, 3:] /= np.linalg.norm(mixed[:, :, 3:], axis=-1, keepdims=True)
                    selected.append(cbase | {"kind": "C", "name": pace, "pace": pace, "frames": frames,
                        "poses": compose(head, mixed), "events": [["s", START, pitch]],
                        "low": blend**2 * (3 - 2*blend),
                        "track": [[t, v if pace == "stance" else 0., 400*v if pace == "speed" else 0., float(pressed), 1.]
                                  for t, v, pressed in zip(times, blend, request)]})
            # Standing pitch up (+30), pitch down (-45), and refused cut on MK4-A (0), VX-9 (7), PX9-S (1).
            if design in (0, 1, 7):
                base = next(t for t in head["takes"] if t["design"] == design and t["body"] == body and t["pace"] == "0" and t["name"] == "none")
                hz = base["hz"]
                frames = round(TOTAL * hz)
                poses = np.tile(base["poses"][:1], (frames, 1, 1))
                track = [[i / hz, 1.0, 0.0, 1.0, 1.0] for i in range(frames)]
                selected.append(base | {"kind": "C", "name": "pitch +30", "events": [["s", START, 30.0]], "frames": frames, "poses": poses, "track": track})
                selected.append(base | {"kind": "C", "name": "pitch -45", "events": [["s", START, -45.0]], "frames": frames, "poses": poses, "track": track})
                selected.append(base | {"kind": "C", "name": "refused cut", "events": [["s", START, 0.0], ["c", START + 0.18, 0.0]], "frames": frames, "poses": poses, "track": track})

    for take in selected:
        pace = take["pace"]
        if pace not in ("stance", "speed"):
            take["track"] = [row.copy() for row in take["track"]]
            for row in take["track"]:
                row[1] = float(pace.startswith("c"))
                row[2] = {"2": 400., "cw": 200.}.get(pace, 0.)
    head["takes"] = selected

    with tempfile.TemporaryDirectory(prefix="weapon-strike-pose-") as folder:
        exe = native.build("WeaponStrikePose.cpp", folder, cut.pieces())

        def run_design(design):
            some = [t for t in selected if t["design"] == design]
            path = Path(folder) / f"{design}.bin"
            native.feed(head, some, path)
            lines = subprocess.check_output([exe, path], text=True).splitlines()
            bind = np.array(lines[0].split()[1:], float).reshape(13, 7)
            rows = np.array(" ".join(lines[1:]).split(), float).reshape(-1, 4 + 14 * 7)
            rows_before = None
            if design not in PISTOLS:
                blines = subprocess.check_output([exe, path, "before"], text=True).splitlines()
                rows_before = np.array(" ".join(blines[1:]).split(), float).reshape(-1, 4 + 14 * 7)
            return some, bind, rows, rows_before

        with ThreadPoolExecutor(4) as pool:
            results = dict(zip(range(13), pool.map(run_design, range(13))))

    # Bind-pose reference directions for elbow/wrist checks (exact amplitudes.py convention).
    _, bind0, _, _ = results[0]
    bind_pos = bind0[:, :3] @ P_SWAP
    bind_rot = [P_SWAP @ q_to_mat(bind0[i, 3:]) @ P_SWAP for i in range(13)]
    # Audit indices: 0 pelvis, 1 spine_05, 2 head,
    # 3 upperarm_l, 4 lowerarm_l, 5 hand_l, 6 middle_01_l, 7 thumb_01_l,
    # 8 upperarm_r, 9 lowerarm_r, 10 hand_r, 11 middle_01_r, 12 thumb_01_r
    bdir = lambda a, c: unit(bind_pos[c] - bind_pos[a])
    side_idx = {"l": (3, 4, 5, 6, 7, 1.0), "r": (8, 9, 10, 11, 12, -1.0)}

    def wrist_angles(Rl_delta, Rh_delta, sname):
        iu, il, ih, im, it, sg = side_idx[sname]
        rel = Rl_delta.T @ Rh_delta
        axis = bdir(il, ih)
        tw = twist_deg(rel, axis) * sg
        h0 = bdir(ih, im)
        h = rel @ h0
        palm = unit(np.cross(axis, bind_pos[it] - bind_pos[ih]))
        svec = unit(np.cross(palm, axis))
        flex = math.degrees(math.atan2(float(h @ svec), float(h @ axis)) - math.atan2(float(h0 @ svec), float(h0 @ axis)))
        dev = math.degrees(math.asin(float(np.clip(h @ palm, -1.0, 1.0))) - math.asin(float(np.clip(h0 @ palm, -1.0, 1.0))))
        return flex, dev, tw

    def strike_bin_rotations(design, body, aim, after, sname):
        frames_s, raw = stakes[(design, body, aim)]
        fr = max(0.0, min(float(frames_s - 1), (before_s + after) * hz_s))
        i0 = min(int(fr), frames_s - 2)
        al = fr - i0
        il_t = sidx["lowerarm_" + sname] + 1
        ih_t = sidx["hand_" + sname] + 1
        ql = nlerp(decode_q(raw[fingers_s + i0 * swidth + il_t]), decode_q(raw[fingers_s + (i0 + 1) * swidth + il_t]), al)
        qh = nlerp(decode_q(raw[fingers_s + i0 * swidth + ih_t]), decode_q(raw[fingers_s + (i0 + 1) * swidth + ih_t]), al)
        return ql, qh

    def strike_bin_wrist(design, body, low, after, sname):
        ql, qh = strike_bin_rotations(design, body, int(low == 1), after, sname)
        if 0 < low < 1:
            low_l, low_h = strike_bin_rotations(design, body, 1, after, sname)
            ql, qh = nlerp(ql, low_l, low), nlerp(qh, low_h, low)
        return wrist_angles(P_SWAP @ q_to_mat(ql) @ P_SWAP, P_SWAP @ q_to_mat(qh) @ P_SWAP, sname)

    worst = {
        "move_cm": 0.0, "turn_deg": 0.0, "shake_cm": 0.0, "arm_cm": 0.0, "back_cm": 0.0,
        "min_body_clear_cm": 999.0, "min_head_clear_cm": 999.0,
        "elbow_max": 0.0, "elbow_min": 180.0,
        "wrist_flex_lo": 0.0, "wrist_flex_hi": 0.0,
        "wrist_dev_max": 0.0, "wrist_twist_max": 0.0,
        "crouch_lean_loss_deg": 0.0, "crouch_head_rise_cm": 0.0, "crouch_pelvis_rise_cm": 0.0,
        "crouch_butt_travel_diff_deg": 0.0, "crouch_butt_axis_diff_deg": 0.0,
        "crouch_butt_z_drop_cm": 0.0, "crouch_butt_z_rise_cm": 0.0,
        "crouch_butt_reach_loss_cm": 0.0, "crouch_support_grip_drift_cm": 0.0,
        "pistol_freeze_cm": 0.0, "pistol_freeze_deg": 0.0,
    }
    pistol_checked = 0

    def trunk_lean_deg(pelvis, spine_top):
        d = spine_top - pelvis
        return math.degrees(math.atan2(float(d[1]), max(float(d[2]), 1e-6)))
    failures = []
    elbow_over = []
    strike_bin_wrist_frames = 0
    added_wrist_frames = 0
    total_cases = 0
    total_frames = 0

    for design, (some, _, rows, rows_before) in results.items():
        is_pistol = design in PISTOLS
        for ti, take in enumerate(some):
            hz = take["hz"]
            f_start = round(START * hz)
            f_contact = round((START + CONTACT) * hz)
            f_end = round((START + DURATION) * hz)
            aim = 1 if take["pace"].startswith("c") else 0
            allow_dev, allow_twist = STRIKE_BIN_WRIST_ALLOWLIST.get((design, take["body"], aim), (25.0, 95.0))
            for side in (0, 1):
                r = rows[(rows[:, 0] == ti) & (rows[:, 1] == side)]
                total_cases += 1
                total_frames += len(r)
                tag = f"{native.NAMES[design]} {native.BODY[take['body']]} {take['name']} {'L' if side else 'R'}"
                if len(r) != take["frames"] or not np.isfinite(r).all() or not r[:, 3].all():
                    failures.append(f"{tag}: weapon missing or NaN")
                    continue

                T = r[:, 4:].reshape(len(r), 14, 7)
                # Approved pistols (PX9-S, Desert Hawk, R-38) are frozen to 31 Dec 2026 baseline (<= 0.01 cm, <= 0.01 deg).
                if is_pistol:
                    pkey = f"d{design}_b{take['body']}_{take['name'].replace(' ', '_')}_s{side}"
                    if pkey not in pistol_base or pistol_base[pkey].shape != (len(T), 98) or not np.isfinite(pistol_base[pkey]).all():
                        raise ValueError(f"Missing or invalid frozen pistol case {pkey}")
                    ref = pistol_base[pkey].reshape(-1, 14, 7)
                    p_cm = float(np.linalg.norm(T[:, :, :3] - ref[:, :, :3], axis=2).max())
                    q1 = T[:, :, 3:] / np.maximum(np.linalg.norm(T[:, :, 3:], axis=2, keepdims=True), 1e-9)
                    q2 = ref[:, :, 3:] / np.maximum(np.linalg.norm(ref[:, :, 3:], axis=2, keepdims=True), 1e-9)
                    p_deg = float(np.degrees(2.0 * np.arccos(np.clip(np.abs((q1 * q2).sum(axis=2)), 0.0, 1.0))).max())
                    worst["pistol_freeze_cm"] = max(worst["pistol_freeze_cm"], p_cm)
                    worst["pistol_freeze_deg"] = max(worst["pistol_freeze_deg"], p_deg)
                    pistol_checked += 1
                    if p_cm > 0.01 or p_deg > 0.01:
                        failures.append(f"{tag}: frozen pistol drifted ({p_cm:.4f} cm, {p_deg:.4f} deg > 0.01)")

                # Crouched long guns: preserve live crouched forward trunk lean (level view) AND keep butt aim,
                # height, forward reach and both-hands grip aligned with the previous version across level, up, down,
                # still and walking.
                if (not is_pistol) and take["pace"].startswith("c"):
                    if take["name"] in ("strike c", "strike cw"):
                        pel0, sp50, hd0 = T[f_start - 1, 1, :3], T[f_start - 1, 2, :3], T[f_start - 1, 3, :3]
                        live_lean = trunk_lean_deg(pel0, sp50)
                        leans = [trunk_lean_deg(T[f, 1, :3], T[f, 2, :3]) for f in range(f_start, min(len(r), f_end + 1))]
                        lean_loss = live_lean - min(leans)
                        hd_rise = float(T[f_start:min(len(r), f_end + 1), 3, 2].max() - hd0[2])
                        pel_rise = float(T[f_start:min(len(r), f_end + 1), 1, 2].max() - pel0[2])
                        worst["crouch_lean_loss_deg"] = max(worst["crouch_lean_loss_deg"], lean_loss)
                        worst["crouch_head_rise_cm"] = max(worst["crouch_head_rise_cm"], hd_rise)
                        worst["crouch_pelvis_rise_cm"] = max(worst["crouch_pelvis_rise_cm"], pel_rise)
                        if lean_loss > 3.0:
                            failures.append(f"{tag}: crouched trunk stood upright (lost {lean_loss:.1f} deg > 3.0)")
                        if hd_rise > 4.0:
                            failures.append(f"{tag}: crouched head rose +{hd_rise:.2f} cm > 4.0")
                        if pel_rise > 1.0:
                            failures.append(f"{tag}: crouched pelvis rose +{pel_rise:.2f} cm > 1.0")
                    if rows_before is not None:
                        rb = rows_before[(rows_before[:, 0] == ti) & (rows_before[:, 1] == side)]
                        Tb = rb[:, 4:].reshape(len(rb), 14, 7)
                        # Local butt vector from Strike.bin Blow at contact; mirrored weapons apply Rx(180)*R*Ry(180).
                        bl = sblows[(design, take["body"], 1)].copy()
                        if side == 1:
                            bl = np.array([bl[0], -bl[1], bl[2]], float)
                        pitch_deg = float(take["events"][0][2])
                        view_vec = np.array([0.0, math.cos(math.radians(pitch_deg)), math.sin(math.radians(pitch_deg))], float)
                        fp = max(f_start, f_contact - 5)

                        def butt_metrics(arr):
                            bc = arr[f_contact, 0, :3] + q_to_mat(arr[f_contact, 0, 3:]) @ bl
                            bp = arr[fp, 0, :3] + q_to_mat(arr[fp, 0, 3:]) @ bl
                            dv = bc - bp
                            ang_view = angle_deg(dv, view_vec)
                            el = math.degrees(math.atan2(float(dv[2]), max(math.hypot(float(dv[0]), float(dv[1])), 1e-6)))
                            ax = bc - arr[f_contact, 0, :3]
                            ax_el = math.degrees(math.atan2(float(ax[2]), max(math.hypot(float(ax[0]), float(ax[1])), 1e-6)))
                            sup_idx = 11 if side == 1 else 6  # hand_r (1+10) if mirrored, hand_l (1+5) otherwise
                            sup_d = q_to_mat(arr[f_contact, 0, 3:]).T @ (arr[f_contact, sup_idx, :3] - arr[f_contact, 0, :3])
                            return bc, ang_view, el, ax_el, sup_d

                        bc_a, av_a, el_a, ax_a, sd_a = butt_metrics(T)
                        bc_b, av_b, el_b, ax_b, sd_b = butt_metrics(Tb)
                        tr_drop = max(0.0, min(el_b, pitch_deg) - el_a)
                        av_worse = max(0.0, av_a - av_b)
                        ax_diff = abs(ax_a - ax_b)
                        dz = float(bc_a[2] - bc_b[2])
                        dy = float(bc_a[1] - bc_b[1])
                        sup_drift = float(np.linalg.norm(sd_a - sd_b))
                        worst["crouch_butt_travel_diff_deg"] = max(worst["crouch_butt_travel_diff_deg"], max(tr_drop, av_worse))
                        worst["crouch_butt_axis_diff_deg"] = max(worst["crouch_butt_axis_diff_deg"], ax_diff)
                        worst["crouch_butt_z_drop_cm"] = min(worst["crouch_butt_z_drop_cm"], dz)
                        worst["crouch_butt_z_rise_cm"] = max(worst["crouch_butt_z_rise_cm"], dz)
                        worst["crouch_butt_reach_loss_cm"] = min(worst["crouch_butt_reach_loss_cm"], dy)
                        worst["crouch_support_grip_drift_cm"] = max(worst["crouch_support_grip_drift_cm"], sup_drift)
                        if tr_drop > 6.0 or av_worse > 6.0:
                            failures.append(f"{tag}: butt travel tilted down or away from view (el {el_a:+.1f} vs {el_b:+.1f}, view_ang {av_a:.1f} vs {av_b:.1f}, limit 6.0 deg)")
                        if ax_diff > 6.0:
                            failures.append(f"{tag}: butt axis tilted vs before ({ax_a:+.1f} vs {ax_b:+.1f}, diff {ax_diff:.1f} > 6.0 deg)")
                        if dz < -6.0 or dz > 6.0:
                            failures.append(f"{tag}: butt height drifted vs before ({dz:+.1f} cm, limit +-6.0 cm)")
                        if dy < -4.0:
                            failures.append(f"{tag}: butt reach forward dropped ({dy:+.1f} cm, limit >= -4.0 cm)")
                        if sup_drift > 0.5:
                            failures.append(f"{tag}: support hand left grip ({sup_drift:.2f} cm > 0.5 cm)")
                w_pos, w_q = T[:, 0, :3], T[:, 0, 3:]
                move = np.linalg.norm(np.diff(w_pos, axis=0), axis=1).max()
                turn = native.angle(w_q[1:], w_q[:-1]).max()
                shake = np.linalg.norm(np.diff(w_pos, 2, axis=0), axis=1).max()
                arm = max(
                    np.ptp(np.linalg.norm(T[:, 1 + 4, :3] - T[:, 1 + 3, :3], axis=1)),
                    np.ptp(np.linalg.norm(T[:, 1 + 5, :3] - T[:, 1 + 4, :3], axis=1)),
                    np.ptp(np.linalg.norm(T[:, 1 + 9, :3] - T[:, 1 + 8, :3], axis=1)),
                    np.ptp(np.linalg.norm(T[:, 1 + 10, :3] - T[:, 1 + 9, :3], axis=1)),
                )
                back = float(np.linalg.norm(w_pos[-1] - w_pos[f_start - 1])) if take["pace"] != "2" else 0.0

                worst["move_cm"] = max(worst["move_cm"], float(move))
                worst["turn_deg"] = max(worst["turn_deg"], float(turn))
                worst["shake_cm"] = max(worst["shake_cm"], float(shake))
                worst["arm_cm"] = max(worst["arm_cm"], float(arm))
                worst["back_cm"] = max(worst["back_cm"], back)

                if move > 34.0:
                    failures.append(f"{tag}: move {move:.1f} cm/frame > 34")
                if turn > TURN_LIMIT_DEG:
                    turn_f = int(np.argmax(native.angle(w_q[1:], w_q[:-1]))) + 1
                    failures.append(f"{tag}: turn {turn:.1f} deg/frame at f={turn_f} (t={(turn_f-f_start)/hz:.3f}s) > {TURN_LIMIT_DEG:g}")
                if arm > 0.15:
                    failures.append(f"{tag}: arm length drift {arm:.2f} cm > 0.15")
                if take["pace"] != "2" and back > 0.25:
                    failures.append(f"{tag}: did not return to hold ({back:.2f} cm)")

                # Measure the live hold's own baseline wrist peaks before the strike starts.
                live_peak = {"l": [0.0, 0.0, 0.0], "r": [0.0, 0.0, 0.0]}
                for f in range(0, f_start):
                    for sname in ("l", "r"):
                        _, il, ih, _, _, _ = side_idx[sname]
                        Rl = (P_SWAP @ q_to_mat(T[f, 1 + il, 3:]) @ P_SWAP) @ bind_rot[il].T
                        Rh = (P_SWAP @ q_to_mat(T[f, 1 + ih, 3:]) @ P_SWAP) @ bind_rot[ih].T
                        fl, dv, tw = wrist_angles(Rl, Rh, sname)
                        live_peak[sname][0] = max(live_peak[sname][0], abs(fl))
                        live_peak[sname][1] = max(live_peak[sname][1], abs(dv))
                        live_peak[sname][2] = max(live_peak[sname][2], abs(tw))

                # Active strike frames: check weapon vs own body, elbows, and per-frame wrists vs Strike.bin.
                active_end = min(len(r), f_end + 1)
                cut_age = None
                for f in range(f_start, active_end):
                    age = (f - f_start) / hz
                    if take["name"] == "refused cut":
                        # Cut triggers at Time >= START + 0.18; Smash.Held freezes at the last active frame before the cut.
                        if age >= 0.18 - 1e-6:
                            if cut_age is None:
                                cut_age = max(0.0, (f - 1 - f_start) / hz)
                            age = cut_age
                    if take["pace"] == "stance":
                        aim = take["low"][f]
                        limits = [STRIKE_BIN_WRIST_ALLOWLIST.get((design, take["body"], a), (25., 95.)) for a in (0, 1)]
                        allow_dev, allow_twist = (1-aim)*np.array(limits[0]) + aim*np.array(limits[1])
                    after = combat_after(is_pistol, age)

                    pelvis = T[f, 1, :3]
                    chest = T[f, 2, :3]
                    head_p = T[f, 3, :3] + np.array([0.0, 0.0, 8.0])
                    wp = w_pos[f]
                    d_torso = seg_dist(wp, pelvis, chest)
                    d_head = float(np.linalg.norm(wp - head_p))
                    worst["min_body_clear_cm"] = min(worst["min_body_clear_cm"], d_torso)
                    worst["min_head_clear_cm"] = min(worst["min_head_clear_cm"], d_head)
                    if d_torso < 11.0:
                        failures.append(f"{tag} f={f}: weapon grip inside torso ({d_torso:.1f} cm)")
                    if d_head < 11.0:
                        failures.append(f"{tag} f={f}: weapon grip inside head ({d_head:.1f} cm)")

                    for sname, (iu, il, ih, im, it, sg) in side_idx.items():
                        pu = T[f, 1 + iu, :3] @ P_SWAP
                        pl = T[f, 1 + il, :3] @ P_SWAP
                        ph = T[f, 1 + ih, :3] @ P_SWAP
                        el = angle_deg(pl - pu, ph - pl)
                        worst["elbow_max"] = max(worst["elbow_max"], el)
                        worst["elbow_min"] = min(worst["elbow_min"], el)
                        if el > 146.0:
                            elbow_over.append((el, tag, sname, f))
                            failures.append(f"{tag} {sname} f={f}: elbow {el:.1f} deg > 146")

                        Rl = (P_SWAP @ q_to_mat(T[f, 1 + il, 3:]) @ P_SWAP) @ bind_rot[il].T
                        Rh = (P_SWAP @ q_to_mat(T[f, 1 + ih, 3:]) @ P_SWAP) @ bind_rot[ih].T
                        flex, dev, tw = wrist_angles(Rl, Rh, sname)
                        worst["wrist_flex_lo"] = min(worst["wrist_flex_lo"], flex)
                        worst["wrist_flex_hi"] = max(worst["wrist_flex_hi"], flex)
                        worst["wrist_dev_max"] = max(worst["wrist_dev_max"], abs(dev))
                        worst["wrist_twist_max"] = max(worst["wrist_twist_max"], abs(tw))

                        over_flex = flex < -70.5 or flex > 75.5
                        over_dev = abs(dev) > 25.5
                        over_tw = abs(tw) > 95.5
                        if over_flex or over_dev or over_tw:
                            src_s = ("r" if sname == "l" else "l") if side == 1 else sname
                            sfl, sdv, stw = strike_bin_wrist(design, take["body"], aim, after, src_s)
                            added = False
                            if over_flex and abs(flex) > max(abs(sfl), live_peak[sname][0]) + 0.5:
                                added = True
                                failures.append(f"{tag} {sname} f={f}: added wrist flex {flex:.1f} (Strike.bin {sfl:.1f})")
                            if over_dev:
                                if abs(dev) > max(abs(sdv), live_peak[sname][1]) + 0.5:
                                    added = True
                                    failures.append(f"{tag} {sname} f={f}: added wrist dev {abs(dev):.1f} (Strike.bin {abs(sdv):.1f}, hold {live_peak[sname][1]:.1f})")
                                elif abs(dev) > live_peak[sname][1] + 0.3 and abs(dev) > max(25.0, allow_dev) + 0.3:
                                    added = True
                                    failures.append(f"{tag} {sname} f={f}: wrist dev {abs(dev):.1f} exceeds allowlist {allow_dev:.1f}")
                            if over_tw:
                                if abs(tw) > max(abs(stw), live_peak[sname][2]) + 0.5:
                                    added = True
                                    failures.append(f"{tag} {sname} f={f}: added wrist twist {abs(tw):.1f} (Strike.bin {abs(stw):.1f}, hold {live_peak[sname][2]:.1f})")
                                elif abs(tw) > live_peak[sname][2] + 0.3 and abs(tw) > max(95.0, allow_twist) + 0.3:
                                    added = True
                                    failures.append(f"{tag} {sname} f={f}: wrist twist {abs(tw):.1f} exceeds allowlist {allow_twist:.1f}")
                            if added:
                                added_wrist_frames += 1
                            else:
                                strike_bin_wrist_frames += 1

    lines = [
        f"Weapon strike pose check: {total_cases} cases (13 weapons x 2 bodies x 2 shoulders x stand/walk/crouch + pitch/crouch-pitch/refused/stance/speed), {total_frames} frames",
        f"  continuity : max move={worst['move_cm']:.2f} cm/f (limit 34), turn={worst['turn_deg']:.2f} deg/f (limit {TURN_LIMIT_DEG:g}), shake={worst['shake_cm']:.2f} cm/f2, arm_drift={worst['arm_cm']:.4f} cm, return_err={worst['back_cm']:.4f} cm",
        f"  clearance  : min grip-to-torso-axis={worst['min_body_clear_cm']:.2f} cm, min grip-to-head={worst['min_head_clear_cm']:.2f} cm",
        f"  crouch     : max trunk lean loss={worst['crouch_lean_loss_deg']:.2f} deg (limit 3.0), max head rise=+{worst['crouch_head_rise_cm']:.2f} cm (limit 4.0), max pelvis rise=+{worst['crouch_pelvis_rise_cm']:.2f} cm (limit 1.0)",
        f"  crouch aim : max |travel_el-before|={worst['crouch_butt_travel_diff_deg']:.2f} deg (limit 6.0), max |axis_el-before|={worst['crouch_butt_axis_diff_deg']:.2f} deg (limit 6.0), butt dZ={worst['crouch_butt_z_drop_cm']:+.2f}..{worst['crouch_butt_z_rise_cm']:+.2f} cm (limit +-6.0), min butt dY={worst['crouch_butt_reach_loss_cm']:+.2f} cm (limit >=-4.0), support_grip_drift={worst['crouch_support_grip_drift_cm']:.3f} cm (limit 0.5)",
        f"  pistols    : frozen baseline check ({pistol_checked} cases) max_pos={worst['pistol_freeze_cm']:.5f} cm (limit 0.01), max_rot={worst['pistol_freeze_deg']:.5f} deg (limit 0.01)",
        f"  elbows     : {worst['elbow_min']:.1f} .. {worst['elbow_max']:.1f} deg (limit 0..145 deg, over={len(elbow_over)})",
        f"  wrists     : flex {worst['wrist_flex_lo']:.1f} .. {worst['wrist_flex_hi']:.1f} deg (limit -70..75), max |dev|={worst['wrist_dev_max']:.1f} deg, max |twist|={worst['wrist_twist_max']:.1f} deg",
        f"  wrist audit: {added_wrist_frames} added/worsened frames (FAIL if >0); {strike_bin_wrist_frames} frames strictly within pre-existing Strike.bin allowlist ({len(STRIKE_BIN_WRIST_ALLOWLIST)} takes)",
    ]
    if pistol_checked != 48:
        failures.append(f"Only {pistol_checked}/48 frozen pistol cases checked")
    if failures:
        lines.append(f"FAIL ({len(failures)}):")
        lines += ["  " + x for x in failures[:30]]
    else:
        lines.append("PASS weapon strike pose audit")
    out_text = "\n".join(lines)
    print(out_text)
    if args.out:
        p = (ROOT / args.out).resolve()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(out_text + "\n", encoding="utf-8")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

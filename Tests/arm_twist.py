"""Both arms of the thirteen weapons held, aimed and reloaded, standing and crouched: an elbow only bends, and the weapon stays out of the body.

python -B Tools/RunTest.py -n 1 -- Tests/arm_twist.py run output/<folder> [--weapons 9 10] [--bodies f m] [--copy 3]
    Opens the TestZone without a window, one instance at a time (-ReloadArmsTest), and records the body as drawn.
python -B Tests/arm_twist.py check output/<folder> [--list]
    Fails when an elbow twists or folds past its range, the skin is wrung between two bones of a forearm, an elbow swings over its hand, the support hand leaves a weapon that is
    only aimed, or the weapon enters the head, the trunk or a thigh.
"""
import argparse
import os
import struct
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
NAMES = "MK4-A PX9-S R-880 AWX KA-47 MX7 GR-12 VX-9 DesertHawk R-38 T-45 LB-6 G-200".split()
# Degrees and centimetres, the same for every weapon and both bodies.
TWIST, WRING, FOLD, OVER, GRIP, LEAP = 45, 62, 145, 8, 1.2, 14
# The criterion of Tests/skin.py: more than 1.2 cm inside.
INSIDE = 1.2
NOT_WEAPON = ("Duffel", "Groom", "Pack", "Crop", "_Case", "Rounds", "Beard", "Piece", "Cylinder")


def run(args):
    from pryors_editor import run_game
    assert os.getenv("PRYORS_IN_QUEUE"), "Run it through Tools/RunTest.py"
    engine = Path(os.getenv("UE_ROOT") or "E:/EpicGames/UE_5.9") / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
    project = ROOT / f"output/copies/{args.copy}" if args.copy else ROOT
    for weapon in args.weapons:
        for body in args.bodies:
            folder = args.folder.resolve() / f"{body}{weapon}"
            folder.mkdir(parents=True)
            with (folder / "stdout.log").open("wb") as log:
                run_game([str(engine), str(project / "Pryors.uproject"), "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1?Kit", "-game",
                          "-unattended", "-NoSound", "-NoMCP", "-NoLiveCoding", "-NoSteam", "-NoAnalytics", "-NoSaveConfig", "-nosplash",
                          "-nop4", "-multiprocess", "-NoBots", "-NoPryorsFicha", "-RenderOffscreen", "-windowed", "-ResX=320", "-ResY=180",
                          "-UseFixedTimeStep", "-FPS=30", "-PryorsPoseMotionTest", "-PoseShells", "-PoseDrawn", "-ReloadArmsTest",
                          f"-PullDesign={weapon}", "-StreetPick", f"-StreetSex={int(body == 'f')}", "-ExecCmds=ShowFlag.Rendering 0",
                          f"-PoseSkin={folder}", f"-abslog={folder / 'run.log'}", f"-UserDir={folder / 'user'}"],
                         cwd=project, stdout=log, stderr=subprocess.STDOUT, timeout=900, check=True, allow_copy=bool(args.copy))
            print(folder.name, "recorded", flush=True)


def read(folder):
    lines = (folder / "skin_topology.txt").read_text().split("\n")
    count = int(lines[0].split()[1])
    names, rest = zip(*((row[0], [float(x) for x in row[2:5]]) for row in (line.split() for line in lines[1:count + 1])))
    skin = [line.split() for line in lines if line.startswith("v ")]
    owner, bind = np.array([int(v[1]) for v in skin]), np.array([[float(x) for x in v[2:5]] for v in skin])
    data, at, frames = (folder / "skin.bin").read_bytes(), 0, []
    while at + 32 <= len(data):
        case = data[at:at + 16].split(b"\0")[0].decode()
        _, time, _, props = struct.unpack_from("4f", data, at + 16)
        at += 32
        held = []
        for _ in range(int(props)):
            held.append((data[at:at + 32].split(b"\0")[0].decode(), np.array(struct.unpack_from("10f", data, at + 32))))
            at += 72
        size = int(struct.unpack_from("f", data, at)[0])
        drawn = np.frombuffer(data, "f4", size * 3, at + 4).reshape(-1, 3)
        at += 4 + size * 12
        size = int(struct.unpack_from("f", data, at)[0])
        bones = np.frombuffer(data, "f4", size * 12, at + 4).reshape(-1, 4, 3)
        at += 4 + size * 48
        frames.append((case, time, held, drawn, bones))
    return list(names), np.array(rest), owner, bind, frames


def surface(path):
    """Points spread over the triangles of a part, so a flat side counts as much as an edge."""
    rows = [line.split() for line in path.read_text().split("\n") if line]
    corners = np.array([[float(x) for x in r[1:4]] for r in rows if r[0] == "v"])
    faces = np.array([[int(x) for x in r[1:4]] for r in rows if r[0] == "f"])
    if not len(faces):
        return corners
    if faces.max() >= len(corners):
        faces = faces - faces.min()
    mix = np.random.default_rng(1).dirichlet((1, 1, 1), (len(faces), 4))
    return np.concatenate([corners, np.einsum("ijk,ikl->ijl", mix, corners[faces]).reshape(-1, 3)])


def about(turn, axis):
    q = Rotation.from_matrix(turn).as_quat()
    return abs((np.degrees(2 * np.arctan2(q[:3] @ axis, q[3])) + 180) % 360 - 180)


def capsules(names, rest, owner, bind):
    out = []
    for name, start, end, parts in (("head", "head", None, ("head",)), ("trunk", "spine_03", "neck_01", ("spine_03", "spine_04", "spine_05")),
                                    ("belly", "pelvis", "spine_03", ("pelvis", "spine_01", "spine_02")),
                                    ("thigh", "thigh_l", "calf_l", ("thigh_l",)), ("thigh", "thigh_r", "calf_r", ("thigh_r",))):
        a = rest[names.index(start)]
        b = rest[names.index(end)] if end else a + [0, 0, 14]
        points = bind[np.array([names[i].startswith(parts) for i in owner])]
        way = (b - a) / np.linalg.norm(b - a)
        off = points - a - ((points - a) @ way)[:, None] * way
        out.append((name, names.index(start), a, b, .8 * np.median(np.linalg.norm(off, axis=1))))
    return out


def measure(folder):
    names, rest, owner, bind, frames = read(folder)
    shapes = {}
    for path in folder.glob("prop_SM_*.txt"):
        if not any(word in path.name for word in NOT_WEAPON):
            shapes[path.stem[5:]] = surface(path)
    body, worst = capsules(names, rest, owner, bind), defaultdict(lambda: (0, 0))
    before = {}
    for case, time, held, drawn, bones in frames:
        def note(what, value):
            worst[case, what] = max(worst[case, what], (value, time))
        def joint(name):
            i = names.index(name)
            return rest[i] @ bones[i][:3] + bones[i][3]
        for side in ("_l", "_r"):
            upper, lower, hand = (joint(n + side) for n in ("upperarm", "lowerarm", "hand"))
            u, f = (lower - upper) / np.linalg.norm(lower - upper), (hand - lower) / np.linalg.norm(hand - lower)
            still = rest[names.index("hand" + side)] - rest[names.index("lowerarm" + side)]
            turn = bones[names.index("upperarm" + side)][:3] @ bones[names.index("lowerarm" + side)][:3].T
            note("twist", about(turn, still / np.linalg.norm(still)))
            chain = [bones[names.index(n + side)][:3] for n in ("lowerarm", "lowerarm_twist_02", "lowerarm_twist_01", "hand")]
            note("wring", max(about(a @ b.T, still / np.linalg.norm(still)) for a, b in zip(chain, chain[1:])))
            note("fold", np.degrees(np.arccos(np.clip(u @ f, -1, 1))))
            note("over", lower[2] - max(upper[2], hand[2]))
            # What the elbow moves in one frame beyond what the shoulder and the hand take it.
            was = before.get((case, side))
            if was and 0 < time - was[0] < .05:
                note("leap", np.linalg.norm(lower - was[2]) - max(np.linalg.norm(upper - was[1]), np.linalg.norm(hand - was[3])))
            before[case, side] = time, upper, lower, hand
        weapon = [Rotation.from_quat(p[3:7]).apply(shapes[n] * p[7:10]) + p[:3] for n, p in held if n in shapes and len(shapes[n])]
        if not weapon:
            continue
        weapon = np.concatenate(weapon)
        thin = weapon[::max(1, len(weapon) // 2000)]
        for name, i, a, b, radius in body:
            start, end = a @ bones[i][:3] + bones[i][3], b @ bones[i][:3] + bones[i][3]
            way = end - start
            along = np.clip((thin - start) @ way / (way @ way), 0, 1)
            note(name, radius - np.linalg.norm(thin - start - along[:, None] * way, axis=1).min())
        if time < 0 and "aim" in case:
            near, side = cKDTree(weapon), "_r" if case.endswith("_l") else "_l"
            tips = [near.query(drawn[owner == names.index(t + side)])[0].min() for t in
                    ("index_03", "middle_03", "ring_03", "pinky_03", "thumb_03") if (owner == names.index(t + side)).any()]
            note("grip", float(np.mean(tips)))
    return worst


LIMITS = {"twist": TWIST, "wring": WRING, "fold": FOLD, "over": OVER, "leap": LEAP, "grip": GRIP, "head": INSIDE, "trunk": INSIDE, "belly": INSIDE, "thigh": INSIDE}


def plain(folder):
    return dict(measure(folder))


def check(args):
    folders = sorted((f for f in args.folder.iterdir() if (f / "skin.bin").exists()), key=lambda f: (int(f.name[1:]), f.name))
    failed = 0
    # Four at a time, so that the machine stays free for the other work.
    with ProcessPoolExecutor(2) as pool:
        measured = list(pool.map(plain, folders))
    for folder, worst in zip(folders, measured):
        for case in dict.fromkeys(c for c, _ in worst):
            values = {what: worst[case, what] for what in LIMITS if (case, what) in worst}
            wrong = [w for w, (v, _) in values.items() if v > LIMITS[w]]
            failed += len(wrong)
            if wrong or args.list:
                print(f"{NAMES[int(folder.name[1:])]:10} {'Raven' if folder.name[0] == 'f' else 'Hush':5} {case:16}",
                      *(f"{'!' if w in wrong else ''}{w} {v:.1f}@{t:.2f}" for w, (v, t) in values.items() if args.list or w in wrong), flush=True)
    print(f"{'FAIL' if failed or not folders else 'PASS'} arm_twist: {len(folders)} recordings, {failed} over the limit")
    return bool(failed) or not folders


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("run", "check"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--weapons", type=int, nargs="+", default=range(13))
    parser.add_argument("--bodies", nargs="+", default=("f", "m"), choices=("f", "m"))
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--copy", type=int, choices=(1, 2, 3), help="record the game compiled in this copy (RunTest.py --editor-root)")
    options = parser.parse_args()
    sys.exit(run(options) if options.action == "run" else check(options))

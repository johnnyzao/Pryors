"""Holding wrist, forearm skin and steady hands with a weapon, on the default carry.

python Tools/RunTest.py -n 2 -- Tests/grip_wrist.py run <folder> [--weapons 4 0] [--sexes 0 1] [--shots [--size 1600]] [--extra=-Flag ...]
    Opens the TestZone once per weapon and body, at most --jobs at a time, and records every frame with all the skin.
python Tests/grip_wrist.py check <folder> [--volume .8] [--jump 2.5]
    Volume: hull area of the skin rings round the wrist, without the bend, against the same rings at rest.
    Jump: second difference, in degrees or cm per frame, of the hand on the weapon, the forearm and its twist bones.
"""
import argparse, struct, subprocess, sys, time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def run(a):
    sys.path.insert(0, str(a.project.resolve().parent / 'Tests'))  # An isolated copy checks its own build.
    from pryors_editor import launch_game
    queue, live, failed = [(w, s) for s in a.sexes for w in a.weapons], [], []
    while queue or live:
        while queue and len(live) < a.jobs:
            weapon, sex = queue.pop(0)
            folder = a.folder.resolve() / f's{sex}d{weapon}'
            folder.mkdir(parents=True)
            size = [f'-ResX={a.size}', f'-ResY={a.size}', f'-PoseShots={folder}'] if a.shots else ['-ResX=160', '-ResY=90']
            skin = [] if a.shots else [f'-PoseSkin={folder}', '-PoseEveryFrame', '-PoseFullSkin', '-PoseDrawn', '-ExecCmds=ShowFlag.Rendering 0']
            log = folder / 'run.log'
            live.append(((weapon, sex), log, time.monotonic(), launch_game([str(a.editor), str(a.project.resolve()),
                '/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1?Kit', '-game', '-unattended', '-nosplash', '-nop4', '-NoSound',
                '-NoLiveCoding', '-NoAnalytics', '-NoSteam', '-NoSaveConfig', '-multiprocess', '-NoAssetRegistryCacheWrite', '-NoCrashDialog',
                '-NoPryorsBooking', '-RenderOffscreen', '-windowed', '-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384',
                '-UseFixedTimeStep', '-FPS=60', '-PryorsPoseMotionTest', f'-PoseWeapon={weapon}', '-StreetPick', f'-StreetSex={sex}',
                *([f'-PoseCases={",".join(a.cases)}'] if a.cases else []), f'-abslog={log}', f'-UserDir={folder / "user"}', *skin, *size, *a.extra],
                cwd=a.project.resolve().parent, creationflags=subprocess.CREATE_NO_WINDOW)))
        time.sleep(.5)
        for job in live[:]:
            key, log, start, process = job
            if process.poll() is None and time.monotonic() - start < a.limit: continue
            if process.poll() is None: process.kill()
            live.remove(job)
            ok = log.exists() and 'PRYORS_TEST PASS pose_motion' in log.read_text(errors='replace')
            print(key, 'pass' if ok else 'pose_motion did not pass', f'{time.monotonic() - start:.0f} s', flush=True)
            if not ok: failed.append(key)
    sys.exit(bool(failed))


def topology(folder):
    names, bind, bone, rest = [], [], [], []
    for line in open(folder / 'skin_topology.txt'):
        p = line.split()
        if p[0] == 'bones': continue
        if p[0] == 'v': bone.append(int(p[1])); rest.append([float(x) for x in p[2:5]])
        else: names.append(p[0]); bind.append([float(x) for x in p[2:5]])
    return {n: i for i, n in enumerate(names)}, np.array(bind), np.array(bone), np.array(rest)


def frames(folder):
    data, o = np.memmap(folder / 'skin.bin', 'u1', 'r'), 0
    raw = memoryview(data)
    while o < len(data):
        case = bytes(raw[o:o + 16]).split(b'\0')[0].decode(); o += 16
        design, age, floor, n = struct.unpack_from('4f', raw, o); o += 16
        items = {}
        for _ in range(int(n)):
            name = bytes(raw[o:o + 32]).split(b'\0')[0].decode(); o += 32
            items[name] = struct.unpack_from('10f', raw, o); o += 40
        n = int(struct.unpack_from('f', raw, o)[0]); o += 4
        skin = np.frombuffer(raw, '<f4', n * 3, o).reshape(n, 3); o += n * 12
        n = int(struct.unpack_from('f', raw, o)[0]); o += 4
        bones = np.frombuffer(raw, '<f4', n * 12, o).reshape(n, 4, 3); o += n * 48
        yield case, age, items, skin, bones


def frame_of(axis):
    side = np.cross(axis, [0, 0, 1.] if abs(axis[2]) < .9 else [1., 0, 0]); side /= np.linalg.norm(side)
    return np.stack((side, np.cross(axis, side)), 1)


def area(points, axis):
    from scipy.spatial import ConvexHull
    return ConvexHull(points @ frame_of(axis)).volume


def upright(points, rest):
    """The ring turned back onto its rest pose: a bent wrist tilts the ring, only a pinched one shrinks it."""
    u, _, v = np.linalg.svd((points - points.mean(0)).T @ (rest - rest.mean(0)))
    return points @ (u * [1, 1, np.sign(np.linalg.det(u @ v))]) @ v


def turn(a, b):
    return np.degrees(np.arccos(np.clip((np.einsum('...ij,...ij->...', a, b) - 1) / 2, -1, 1)))


def matrix(x, y, z, w):
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)],
                     [2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)],
                     [2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)]])


def measure(folder):
    """Per case: age, wrist volume, hand, forearm and twist turns, and the hand on the weapon."""
    index, bind, bone, rest = topology(folder)
    rings = {}
    for s in 'lr':
        elbow, wrist = bind[index['lowerarm_' + s]], bind[index['hand_' + s]]
        axis = (wrist - elbow) / np.linalg.norm(wrist - elbow)
        along, off = (rest - elbow) @ axis / np.linalg.norm(wrist - elbow), np.linalg.norm(np.cross(rest - wrist, axis), axis=1)
        arm = np.isin(bone, [i for n, i in index.items() if n.startswith(('lowerarm', 'hand')) and n.endswith('_' + s)]) & (off < 9)
        rings[s] = []
        for at in np.arange(.55, 1.06, .1):
            ring = np.flatnonzero(arm & (abs(along - at) < .05))
            if len(ring) > 8: rings[s].append((at, ring, area(rest[ring], axis), axis))
    out = {}
    for case, age, items, skin, M in frames(folder):
        s = 'l' if case.endswith('_l') else 'r'
        R = {k: M[index[k + '_' + s], :3] for k in ('lowerarm', 'hand', 'lowerarm_twist_01', 'lowerarm_twist_02')}
        P = {k: bind[index[k + '_' + s]] @ R[k] + M[index[k + '_' + s], 3] for k in R}
        chest = M[index['spine_05'], :3]
        shares = [area(upright(skin[ring], rest[ring]), axis) / full for _, ring, full, axis in rings[s]]
        gun = next((v for k, v in items.items() if k in GUNS), None)
        held = matrix(*gun[3:7]) if gun else np.full((3, 3), np.nan)  # A reload draws the weapon in two pieces.
        grip = (P['hand'] - np.array(gun[:3])) @ held.T if gun else np.full(3, np.nan)
        U = lambda m: m / np.linalg.norm(m, axis=1)[:, None]
        rel = [U(R['hand']) @ held.T, U(R['hand']) @ U(chest).T, U(R['lowerarm']) @ U(chest).T,
               U(R['lowerarm_twist_01']) @ U(R['lowerarm']).T, U(R['lowerarm_twist_02']) @ U(R['lowerarm']).T, U(R['hand']) @ U(R['lowerarm']).T]
        out.setdefault(case, []).append((age, shares, rel, grip))
    return [r[0] for r in rings['r']], out


GUNS = {'SM_MK4A', 'SM_PX9S', 'SM_R880', 'SM_AWX', 'SM_KA47', 'SM_MX7', 'SM_GR12', 'SM_VX9', 'SM_DesertHawk',
        'SM_R38', 'SM_T45', 'SM_LB6', 'SM_G200'}
PARTS = ('hand/weapon', 'hand/chest', 'forearm/chest', 'twist_01', 'twist_02', 'wrist')


def check(a):
    bad = 0
    for folder in sorted(p.parent for p in a.folder.glob('*/skin.bin')):
        at, cases = measure(folder)
        print(folder.name, 'rings at', ' '.join(f'{x:.2f}' for x in at))
        for case, rows in cases.items():
            if a.cases and case.removesuffix('_l') not in a.cases: continue
            shares = np.array([r[1] for r in rows])
            low = shares.min(0)
            T = np.array([r[2] for r in rows]); G = np.array([r[3] for r in rows]); age = np.array([r[0] for r in rows])
            step = turn(T[1:], T[:-1])                       # degrees per frame
            jerk = np.nan_to_num(abs(np.diff(step, axis=0))).max(0)
            step = np.nan_to_num(step)
            slide = np.nan_to_num(np.linalg.norm(np.diff(G, axis=0), axis=1)).max()
            total = turn(T[:, 5], np.broadcast_to(np.eye(3), T[:, 5].shape))
            when = age[1:][step.max(1).argmax()]
            fail = low.min() < a.volume or jerk.max() > a.jump or slide > .5
            bad += fail
            print(f'  {"FAIL" if fail else "ok  "} {case:14s} volume {" ".join(f"{x:.2f}" for x in low)} | wrist {total.min():.0f}..{total.max():.0f} | step/jerk '
                  + ' '.join(f'{n}={x:.1f}/{j:.1f}' for n, x, j in zip(PARTS, step.max(0), jerk)) + f' slide {slide:.2f} t={when:.2f}')
    print('PRYORS_TEST', 'FAIL' if bad else 'PASS', 'grip_wrist')
    sys.exit(bool(bad))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('mode', choices=['run', 'check'])
    p.add_argument('folder', type=Path)
    p.add_argument('--weapons', type=int, nargs='+', default=[4, 0, 2, 3, 1])
    p.add_argument('--sexes', type=int, nargs='+', default=[0])
    p.add_argument('--jobs', type=int, default=2)
    p.add_argument('--limit', type=int, default=600)
    p.add_argument('--shots', action='store_true')
    p.add_argument('--size', type=int, default=720, help='pixels a side of --shots')
    p.add_argument('--extra', action='append', default=[])
    p.add_argument('--cases', nargs='+', default=[])
    p.add_argument('--volume', type=float, default=.8)
    p.add_argument('--jump', type=float, default=2.5)
    p.add_argument('--project', type=Path, default=ROOT / 'Pryors.uproject')
    p.add_argument('--editor', type=Path, default=Path('E:/EpicGames/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'))
    a = p.parse_args()
    (run if a.mode == 'run' else check)(a)

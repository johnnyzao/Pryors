"""Run through python -B Tools/RunTest.py -n 2 -- python -B Tests/porto_d1_network.py"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from pryors_editor import launch_game

ROOT = Path(__file__).resolve().parents[1]
LANES = [(53, -180, 710), (-360, -125, 280), (466, -125, 280),
         (-277, -420, -180), (383, -420, -180)]
SAMPLE = re.compile(
    r'D1_CLIENT x=(-?[\d.]+) y=(-?[\d.]+) z=(-?[\d.]+) ground=(-?[\d.]+) '
    r'floor=(\d+) hall=(\d+) bound=(\d+) views=4 clipped=(\d+)')
RESULT = re.compile(r'D1_RESULT frames=(\d+) views=(\d+) failures=(\d+)')
NETWORK_FAILURE = re.compile(
    r'ignoring server correction|could not resolve the new relative movement base actor|'
    r'LogNetPlayerMovement: (?:Warning|Error):|Fatal error:|Assertion failed:|'
    r'D1 (?:missing|unexpected|obstruction)', re.I)


def audit(host, guest):
    """Require the autonomous pawn to cover each path in the same order as the server."""
    paths, replacements = [], []
    for role, log in [('guest', guest), ('host', host)]:
        ignored = log.lower().count('ignoring server correction')
        assert not ignored, (role, ignored, 'ignored server corrections')
        faults = [line for line in log.splitlines() if NETWORK_FAILURE.search(line)]
        assert not faults, (role, len(faults), faults[:2])
        assert 'Build Configuration: Development' in log and '/Game/Pryors/Maps/PortoGaia' in log
        bases = re.findall(r'D1_BASE path=(\S+) static=1 stable=1', log)
        assert len(bases) == 1 and 'PortoD1Hall.' in bases[0], (role, bases)
        paths.append(bases[0])
        placed = re.findall(r'D1 placed at X=-15571\.050 Y=-47996\.250 Z=4413\.709 removed=(33|0) models=19', log)
        assert len(placed) == 1, (role, placed)
        replacements.append(int(placed[0]))
    assert paths[0] == paths[1] and replacements[0] == replacements[1], (paths, replacements)
    assert 'Join succeeded: D1Guest' in host
    legs = re.findall(r'D1_TEST leg=(\d+) speed=(\d+) failures=(\d+) closest=([\d.]+)', host)
    assert len(legs) == 20
    for i, (leg, speed, failures, closest) in enumerate(legs):
        assert (int(leg), int(speed), int(failures)) == (i, 250 if i < 10 else 600, 0), legs[i]
        assert 80 <= float(closest) <= 125, legs[i]
    results = RESULT.findall(host)
    assert len(results) == 1
    frames, views, errors = map(int, results[0])
    assert frames > 0 and views == 8 * frames and errors == 0, results

    segments = []
    samples = SAMPLE.findall(guest)
    assert samples and len(samples) == guest.count('D1_CLIENT '), 'Incomplete guest samples'
    for row in samples:
        x, y = map(float, row[:2])
        floor, hall, bound, clipped = map(int, row[4:])
        assert floor == 1 and bound == 1 and clipped == 0, ('Client floor or view failure', row)
        assert y >= 500 or hall == 1, ('Unexpected interior floor', row)
        lane = min(range(5), key=lambda k: abs(x - LANES[k][0]))
        assert abs(x - LANES[lane][0]) <= 12, ('Client left lane', row)
        if not segments or segments[-1][0] != lane:
            segments.append((lane, []))
        segments[-1][1].append((y, hall, bound))
    assert [s[0] for s in segments] == list(range(5)) * 4, [(i, len(p)) for i, p in segments]
    coverage = []
    for i, (lane, samples_in_leg) in enumerate(segments):
        _, low, high = LANES[lane]
        outbound = (i // 5) % 2 == 0
        ys = [s[0] for s in samples_in_leg]
        assert len(ys) >= 3, (i, ys)
        leg_start, leg_end = (ys[0], ys[-1]) if outbound else (ys[-1], ys[0])
        margin = min(95, .28 * (high - low))
        assert leg_start <= low + margin and leg_end >= high - margin, ('Incomplete leg', i, ys)
        assert all(abs(b - a) <= 180 for a, b in zip(ys, ys[1:])), ('Position gap', i, ys)
        contacts = sum(hall and bound for _, hall, bound in samples_in_leg)
        assert contacts > 0, ('Unbound client floor', i)
        if lane == 0:
            assert any(y > 580 and not hall for y, hall, _ in samples_in_leg), ('No pavement', i)
            assert any(310 < y < 495 and hall and bound for y, hall, bound in samples_in_leg), ('No ramp', i)
            assert any(abs(y - 550) <= 70 for y in ys), ('No threshold', i)
        coverage.append(dict(leg=i, lane=lane, speed_cm_s=int(legs[i][1]), samples=len(ys),
                             start_cm=ys[0], end_cm=ys[-1], bound_shop_samples=contacts,
                             host_closest_cm=float(legs[i][3])))
    return dict(result='PASS', map='PortoGaia', engine=re.search(r'Engine Version: (\S+)', host)[1],
                mode='Development NullRHI listen server and autonomous client', base=paths[0],
                removed=replacements[0], host_frames=frames, host_views=views, host_failures=errors,
                guest_floor_samples=len(samples), guest_views=4 * len(samples), guest_clipped=0,
                guest_legs=coverage, ignored_corrections={'host': 0, 'guest': 0})


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(project):
    if not os.getenv('PRYORS_IN_QUEUE') or not __debug__:
        raise RuntimeError('Run with assertions enabled through Tools/RunTest.py -n 2')
    folder = ROOT/'output/porto-d1-prep'
    folder.mkdir(parents=True, exist_ok=True)
    evidence = Path(tempfile.mkdtemp(prefix='network-', dir=folder))
    print(evidence, flush=True)
    exe = Path('E:/EpicGames/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
    base = project.parent
    manifest = base/'Binaries/Win64/UnrealEditor.modules'
    module = manifest.parent/json.loads(manifest.read_bytes())['Modules']['Pryors']
    sources = [base/'Source/Pryors/Tests/PryorsPortoD1Test.cpp',
               base/'Source/Pryors/Gameplay/Modes/Simulation/PryorsPortoD1.cpp',
               base/'Source/Pryors/Gameplay/Modes/Simulation/PryorsPortoD1Layout.inl']
    assert all(module.stat().st_mtime > source.stat().st_mtime for source in sources), 'Await the joint build'
    packages = list((base/'Content/Pryors/Environments/Interiors/PortoD1').glob('*.uasset'))
    assert len(packages) == 14
    files = [module, manifest, *sources, *packages, base/'Content/Pryors/Maps/PortoGaia.umap', Path(__file__).resolve()]
    hashes = {p.name: sha(p) for p in files}
    (evidence/'module.sha256').write_text(hashes[module.name])
    (evidence/'inputs.json').write_text(json.dumps(hashes, indent=2))
    processes = []

    def start(role, url, *extra):
        command = [exe, project, url, '-game', '-nullrhi', '-NoSound', '-NoLiveCoding', '-NoSteam',
                   '-unattended', '-nop4', '-nosplash', '-NoAnalytics', '-NoMCP', '-NoSaveOnExit',
                   '-NoVerifyGC', '-forceflush', '-ExecCmds=t.MaxFPS 90', '-PryorsD1Check', f'-abslog={evidence}/{role}.log',
                   f'-UserDir={evidence}/{role}', *extra]
        processes.append(launch_game(command, allow_copy=True, cwd=base, creationflags=subprocess.CREATE_NO_WINDOW))

    def read(role):
        path = evidence/f'{role}.log'
        return path.read_text('utf8', errors='replace') if path.exists() else ''

    def wait(pattern, seconds):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline and all(p.poll() is None for p in processes):
            match = pattern.search(read('host'))
            if match:
                print(match.group(), flush=True)
                return
            time.sleep(2)
        raise RuntimeError(f'Missing {pattern} in {evidence}')

    try:
        start('host', '/Game/Pryors/Maps/PortoGaia?listen?PryorsName=D1Host', '-port=19491', '-MULTIHOME=127.0.0.1')
        wait(re.compile(r'D1 placed at .*models=19'), 360)
        start('guest', '127.0.0.1:19491?PryorsName=D1Guest')
        wait(RESULT, 600)
        time.sleep(2)
        assert all(p.poll() is None for p in processes)
    finally:
        for p in reversed(processes):
            if p.poll() is None:
                p.terminate()
            p.wait()
    report = audit(read('host'), read('guest'))
    assert hashes == {p.name: sha(p) for p in files}, 'Build or input changed during observation'
    report['inputs_sha256'] = hashes
    report['logs_sha256'] = {role: sha(evidence/f'{role}.log') for role in ['host', 'guest']}
    (evidence/'evidence-audit.json').write_text(json.dumps(report, indent=2))
    print('PASS D1 client legs', len(report['guest_legs']), 'floor', report['guest_floor_samples'],
          'views', report['guest_views'], 'ignored corrections 0', flush=True)


if __name__ == '__main__':
    run(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT/'Pryors.uproject')

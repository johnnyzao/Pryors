"""Run with python -B Tools/RunTest.py -n 2 -- python -B Tests/porto_h1_network.py"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

from pryors_editor import launch_game


ROOT = Path(__file__).resolve().parents[1]
RESULT = re.compile(r'H1_RESULT frames=(\d+) views=(\d+) failures=(\d+)')
LISTEN = re.compile(r'IpNetDriver listening on port (\d+)')
CLIENT = re.compile(
    r'H1_CLIENT x=(-?[\d.]+) y=(-?[\d.]+) height=(-?[\d.]+) gap=(-?[\d.]+) '
    r'floor=(\d+) house=(\d+) base=(\d+) views=4 clipped=(\d+)')
ERRORS = {
    'ignored_corrections': r'ignoring server correction',
    'unresolved_bases': r'could not resolve the new (?:absolute|relative) movement base actor',
    'unsupported_meshes': r'FNetGUIDCache::SupportsObject: .*StaticMeshComponent.*NOT Supported',
    'other_faults': r'LogNetPlayerMovement: (?:Warning|Error):|Fatal error:|Assertion failed:|'
                    r'(?:Warning|Error): .*PryorsPortoH1Floor',
}


def verify(host, guest):
    paths, faults = [], {}
    for role, log in [('host', host), ('guest', guest)]:
        faults[role] = {key: len(re.findall(pattern, log, re.I)) for key, pattern in ERRORS.items()}
        assert not any(faults[role].values()), (role, faults[role])
        assert 'Build Configuration: Development' in log and '/Game/Pryors/Maps/PortoGaia' in log
        assert '-nullrhi' in log.lower() and '-PryorsH1Check' in log
        matches = re.findall(r'H1 Porto house loaded at .*? base=(\S+) stable=1', log)
        assert len(matches) == log.count('H1 Porto house loaded at') == 1, (role, matches)
        assert 'PersistentLevel.PryorsPortoH1Floor.' in matches[0], matches
        paths.append(matches[0])
    assert paths[0] == paths[1], paths
    port, = LISTEN.findall(host)
    assert f'LoadMap: 127.0.0.1:{port}/Game/Pryors/Maps/PortoGaia?' in guest
    assert 'Join succeeded: H1Guest' in host and 'H1_TEST caches=3' in host
    legs = re.findall(r'H1_TEST leg=(\d+) speed=(\d+) closest=([\d.]+) failures=(\d+)', host)
    assert len(legs) == 4, legs
    for i, (leg, speed, closest, failures) in enumerate(legs):
        assert (int(leg), int(speed), int(failures)) == (i, 250 if i < 2 else 600, 0), legs[i]
        assert 150 <= float(closest) <= 170, legs[i]
    results = RESULT.findall(host)
    assert len(results) == 1, results
    frames, views, failures = map(int, results[0])
    assert frames > 0 and views == 8 * frames and failures == 0, results

    # Each trip must include both pavement ends, both slopes and the centre in order.
    samples = CLIENT.findall(guest)
    assert samples and len(samples) == guest.count('H1_CLIENT '), 'Missing or malformed client samples'
    zones, inside, previous_y, max_step = [], 0, None, 0
    for row in samples:
        x, y = map(float, row[:2])
        supported, house, base, clipped = map(int, row[4:])
        assert supported and not clipped, ('Client floor or view failure', row)
        assert abs(x - 80.) <= 14., ('Unexpected client lane', row)
        if abs(y) <= 510:
            assert house and base, ('Client is not riding the stable H1 floor', row)
            inside += 1
        if previous_y is not None:
            max_step = max(max_step, abs(y - previous_y))
        previous_y = y
        zone = (2 if y > 555 else -2 if y < -555 else 1 if 365 < y < 520 else
                -1 if -520 < y < -365 else 0 if abs(y) < 120 else None)
        if zone is not None and (not zones or zone != zones[-1]):
            zones.append(zone)
    assert zones == [2, 1, 0, -1, -2, -1, 0, 1] * 2 + [2], zones
    assert max_step <= 180., ('Client position discontinuity', max_step)
    return dict(map='PortoGaia', configuration='Development', renderer='NullRHI', port=int(port),
                movement_base=paths[0], faults=faults, players=2, caches=3,
                speeds_cm_s=[int(leg[1]) for leg in legs], closest_cm=[float(leg[2]) for leg in legs],
                server_frames=frames, server_views=views, client_zone_sequence=zones,
                client_floor_samples=len(samples), client_house_base_samples=inside,
                client_views=4 * len(samples), max_sample_step_cm=round(max_step, 2),
                max_abs_floor_gap_cm=max(abs(float(row[3])) for row in samples))


def main():
    if not os.getenv('PRYORS_IN_QUEUE') or not __debug__:
        raise RuntimeError('Run in the Unreal test queue with assertions enabled')
    project = ROOT / 'Pryors.uproject'
    exe = Path('E:/EpicGames/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
    module = ROOT / 'Binaries/Win64/UnrealEditor-Pryors.dll'
    sources = [ROOT / 'Source/Pryors/Tests/PryorsPortoH1Test.cpp',
               ROOT / 'Source/Pryors/Gameplay/Heists/HouseLayout.h']
    assert module.stat().st_mtime > max(p.stat().st_mtime for p in sources), 'Rebuild required'
    output = ROOT / 'output/porto-H1-build'
    output.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='network-stable-', dir=output))
    print(run, flush=True)
    digest = hashlib.sha256(module.read_bytes()).hexdigest()
    (run / 'module.sha256').write_text(digest, encoding='ascii')
    processes = []

    def start(role, url, *extra):
        args = [exe, project, url, '-game', '-NullRHI', '-NoSound', '-NoLiveCoding', '-NoSteam',
                '-unattended', '-nop4', '-nosplash', '-NoAnalytics', '-NoMCP', '-NoSaveOnExit',
                '-forceflush', '-PryorsH1Check', '-LogCmds=LogNetPlayerMovement Verbose',
                f'-abslog={run}/{role}.log', f'-UserDir={run}/{role}', *extra]
        processes.append(launch_game(args, cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW))

    def read(role):
        return (run / f'{role}.log').read_text('utf8', errors='replace')

    def wait(pattern, seconds):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if any(p.poll() is not None for p in processes):
                raise RuntimeError(f'Unreal stopped early in {run}')
            if (run / 'host.log').exists():
                match = re.search(pattern, read('host'))
                if match:
                    print(match.group(), flush=True)
                    return match
            time.sleep(1)
        raise RuntimeError(f'Missing {pattern} in {run}')

    try:
        start('host', '/Game/Pryors/Maps/PortoGaia?listen?PryorsName=H1Host',
              '-port=38671', '-MULTIHOME=127.0.0.1')
        wait(r'H1 Porto house loaded at .*', 300)
        # Unreal can move to another port if a concurrent job has bound the requested one.
        port = int(wait(LISTEN, 15)[1])
        assert 0 < port <= 65535
        start('guest', f'127.0.0.1:{port}?PryorsName=H1Guest')
        wait(r'Join succeeded: H1Guest', 150)
        wait(RESULT, 600)
        time.sleep(2)  # Allow the final movement update to reach the client.
        assert all(p.poll() is None for p in processes)
        assert digest == hashlib.sha256(module.read_bytes()).hexdigest(), 'Module changed during test'
    finally:
        for process in reversed(processes):
            if process.poll() is None:
                process.terminate()
            process.wait()
    proof = verify(read('host'), read('guest'))
    proof['module_sha256'] = digest
    (run / 'proof.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf8')
    print('PASS H1', proof)


if __name__ == '__main__':
    main()

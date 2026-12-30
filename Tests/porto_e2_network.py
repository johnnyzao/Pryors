"""Run with python -B Tools/RunTest.py -n 2 -- Tests/porto_e2_network.py [Pryors.uproject]."""
import argparse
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
OUTPUT = ROOT / 'output/porto-E2-build'
SOURCES = ['Source/Pryors/Tests/PryorsPortoElectronicsTest.cpp',
           'Source/Pryors/Core/PryorsPerspective.cpp', 'Source/Pryors/Core/PryorsPerspective.h']
SOURCES += [str(p.relative_to(ROOT)) for p in sorted(
    (ROOT/'Source/Pryors/Gameplay/Modes/Simulation').glob('*Electronics*')) if p.is_file()]
ENGINE = Path(os.environ.get('UE_ROOT') or 'E:/EpicGames/UE_5.9')
EXE = ENGINE / 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
CLIENT = re.compile(r'E2_CLIENT x=(-?[\d.]+) y=(-?[\d.]+) z=(-?[\d.]+) displays=(\d+) '
                    r'views=(\d+) clipped=(\d+) floorErrors=(\d+)')
RESULT = re.compile(r'E2_RESULT frames=(\d+) views=(\d+) failures=(\d+) retracted=(\d+) '
                    r'minimumDepth=([\d.-]+) short=(\d+) minimumClearance=([\d.]+)')
LANES = (('through', 0, 1550, False), ('west', -940, 970, False), ('east', 940, 970, False),
         ('front', 370, 940, True), ('rear', -370, 940, True))


def observations(log):
    rows = [tuple(map(float, row)) for row in CLIENT.findall(log)]
    if not rows:
        raise RuntimeError('No replicated E2 guest positions')
    # Detect actual travel between opposite ends. A teleport by itself never counts.
    passes = []
    for (x, y, *_), (u, v, *_) in zip(rows, rows[1:]):
        for label, lane, half, across in LANES:
            a, b, side, next_side = (x, u, y, v) if across else (y, v, x, u)
            if not (1 < abs(b-a) < 250 and abs(next_side-side) < 2 and abs(abs(side-lane)-50) < 15):
                continue
            sign = 1 if b > a else -1
            if not passes or passes[-1][:2] != [label, sign] or abs(a-passes[-1][3]) > 50:
                passes.append([label, sign, a, b, half, 1, a*b <= 0])
            else:
                passes[-1][3] = b
                passes[-1][5] += 1
                passes[-1][6] |= a*b <= 0
    legs = [[label, sign, start, end, steps] for label, sign, start, end, half, steps, crossed in passes
            if -sign*start > half-200 and sign*end > half-200 and crossed and steps >= 10]
    return dict(samples=len(rows), displays=int(max(r[3] for r in rows)), views=int(rows[-1][4]),
                clipped=int(rows[-1][5]), floor_errors=int(rows[-1][6]), routes=legs)


def run():
    if not os.getenv('PRYORS_IN_QUEUE'):
        raise SystemExit(__doc__)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', nargs='?', type=Path, default=ROOT/'Pryors.uproject')
    PROJECT = parser.parse_args().project.resolve(strict=True)
    MODULE = PROJECT.parent/'Binaries/Win64/UnrealEditor-Pryors.dll'
    MANIFEST = MODULE.with_name('UnrealEditor.modules')
    LEVEL = PROJECT.parent/'Content/Pryors/Maps/PortoGaia.umap'
    assert LEVEL.samefile(ROOT/'Content/Pryors/Maps/PortoGaia.umap'), 'Different map file'
    sources = {}
    for path in SOURCES:
        source = PROJECT.parent/path
        data = source.read_bytes()
        assert MODULE.stat().st_mtime > source.stat().st_mtime, 'Stale Development module: '+path
        assert data == (ROOT/path).read_bytes(), 'Source mismatch: '+path
        sources[path] = hashlib.sha256(data).hexdigest()
    manifest = MANIFEST.read_bytes()
    assert json.loads(manifest)['Modules']['Pryors'] == MODULE.name
    binary = MODULE.read_bytes()
    assert 'E2_CLIENT x='.encode('utf-16le') in binary, 'Guest probe missing from module'
    digest = hashlib.sha256(binary).hexdigest()
    del binary
    OUTPUT.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='network-', dir=OUTPUT))
    print(folder, flush=True)
    (folder/'module.sha256').write_text(digest)
    report = dict(status='RUNNING', configuration='Unreal Development NullRHI', module_sha256=digest,
                  project=str(PROJECT), sources_sha256=sources,
                  build_id=json.loads(manifest)['BuildId'], manifest_sha256=hashlib.sha256(manifest).hexdigest(),
                  level_sha256=hashlib.sha256(LEVEL.read_bytes()).hexdigest(), folder=str(folder))
    processes = []

    def record():
        payload = json.dumps(report, indent=2)
        (folder/'result.json').write_text(payload)
        (OUTPUT/'latest-network.json').write_text(payload)

    def start(role, url, *extra):
        args = [EXE, PROJECT, url, '-game', '-ExecCmds=t.MaxFPS 60', '-multiprocess',
                '-NoSaveConfig', '-NoAssetRegistryCacheWrite', '-NullRHI', '-NoSound', '-NoLiveCoding',
                '-NoSteam', '-unattended', '-nop4', '-nosplash', '-NoAnalytics', '-NoSaveOnExit',
                '-forceflush', '-PryorsE2Check', f'-ModelContextProtocolPort={19583+int(role=="guest")}',
                f'-abslog={folder}/{role}.log', f'-UserDir={folder}/{role}', *extra]
        processes.append(launch_game(args, allow_copy=True, cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW,
                                          stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT))

    def wait(pattern, seconds):
        deadline = time.monotonic() + seconds
        log = folder/'host.log'
        while time.monotonic() < deadline:
            if log.exists():
                match = re.search(pattern, log.read_text('utf8', errors='replace'))
                if match:
                    return match
            if any(p.poll() is not None for p in processes):
                break
            time.sleep(2)
        raise RuntimeError(f'Missing {pattern} in {folder}')

    try:
        record()
        start('host', '/Game/Pryors/Maps/PortoGaia?listen?PryorsName=E2Host', '-port=19582', '-MULTIHOME=127.0.0.1')
        print(wait(r'E2 hall at .*removed=\d+', 300).group(), flush=True)
        start('guest', '127.0.0.1:19582?PryorsName=E2Guest')
        result = wait(RESULT, 600)
        print(result.group(), flush=True)
        report['measurements'] = result.group()
        for role in ['host', 'guest']:
            log = (folder/(role+'.log')).read_text('utf8', errors='replace')
            report[role] = dict(loaded=log.count('E2 hall at X=37707.500 Y=64514.500 Z=4500.000 removed=71 expected=71') == 1,
                                development='LogInit: Build Configuration: Development' in log,
                                engine=re.search(r'LogInit: Engine Version: (\S+)', log)[1],
                                map_path='/Game/Pryors/Maps/PortoGaia' in log,
                                unresolved_bases=log.count('could not resolve the new relative movement base actor'))
            if role == 'host':
                report['legs'] = re.findall(r'E2_TEST leg=[^\r\n]+', log)
                report['players_and_displays'] = 'E2_TEST players=2 displays=92' in log
            else:
                report['guest'].update(observations(log))
            assert report[role]['loaded'] and not report[role]['unresolved_bases'], role
            assert report[role]['development'] and report[role]['map_path'], role
        assert int(result[3]) == 0 and int(result[2]) == 8*int(result[1])
        assert len(report['legs']) == 20 and report['players_and_displays']
        guest = report['guest']
        assert guest['displays'] == 92 and guest['views'] > 0 and guest['clipped'] == guest['floor_errors'] == 0, guest
        assert [leg[0] for leg in guest['routes']] == [lane[0] for lane in LANES]*4, guest['routes']
        assert [leg[1] for leg in guest['routes']] == ([-1]*5+[1]*5)*2, guest['routes']
        assert MANIFEST.read_bytes() == manifest and hashlib.sha256(MODULE.read_bytes()).hexdigest() == digest, 'Build changed'
        assert hashlib.sha256(LEVEL.read_bytes()).hexdigest() == report['level_sha256'], 'Map changed'
        report['status'] = 'PASS'
        print('PASS E2 host and guest', flush=True)
    except BaseException as exc:
        report.update(status='FAILED', error=repr(exc))
        raise
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
            process.wait()
        for role in ('host', 'guest'):
            if role in report:
                report[role]['log_sha256'] = hashlib.sha256((folder/(role+'.log')).read_bytes()).hexdigest()
        record()


if __name__ == '__main__':
    run()

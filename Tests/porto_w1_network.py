"""Use python -B Tools/RunTest.py -n 2 -- Tests/porto_w1_network.py in Development."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'output/porto-W1-build/Integration'
PROJECT = ROOT / 'Pryors.uproject'
MODULE = ROOT / 'Binaries/Win64/UnrealEditor-Pryors.dll'
ENGINE = Path(os.environ.get('UE_ROOT') or 'E:/EpicGames/UE_5.9')
EXE = ENGINE / 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
SOURCE = ROOT / 'Source/Pryors/Gameplay/Modes/Simulation'
FILES = [*sorted(SOURCE.glob('PryorsPortoW1*')), ROOT / 'Source/Pryors/Tests/PryorsPortoW1Test.cpp',
         *sorted((ROOT / 'Content/Pryors/Environments/Interiors/PortoW1').glob('*.uasset')),
         ROOT / 'Content/Pryors/Maps/PortoGaia.umap',
         *(ROOT / f'Content/Pryors/Art/PortoGaia/River/SM_RiverGround{i}.uasset' for i in range(3))]
# Guest walks the positive-offset lane. Each row gives its fixed coordinate,
# midpoint, half length and whether the moving coordinate is X.
ROUTES = [(50, -720, 490, False), (-155, 0, 732, True), (-630, 0, 732, True),
          (554, 0, 190, False), (-454, 0, 190, False), (480, 465, 270, False),
          (-380, 465, 270, False), (786, 615, 180, True), (786, -615, 180, True)]
SAMPLE = re.compile(r'W1_CLIENT x=([-\d.]+) y=([-\d.]+) z=([-\d.]+) floor=(\d+) '
                    r'surface=(\S+) base=(\S+) views=(\d+) clipped=(\d+)')


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def warnings(text):
    return {
        'ignored_corrections': len(re.findall('ignoring server correction', text, re.I)),
        'unresolved_bases': len(re.findall(r'could not resolve .*movement base|unresolved movement base', text, re.I)),
        'unsupported_mesh': len(re.findall(r'FNetGUIDCache::SupportsObject: .*StaticMeshComponent.*NOT Supported', text, re.I)),
        'unresolved_shop': len(re.findall(r'LogNet(?:PackageMap|PlayerMovement)?: (?:Warning|Error): .*PortoW1', text, re.I)),
        'movement_warnings': len(re.findall(r'LogNetPlayerMovement: (?:Warning|Error):', text)),
        'engine_errors': len(re.findall(r'Fatal error:|Assertion failed:|Ensure condition failed:', text)),
    }


def traversals(rows):
    """Require ordered, continuous movement on every guest lane, excluding relocations."""
    cursor = 0
    result = []
    for leg in range(36):
        fixed, middle, half, across = ROUTES[leg % 9]
        sign = 1 if leg // 9 % 2 else -1
        length = half * 2
        points = []
        while cursor < len(rows):
            x, y, _, _, surface, base, views, _ = rows[cursor]
            cursor += 1
            u, v = (float(y), float(x)) if across else (float(x), float(y))
            distance = (v - middle) * sign + half
            if not points and (abs(u - fixed) > 14 or abs(distance) > 45):
                continue
            require(abs(u - fixed) <= 14, f'Guest left lane {leg} at sample {cursor}')
            if points:
                step = distance - points[-1][0]
                require(-12 <= step < 180, f'Guest discontinuity {step:.1f} cm on leg {leg}')
            points.append((distance, int(views), surface, base))
            if distance >= length - 35:
                break
        moving = [p for p in points if p[1] == 4]
        require(len(moving) >= 3 and points[-1][0] >= length - 35 and
                any(.30 * length <= p[0] <= .70 * length for p in moving),
                f'Incomplete guest leg {leg} at sample {cursor}')
        result.append(dict(leg=leg, speed=250 if leg<18 else 600, direction=sign,
                           observed_cm=round(points[-1][0]-points[0][0], 1),
                           samples=len(points), moving=len(moving), views=4*len(moving),
                           sill_hits=sum(p[2]=='PortoW1Sill' for p in points)))
    return result


def validate(host, guest):
    issues = {name: warnings(text) for name, text in [('host', host), ('guest', guest)]}
    require(not any(sum(values.values()) for values in issues.values()), issues)
    paths = []
    for text in (host, guest):
        require('Build Configuration: Development' in text and 'Engine Version: 5.9.0-' in text,
                'Unexpected engine or configuration')
        require('-nullrhi' in text.lower() and '-PryorsW1Check' in text, 'Missing headless W1 flags')
        require(len(re.findall(r'W1 PortoGaia lot=210 removed=(?:51|0) stock=304', text)) == 1, 'Installation count')
        bases = re.findall(r'W1_BASE stable=1 floor=(\S+) sill=(\S+)', text)
        require(len(bases)==1 and '.PortoW1Hall.' in bases[0][0] and
                bases[0][1].endswith('.PortoW1Hall.PortoW1Sill'), 'Missing stable W1 bases')
        paths.append(bases[0])
    require(paths[0] == paths[1], 'Different floor or threshold identity across peers')
    require(re.findall(r'Join succeeded: (\S+)', host)==['W1Guest'] and
            'Welcomed by server (Level: /Game/Pryors/Maps/PortoGaia' in guest,
            'Expected exactly one W1Guest joining PortoGaia')
    legs = re.findall(r'W1_TEST leg=(\d+) speed=(\d+) failures=(\d+)', host)
    require(legs == [(str(i), '250' if i < 18 else '600', '0') for i in range(36)], 'Failed server leg')
    server = re.findall(r'W1_RESULT frames=(\d+) views=(\d+) failures=0\b', host)
    require(len(server)==1 and int(server[0][1])==8*int(server[0][0])>0, 'Missing server camera evidence')
    rows = SAMPLE.findall(guest)
    require(rows and len(rows)==guest.count('W1_CLIENT '), 'Missing or malformed autonomous proxy observations')
    for i, row in enumerate(rows):
        require(row[3]=='1' and row[6] in ('0','4') and row[7]=='0', f'Bad floor or camera at guest sample {i}: {row}')
        if row[6]=='4':
            require(row[5]!='None' and row[5]==row[4], f'Guest movement base differs from floor at sample {i}: {row}')
    routes = traversals(rows)
    floor = paths[0][0].split('.')[-1]
    bases = Counter(row[5] for row in rows)
    require(bases[floor] and bases['PortoW1Sill'], f'Guest did not use both movement bases: {bases}')
    require(all(r['sill_hits']>0 for r in routes[::9]), 'Missing sill contact on a guest entrance or exit')
    return dict(result='PASS W1', warnings=issues, base_paths=paths[0], server_legs=len(legs),
                server_frames=int(server[0][0]), server_views=int(server[0][1]), guest_floor_samples=len(rows),
                guest_views=sum(int(row[6]) for row in rows), guest_bases=bases, guest_legs=routes,
                scope='Two loopback peers. Server-assisted starts and movement. Guest observations only. NullRHI.')


def main():
    require(os.getenv('PRYORS_IN_QUEUE'), 'Reserve two Unreal slots with Tools/RunTest.py')
    require(MODULE.stat().st_mtime_ns > max(p.stat().st_mtime_ns for p in FILES if p.suffix in ('.h','.cpp','.inl')),
            'Coordinated Development build required')
    OUTPUT.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='network-', dir=OUTPUT))
    print(run, flush=True)
    module = digest(MODULE)
    (run/'module.sha256').write_text(module)
    files = {str(p.relative_to(ROOT)): digest(p) for p in FILES}
    peers = []

    def launch(role, url, *args):
        require(digest(MODULE)==module, 'Module changed before launch')
        peers.append(subprocess.Popen([EXE, PROJECT, url, '-game', '-NullRHI', '-RenderOffscreen',
            '-NoSound', '-NoLiveCoding', '-NoSteam', '-unattended', '-nop4', '-nosplash', '-NoAnalytics',
            '-NoMCP', '-NoSaveOnExit', '-forceflush', '-PryorsW1Check', '-NoCrashDialog',
            '-LogCmds=LogNetPlayerMovement Verbose',
            f'-abslog={run}/{role}.log', f'-UserDir={run}/{role}', *args], cwd=ROOT,
            creationflags=subprocess.CREATE_NO_WINDOW))

    def wait(role, marker, seconds):
        log = run / f'{role}.log'
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline and all(p.poll() is None for p in peers):
            if log.exists():
                text = log.read_text(encoding='utf8', errors='replace')
                if role=='host':
                    require(not re.search(r'Join succeeded: (?!W1Guest\b)',text), 'An unexpected guest joined W1')
                if marker in text:
                    print(role, marker, flush=True)
                    return text
            time.sleep(1)
        raise RuntimeError(f'{role} missing {marker} in {run}')

    try:
        # A fixed port may belong to a different queued pair. Use the actual UE binding.
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.bind(('127.0.0.1', 0))
            requested = probe.getsockname()[1]
        launch('host','/Game/Pryors/Maps/PortoGaia?listen?PryorsName=W1Host',f'-port={requested}','-MULTIHOME=127.0.0.1')
        host = wait('host', 'W1_BASE stable=', 300)
        bindings = re.findall(r'GameNetDriver .*IpNetDriver listening on port (\d+)', host)
        require(len(bindings)==1, 'Expected one level listener in the W1 log')
        port = int(bindings[0])
        print('W1 bound port',port,flush=True)
        launch('guest',f'127.0.0.1:{port}?PryorsName=W1Guest')
        wait('guest', 'W1_BASE stable=', 300)
        wait('host', 'W1_RESULT frames=', 600)
        time.sleep(1)
    finally:
        for peer in reversed(peers):
            if peer.poll() is None:
                peer.terminate()
            peer.wait()
    logs = [run/'host.log', run/'guest.log']
    report = validate(*(p.read_text(encoding='utf8', errors='replace') for p in logs))
    require(all(digest(ROOT/name)==value for name,value in files.items()), 'W1 source or map changed during the test')
    require(digest(MODULE)==module, 'Development module changed during the network test')
    report.update(module=module, port=port, files=files, logs={p.name:digest(p) for p in logs},
                  module_at_finish=digest(MODULE), runner=digest(Path(__file__)))
    (run/'result.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['result'], 'guest legs', len(report['guest_legs']), 'floor',report['guest_floor_samples'],
          'views',report['guest_views'], 'warnings',report['warnings'],flush=True)


if __name__ == '__main__':
    main()

"""Run once via python -B Tools/RunTest.py -n 2 -- python -B Tests/porto_c2_network.py."""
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

assert os.getenv('PRYORS_IN_QUEUE')
root = Path(__file__).resolve().parents[1]
project = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else root / 'Pryors.uproject'
output = root / 'output/porto-C2-integration'
output.mkdir(parents=True, exist_ok=True)
run = Path(tempfile.mkdtemp(prefix='network-', dir=output))
print(run, flush=True)
engine = Path(os.environ.get('UE_ROOT') or 'E:/EpicGames/UE_5.9')
exe = engine / 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
module = project.parent / 'Binaries/Win64/UnrealEditor-Pryors.dll'
assert module.stat().st_mtime > (project.parent / 'Source/Pryors/Tests/PryorsPortoC2Test.cpp').stat().st_mtime
plan = json.loads((root / 'Assets/Maps/PortoGaia/River/installations.json').read_text())
assert 'C2' in plan['cuts'] and 'porto_c2' in plan['placement'] and plan['tags']['PortoC2'] == 8
assets = [module, root / 'Content/Pryors/Maps/PortoGaia.umap',
          root / 'Content/Pryors/Art/PortoGaia/River/SM_RiverGround0.uasset']
assets.extend(sorted((root / 'Content/Pryors/Environments/PortoC2').glob('SM_*.uasset')))
assert len(assets) == 5
hashes = {item.name: hashlib.sha256(item.read_bytes()).hexdigest() for item in assets}
(run / 'hashes.json').write_text(json.dumps(hashes, indent=2))
(run / 'module.sha256').write_text(hashes[module.name])
processes = []


def start(role, url, *extra):
    args = [exe, project, url, '-game', '-NullRHI', '-unattended', '-nosplash', '-nop4',
            '-NoSound', '-NoLiveCoding', '-NoSteam', '-NoAnalytics', '-NoMCP', '-NoSaveOnExit',
            '-NoSaveConfig', '-NoAssetRegistryCacheWrite', '-multiprocess', '-forceflush',
            '-ExecCmds=t.MaxFPS 60', f'-abslog={run}/{role}.log', f'-UserDir={run}/{role}', *extra]
    processes.append(launch_game(args, allow_copy=True, cwd=project.parent, creationflags=subprocess.CREATE_NO_WINDOW,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT))


def read(role):
    log = run / (role + '.log')
    return log.read_text('utf8', errors='replace') if log.exists() else ''


def wait(pattern, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        data = read('host')
        match = re.search(pattern, data)
        if match:
            return match
        if 'C2 missing saved cafe' in data or any(p.poll() is not None for p in processes):
            break
        time.sleep(2)
    raise RuntimeError(f'Missing {pattern} in {run}')


try:
    start('host', '/Game/Pryors/Maps/PortoGaia?listen?PryorsName=C2Host',
          '-port=19542', '-MULTIHOME=127.0.0.1', '-PryorsC2Check')
    print(wait(r'C2 loaded tagged=8', 300).group(), flush=True)
    start('guest', '127.0.0.1:19542?PryorsName=C2Guest', '-PryorsC2Check')
    result = wait(r'C2_RESULT frames=(\d+) views=(\d+) failures=(\d+)', 600)
    print(result.group(), flush=True)
    host, guest = read('host'), read('guest')
    frames, views, failures = map(int, result.groups())
    assert 'Join succeeded: C2Guest' in host and '/Game/Pryors/Maps/PortoGaia' in guest
    assert 'could not resolve the new relative movement base actor' not in guest
    assert 'C2 loaded tagged=8' in guest
    observations = re.findall(r'C2_CLIENT x=(-?[0-9.]+) y=(-?[0-9.]+) floor=(\d+) views=(\d+) errors=(\d+)',guest)
    sample = [(float(x), float(y)) for x,y,*_ in observations]
    invalid = [row for row in observations if row[2:] != ('1','4','0')]
    assert observations and not invalid, ('Client floor or view failed',invalid[:5])
    door = [y for x,y in sample if abs(x)<125 and y<300]
    assert door and min(door)<-1000 and max(door)>100, 'Guest did not cross the entrance'
    for direction in (-1, 1):
        assert any((a+900)*direction <= 0 < (b+900)*direction and abs(a-b)<180
                   for a,b in zip(door,door[1:])), ('Missing client threshold crossing',direction)
    assert any(abs(x)<1250 and y>950 for x,y in sample), 'Missing rear traversal on guest'
    print('C2 client floor samples',len(sample),'views',4*len(sample),'door range',min(door),max(door),flush=True)
    gaps = [float(x) for x in re.findall(r'C2_PAIR leg=\d+ closest_cm=([0-9.]+)', host)]
    speeds = re.findall(r'C2_TEST leg=\d+ speed=(\d+)', host)
    assert speeds == ['250'] * 6 + ['600'] * 6 and len(gaps) == 12
    assert frames > 0 and views == 8 * frames and failures == 0
    assert hashes == {item.name: hashlib.sha256(item.read_bytes()).hexdigest() for item in assets}, 'Build or map changed'
    print(f'C2 NETWORK PASS players=2 legs=12 closest_cm={min(gaps)} views={views}', flush=True)
finally:
    for process in processes:
        if process.poll() is None:
            process.terminate()
        process.wait()

"""Queue with python Tools/RunTest.py -n 1 -- Tests/arrabida_crossing.py."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from pryors_editor import ROOT, run_game

assert os.getenv('PRYORS_IN_QUEUE')
output = Path(tempfile.mkdtemp(prefix='porto19-drive-', dir=ROOT/'output'))
print(output, flush=True)
engine = Path(os.getenv('UE_ROOT', 'E:/EpicGames/UE_5.9'))
exe = engine/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
base = '/Game/Pryors/Maps/PortoGaia'
trial = '/Game/Developers/Porto19Road/PortoGaia'


def run(name, level, flags):
    log = output/(name+'.log')
    args = [str(exe), str(ROOT/'Pryors.uproject'), level, *flags, '-NullRHI',
            '-unattended', '-nosplash', '-nop4', '-NoSound', '-NoLiveCoding', '-NoAnalytics',
            '-NoSteam', '-NoMCP', '-NoCrashDialog', '-NoSaveConfig', '-NoAssetRegistryCacheWrite',
            '-multiprocess', '-forcelogflush', f'-abslog={log}', f'-UserDir={output/name}']
    run_game(args, cwd=ROOT, timeout=900, check=True, creationflags=subprocess.CREATE_NO_WINDOW,
             stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    return log.read_text(errors='replace')


def smooth(t):
    t = min(1., max(0., t))
    return t*t*(3-2*t)


def route(direction):
    for i in range(84):
        y = (-402 + i*834/83) if direction == 1 else (432 - i*834/83)
        station = abs(y)-171.42
        x = -480 - 5.8*smooth(station/158.58) - direction*3.75
        end, height, road = (386,34.37,36.39) if y < 0 else (416,37.75,39.62)
        z = 45 + (height-45)*smooth(station/(end-171.42))
        z += max(0., abs(y)-end)*(road-height)/16
        yield f'X={100*x:.2f} Y={100*y:.2f} Z={100*z:.2f}'


if '--main' not in sys.argv and '--drive-only' not in sys.argv:
    script = ROOT/'Tools/porto_19_links.py'
    stage = run('stage', '/Engine/Maps/Entry', [f'-ExecutePythonScript={script}'])
    assert 'ARRABIDA_LINKS PASS' in stage, output
    print('Stage PASS', flush=True)
if '--stage-only' not in sys.argv:
    failures = []
    for name, direction in [('Gaia', 1), ('Porto', -1)]:
        path = output/(name+'.txt')
        path.write_text('\n'.join(route(direction))+'\n')
        log = run(name, base if '--main' in sys.argv else trial, [
            '-game', '-UseFixedTimeStep', '-FPS=60', '-HeistPerf', '-HeistBaseline',
            f'-BayCrossing={path}', '-BayDrive'])
        progress = [line for line in log.splitlines() if 'BAY_CROSS ' in line]
        print(name, progress[-2:], flush=True)
        if 'BAY_CROSS PASS drive=1' not in log or len(progress) < 84:
            failures.append(name)
    assert not failures, failures

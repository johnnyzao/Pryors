"""Run through Tools/RunTest.py -n 2. Uses a disposable profile for each player."""
import argparse
from pathlib import Path
import subprocess
import time

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--project', type=Path, default=root / 'Pryors.uproject')
parser.add_argument('--engine', type=Path, default=Path('E:/EpicGames/UE_5.9'))
parser.add_argument('--port', type=int, default=18761)
parser.add_argument('--solo', action='store_true')
args = parser.parse_args()
out = root / 'output' / ('ffa-' + time.strftime('%Y%m%d-%H%M%S'))
out.mkdir()
print(out, flush=True)
exe = args.engine / 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
jobs = []


def start(role, place, *options):
    log = out / (role + '.log')
    cmd = [str(exe), str(args.project.resolve()), place, '-game', '-unattended',
           '-NoPryorsBooking', '-NullRHI', '-NoSound', '-NoLiveCoding', '-nosplash',
           '-nop4', '-NoSteam', '-NoAnalytics', '-NoCrashDialog', '-multiprocess',
           '-NoAssetRegistryCacheWrite', '-forcelogflush', '-ExecCmds=t.MaxFPS 35',
           f'-ModelContextProtocolPort={args.port+10+len(jobs)}', f'-abslog={log}',
           f'-UserDir={out/role}', *options]
    proc = subprocess.Popen(cmd, cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    jobs.append((proc, log))
    return log


def wait(log, token):
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        for proc, path in jobs:
            lines = path.read_text(errors='replace') if path.exists() else ''
            for line in lines.splitlines():
                if any(word in line for word in ('Fatal error:', 'Assertion failed:', 'Ensure condition failed')) or (
                        'PRYORS_FFA_TEST' in line and 'FAIL' in line):
                    raise RuntimeError(line)
            if proc.poll() is not None:
                raise RuntimeError(f'{path} exited {proc.returncode}')
            if path == log and token in lines:
                return lines
        time.sleep(1)
    raise TimeoutError(f'{log} missing {token}')


try:
    host = start('host', '/Game/Pryors/Maps/FFA?listen?Profile=1?Kit?PryorsName=HostFFA',
                 f'-port={args.port}', '-FFAProbe', *([] if args.solo else ['-FFAWithPeer']))
    if not args.solo:
        wait(host, 'PRYORS_ALPHA kit player=')
        guest = start('guest', f'127.0.0.1:{args.port}?PryorsName=GuestFFA')
        wait(guest, 'Welcomed by server')
    result = wait(host, 'PRYORS_FFA_TEST winner PASS')
    for line in result.splitlines():
        if 'PRYORS_FFA' in line:
            print(line)
    for check in ['yard', 'no_bypass', 'counter', 'walk', 'delay', 'repeat', 'vendor', 'drive', 'stock', 'sale', 'deposit', 'bag', 'outer_sale', 'fixtures', 'table_variety', 'single_reach', 'single_pickup', 'variety', 'locker_open', 'glass_open', 'table', 'split_payment', 'collect', 'cash_not_banked', 'winner']:
        assert f'PRYORS_FFA_TEST {check} PASS' in result, check
finally:
    for proc, _ in reversed(jobs):
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=30)

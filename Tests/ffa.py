"""Run through Tools/RunTest.py -n 2. Uses a disposable profile for each player."""
import argparse
from pathlib import Path
import subprocess
import time

from pryors_editor import launch_game

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
target = parser.add_mutually_exclusive_group()
target.add_argument('--project', type=Path, default=root / 'Pryors.uproject')
target.add_argument('--executable', type=Path, help='Packaged Pryors/Binaries/Win64/Pryors.exe')
parser.add_argument('--engine', type=Path, default=Path('E:/EpicGames/UE_5.9'))
parser.add_argument('--port', type=int, default=18761)
parser.add_argument('--room', action='store_true', help='Create and join using the F4 panel')
parser.add_argument('--solo', action='store_true')
parser.add_argument('--scores', action='store_true', help='Capture the safe and the guest scoreboard')
args = parser.parse_args()
if args.solo and args.scores:
    parser.error('--scores requires a guest')
out = root / 'output' / ('ffa-' + time.strftime('%Y%m%d-%H%M%S'))
out.mkdir()
print(out, flush=True)
exe = args.executable.resolve(strict=True) if args.executable else args.engine / 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
jobs = []


def start(role, place, *options):
    log = out / (role + '.log')
    render = ['-RenderOffscreen', '-windowed', '-ResX=1600', '-ResY=900',
              '-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384', f'-FFAShots={out}']
    scene = [place] if args.executable else [str(args.project.resolve()), place, '-game']
    cmd = [str(exe), *scene, '-unattended',
           '-NoPryorsBooking', *(render if args.scores else ['-NullRHI']), *(['-AudioMixer','-SellerAudioTest'] if args.scores else ['-NoSound']), '-NoLiveCoding', '-nosplash',
           '-nop4', '-NoSteam', '-NoAnalytics', '-NoCrashDialog', '-multiprocess',
           '-NoAssetRegistryCacheWrite', '-forcelogflush', '-ExecCmds=t.MaxFPS 35',
           f'-ModelContextProtocolPort={args.port+10+len(jobs)}', f'-abslog={log}',
           f'-UserDir={out/role}', *options]
    proc = launch_game(cmd, allow_copy=True, cwd=exe.parent if args.executable else root,
                       stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
    jobs.append((proc, log))
    return log


def wait(log, token):
    deadline = time.monotonic() + 360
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
    solo_map = '/Game/Pryors/Maps/FFA?Profile=1?Kit'
    host = start('host', solo_map if args.room else '/Game/Pryors/Maps/FFA?listen?Profile=1?Kit?PryorsName=HostFFA',
                 *(['-FFARoomProbe'] if args.room else []),
                 f'-port={args.port}', '-FFAProbe', '-FFAExitProbe', *([] if args.solo else ['-FFAWithPeer']))
    if args.room:
        wait(host, 'PRYORS_FFA_TEST room_connect PASS')
        wait(host, f'IpNetDriver listening on port {args.port}')
    if not args.solo:
        wait(host, 'PRYORS_ALPHA kit player=')
        guest = start('guest', solo_map if args.room else f'127.0.0.1:{args.port}?PryorsName=GuestFFA',
                      *(['-FFAProbe', '-FFARoomProbe', f'-FFAGuestPort={args.port}'] if args.room else []),
                      *(['-FFAScores'] if args.scores else []))
        if args.room:
            wait(guest, 'PRYORS_FFA_TEST room_invalid PASS')
            wait(guest, 'PRYORS_FFA_TEST room_connect PASS')
        wait(guest, 'Welcomed by server')
    result = wait(host, 'PRYORS_FFA_TEST rematch PASS')
    for log in ([host] if args.solo else [host, guest]):
        wait(log, 'Bringing World /Game/Pryors/Maps/Menu')
    for line in result.splitlines():
        if 'PRYORS_FFA' in line:
            print(line)
    for check in ['yard', 'no_bypass', 'counter', 'walk', 'delay', 'repeat', 'vendor', 'drive', 'stock', 'shelf_value', 'sale', 'deposit', 'second_sale', 'two_runs', 'bag', 'outer_sale', 'fixtures', 'table_variety', 'single_reach', 'single_pickup', 'variety', 'locker_open', 'glass_open', 'table', 'split_payment', 'collect', 'cash_not_banked', 'winner']:
        assert f'PRYORS_FFA_TEST {check} PASS' in result, check
    if args.scores:
        for check in ['safe_open', 'one_stack', 'safe_card_drag_split', *(f'safe_input_{i}' for i in range(8))]:
            assert f'PRYORS_FFA_TEST {check} PASS' in result, check
        for line in wait(guest, 'FFA_SCORES PASS').splitlines():
            if 'FFA_SCORES' in line:
                print(line)
        for name in ('safe', 'scores', 'released', 'map', 'winner', 'guest-result'):
            assert (out / f'{name}.png').stat().st_size > 0, name
finally:
    for proc, _ in reversed(jobs):
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=30)

"""Run via python Tools/RunTest.py -n 1 -- Tests/commerce.py [--render]."""
from pathlib import Path
from pryors_editor import run_game
import argparse, os, subprocess, sys, uuid, winreg

if os.environ.get('PRYORS_IN_QUEUE') != '1':
    sys.exit('Use python Tools/RunTest.py -n 1 -- Tests/commerce.py')
parser = argparse.ArgumentParser()
parser.add_argument('--render', action='store_true')
parser.add_argument('--bundle', action='store_true')
parser.add_argument('--local-bundle', action='store_true',
                    help='Check all finishes in standalone editor play with a fresh, unowned profile')
parser.add_argument('--size', default='1366x768')
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
out = root / 'output' / ('commerce-' + uuid.uuid4().hex[:12])
out.mkdir(parents=True)
print(out, flush=True)
engine = os.environ.get('UE_ROOT')
if not engine:
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\EpicGames\Unreal Engine\5.9') as k:
        engine = winreg.QueryValueEx(k, 'InstalledDirectory')[0]
log = out / 'commerce.log'
cmd = [str(Path(engine) / 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'), str(root/'Pryors.uproject'),
       '/Game/Pryors/Maps/Menu', '-game', '-unattended', '-nosplash', '-nop4', '-NoSound', '-NoLiveCoding',
       '-NoAnalytics', '-NoSteam', '-Multiprocess', f'-abslog={log}', f'-UserDir={out/"user"}',
       f'-SCProfile={out/"Wallet"}']
if sum((args.bundle, args.local_bundle, args.render)) > 1:
    parser.error('Select only one render or bundle check')
if args.bundle:
    cmd.append('-PryorsGalleryFixture')
if args.render:
    w, h = map(int,args.size.split('x'))
    cmd += ['-TideProbe','-RenderOffscreen','-windowed',f'-ResX={w}',f'-ResY={h}',
            '-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384', '-ExecCmds=t.MaxFPS 30']
else:
    cmd += ['-NullRHI', '-ExecCmds=Automation RunTests Pryors.Commerce', '-TestExit=Automation Test Queue Empty']
with (out/'console.log').open('wb') as stream:
    run = run_game(cmd, cwd=root, stdout=stream, stderr=subprocess.STDOUT, timeout=360)
lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
for line in lines:
    if any(t in line for t in ('SC_PROBE', 'Test Completed.', 'Fatal error:', 'Ensure condition failed', 'LogAutomationController: Error')):
        print(line)
if run.returncode or any(t in line for line in lines for t in ('SC_PROBE FAIL', 'Fatal error:', 'Ensure condition failed', 'LogAutomationController: Error','Result={Fail}')):
    sys.exit('Failed, inspect ' + str(log))
if args.render:
    expected = ['menu','case','store','confirm','receipt','inspect','collection','admin','trial']
    if not any('SC_TRIAL id=1 ' in line for line in lines):
        sys.exit('Missing weapon trial')
    if not any('SC_PROBE DONE balance=9998800' in l for l in lines) or not all((out/(x+'.png')).exists() for x in expected):
        sys.exit('Incomplete SC probe')
else:
    for case in ('Flow', 'Persistence', 'Outfits', 'PryorsBundle'):
        if not any('Result={Success}' in l and 'Pryors.Commerce.'+case in l for l in lines):
            sys.exit('Test did not pass: ' + case)
if args.bundle or args.local_bundle:
    log = out / 'gallery.log'
    cmd = cmd[:3] + ['-game', '-unattended', '-nosplash', '-nop4', '-NoSound', '-NoLiveCoding',
        '-NoAnalytics', '-NoSteam', '-Multiprocess', '-NoCrashDialog', '-forcelogflush',
        '-GalleryTest', '-PryorsBundleTest', '-RenderOffscreen', '-windowed', '-ResX=1366', '-ResY=768',
        # Allow 30 streaming frames per second of gallery time even on a busy GPU.
        '-UseFixedTimeStep', '-FPS=30',
        '-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384', '-ExecCmds=t.MaxFPS 30',
        f'-abslog={log}', f'-UserDir={out/"gallery-user"}', f'-PryorsBayProbe={out/"gallery.cmd"}',
        f'-GalleryShots={out}', '-ModelContextProtocolPort=18379']
    if args.local_bundle:
        marker = out / 'gallery-user/Saved/Development/PryorsFinishes.enabled'
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.touch()
    else:
        cmd.append(f'-SCProfile={out/"Wallet-Bundle"}')
    with (out/'gallery-console.log').open('wb') as stream:
        run = run_game(cmd, cwd=root, stdout=stream, stderr=subprocess.STDOUT, timeout=360)
    lines = log.read_text(encoding='utf-8', errors='replace').splitlines()
    for line in lines:
        if 'GALLERY_TEST' in line or 'PRYORS_TEST' in line:
            print(line)
    if (run.returncode or not any('GALLERY_TEST PASS' in line for line in lines)
            or sum('PRYORS_TEST weapon=' in line for line in lines) != 13
            or sum('PRYORS_TEST car=' in line for line in lines) != 2
            or len(list(out.glob('weapon-*.png'))) != 13
            or not all((out/name).is_file() for name in ('mulligan.png', 'sturm.png'))
            or any(t in line for line in lines for t in ('Fatal error:', 'Ensure condition failed'))):
        sys.exit('Incomplete PRYORS Collection test, inspect ' + str(log))
print('PASS')

"""Development game captures on the isolated coast. Run via Tools/RunTest.py -n 1."""
import math
import os
from pathlib import Path
import subprocess
import sys
import time

from pryors_editor import launch_game, run_game


root = Path(__file__).resolve().parents[1]
engine = Path(os.environ.get('UE_ROOT', 'E:/EpicGames/UE_5.9'))
exe = engine/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
angle = -450/700
level = 'Porto25/PortoGaia'


def capture(name, radial, lateral, height, pitch, offset):
    dest = root/'output/porto25'/f'{name}-{time.time_ns()}'
    dest.mkdir(parents=True)
    log = dest/'game.log'
    probe = dest/'input.cmd'
    frame = dest/'input.cmd.png'
    c, s = math.cos(angle), math.sin(angle)
    x, y = 100*(radial*c-lateral*s), 100*(radial*s+lateral*c)
    pos = f'{x:.2f} {y:.2f} {height*100:.1f} {pitch} {math.degrees(angle)+offset:.3f} 0'
    args = [str(exe), str(root/'Pryors.uproject'), '/Game/Pryors/Maps/'+level,
            '-game','-RenderOffscreen','-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384',
            '-ResX=1600','-ResY=900','-unattended','-nosplash','-nop4','-NoSound',
            '-NoLiveCoding','-NoAnalytics','-NoSteam','-ModelContextProtocolPort=19825','-NoCrashDialog',
            '-NoSaveConfig','-multiprocess','-forcelogflush','-abslog='+str(log),
            '-UserDir='+str(dest/'user'),'-PryorsBayProbe='+str(probe),
            '-ExecCmds=t.MaxFPS 60,BugItGo '+pos+',stat unit,stat RHI']
    print(dest, pos, flush=True)
    with launch_game(args, cwd=root, creationflags=subprocess.CREATE_NO_WINDOW,
                     stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT) as proc:
        def wait(predicate, seconds):
            end = time.monotonic()+seconds
            while not predicate():
                if proc.poll() is not None or time.monotonic()>end:
                    raise RuntimeError(f'Check {log}')
                time.sleep(.5)
        try:
            wait(lambda: log.exists() and 'Bringing World' in log.read_text(errors='ignore'),300)
            time.sleep(12)
            for i,verb in enumerate(['shot','shotui']):
                probe.write_text(verb+' '+name)
                wait(lambda: frame.exists() and frame.stat().st_size>10000,90)
                time.sleep(1)
                frame.rename(dest/(name+('-stats' if i else '')+'.png'))
            probe.write_text('quit now')
            assert proc.wait(timeout=90)==0
        finally:
            if proc.poll() is None:
                proc.terminate()
    errors = [line for line in log.read_text(errors='ignore').splitlines() if any(
        k in line for k in ('Failed to compile Material','Default Material will be used','missing usage flag'))]
    print('Material warnings',errors[:6],flush=True)


def stage():
    folder = root/'output/porto25'/f'build-{time.time_ns()}'
    folder.mkdir(parents=True)
    log = folder/'editor.log'
    print(log,flush=True)
    args = [str(exe), str(root/'Pryors.uproject'), '-ExecutePythonScript='+str(root/'Tools/porto25.py'),
            '-NullRHI','-unattended','-nosplash','-nop4','-NoSound','-NoLiveCoding','-NoAnalytics',
            '-NoSteam','-ModelContextProtocolPort=19825','-multiprocess','-NoSaveConfig','-NoAssetRegistryCacheWrite',
            '-NoCrashDialog','-abslog='+str(log),'-forcelogflush']
    run_game(args,cwd=root,env={**os.environ,'PORTO25_MODE':'stage'},
                   creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.DEVNULL,
                   stderr=subprocess.STDOUT,timeout=600)
    body = log.read_text(errors='ignore')
    assert 'PORTO25 LOD' in body and 'PORTO25 survey 864' in body, log
    assert 'PORTO25 routes and barriers PASS' in body, log


if __name__=='__main__':
    assert os.environ.get('PRYORS_IN_QUEUE')
    if not (root/'Content/Pryors/Maps/Porto25/PortoGaia.umap').exists() or '--stage' in sys.argv:
        stage()
        if '--stage' in sys.argv:
            sys.argv.remove('--stage')
    assert (root/'Content/Pryors/Maps/Porto25/PortoGaia.umap').exists()
    views = {'near': (846,-.7,3.35,15,2), 'far': (784,-.7,2.95,4,0),
             'side': (781,-37,6,3,33)}
    for key in sys.argv[1:] or ['near','far']:
        capture(key,*views[key])

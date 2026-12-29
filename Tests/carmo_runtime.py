"""Capture the Porto 13 trial with the shared Development game harness."""
import os
from pathlib import Path
import subprocess
import sys
import csv
import statistics
import tempfile
import time
from pryors_editor import launch_game

VIEWS = {
    'portal': '-33380 -59390 4675 15 -25 0',
    'street': '-34800 -57700 4760 19 -35 0',
    'far': '-36000 -56700 5300 5 -31 0',
    'wide': '-36000 -56700 5300 5 -45 0',
    'wall': '-31400 -57550 4680 16 -89 0',
}

def capture(view, level):
    root = Path(__file__).resolve().parents[1]
    folder = Path(tempfile.mkdtemp(prefix='carmo13-'+view+'-', dir=root/'output'))
    print(folder, flush=True)
    log = folder/'game.log'
    probe = folder/'view.cmd'
    frame = folder/'view.cmd.png'
    exe = Path(os.getenv('UE_ROOT','E:/EpicGames/UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
    args = [str(exe), str(root/'Pryors.uproject'), '/Game/Pryors/Maps/'+level,
            '-game','-RenderOffscreen','-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384',
            '-ResX=1600','-ResY=900','-unattended','-nosplash','-nop4','-NoSound',
            '-NoLiveCoding','-NoAnalytics','-NoSteam','-NoMCP','-NoCrashDialog',
            '-NoSaveConfig','-multiprocess','-forcelogflush',f'-abslog={log}',
            f'-UserDir={folder}/profile',f'-PryorsBayProbe={probe}','-csvCaptureFrames=240',
            '-ExecCmds=BugItGo '+VIEWS[view]+',t.MaxFPS 60']
    with launch_game(args,cwd=root,creationflags=subprocess.CREATE_NO_WINDOW,
                     stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT) as proc:
        try:
            deadline = time.monotonic()+420
            def wait(predicate):
                while not predicate():
                    if proc.poll() is not None or time.monotonic()>deadline:
                        raise RuntimeError(log)
                    time.sleep(.5)
            started = time.monotonic()
            wait(lambda: log.exists() and ('CSV finalize time' in log.read_text(errors='ignore')
                                          or time.monotonic()-started>100))
            time.sleep(5)
            probe.write_text('shot settled')
            wait(lambda: frame.exists() and frame.stat().st_size>1000)
            time.sleep(1)
            frame.rename(folder/(view+'.png'))
            probe.write_text('quit now')
            assert proc.wait(timeout=120)==0
        finally:
            if proc.poll() is None:
                proc.terminate()
    csv.field_size_limit(4000000)
    report = next(folder.rglob('*.csv'), None)
    if report is None:
        print('Missing CSV',log,flush=True)
        return
    with report.open(encoding='utf-8-sig') as src:
        rows = list(csv.reader(src))
    header = rows[-2] if 'FrameTime' in rows[-2] else rows[0]
    for key in ('FrameTime','GameThreadTime','RenderThreadTime','GPUTime','RHI/DrawCalls'):
        if key in header:
            print(key,statistics.median(float(r[header.index(key)]) for r in rows[121:241]),flush=True)


def stage():
    """Run the full editor headlessly so static mesh subsystems are available."""
    root = Path(__file__).resolve().parents[1]
    folder = Path(tempfile.mkdtemp(prefix='carmo13-stage-',dir=root/'output'))
    print(folder,flush=True)
    exe = Path(os.getenv('UE_ROOT','E:/EpicGames/UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
    args = [str(exe),str(root/'Pryors.uproject'),f'-ExecutePythonScript={root}/Tools/porto13.py',
            '-NullRHI','-unattended','-nosplash','-nop4','-NoSound','-NoLiveCoding',
            '-NoAnalytics','-NoMCP','-multiprocess','-NoSaveConfig']
    for mode in ('refresh','verify'):
        log = folder/(mode+'.log')
        subprocess.run([*args,f'-abslog={log}'],cwd=root,env={**os.environ,'CARMO_STAGE':mode},
                       timeout=600,check=True,creationflags=subprocess.CREATE_NO_WINDOW,
                       stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
        assert 'CARMO routes steps barriers PASS' in log.read_text(errors='ignore'), log


if __name__ == '__main__':
    if not os.getenv('PRYORS_IN_QUEUE'):
        raise SystemExit('Use Tools/RunTest.py -n 1')
    level = os.getenv('CARMO_LEVEL','Porto13/PortoGaia')
    if level=='Porto13/PortoGaia' and (os.getenv('CARMO_REFRESH') or not (Path(__file__).resolve().parents[1]/'Content/Pryors/Maps'/(level+'.umap')).is_file()):
        bulk = [sys.executable,'Tools/Bulk.py']
        subprocess.run([*bulk,'edit','Porto 13 isolated native refresh'],check=True)
        try:
            stage()
        finally:
            subprocess.run([*bulk,'leave'],check=True)
    for view in sys.argv[1:] or VIEWS:
        capture(view, level)

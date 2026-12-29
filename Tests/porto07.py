"""Use Tools/RunTest.py -n 1 -- Tests/porto07.py review RUN_NAME."""
import csv
import math
import os
from pathlib import Path
import subprocess
import sys

from pryors_editor import ROOT, run_game


def run(mode, folder):
    folder.mkdir(parents=True, exist_ok=False)
    log = folder/'native.log'
    engine = Path(os.environ.get('UE_ROOT', 'E:/EpicGames/UE_5.9'))
    args = [str(engine/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'), str(ROOT/'Pryors.uproject')]
    editor = mode in ('import', 'verify')
    if editor:
        args += ['/Engine/Maps/Entry', f'-ExecutePythonScript={ROOT}/Tools/porto07.py', '-NullRHI']
    else:
        # A tracking shot on the outer side of the uphill lane and a fixed view from the river.
        camera = {
            'near': ((475,-370,-120),(0,0,-203),'follow index=3'),
            'far': ((-30000,11200,8600),(-33500,24700,3700),'fixed index=5'),
            'quay': ((-51250,16450,580),(-52800,17100,925),'fixed index=0'),
            'high': ((-14800,29900,5350),(-12400,32600,4220),'fixed index=9'),
        }[mode]
        lines = [f'X={x} Y={y} Z={z}' for x,y,z in camera[:2]]
        (folder/'camera.txt').write_text('\n'.join(lines+[camera[2]+' frames=180'])+'\n')
        level = os.environ.get('PORTO07_LEVEL','PortoCombined/PortoGaia')
        assert level in ('PortoCombined/PortoGaia','Porto01/PortoGaia','PortoGaia')
        assert (ROOT/'Content/Pryors/Maps'/f'{level}.umap').is_file(),level
        args += ['/Game/Pryors/Maps/'+level,'-game','-GaiaCableTest','-RenderOffscreen',
                 '-ResX=1600','-ResY=900','-UseFixedTimeStep','-FPS=30',
                 '-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384',
                 f'-GaiaFilmDir={folder}','-ExecCmds=Pryors.GaiaFilm']
    args += ['-unattended','-nosplash','-nop4','-NoSound','-NoLiveCoding','-NoAnalytics',
             '-NoSteam','-NoMCP','-NoCrashDialog','-NoSaveConfig','-multiprocess','-forcelogflush',
             f'-abslog={log}', f'-UserDir={folder}/profile']
    run_game(args, cwd=ROOT, timeout=600, check=True, creationflags=subprocess.CREATE_NO_WINDOW,
             stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT, env={**os.environ,'PORTO07_MODE':mode})
    report = log.read_text(errors='replace')
    if editor:
        assert f'PORTO07 {mode} PASS' in report, log
        return
    assert 'GAIA_FILM PASS' in report and 'PRYORS_GAIA_LINE cars=20 stations=2' in report, log
    supports = [line for line in report.splitlines() if 'PRYORS_GAIA_SUPPORT index=' in line]
    assert len(supports)==3 and all('hit=1' in line for line in supports), supports
    assert 'PRYORS_GAIA_CLEARANCE blocked=0' in report and 'PRYORS_GAIA_OBSTACLE' not in report, log
    assert not any('Porto07' in line and ('Failed to compile' in line or 'missing usage flag' in line
                   or 'Default Material will be used' in line) for line in report.splitlines()), log
    rows = [list(map(float,row)) for row in csv.reader((folder/'motion.csv').read_text().splitlines())]
    assert len(rows)==180 and all((folder/f'{i:04d}.png').stat().st_size>10000 for i in range(180))
    for a,b in zip(rows,rows[1:]):
        assert abs(b[1]-a[1]-1/30)<.001 and 0.1<math.dist(a[2:],b[2:])<8, (a,b)
    from imageio_ffmpeg import get_ffmpeg_exe
    subprocess.run([get_ffmpeg_exe(),'-loglevel','error','-framerate','30','-i',str(folder/'%04d.png'),
                    '-c:v','libx264','-threads','3','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',
                    str(folder.parent/(mode+'.mp4'))],check=True)


if __name__=='__main__':
    if not os.environ.get('PRYORS_IN_QUEUE'):
        raise SystemExit('Use Tools/RunTest.py -n 1')
    action,label=sys.argv[1:]
    assert label.replace('-','').isalnum()
    suites={'review':('import','verify','near','far','quay','high'),
            'assets':('import','verify'), 'film':('near','far','quay','high')}
    for mode in suites.get(action,(action,)):
        run(mode, ROOT/'output'/'porto07'/label/mode)

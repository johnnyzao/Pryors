"""Run three matched native views via Tools/RunTest.py -n 1."""
import csv
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
from pryors_editor import ROOT, run_game

if not os.environ.get('PRYORS_IN_QUEUE'):
    raise SystemExit('Use Tools/RunTest.py -n 1')
engine = Path(os.environ.get('UE_ROOT', 'E:/EpicGames/UE_5.9'))
exe = engine / 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
levels = {'base': 'PortoGaia', 'high': 'Porto20High/PortoGaia', 'low': 'Porto20Low/PortoGaia'}


def check(name):
    level = levels[name]
    folder = Path(tempfile.mkdtemp(prefix='infante20-'+name+'-', dir=ROOT/'output'))
    print(folder, flush=True)
    shots = folder/'shots'
    shots.mkdir()
    if name != 'base':
        script = ROOT/'Tests'/('infante_low.py' if name == 'low' else 'porto_20_infante.py')
        log = folder/'stage.log'
        stage = [str(exe), str(ROOT/'Pryors.uproject'), '/Engine/Maps/Entry',
                 f'-ExecutePythonScript={script}', '-NullRHI', '-unattended', '-nosplash',
                 '-nop4', '-NoSound', '-NoLiveCoding', '-NoAnalytics', '-NoSteam', '-NoMCP',
                 '-NoSaveConfig', '-multiprocess', '-forcelogflush', f'-abslog={log}',
                 f'-UserDir={folder}/stage']
        run_game(stage, cwd=ROOT, timeout=900, check=True, creationflags=subprocess.CREATE_NO_WINDOW,
                 stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        if ('PORTO20 LOW PASS' if name == 'low' else 'PORTO20 PASS') not in log.read_text(errors='replace'):
            raise RuntimeError(log)
    eye = 4690 if name == 'high' else 700
    views = [(20700, 9450, 340), (40840, -11500, eye), (45000, 15500, 3750)]
    offsets = [(-920,450,195), (480,-610,170), (1700,1350,1045)]
    route = [f'X={x-dx} Y={y-dy} Z={z-dz}' for (x,y,z),(dx,dy,dz) in zip(views,offsets)]
    (folder/'route.txt').write_text('\n'.join(route)+'\n')
    args = [str(exe), str(ROOT/'Pryors.uproject'), '/Game/Pryors/Maps/'+level,
            '-game', '-RenderOffscreen', '-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384',
            '-ResX=1600', '-ResY=900', '-unattended', '-nosplash', '-nop4', '-NoSound',
            '-NoLiveCoding', '-NoAnalytics', '-NoSteam', '-NoMCP', '-NoCrashDialog',
            '-NoSaveConfig', '-multiprocess', '-forcelogflush', f'-abslog={folder}/game.log',
            f'-UserDir={folder}/profile', f'-WorldTreesShots={shots}',
            '-ExecCmds=r.VSync 0,t.MaxFPS 0,Pryors.TestWorldTrees']
    run_game(args, cwd=ROOT, timeout=900, check=True, creationflags=subprocess.CREATE_NO_WINDOW,
             stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    rows = list(csv.reader((shots/'frames.csv').read_text().splitlines()))
    assert len(rows) == 720
    for i in range(3):
        assert (shots/f'view{i}.png').stat().st_size > 10000
        data = [list(map(float,row[2:])) for row in rows if int(row[1]) == i]
        print(name, i, 'median frame/game/render/GPU ms, calls, primitives',
              [round(statistics.median(col),3) for col in zip(*data)], flush=True)
    if name != 'low':
        return
    details = folder/'details'
    (details/'shots').mkdir(parents=True)
    views = [(35500, 8500, 230), (41200, -16700, 585), (41800, 16700, 1050)]
    lines = [f'X={x-dx} Y={y-dy} Z={z-dz}' for (x,y,z),(dx,dy,dz) in zip(views,offsets)]
    (details/'route.txt').write_text('\n'.join(lines)+'\n')
    detail_args = [arg.replace(str(folder), str(details)) for arg in args]
    run_game(detail_args, cwd=ROOT, timeout=900, check=True, creationflags=subprocess.CREATE_NO_WINDOW,
             stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    assert all((details/'shots'/f'view{i}.png').stat().st_size > 10000 for i in range(3))
    for drive, x in ((True, 39825), (False, 40835)):
        mode = 'drive' if drive else 'walk'
        path = folder / (mode+'.txt')
        route = []
        for y in range(-17000, 17001, 1000):
            z = 400 + 700 * max(0, 1-(y/14813)**2)**2
            route.append(f'X={x} Y={y} Z={z:.3f}')
        path.write_text('\n'.join(route)+'\n')
        log = folder / (mode+'.log')
        run = [a for a in args if not a.startswith(('-abslog=', '-WorldTreesShots=', '-ExecCmds=', '-RenderOffscreen'))]
        run += ['-NullRHI', '-UseFixedTimeStep', '-FPS=60', '-HeistPerf', '-HeistBaseline',
                f'-BayCrossing={path}', f'-abslog={log}']
        if drive:
            run.append('-BayDrive')
        run_game(run, cwd=ROOT, timeout=420, check=True, creationflags=subprocess.CREATE_NO_WINDOW,
                 stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        assert f'BAY_CROSS PASS drive={int(drive)}' in log.read_text(errors='replace'), log
        print(mode, 'PASS', flush=True)



errors = []
for case in sys.argv[1:]:
    try:
        check(case)
    except Exception as error:
        print(case, error, flush=True)
        errors.append(case)
if errors:
    raise SystemExit(f'Failed native checks: {errors}')

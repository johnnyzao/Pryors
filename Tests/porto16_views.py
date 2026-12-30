"""Queued Development review of the reserved Guindais project, one process at a time."""
import csv
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys

from pryors_editor import run_game

ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path(os.environ.get('UE_ROOT','E:/EpicGames/UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
CAMERAS = [(-16.,-1.6,4.2),(-5.3,-3.3,3.9),(5.5,21.,14.9)]
OFFSETS = [(-920,450,195),(480,-610,170),(1700,1350,1045)]


def route():
    lines = []
    for (x,y,z),(dx,dy,dz) in zip(CAMERAS,OFFSETS):
        a,b = x+40,y-6.5
        r = math.hypot(110,78)
        p = 100*(99+(110*a+78*b)/r)-dx,100*(-318+(110*b-78*a)/r)-dy,3750+z*100-dz
        lines.append('X=%.3f Y=%.3f Z=%.3f'%p)
    return '\n'.join(lines)+'\n'


def main(copy,label,mode):
    assert os.environ.get('PRYORS_IN_QUEUE'), 'Use Tools/RunTest.py -n 1'
    assert copy in ('1','2','3','root') and mode in ('stage','before','after','central')
    project = ROOT if copy=='root' else ROOT/'output/copies'/copy
    out = ROOT/'output/porto16-native'/label/mode
    out.mkdir(parents=True,exist_ok=False)
    log = out/'unreal.log'
    args = [str(ENGINE),str(project/'Pryors.uproject')]
    if mode=='stage':
        args += ['/Engine/Maps/Entry',f'-ExecutePythonScript={ROOT}/Tests/porto16.py','-NullRHI']
    else:
        level = 'Porto16/PortoGaia' if mode=='after' else 'PortoGaia'
        if mode=='central':
            level = os.environ.get('PORTO16_REVIEW_LEVEL',level)
            assert level.endswith('PortoGaia') and '..' not in level and not level.startswith('/')
        shots = out/'shots'
        shots.mkdir()
        (out/'route.txt').write_text(route(),encoding='ascii')
        args += ['/Game/Pryors/Maps/'+level,'-game','-RenderOffscreen','-ResX=1600','-ResY=900',
                 '-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384',f'-WorldTreesShots={shots}',
                 '-ExecCmds=r.VSync 0,t.MaxFPS 0,Pryors.TestWorldTrees']
    args += ['-unattended','-nosplash','-nop4','-NoSound','-NoLiveCoding','-NoAnalytics','-NoSteam',
             '-NoMCP','-NoCrashDialog','-NoSaveConfig','-multiprocess','-forcelogflush',
             f'-abslog={log}',f'-UserDir={out}/profile']
    print('PORTO16',mode,project,out,flush=True)
    run_game(args, allow_copy=True, cwd=project,timeout=900,check=True,creationflags=subprocess.CREATE_NO_WINDOW,
                   stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
    report = log.read_text(errors='replace')
    if mode=='stage':
        assert 'PORTO16 RELOAD PASS' in report,log
        return
    for line in report.splitlines():
        if 'Guindais' in line and any(s in line.lower() for s in
             ('missing usage flag','default material will be used','failed to compile material')):
            raise RuntimeError(line)
    rows = list(csv.reader((shots/'frames.csv').read_text().splitlines()))
    assert len(rows)==720
    for i in range(3):
        assert (shots/f'view{i}.png').stat().st_size>10000
        data = [list(map(float,row[2:])) for row in rows if int(row[1])==i]
        assert len(data)==240
        print(i,'median frame/game/render/GPU ms, calls, primitives',
              [round(statistics.median(col),3) for col in zip(*data)],flush=True)


if __name__=='__main__':
    main(*sys.argv[1:])

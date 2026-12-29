"""Use the project's three-view native benchmark for the Porto 28 street and dining room."""
import csv
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys

from pryors_editor import ROOT, run_game

OFFSETS = [(-920,450,195),(480,-610,170),(1700,1350,1045)]
VIEWS = {
    'street': [(-1100,1150,172),(480,-1390,295),(1120,1280,260)],
    'room': [(-710,790,154),(265,650,160),(1110,630,178)],
    'detail': [(-890,1235,155),(-215,841,137),(700,800,193)],
    'front': [(-1110,730,166),(820,-1760,485),(1110,1180,244)],
}


def stage(label):
    base = ROOT/'output/porto28-native'/label
    base.mkdir(parents=True,exist_ok=True)
    log = base/'install.log'
    engine = Path(os.environ.get('UE_ROOT','E:/EpicGames/UE_5.9'))
    args = [str(engine/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'),str(ROOT/'Pryors.uproject'),
        '/Engine/Maps/Entry',f'-ExecutePythonScript={ROOT}/Tools/porto28.py','-NullRHI','-unattended','-nosplash','-nop4',
        '-NoSound','-NoLiveCoding','-NoAnalytics','-NoSteam','-NoMCP','-NoCrashDialog',
        '-NoSaveConfig','-multiprocess','-forcelogflush',f'-abslog={log}',f'-UserDir={base}/editor']
    run_game(args,cwd=ROOT,timeout=600,creationflags=subprocess.CREATE_NO_WINDOW,
             env={**os.environ,'VILAR_MODE':'stage'},stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
    report = log.read_text(errors='replace')
    if 'VILAR reopened' not in report:
        raise RuntimeError(f'Check native installation: {log}')
    if 'VILAR staged' not in report:
        print('Collision check incomplete. Inspect',log,flush=True)


def main(label, route):
    if not os.environ.get('PRYORS_IN_QUEUE'):
        raise SystemExit('Run via Tools/RunTest.py -n 1 -- Tests/porto28_views.py LABEL ROUTE')
    base = ROOT/'output/porto28-native'/label
    shots = base/'shots'
    shots.mkdir(parents=True,exist_ok=False)
    layout = json.loads((ROOT/'Assets/Maps/PortoGaia/River/layout.json').read_text(encoding='utf8'))
    a,b = layout['buildings'][360]['p'][:2]
    theta = math.atan2(a[1]-b[1],a[0]-b[0])
    c,s = math.cos(theta),math.sin(theta)
    lines = []
    walking = route=='walk'
    path = [(1040,y,5) for y in (-1350,-930,-720,-510,-300,-90,120,350,580,765)]
    path += [(x,756,5) for x in (860,670,480,290,100,-90,-280,-470,-660,-850,-1040)]
    points = zip(path,[(0,0,0)]*len(path)) if walking else zip(VIEWS[route],OFFSETS)
    for (x,y,z),(dx,dy,dz) in points:
        xw = 50*(a[0]+b[0])+c*x-s*y-dx
        yw = 50*(a[1]+b[1])+s*x+c*y-dy
        lines.append(f'X={xw:.3f} Y={yw:.3f} Z={4500+z-dz:.3f}')
    (base/'route.txt').write_text('\n'.join(lines)+'\n')
    engine = Path(os.environ.get('UE_ROOT','E:/EpicGames/UE_5.9'))
    level = 'PortoGaia' if label.startswith('baseline') else 'Porto28/PortoGaia'
    args = [str(engine/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'),str(ROOT/'Pryors.uproject'),
        '/Game/Pryors/Maps/'+level,'-game','-RenderOffscreen','-ResX=1600','-ResY=900',
        '-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384','-unattended','-nosplash',
        '-nop4','-NoSound','-NoLiveCoding','-NoAnalytics','-NoSteam','-NoMCP','-NoCrashDialog',
        '-NoSaveConfig','-multiprocess','-forcelogflush',f'-abslog={base}/game.log',
        f'-UserDir={base}/profile',f'-WorldTreesShots={shots}',
        '-ExecCmds=r.VSync 0,t.MaxFPS 0,Pryors.TestWorldTrees']
    if walking:
        args[-2:] = ['-UseFixedTimeStep','-FPS=30','-HeistPerf','-HeistBaseline',
                     f'-BayCrossing={base}/route.txt',f'-BayShots={shots}']
    run_game(args, cwd=ROOT, timeout=600,check=True,creationflags=subprocess.CREATE_NO_WINDOW,
             stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
    if walking:
        log = (base/'game.log').read_text(errors='replace')
        assert 'BAY_CROSS PASS' in log and log.count('BAY_CROSS drive=0 point=')==len(path)-1
        print('VILAR walk PASS',len(path)-1)
        return
    rows = list(csv.reader((shots/'frames.csv').read_text().splitlines()))
    assert len(rows)==720
    for i in range(3):
        assert (shots/f'view{i}.png').stat().st_size>10000
        data = [list(map(float,row[2:])) for row in rows if int(row[1])==i]
        print(i,'median frame/game/render/GPU ms, calls, primitives',
              [round(statistics.median(col),3) for col in zip(*data)],flush=True)


if __name__ == '__main__':
    if sys.argv[2]=='review':
        if not os.environ.get('PRYORS_IN_QUEUE'):
            raise SystemExit('Run with Tools/RunTest.py')
        stage(sys.argv[1])
        path = ROOT/'Content/Pryors/Maps/Porto28/PortoGaia.umap'
        if not path.is_file():
            raise SystemExit('Stage the isolated Porto 28 map before the review.')
        for route in ('street','room','front','detail','walk'):
            main(sys.argv[1]+'-'+route,route)
    else:
        main(*sys.argv[1:])

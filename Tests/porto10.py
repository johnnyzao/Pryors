"""Run in the reserved checkout with Tools/RunTest.py -n 1 -- Tests/porto10.py RUN MODE."""
import csv
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys

from pryors_editor import ROOT, run_game

PROJECT = ROOT if (ROOT/'Assets').exists() else ROOT.parents[2]
# Local centimetres in the lot frame. Each group uses the three fixed native camera angles.
VIEWS = {
    'street': [(-1580,2460,205),(410,-1940,180),(830,2430,790)],
    'hall': [(-240,610,166),(100,-620,165),(1420,610,526)],
    'detail': [(-640,0,162),(640,0,161),(810,755,523)],
}
ENGINE = Path(os.environ.get('UE_ROOT','E:/EpicGames/UE_5.9'))
EXE = ENGINE/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'


def launch(folder, options, stage=False):
    log = folder/'native.log'
    args = [str(EXE),str(ROOT/'Pryors.uproject'),*options,'-unattended','-nosplash','-nop4',
            '-NoSound','-NoLiveCoding','-NoAnalytics','-NoSteam','-NoMCP','-NoCrashDialog',
            '-NoSaveConfig','-multiprocess','-forcelogflush',f'-abslog={log}',f'-UserDir={folder}/user']
    run_game(args,cwd=ROOT,timeout=900,creationflags=subprocess.CREATE_NO_WINDOW,
             env={**os.environ,'PORTO10_STAGE':str(int(stage))},stdout=subprocess.DEVNULL,
             stderr=subprocess.STDOUT,check=True)
    report = log.read_text(errors='replace')
    for line in report.splitlines():
        if 'PORTO10' in line:
            print(line,flush=True)
        if any(s in line for s in ('missing usage flag','Default Material will be used','Failed to compile Material')):
            print(line,flush=True)
    assert 'LogPython: Error:' not in report, log
    return report


def views(folder,route,baseline):
    lot = json.loads((PROJECT/'Assets/Maps/PortoGaia/River/layout.json').read_text(encoding='utf8'))['buildings'][229]
    a,b,c = lot['p'][:3]
    yaw = math.atan2(b[1]-a[1],b[0]-a[0])
    co,si = math.cos(yaw),math.sin(yaw)
    offsets = [(-920,450,195),(480,-610,170),(1700,1350,1045)]
    points = VIEWS[route]
    lines = []
    for (x,y,z),(dx,dy,dz) in zip(points,offsets,strict=True):
        px = 50*(a[0]+c[0])+co*x-si*y-dx
        py = 50*(a[1]+c[1])+si*x+co*y-dy
        lines.append(f'X={px:.3f} Y={py:.3f} Z={4500+z-dz:.3f}')
    shots = folder/'shots'
    shots.mkdir()
    (folder/'route.txt').write_text('\n'.join(lines)+'\n')
    level = 'PortoGaia' if baseline else 'Porto10/PortoGaia'
    launch(folder,['/Game/Pryors/Maps/'+level,'-game','-RenderOffscreen','-ResX=1600','-ResY=900',
                   '-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384',f'-WorldTreesShots={shots}',
                   '-ExecCmds=r.VSync 0,t.MaxFPS 0,Pryors.TestWorldTrees'])
    rows = list(csv.reader((shots/'frames.csv').read_text().splitlines()))
    assert len(rows)==720
    for i in range(3):
        assert (shots/f'view{i}.png').stat().st_size>10000
        data = [list(map(float,row[2:])) for row in rows if int(row[1])==i]
        print(route,i,'median frame/game/render/GPU ms, calls, primitives',
              [round(statistics.median(col),3) for col in zip(*data)],flush=True)


if __name__=='__main__':
    if not os.environ.get('PRYORS_IN_QUEUE'):
        raise SystemExit('Use Tools/RunTest.py')
    if ROOT == PROJECT:
        subprocess.run([sys.executable,'Tools/Bulk.py','check'],cwd=ROOT,check=True)
    label,mode = sys.argv[1:]
    if mode=='review':
        for suffix,action in [('install','stage'),('street','street'),('hall','hall'),('detail','detail'),('before','baseline-street')]:
            subprocess.run([sys.executable,'-B',__file__,label+'-'+suffix,action],check=True)
        sys.exit(0)
    assert label.replace('-','').isalnum()
    base = PROJECT/'output/porto10-native'/label
    base.mkdir(parents=True,exist_ok=False)
    if mode in ('survey','stage'):
        report = launch(base,['/Engine/Maps/Entry',f'-ExecutePythonScript={PROJECT}/Tools/porto10.py',
                              '-NullRHI'],mode=='stage')
        assert ('PORTO10 PASS' if mode=='stage' else 'PORTO10 inventory') in report
    else:
        views(base,mode.removeprefix('baseline-'),mode.startswith('baseline-'))

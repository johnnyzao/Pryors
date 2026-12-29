"""Run in the reserved checkout with Tools/RunTest.py -n 1 -- Tests/porto11.py RUN MODE."""
import csv
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys

from pryors_editor import ROOT, run_game

PROJECT = ROOT.parents[2] if ROOT.parent.name == 'copies' else ROOT
ART = PROJECT/'Assets/Environments/Porto11'
ENGINE = Path(os.environ.get('UE_ROOT','E:/EpicGames/UE_5.9'))
EXE = ENGINE/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'


def launch(folder, options, stage=False):
    log = folder/'native.log'
    args = [str(EXE),str(ROOT/'Pryors.uproject'),*options,'-unattended','-nosplash','-nop4',
            '-NoSound','-NoLiveCoding','-NoAnalytics','-NoSteam','-NoMCP','-NoCrashDialog',
            '-NoSaveConfig','-multiprocess','-forcelogflush',f'-abslog={log}',f'-UserDir={folder}/user']
    run_game(args,cwd=ROOT,timeout=900,creationflags=subprocess.CREATE_NO_WINDOW,
             env={**os.environ,'PORTO11_STAGE':str(int(stage))},stdout=subprocess.DEVNULL,
             stderr=subprocess.STDOUT,check=True)
    report = log.read_text(errors='replace')
    for line in report.splitlines():
        if 'PORTO11' in line:
            print(line,flush=True)
        if any(s in line for s in ('missing usage flag','Default Material will be used','Failed to compile Material')):
            print(line,flush=True)
    return report


def camera_transform():
    lot = json.loads((PROJECT/'Assets/Maps/PortoGaia/River/layout.json').read_text(encoding='utf8'))['buildings'][475]
    a,b,c = lot['p'][:3]
    yaw = math.atan2(b[1]-a[1],b[0]-a[0])
    co,si = math.cos(yaw),math.sin(yaw)
    def transform(x,y,z):
        return (50*(a[0]+c[0])+co*x-si*y,50*(a[1]+c[1])+si*x+co*y,4500+z)
    return transform


def fixed_views(base,level):
    transform = camera_transform()
    shots = {
        'front': ((-212.5,2200,240),(-212.5,945,500)),
        'stairs': ((-212.5,820,162),(-212.5,15,230)),
        'glass': ((-212.5,-150,350),(-212.5,100,790)),
    }
    for name,pair in shots.items():
        folder = base/name
        folder.mkdir()
        lines = ['X=%.3f Y=%.3f Z=%.3f'%transform(*point) for point in pair]
        (folder/'camera.txt').write_text('\n'.join(lines+['fixed index=0 frames=2'])+'\n')
        report = launch(folder,['/Game/Pryors/Maps/'+level,'-game','-GaiaCableTest','-RenderOffscreen',
                         '-ResX=1600','-ResY=900','-UseFixedTimeStep','-FPS=30',
                         '-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384',
                         f'-GaiaFilmDir={folder}','-ExecCmds=Pryors.GaiaFilm'])
        assert 'GAIA_FILM PASS' in report and (folder/'0001.png').stat().st_size>10000


def views(folder,route,level):
    transform = camera_transform()
    offsets = [(-920,450,195),(480,-610,170),(1700,1350,1045)]
    points = json.loads((ART/'views.json').read_text())[route]
    lines = []
    for (x,y,z),(dx,dy,dz) in zip(points,offsets,strict=True):
        px,py,pz = transform(x,y,z)
        lines.append(f'X={px-dx:.3f} Y={py-dy:.3f} Z={pz-dz:.3f}')
    shots = folder/'shots'
    shots.mkdir()
    (folder/'route.txt').write_text('\n'.join(lines)+'\n')
    assert (ROOT/'Content/Pryors/Maps'/(level+'.umap')).is_file(),level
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
    label,mode = sys.argv[1:]
    assert label.replace('-','').isalnum()
    base = PROJECT/'output/porto11-native'/label
    base.mkdir(parents=True,exist_ok=False)
    if mode in ('survey','stage'):
        report = launch(base,['/Engine/Maps/Entry',f'-ExecutePythonScript={PROJECT}/Tools/porto11.py',
                              '-NullRHI'],mode=='stage')
        assert ('PORTO11 PASS' if mode=='stage' else 'PORTO11 inventory') in report
    else:
        level = 'Porto11/PortoGaia'
        if mode.startswith(('baseline-','shared-')):
            level = 'PortoGaia'
        elif mode.startswith('combined-'):
            level = 'PortoCombined/PortoGaia'
        route = mode.split('-')[-1]
        if route=='fixed':
            fixed_views(base,level)
            sys.exit(0)
        for key in (('street','room','detail') if route=='all' else (route,)):
            (base/key).mkdir()
            views(base/key,key,level)

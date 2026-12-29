"""Run via python Tools/RunTest.py -n 1 -- Tests/porto18.py review combined."""
import csv
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

from pryors_editor import ROOT, run_game

PROJECT = ROOT if (ROOT/'Assets/Maps/PortoGaia').exists() else ROOT.parents[2]
ENGINE = Path(os.getenv('UE_ROOT', 'E:/EpicGames/UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
MAP = '/Game/Pryors/Maps/PortoGaia'
TEST = '/Game/Pryors/Maps/Porto18/PortoGaia'
# Camera positions in lot centimetres, with absolute elevation. Native benchmark yaw is fixed.
VIEWS = {
    'outside': [(-2180,0,880), (1960,-1780,850), (1850,3140,2310)],
    'inside': [(-1550,-220,978), (1060,-215,986), (1540,300,1130)],
}
OFFSETS = [(-920,450,195), (480,-610,170), (1700,1350,1045)]


def route(mode):
    a,b,c = json.loads((PROJECT/'Assets/Maps/PortoGaia/River/layout.json').read_text(
        encoding='utf8'))['buildings'][81]['p'][:3]
    theta = math.atan2(b[1]-a[1],b[0]-a[0])
    co,si = math.cos(theta),math.sin(theta)
    for (x,y,z),(dx,dy,dz) in zip(VIEWS[mode],OFFSETS):
        xw = 50*(a[0]+c[0])+co*x-si*y-dx
        yw = 50*(a[1]+c[1])+si*x+co*y-dy
        yield f'X={xw:.3f} Y={yw:.3f} Z={z-dz:.3f}'


def main(mode, target='isolated'):
    assert os.getenv('PRYORS_IN_QUEUE'), 'Use Tools/RunTest.py'
    if mode in ('review','copy'):
        if PROJECT == ROOT and (mode == 'copy' or subprocess.call([sys.executable,'Tools/Bulk.py','check'],cwd=ROOT)):
            copies = [sys.executable, 'Tools/Copies.py']
            slot = Path(subprocess.check_output(copies + ['reserve','Porto18 combined runtime performance and circulation'],
                                               cwd=ROOT, text=True).splitlines()[-1])
            try:
                subprocess.run([sys.executable, '-B', str(slot/'Tests/porto18.py'), mode, target],
                               cwd=slot, check=True)
            finally:
                subprocess.run(copies + ['release',slot.name], cwd=ROOT, check=True)
            return
        for action in ('outside', 'inside'):
            main(action, target)
        return
    assert mode in ('stage','before','outside','inside')
    assert target in ('isolated','combined','live')
    assert mode != 'stage' or target == 'isolated'
    if PROJECT == ROOT:
        subprocess.run([sys.executable,'Tools/Bulk.py','check'],cwd=ROOT,check=True)
    out = Path(tempfile.mkdtemp(prefix='porto18-'+mode+'-',dir=PROJECT/'output'))
    print(out,flush=True)
    log = out/'native.log'
    if mode=='stage':
        opts = ['/Engine/Maps/Entry',f'-ExecutePythonScript={PROJECT}/Tools/porto18.py','-NullRHI']
    else:
        shots = out/'shots'
        shots.mkdir()
        (out/'route.txt').write_text('\n'.join(route('outside' if mode=='before' else mode))+'\n')
        level = {'isolated':TEST,'combined':'/Game/Pryors/Maps/PortoCombined/PortoGaia',
                 'live':MAP}[target]
        if mode=='before':
            level = MAP
        path = PROJECT/'Content'/(level.removeprefix('/Game/')+'.umap')
        assert (b'Porto18_BeiraRio' in path.read_bytes()) == (mode!='before'), level
        opts = [level,'-game','-RenderOffscreen','-ResX=1920','-ResY=1080',
                '-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384',f'-WorldTreesShots={shots}',
                '-ExecCmds=r.VSync 0,t.MaxFPS 0,Pryors.TestWorldTrees']
    args = [str(ENGINE),str(ROOT/'Pryors.uproject'),*opts,'-unattended','-nosplash','-nop4',
            '-NoSound','-NoLiveCoding','-NoAnalytics','-NoSteam','-NoMCP','-NoCrashDialog',
            '-NoSaveConfig','-multiprocess','-forcelogflush',f'-abslog={log}',f'-UserDir={out}/user']
    run_game(args,cwd=ROOT,timeout=900,check=True,creationflags=subprocess.CREATE_NO_WINDOW,
             stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
    report = log.read_text(errors='replace')
    for line in report.splitlines():
        if any(s in line.lower() for s in ('missing usage flag','default material will be used',
                                            'failed to compile material')):
            print(line)
            assert not any(s in line.lower() for s in ('porto18','beirario','rivermarket'))
    if mode=='stage':
        assert 'PORTO18 ROUTES PASS' in report and 'LogPython: Error:' not in report, log
        return
    rows = list(csv.reader((shots/'frames.csv').read_text().splitlines()))
    assert len(rows)==720
    metrics = {}
    for i in range(3):
        assert (shots/f'view{i}.png').stat().st_size>10000
        data = [list(map(float,row[2:])) for row in rows if int(row[1])==i]
        assert len(data)==240
        metrics[i] = dict(zip(('frame_ms','game_ms','render_ms','gpu_ms','calls','primitives'),
                              (statistics.median(col) for col in zip(*data))))
    (out/'medians.json').write_text(json.dumps(metrics,indent=2))
    print(metrics)


if __name__=='__main__':
    main(*sys.argv[1:])

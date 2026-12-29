"""Launch through Tools/RunTest.py -n 1 -- Tests/porto33.py RUN stage|views|baseline [project root]."""
import csv
import os
from pathlib import Path
import statistics
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
PROJECT=Path(sys.argv[3]).resolve() if len(sys.argv)>3 else ROOT
OUT=ROOT/'output/porto33'/sys.argv[1]
MODE=sys.argv[2]
assert os.getenv('PRYORS_IN_QUEUE')
OUT.mkdir(parents=True,exist_ok=False)
engine=Path(os.environ.get('UE_ROOT','E:/EpicGames/UE_5.9'))
args=[str(engine/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'),str(PROJECT/'Pryors.uproject')]
log=OUT/'native.log'
if MODE in ('stage','refresh'):
    args+=['/Engine/Maps/Entry',f'-ExecutePythonScript={ROOT}/Tools/porto33.py','-NullRHI']
else:
    shots=OUT/'shots'
    shots.mkdir()
    cameras=[(-4870,-20150,1055),(-3590,-20700,1200),(-2320,-18600,1850)]
    if MODE=='close':
        cameras=[(-4240,-20190,1070),(-3725,-20645,1147),(-3780,-20710,1185)]
    offsets=[(-920,450,195),(480,-610,170),(1700,1350,1045)]
    points=[tuple(a-b for a,b in zip(p,d)) for p,d in zip(cameras,offsets)]
    (OUT/'route.txt').write_text(''.join(f'X={x} Y={y} Z={z}\n' for x,y,z in points))
    level=os.getenv('PORTO33_CAPTURE_LEVEL','PortoGaia') if MODE!='baseline' else 'PortoGaia'
    assert level in ('PortoGaia','Porto33/PortoGaia','PortoCombined/PortoGaia')
    args+=['/Game/Pryors/Maps/'+level,'-game','-RenderOffscreen','-ResX=1600','-ResY=900',
           '-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384',f'-WorldTreesShots={shots}',
           '-ExecCmds=r.VSync 0,t.MaxFPS 0,Pryors.TestWorldTrees']
args+=['-unattended','-nosplash','-nop4','-NoSound','-NoLiveCoding','-NoAnalytics','-NoSteam','-NoMCP',
       '-NoCrashDialog','-NoSaveConfig','-multiprocess','-forcelogflush',f'-abslog={log}',f'-UserDir={OUT}/profile']
options=dict(cwd=PROJECT,creationflags=subprocess.CREATE_NO_WINDOW,env={**os.environ,'PORTO33_STAGE':'1'},
             stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT,timeout=1200)
if MODE=='refresh':
    options['env']['PORTO33_REFRESH']='1'
if PROJECT==ROOT:
    from pryors_editor import run_game
    result=run_game(args,**options)
else:
    assert 'Porto 33' in (PROJECT/'RESERVED.json').read_text()
    result=subprocess.run(args,**options)
assert result.returncode==0,log
if MODE in ('stage','refresh'):
    assert 'PORTO33 PASS' in log.read_text(errors='replace'),log
else:
    rows=list(csv.reader((shots/'frames.csv').read_text().splitlines()))
    assert len(rows)==720
    for i in range(3):
        assert (shots/f'view{i}.png').stat().st_size>10000
        data=[list(map(float,row[2:])) for row in rows if int(row[1])==i]
        print(i,'median frame/game/render/GPU ms, calls, primitives',
              [round(statistics.median(col),3) for col in zip(*data)])
print('PASS',OUT)

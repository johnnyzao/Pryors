from pathlib import Path
import subprocess,sys,time,hashlib,os,tempfile
D=Path(__file__).resolve().parent
if len(sys.argv)!=5 or sys.argv[1] not in ('1','2','3'): raise SystemExit('Expected reserved copy number, lag, variation and loss')
project=D.parents[1]
root=project/'output/copies'/sys.argv[1]
if not (root/'RESERVED.json').is_file(): raise SystemExit('Reserve the test copy first')
sys.path.insert(0,str(root/'Tests'))
from pryors_editor import launch_game
d=Path(tempfile.mkdtemp(prefix='r2-net-',dir=project/'output'))
print(d,flush=True)
editor=Path(os.environ.get('UE_ROOT') or Path.home()/'Epic Games/UE_5.9')/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
mapfile=root/'Content/Developers/tiago/PortoBank/R2PortoLocalTestZone.umap'
digest=lambda:hashlib.sha256(mapfile.read_bytes()).hexdigest()
if not mapfile.is_file(): raise SystemExit('Missing R2PortoLocalTestZone development map')
original=digest()
(d/'map.txt').write_text(original)
lag,jitter,loss=map(int,sys.argv[2:5])
procs={}
def start(role,travel,opts):
    args=[str(editor),str(root/'Pryors.uproject'),travel,*opts,f'-PktLag={lag}',f'-PktLagVariance={jitter}',f'-PktLoss={loss}','-NoSound','-nosplash','-nop4','-NoLiveCoding','-unattended','-NoSteam','-NoAnalytics','-NoCrashDialog','-forcelogflush','-multiprocess','-NoSaveConfig','-NoAssetRegistryCacheWrite',f'-ModelContextProtocolPort={18962+len(procs)}',f'-UserDir={d/role}',f'-abslog={d/(role+".log")}',f'-R2NetClock={d/"sync.txt"}']
    with (d/(role+'.stdout')).open('wb') as f:
        p=launch_game(args,cwd=root,creationflags=subprocess.CREATE_NO_WINDOW,stdout=f,stderr=subprocess.STDOUT)
    procs[role]=p
    print(role,p.pid,flush=True)
def log(role):
    f=d/(role+'.log')
    return f.read_text(encoding='utf-8-sig',errors='replace') if f.exists() else ''
def wait(ok):
    until=time.monotonic()+145
    while not ok():
        if time.monotonic()>until or any(p.poll()!=None for p in procs.values()):raise RuntimeError('Check peer logs')
        time.sleep(1)
try:
    start('server','/Game/Developers/Tiago/PortoBank/R2PortoLocalTestZone?Admin?Parque',['-server','-NullRHI','-port=18959','-MULTIHOME=127.0.0.1','-ExecCmds=t.MaxFPS 60'])
    wait(lambda:'listening on port 18959' in log('server') or 'Bringing up level for play' in log('server'))
    for i in range(2):
        start('client'+str(i),'127.0.0.1:18959?Profile='+str(i),['-game','-RenderOffscreen','-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384','-windowed','-ResX=800','-ResY=450','-ExecCmds=t.MaxFPS 45'])
    wait(lambda:all('DUAL DONE' in log(r) for r in procs))
    assert digest()==original
    print('complete',original)
finally:
    for p in reversed(list(procs.values())):
        if p.poll()==None:p.terminate()
        p.wait(timeout=20)
subprocess.run([sys.executable,'-B',str(D/'check.py'),str(d),*sys.argv[2:]],check=True)

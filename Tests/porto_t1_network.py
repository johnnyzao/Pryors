"""Run through python -B Tools/RunTest.py -n 2 -- python -B Tests/porto_t1_network.py"""
import os, subprocess, time, tempfile, hashlib, re, sys
from pathlib import Path
assert os.getenv('PRYORS_IN_QUEUE')
root=Path(__file__).resolve().parents[1]
D=root/'output/porto-T1-integration'
D.mkdir(parents=True,exist_ok=True)
project=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'Pryors.uproject'
run=Path(tempfile.mkdtemp(prefix='network-',dir=D))
print(run,flush=True)
exe=Path('E:/EpicGames/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
module=project.parent/'Binaries/Win64/UnrealEditor-Pryors.dll'
assert module.stat().st_mtime>(project.parent/'Source/Pryors/Tests/PryorsPortoT1Test.cpp').stat().st_mtime
(run/'module.sha256').write_text(hashlib.sha256(module.read_bytes()).hexdigest())
assert 'PortoT1' in (root/'Assets/Maps/PortoGaia/River/installations.json').read_text()
processes=[]
def start(role,url,*extra):
    p=subprocess.Popen([exe,project,url,'-game','-nullrhi','-NoSound','-NoLiveCoding','-NoSteam','-unattended','-nop4','-nosplash','-NoAnalytics','-NoSplash','-NoMCP','-NoSaveOnExit','-NoVerifyGC','-forceflush',f'-abslog={run}/{role}.log',f'-UserDir={run}/{role}',*extra],cwd=project.parent,creationflags=subprocess.CREATE_NO_WINDOW)
    processes.append(p)
def wait(pattern,seconds):
    deadline=time.monotonic()+seconds
    log=run/'host.log'
    while time.monotonic()<deadline:
        if log.exists():
            match=re.search(pattern,log.read_text('utf8',errors='replace'))
            if match:return match
        if any(p.poll() is not None for p in processes):break
        time.sleep(2)
    raise RuntimeError(f'Missing {pattern} in {run}')
try:
    start('host','/Game/Pryors/Maps/PortoGaia?listen?PryorsName=T1Host','-port=19571','-MULTIHOME=127.0.0.1','-PryorsT1Check')
    print(wait(r'T1 loaded tagged=51',300).group(),flush=True)
    start('guest','127.0.0.1:19571?PryorsName=T1Guest','-PryorsT1Check')
    result=wait(r'T1_RESULT frames=\d+ views=\d+ failures=(\d+)',600)
    print(result.group(),flush=True)
    guest=(run/'guest.log').read_text('utf8',errors='ignore')
    samples=[tuple(map(float,s)) for s in re.findall(r'T1_CLIENT x=(-?[0-9.]+) y=(-?[0-9.]+) z=(-?[0-9.]+)',guest)]
    assert 'T1 loaded tagged=51' in guest
    assert any(abs(x-2850)<130 and y>0 and z<-250 for x,y,z in samples), 'No guest on street'
    assert any(abs(x-2850)<130 and y<-1550 and abs(z-94)<40 for x,y,z in samples), 'No guest on landing'
    assert any(z>1000 and x<2200 for x,y,z in samples), 'No guest on third floor'
    print('T1 guest locations',len(samples),flush=True)
    assert int(result[1])==0
finally:
    for p in processes:
        if p.poll() is None:p.terminate()
        p.wait()



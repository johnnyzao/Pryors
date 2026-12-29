"""Run through python -B Tools/RunTest.py -n 2 -- python -B Assets/Environments/Electronics/E1/network.py"""
import os, subprocess, time, tempfile, hashlib, re, sys
from pathlib import Path
assert os.getenv('PRYORS_IN_QUEUE')
D=Path(__file__).resolve().parent
root=D.parents[3]
project=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'Pryors.uproject'
run=Path(tempfile.mkdtemp(prefix='network-',dir=root/'output'))
print(run,flush=True)
exe=Path('E:/EpicGames/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
module=project.parent/'Binaries/Win64/UnrealEditor-Pryors.dll'
assert module.stat().st_mtime>(project.parent/'Source/Pryors/Tests/PryorsE1Test.cpp').stat().st_mtime
(run/'module.sha256').write_text(hashlib.sha256(module.read_bytes()).hexdigest())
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
    start('host','/Game/Pryors/Maps/PortoGaia?listen?PryorsName=E1Host','-port=19351','-MULTIHOME=127.0.0.1','-PryorsE1Check')
    print(wait(r'E1 site 29 hall and ground at',300).group(),flush=True)
    start('guest','127.0.0.1:19351?PryorsName=E1Guest','-PryorsE1Check')
    result=wait(r'E1_RESULT frames=\d+ views=\d+ failures=(\d+)',600)
    print(result.group(),flush=True)
    assert int(result[1])==0
    guest=(run/'guest.log').read_text('utf8',errors='replace')
    assert 'E1 site 29 hall and ground at' in guest
    observations=re.findall(r'E1_GUEST local=1 x=([-\d.]+) y=([-\d.]+) z=[-\d.]+ views=4 blocked=(\d+) height=([-\d.]+)',guest)
    assert observations and all(int(n)==0 for x,y,n,h in observations)
    axis=[float(y) for x,y,n,h in observations if abs(float(x))<90 and 80<float(h)<115]
    assert axis and min(axis)<-2100 and max(axis)>1100 and any(abs(y)<150 for y in axis)
finally:
    for p in processes:
        if p.poll() is None:p.terminate()
        p.wait()

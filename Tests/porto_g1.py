"""Run through python -B Tools/RunTest.py -n 2 -- python -B Tests/porto_g1.py"""
import os, subprocess, time, tempfile, hashlib, re, sys
from pathlib import Path
assert os.getenv('PRYORS_IN_QUEUE')
root=Path(__file__).resolve().parents[1]
D=root/'output/porto-G1-build'
D.mkdir(parents=True,exist_ok=True)
project=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'Pryors.uproject'
run=Path(tempfile.mkdtemp(prefix='network-',dir=D))
print(run,flush=True)
exe=Path('E:/EpicGames/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
module=project.parent/'Binaries/Win64/UnrealEditor-Pryors.dll'
assert module.stat().st_mtime>(project.parent/'Source/Pryors/Tests/PryorsPortoG1Test.cpp').stat().st_mtime
(run/'module.sha256').write_text(hashlib.sha256(module.read_bytes()).hexdigest())
processes=[]
def start(role,url,*extra):
    p=subprocess.Popen([exe,project,url,'-game','-nullrhi','-NoSound','-NoLiveCoding','-NoSteam','-unattended','-nop4','-nosplash','-NoAnalytics','-NoSplash','-NoMCP','-multiprocess','-NoSaveConfig','-NoSaveOnExit','-NoVerifyGC','-forceflush',f'-abslog={run}/{role}.log',f'-UserDir={run}/{role}',*extra],cwd=project.parent,creationflags=subprocess.CREATE_NO_WINDOW)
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
    start('host','/Game/Pryors/Maps/PortoGaia?listen?PryorsName=G1Host','-port=19639','-MULTIHOME=127.0.0.1','-PryorsG1Test')
    print(wait(r'G1 station loaded at .*',300).group(),flush=True)
    start('guest','127.0.0.1:19639?PryorsName=G1Guest','-PryorsG1Test')
    result=wait(r'G1_RESULT frames=\d+ views=\d+ failures=(\d+)',600)
    print(result.group(),flush=True)
    assert int(result[1])==0
    guest=(run/'guest.log').read_text('utf8',errors='replace')
    samples=[float(y) for y in re.findall(r'G1_CLIENT y=(-?[\d.]+)',guest)]
    assert 'G1 station loaded' in guest and samples, 'No guest station samples'
    assert 'could not resolve the new relative movement base' not in guest
    assert guest.count('floor=1 views=4 clipped=0')==len(samples)
    print('Client Y range (cm)',min(samples),max(samples),flush=True)
    assert min(samples)<-1100 and max(samples)>-200 and any(-1000<y<-300 for y in samples)
finally:
    for p in processes:
        if p.poll() is None:p.terminate()
        p.wait()



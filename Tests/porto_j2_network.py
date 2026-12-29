"""Run through python -B Tools/RunTest.py -n 2 -- python -B Tests/porto_j2_network.py"""
import os, subprocess, time, tempfile, hashlib, re, sys
from pathlib import Path
assert os.getenv('PRYORS_IN_QUEUE')
root=Path(__file__).resolve().parents[1]
D=root/'output/porto-j2-prep'
D.mkdir(parents=True,exist_ok=True)
project=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'Pryors.uproject'
run=Path(tempfile.mkdtemp(prefix='network-',dir=D))
print(run,flush=True)
exe=Path('E:/EpicGames/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
module=project.parent/'Binaries/Win64/UnrealEditor-Pryors.dll'
assert module.stat().st_mtime>(project.parent/'Source/Pryors/Tests/PryorsPortoJ2Test.cpp').stat().st_mtime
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
    start('host','/Game/Pryors/Maps/PortoGaia?listen?PryorsName=J2Host','-port=19482','-MULTIHOME=127.0.0.1','-PryorsJ2Check')
    print(wait(r'PORTO_J2 hall=.*?replaced=(?:35|0) placements=814',300).group(),flush=True)
    start('guest','127.0.0.1:19482?PryorsName=J2Guest','-PryorsJ2Check')
    result=wait(r'J2_RESULT frames=\d+ views=\d+ failures=(\d+)',600)
    print(result.group(),flush=True)
    assert int(result[1])==0
    guest=(run/'guest.log').read_text('utf8',errors='replace')
    assert 'PORTO_J2 hall=' in guest and 'placements=814' in guest
    samples=[tuple(map(float,p)) for p in re.findall(r'J2_CLIENT x=([-.0-9]+) y=([-.0-9]+) z=([-.0-9]+)',guest)]
    print('J2 guest samples',len(samples),flush=True)
    assert any(y>1405 for x,y,z in samples) and any(abs(x)<120 and y<0 for x,y,z in samples)
    for side in (-1,1):
        assert any(side*x>900 and y<-620 for x,y,z in samples)
    assert 'could not resolve the new relative movement base actor' not in guest
    assert 'J2_TEST players=2 shops=1 pieces=846' in (run/'host.log').read_text('utf8',errors='replace')
    print('PASS J2 host and guest, no unresolved relative movement base',flush=True)
finally:
    for p in processes:
        if p.poll() is None:p.terminate()
        p.wait()

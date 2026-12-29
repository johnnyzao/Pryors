"""Run through python -B Tools/RunTest.py -n 2 -- python -B Tests/porto_f2_network.py"""
import os, subprocess, time, tempfile, hashlib, re, sys
from pathlib import Path
assert os.getenv('PRYORS_IN_QUEUE')
root=Path(__file__).resolve().parents[1]
D=root/'output/porto-F2-build'
D.mkdir(parents=True,exist_ok=True)
project=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'Pryors.uproject'
run=Path(tempfile.mkdtemp(prefix='network-',dir=D))
print(run,flush=True)
exe=Path('E:/EpicGames/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
module=project.parent/'Binaries/Win64/UnrealEditor-Pryors.dll'
assert module.stat().st_mtime>(project.parent/'Source/Pryors/Tests/PryorsPortoF2Test.cpp').stat().st_mtime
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
    start('host','/Game/Pryors/Maps/PortoGaia?listen?PryorsName=F2Host','-port=19462','-MULTIHOME=127.0.0.1','-PryorsF2Check')
    print(wait(r'PORTO_F2 fixtures=88 entries=788',300).group(),flush=True)
    start('guest','127.0.0.1:19462?PryorsName=F2Guest','-PryorsF2Check')
    result=wait(r'F2_RESULT frames=\d+ views=\d+ failures=(\d+)',600)
    print(result.group(),flush=True)
    assert int(result[1])==0
    guest=(run/'guest.log').read_text('utf8',errors='replace')
    assert 'could not resolve the new relative movement base actor' not in guest
    for data in (guest,(run/'host.log').read_text('utf8',errors='replace')):
        assert re.findall(r'PORTO_F2 hall=.*?removed=(\d+)',data)==['0'], 'Expected the saved hall once'
    checks=re.findall(r'F2_CLIENT y=(-?[0-9.]+) floor=(\d+) views=4 clipped=(\d+)',guest)
    assert checks and all(floor=='1' and clipped=='0' for _,floor,clipped in checks), 'Client floor or view failure'
    ends=[]
    for y,_,_ in checks:
        zone='street' if float(y)<-1350 else 'back' if float(y)>950 else 'hall' if -990<float(y)<640 else ''
        if zone and (not ends or zone!=ends[-1]):
            ends.append(zone)
    assert len(ends)>=9 and ends[:9] in ([start,'hall',end,'hall']*2+[start]
                                         for start,end in [('street','back'),('back','street')]), ends
    print('PASS F2 client traversal',ends,'floor samples',len(checks),'camera checks',4*len(checks))
finally:
    for p in processes:
        if p.poll() is None:p.terminate()
        p.wait()

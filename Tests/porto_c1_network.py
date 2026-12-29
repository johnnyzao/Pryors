"""Run through python -B Tools/RunTest.py -n 2 -- python -B Tests/porto_c1_network.py"""
import os, subprocess, time, tempfile, hashlib, re, sys
from pathlib import Path
assert os.getenv('PRYORS_IN_QUEUE')
root=Path(__file__).resolve().parents[1]
D=root/'output/porto-c1-prep'
D.mkdir(parents=True,exist_ok=True)
project=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'Pryors.uproject'
run=Path(tempfile.mkdtemp(prefix='network-',dir=D))
print(run,flush=True)
exe=Path('E:/EpicGames/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
module=project.parent/'Binaries/Win64/UnrealEditor-Pryors.dll'
assert module.stat().st_mtime>(project.parent/'Source/Pryors/Tests/PryorsPortoC1Test.cpp').stat().st_mtime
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
    start('host','/Game/Pryors/Maps/PortoGaia?listen?PryorsName=C1Host','-port=19582','-MULTIHOME=127.0.0.1','-PryorsC1Pair')
    print(wait(r'Porto C1 installed .*removed=67',300).group(),flush=True)
    print(wait(r'Porto C1 entrance failures=0',60).group(),flush=True)
    start('guest','127.0.0.1:19582?PryorsName=C1Guest','-PryorsC1Pair')
    result=wait(r'C1_RESULT frames=\d+ views=\d+ failures=(\d+)',600)
    print(result.group(),flush=True)
    assert int(result[1])==0
    guest=(run/'guest.log').read_text('utf8',errors='replace')
    assert 'Porto C1 installed' in guest
    assert 'could not resolve the new relative movement base actor' not in guest
    probes=re.findall(r'C1_CLIENT y=(-?[0-9.]+) z=(-?[0-9.]+) floor=(\d+) views=(\d+)',guest)
    samples=[float(y) for y,z,floor,views in probes]
    assert samples and min(samples)<100 and max(samples)>960, 'Missing client crossing'
    assert any(400<y<800 for y in samples), 'Missing client interior samples'
    assert all(floor=='1' and views=='8' for y,z,floor,views in probes), 'Guest floor or camera obstruction'
    print('PASS C1 client movement',len(samples),min(samples),max(samples),'views',8*len(samples))
finally:
    for p in processes:
        if p.poll() is None:p.terminate()
        p.wait()

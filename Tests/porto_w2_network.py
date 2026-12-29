"""Run via python -B Tools/RunTest.py -n 2 -- Tests/porto_w2_network.py."""
from pathlib import Path
import hashlib, itertools, os, re, socket, subprocess, tempfile, time
from pryors_editor import ROOT, launch_game, startup_gate

def verify(host, client):
    for role, data in [('host',host), ('client',client)]:
        ignored=len(re.findall(r'ignoring server correction',data,re.I))
        print(f'{role} ignored corrections={ignored}',flush=True)
        assert not ignored and not re.search(r'could not resolve the new (?:relative|absolute) movement base',data,re.I), role
        assert not re.search(r'Error: W2|Fatal error|Ensure condition failed',data), role
        assert data.count('W2 installed originals=91 fixtures=142')==1,role
    pattern=r'W2 installed .*? base=(\S+PortoW2Hall\.\S+) static=1 stable=1'
    bases=[re.findall(pattern,log) for log in (host,client)]
    assert len(bases[0])==1 and bases[0]==bases[1],bases
    for data,ready,start in [(host,'W2 remote possession acknowledged','W2 leg=0 '),
                              (client,'W2 autonomous client ready at ','W2_CLIENT ')]:
        assert data.count(ready)==1 and 0<=data.find(ready)<data.find(start),ready
    assert re.search(r'W2_RESULT legs=12 views=[1-9]\d* errors=0\b',host)
    legs=re.findall(r'W2 leg=(\d+) speed=(\d+) errors=0\b',host)
    assert legs==[(str(i),'250' if i<6 else '600') for i in range(12)],legs
    readings=re.findall(r'W2_CLIENT lane=(\d+) y=([-\d.]+) z=([-\d.]+) floor=(\d+) views=4 clipped=(\d+) base=(\S+)',client)
    assert readings and len(readings)==client.count('W2_CLIENT '),'Missing or malformed client samples'
    failures=[row for row in readings if row[3]!='1' or row[4]!='0']
    assert not failures,(len(failures),failures[:4])
    runs=[(int(lane),[float(row[1]) for row in samples])
          for lane,samples in itertools.groupby(readings,key=lambda row:row[0])]
    assert [lane for lane,_ in runs]==[0,1,2]*4,[(k,len(v)) for k,v in runs]
    directions=[]
    for leg,(lane,positions) in enumerate(runs):
        # Require progress through the street, ramp, hall and office, or across a stock door.
        markers=(-40,285,800,1650,2220) if lane==0 else (1575,1760,1900)
        direction=1 if positions[-1]>positions[0] else -1
        directions.append(direction)
        assert len(positions)>=5 and max(abs(a-b) for a,b in zip(positions,positions[1:]))<180,(leg,positions)
        assert min(positions)<markers[0] and max(positions)>markers[-1],(leg,positions)
        assert all(any(a<=y<=b for y in positions) for a,b in zip(markers,markers[1:])),(leg,positions)
        assert all((b-a)*direction>=-20 for a,b in zip(positions,positions[1:])),(leg,positions)
        print(f'client leg={leg} lane={lane} from={positions[0]} to={positions[-1]} samples={len(positions)}')
    assert directions==[directions[0]*(-1 if i//3%2 else 1) for i in range(12)],directions
    print(f'W2 PASS client legs={len(runs)} floor={len(readings)} views={4*len(readings)} clipped=0 ignored=0 base={bases[0][0]}')

def main():
    if not os.environ.get('PRYORS_IN_QUEUE'):
        raise SystemExit('Run through Tools/RunTest.py -n 2')
    out = Path(tempfile.mkdtemp(prefix='porto-w2-unreal-', dir=ROOT/'output'))
    print(out, flush=True)
    exe = Path(os.environ.get('UE_ROOT','E:/EpicGames/UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
    jobs = {}
    def start(name, address, *args):
        jobs[name] = launch_game([str(exe), str(ROOT/'Pryors.uproject'), address, '-game', '-NullRHI',
            '-unattended', '-nosplash', '-nop4', '-NoSound', '-NoLiveCoding', '-NoAnalytics', '-NoSteam',
            '-forcelogflush', '-PryorsW2Check', '-ExecCmds=t.MaxFPS 45', '-NoCrashDialog','-NoMCP',
            f'-UserDir={out/name}', f'-abslog={out/name}.log', *args], cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
        print(name, jobs[name].pryors_module, flush=True)
    def wait(name, token, timeout=300):
        log = out/(name+'.log')
        until = time.monotonic()+timeout
        while time.monotonic()<until:
            data = log.read_text(errors='replace') if log.exists() else ''
            if any(p.poll() is not None for p in jobs.values()) or re.search('Error: W2|Fatal error|Ensure condition failed',data):
                raise RuntimeError('Check '+str(log))
            if token in data: return data
            time.sleep(1)
        raise TimeoutError(token)
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
            sock.bind(('127.0.0.1',0))
            port=sock.getsockname()[1]
        with startup_gate():
            start('host','/Game/Pryors/Maps/PortoGaia?listen?Profile=2',f'-port={port}','-MULTIHOME=127.0.0.1')
            wait('host',f'listening on port {port}')
            start('client',f'127.0.0.1:{port}?Profile=1')
            assert jobs['host'].pryors_module==jobs['client'].pryors_module
            (out/'module.sha256').write_text(hashlib.sha256(jobs['host'].pryors_module.read_bytes()).hexdigest())
        for name in jobs:wait(name,'W2 installed originals=91 fixtures=142')
        result=wait('host','W2_RESULT',600)
        print(*re.findall('W2 .*|W2_RESULT.*',result),sep='\n')
        time.sleep(1)
    finally:
        for p in reversed(list(jobs.values())):
            if p.poll() is None:p.terminate()
            p.wait()
    verify(*[(out/(role+'.log')).read_text(errors='replace') for role in ('host','client')])


if __name__=='__main__':
    main()

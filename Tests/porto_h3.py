"""H3 geometry checks. Engine: python Tools/RunTest.py -n 1 -- Tests/porto_h3.py --engine"""
import sys,time,json,math,struct,gzip,subprocess
from pathlib import Path
from tempfile import mkdtemp

from pryors_editor import launch_game

root=Path(__file__).resolve().parents[1]
src=root/'Assets/Environments/PortoH3'
river=root/'Assets/Maps/PortoGaia/River'
game=json.loads((river/'game.json').read_text('utf8'))
assert 363 in game['reserved']
site=next(s for s in game['sitios'] if s['id']==3)
assert abs(site['x']-157.083)<.001 and abs(site['y']-514.497)<.001 and site['z']==45
shapes=json.loads((src/'collision.json').read_text())
assert len(shapes)==130
counts=[]
for i in range(3):
    with gzip.open(src/f'level{i}.gz','rb') as f:
        sizes=json.loads(f.readline())
        assert all(size%120==0 for size in sizes.values())
        for size in sizes.values():
            data=f.read(size)
            assert len(data)==size
            for x,y,z,*rest in struct.iter_unpack('<10f',data):
                assert abs(x)<=1350.01 and abs(y)<=1350.01 and -21<z<590 and all(map(math.isfinite,rest))
        assert not f.read(1)
        counts.append(sum(sizes.values())//120)
assert counts[0]>counts[1]>counts[2]>5000
# Add the three movable furniture bodies in their closed positions.
shapes.extend([[-300,-180,45,48,80,90,0],[300,0,105,62,120,210,0],[-300,180,19,38,48,38,0]])
def check(a,b):
    steps=math.ceil(math.dist(a,b)/2)
    for i in range(steps+1):
        u,v=[p+(q-p)*i/steps for p,q in zip(a,b)]
        for x,y,z,w,d,h,angle in shapes:
            if z+h/2<=0 or z-h/2>187:continue
            assert not angle
            assert math.hypot(max(0,abs(u-x)-w/2),max(0,abs(v-y)-d/2))>=40,(u,v,x,y)
for s in (-1,1):
    check((65*s,-800),(65*s,800))
    check((0,65*s),(-700,65*s))
    check((0,104*s),(980,104*s))
    check((-855,0),(-855,665*s))
    check((645,0),(645,665*s))
print('H3_STATIC PASS',counts,len(shapes)-3,'fixed collision boxes')
if '--engine' in sys.argv:
    assert 'PRYORS_IN_QUEUE' in __import__('os').environ
    d=Path(mkdtemp(prefix='porto-h3-game-',dir=root/'output'))
    log=d/'play.log'
    cmd=d/'host.cmd'
    args=[r'E:\EpicGames\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe',str(root/'Pryors.uproject'),
          '/Game/Pryors/Maps/PortoGaia?listen?Profile=0','-game','-port=18783','-MULTIHOME=127.0.0.1',
          '-PryorsH3Check','-NoSteam','-unattended','-nosplash','-nop4','-NoLiveCoding','-NoAnalytics',
          '-NoSound','-nullrhi','-forcelogflush','-ModelContextProtocolPort=18784',
          f'-UserDir={d}/player',f'-abslog={log}',f'-PryorsBayProbe={cmd}']
    print(log,flush=True)
    proc=launch_game(args,cwd=root)
    try:
        until=time.monotonic()+240
        while proc.poll() is None and time.monotonic()<until:
            lines=log.read_text(errors='replace') if log.exists() else ''
            if 'H3_CHECK ' in lines:
                print(next(s for s in lines.splitlines() if 'H3_CHECK ' in s))
                assert 'H3_CHECK PASS' in lines
                break
            time.sleep(1)
        else:raise RuntimeError('No H3 probe result, check Development build and log')
    finally:
        if proc.poll() is None:
            cmd.write_text('quit now')
            try:proc.wait(20)
            except subprocess.TimeoutExpired:proc.terminate()

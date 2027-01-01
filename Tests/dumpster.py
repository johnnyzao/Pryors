"""Run via python Tools/RunTest.py -n 2 -- Tests/dumpster.py --development --port 19674."""
import re
import os
import statistics
import tempfile
import time
from pathlib import Path
import open_bay as bay

bay.folder = Path(tempfile.mkdtemp(prefix="dumpster-", dir=bay.OUTPUT))
print(bay.folder, flush=True)
launch = bay.launch_game
probe = """
import unreal as u
import time
from pathlib import Path
def run():
    task = Path(__file__).with_suffix('.task')
    last = {}
    def tick(dt):
        w = next((x for x in u.ObjectIterator(u.World) if x.get_name()=='TestZone' and u.GameplayStatics.get_player_pawn(x,0)), None) if not last else last['world']
        if not w:return
        if not last:
            bins = sorted(u.GameplayStatics.get_all_actors_of_class(w,u.PryorsDumpster),key=lambda b:b.get_actor_location().x)
            if len(bins)!=5:return
            last.update(world=w,bins=bins)
            u.log('DUMPSTER count=5')
        if task.exists():
            cmd=task.read_text().split()
            if len(cmd)!=2:return
            task.unlink()
            if cmd[0]=='arm':
                me=u.GameplayStatics.get_player_pawn(w,0)
                if last['owner']==task.stem:
                    last['user']=me
                else:
                    origin=last['target'].get_actor_location()
                    others=[x for x in u.GameplayStatics.get_all_actors_of_class(w,u.PryorsCharacter) if x!=me]
                    last['user']=min(others,key=lambda x:(x.get_actor_location()-origin).length())
                last.update(frames=[],name=cmd[1])
                return
            if cmd[0]=='finish':
                (task.parent/(task.stem+'_'+cmd[1]+'.csv')).write_text(
                    'frame,time,dt,angle,x,y,z,shot\\n'+'\\n'.join(last.pop('frames')))
                return
            if cmd[0]=='shot':
                last['shot']=cmd[1]
                u.SystemLibrary.execute_console_command(w,'Shot filename='+task.parent.as_posix()+'/'+cmd[1]+'_.png')
                return
            target=last['bins'][int(cmd[0])]
            last['target']=target
            pc=u.GameplayStatics.get_player_controller(w,0)
            me=u.GameplayStatics.get_player_pawn(w,0)
            f=target.get_actor_forward_vector()
            r=target.get_actor_right_vector()
            at=target.get_actor_location()+u.Vector(0,0,96)
            if 'host' in task.name:
                other=next(x for x in u.GameplayStatics.get_all_actors_of_class(w,u.PryorsCharacter) if x!=me and x.is_player_controlled())
                if cmd[1]=='block':me.set_actor_location(at+f*135,False,True)
                else:
                    user,watcher=(me,other) if cmd[1]=='host' else (other,me)
                    user.set_actor_location(at+f*135,False,True)
                    watcher.set_actor_location(at+f*370+r*95,False,True)
            if cmd[1]!='block':
                last['owner']=cmd[1]
            pc.set_control_rotation(u.Rotator(roll=0,pitch=-10,yaw=target.get_actor_rotation().yaw+180))
        if 'target' in last:
            lid=next(c for c in last['target'].get_components_by_class(u.StaticMeshComponent) if c.get_name()=='Lid')
            rotation=lid.get_editor_property('relative_rotation')
            angle=180-rotation.pitch if abs(rotation.roll)>90 else rotation.pitch
            if 'frames' in last:
                target=last['target']
                d=last['user'].get_actor_location()-target.get_actor_location()
                f=target.get_actor_forward_vector()
                x=d.x*f.x+d.y*f.y
                y=d.y*f.x-d.x*f.y
                frames=last['frames']
                frames.append('%d,%.6f,%.6f,%.2f,%.2f,%.2f,%.2f,%s'%(
                    len(frames),time.perf_counter(),dt,angle,x,y,d.z,last.pop('shot','')))
            if angle!=last.get('angle'):
                u.log('DUMPSTER lid=%.2f'%angle)
                last['angle']=angle
    u.register_slate_post_tick_callback(tick)
run()
"""

def with_probe(args, **kw):
    who = 'host' if '?listen' in str(args) else 'guest'
    script = bay.folder / (who+'.py')
    script.write_text(probe)
    options={'-ResX=1152':'-ResX=960','-ResY=720':'-ResY=600'}
    return launch([str(a)+',py '+script.as_posix() if str(a).startswith('-ExecCmds=') else options.get(str(a),a) for a in args], **kw)

bay.launch_game = with_probe
flags = ['-LockerTest','-multiprocess','-NoSaveConfig','-NoAssetRegistryCacheWrite']
players = ('host','guest')

def place(i, who):
    for p in players:
        command(p,f'{i} {who}')
    time.sleep(2)

def command(p, action):
    task = bay.folder / (p+'.task')
    limit = time.monotonic()+8
    while task.exists():
        if time.monotonic()>limit:
            raise TimeoutError((p, action))
        time.sleep(.01)
    pending = task.with_suffix('.tmp')
    pending.write_text(action)
    pending.replace(task)

step = re.compile(r'DUMPSTER_STEP enter=(\d) local=(\d) age=([\d.]+) '
                  r'x=([-\d.]+) y=([-\d.]+) z=([-\d.]+) pitch=([-\d.]+)')

def travel(i, who, entering, timestamps=None):
    direction = 'enter' if entering else 'exit'
    name = f'{i}_{direction}'
    minimum_age = 2.1 if entering else .875
    if timestamps is None:
        timestamps = (.92, 1.48, 1.85) if entering else (.23, .38, .62)
        if os.environ.get('PRYORS_DUMPSTER_TIMING') == '1':
            # Synchronous screenshots can stall the renderer for the entire crossing.
            timestamps = ()
    pending = {p:list(timestamps) for p in players}
    positions = {}
    captures = []
    for p in players:
        command(p, 'arm '+name)
        positions[p] = (bay.folder/(p+'.log')).stat().st_size
    time.sleep(.25)
    bay.send(who,'locker use down',delay=0)
    start = time.monotonic()
    released = False
    samples = {p:[] for p in players}
    while time.monotonic()-start < 12:
        if not released and time.monotonic()-start>.85:
            bay.send(who,'locker use up',delay=0)
            released = True
        for p in players:
            with (bay.folder/(p+'.log')).open('rb') as log:
                log.seek(positions[p])
                lines = log.read()
                end = lines.rfind(b'\n')+1
                positions[p] += end
            for match in step.finditer(lines[:end].decode(errors='replace')):
                entry, local, age, x, y, z, pitch = map(float,match.groups())
                if entry != entering or local != (who==p):
                    continue
                samples[p].append((age,x,y,z,pitch))
            if not samples[p]:
                continue
            age = samples[p][-1][0]
            if pending[p] and age>=pending[p][0]:
                target = pending[p].pop(0)
                shot = f'{p}_{name}_{target:.2f}_{age:.3f}'
                command(p,'shot '+shot)
                captures.append(shot)
        if released and time.monotonic()-start>=3.3 and all(s and s[-1][0]>=minimum_age for s in samples.values()):
            break
        time.sleep(.01)
    time.sleep(.45)
    for p in players:
        command(p,'finish '+name)
    for p in players:
        path = bay.folder / f'{p}_{name}.csv'
        limit = time.monotonic()+8
        while not path.exists() and time.monotonic()<limit:
            time.sleep(.05)
        frames = path.read_text().splitlines()[1:]
        times = [float(row.split(',')[1]) for row in frames]
        assert len(times)>2, (p,name,'missing frame samples')
        fps = (len(times)-1)/(times[-1]-times[0])
        dt = [1000*(b-a) for a,b in zip(times,times[1:])]
        s = samples[p]
        print(p,name,'frames',len(s),'fps',round(fps,1),'median_ms',round(statistics.median(dt),1),
              'max_ms',round(max(dt),1),'samples',s[:1],s[-1:],flush=True)
        # A proxy can receive the final state before its next motion tick.
        # Verify the landing from the actor transform after replication as well as the crossing.
        assert s and s[0][0]<.35 and s[-1][0]>=minimum_age, (p,name,'incomplete motion',s[:1],s[-1:])
        if not entering:
            assert s[0][0] >= 0 and s[-1][0] < 1.2, (p,name,'exit timing',s[:1],s[-1:])
        x,y,z=map(float,frames[-1].split(',')[4:7])
        assert (abs(x)<3 and abs(y)<3 if entering else x>=80) and abs(z-94)<12, (p,name,'landing',x,y,z)
        assert max(row[3] for row in s)-min(row[3] for row in s)>70, (p,name,'no climb')
        open_samples = [row for row in s if .98<=row[0]<=2.0] if entering else [row for row in s if .17<=row[0]<=.59]
        assert open_samples and min(row[4] for row in open_samples)>95, (p,name,'lid not open at crossing')
        assert not pending[p],(p,name,'missing intermediate captures',pending[p])
        angles = [float(row.split(',')[3]) for row in frames]
        assert max(angles)>90 and abs(angles[-1])<1,(p,name,'lid travel',max(angles),angles[-1])
    for shot in captures:
        assert list(bay.folder.glob(shot+'_*.png')), (shot,'missing capture')
    check(who if entering else None)

def baseline(i):
    # Same viewpoint and renderer as entry, without screenshot requests.
    name = f'{i}_idle'
    for p in players:
        command(p,'arm '+name)
    time.sleep(2.4)
    for p in players:
        command(p,'finish '+name)
    for p in players:
        path = bay.folder / f'{p}_{name}.csv'
        limit = time.monotonic()+8
        while not path.exists() and time.monotonic()<limit:
            time.sleep(.05)
        times = [float(row.split(',')[1]) for row in path.read_text().splitlines()[1:]]
        assert len(times)>2,(p,name,'missing baseline')
        print(p,name,'fps',round((len(times)-1)/(times[-1]-times[0]),1),
              'median_ms',round(1000*statistics.median(b-a for a,b in zip(times,times[1:])),1),flush=True)

def check(inside=None):
    for p in players:
        key='state'+str(time.monotonic_ns())
        bay.send(p,'locker '+key)
        line=next(s for s in bay.tail(p) if 'LOCKER_TEST '+key in s)
        print(p,line,flush=True)
        n=int(bool(inside))
        assert f'inside={n} hidden={n} self={int(inside==p)}' in line

def use(p):
    bay.send(p,'locker use down',delay=.85)
    bay.send(p,'locker use up',delay=.6)
    time.sleep(1.2)

def photo(p,name):
    src=bay.folder/(p+'.cmd.png')
    bay.send(p,'shot '+name)
    for _ in range(60):
        if src.exists() and src.stat().st_size:
            time.sleep(.25)
            src.rename(bay.folder/(name+'.png'))
            return
        time.sleep(.2)
    raise TimeoutError(name)


def main():
    try:
        bay.start('host','/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1?listen?MaxPlayers=3?PryorsName=Host',
                  *flags,f'-port={bay.args.port}','-MULTIHOME=127.0.0.1',render=True)
        bay.wait('host','PRYORS_TESTZONE_STATE .*humans=1',180)
        bay.start('guest',bay.endpoint+'?Profile=0?PryorsName=Guest',*flags,render=True)
        for p in players:
            bay.wait(p,'PRYORS_TESTZONE_STATE .*humans=2',150)
        time.sleep(3)
        for i in (0,1,3,4,2):
            who='guest' if i in (2,1,4) else 'host'
            print('Testing',i,who,flush=True)
            place(i,who)
            check()
            if i==2:
                photo('host','before')
                photo('guest','prompt')
            photo(who,'entry'+str(i))
            baseline(i)
            travel(i,who,True)
            if i==2:
                photo('host','outside')
                photo('guest','inside')
                bay.send('guest','locker orbit')
                place(i,'block')
                use('host')
                check(who)
            travel(i,who,False)
            if i==2:
                line=next(s for s in reversed(bay.tail('guest')) if 'LOCKER_TEST state' in s)
                x,y=map(int,re.search(r'x=(-?\d+) y=(-?\d+)',line).groups())
                assert (x+180)**2+(y-1710)**2>=82**2,('blocked exit',x,y)
            if i==2:photo('host','after')
        for p in players:
            log=(bay.folder/(p+'.log')).read_text(errors='replace')
            assert 'DUMPSTER count=5' in log
            angles=[float(s.split('DUMPSTER lid=')[1]) for s in log.splitlines() if 'DUMPSTER lid=' in s]
            assert max(angles)>90 and abs(angles[-1])<1
        print('PASS five dumpsters, both owners, exclusivity, alternate exit and replicated lids')
    finally:
        for proc in bay.sessions.values():
            if proc.poll() is None:proc.terminate()
            proc.wait(30)


if __name__ == '__main__':
    main()

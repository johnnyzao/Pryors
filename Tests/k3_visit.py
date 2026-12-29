"""Run through Tools/RunTest.py -n 2 -- Tests/k3_visit.py --development --port 18683."""
import re
import time
import uuid
from collections import namedtuple
from concurrent.futures import ThreadPoolExecutor
from itertools import count
import open_bay as bay
from furniture_capture import capture_shot

seq=count()
Row=namedtuple('Row','x y z stock slot bag side')
pattern=re.compile('K3_CHECK '+r' '.join([r'(-?\d+)']*7))
host='shopper'
guest='visitor'

def send(action,delay=.5,who=host):
    bay.send(who,action,delay)

def state(who=host):
    path=bay.folder/(who+'.log')
    offset=path.stat().st_size
    send('k3 state'+str(next(seq)),.12,who)
    for _ in range(120):
        with path.open('rb') as f:
            f.seek(offset)
            m=pattern.search(f.read().decode(errors='replace'))
        if m:
            row=Row(*map(int,m.groups()))
            print(who,row,flush=True)
            return row
        time.sleep(.12)
    raise TimeoutError((who,'no shop response'))

def shot(name):
    capture_shot(bay.folder,host,bay.send,name)

def cross(inbound,fast):
    send('k3 '+('street' if inbound else 'inside'),1)
    if fast:send('k3 run')
    before=state()
    send('walk on',.35)
    try:
        for _ in range(24):
            now=state()
            if now.y<460 if inbound else now.y>615:break
    finally:
        send('walk off',.3)
        if fast:send('k3 stop')
    assert abs(now.x)<185 and 65<now.z<145 and (now.y<460 if inbound else now.y>615),(before,now)
    return before.side

def stairs(side,fast,down):
    send('k3 '+('down' if down else '')+side,1)
    if fast:send('k3 run')
    sign=-1 if side=='west' else 1
    send('walk on',.35)
    try:
        for _ in range(50):
            here=state()
            if sign*here.x>820 if down else sign*here.x<180:break
    finally:
        send('walk off',.25)
        if fast:send('k3 stop')
    assert 605<here.y<770,here
    if down:assert sign*here.x>820 and here.z<-70,here
    else:assert abs(here.x)<210 and 65<here.z<145,here

def take(spot,target):
    send('k3 '+spot,1.3)
    for _ in range(12):
        send('k3 seek'+str(target),.4)
        before=state()
        if before.slot==target:break
    shot(spot)
    assert before.slot==target,(spot,before,target)
    send('tap use',1.25)
    after=state()
    assert after.stock==before.stock-1 and after.bag==before.bag+1 and after.slot!=target,(before,after)
    shot(spot+'-taken')

def check_network_floor(folder):
    results=[]
    failures=0
    for who in (host,guest):
        lines=(folder/(who+'.log')).read_text(encoding='utf8',errors='replace').splitlines()
        assert any('K3 River 356 at ' in line and 'removed=0' in line for line in lines),who
        assert any('BAY_STATE' in line and 'players=2 ' in line for line in lines),who
        sides=[int(m[7]) for line in lines if (m:=pattern.search(line))]
        assert sides and min(sides)<-15 and max(sides)>15,(who,sides)
        unsupported=sum('PryorsMarket_' in line and 'NOT Supported' in line for line in lines)
        ignored=sum('ignoring server correction' in line for line in lines)
        errors=sum(any(term in line for term in ('Fatal error:', 'Ensure condition failed', 'LogNet: Error:',
                    'Unresolved ArchetypeGUID', 'Failed to find object with outer')) for line in lines)
        failures+=unsupported+ignored+errors
        results.append(f'{who} unsupported market components={unsupported}, ignored corrections={ignored}, errors={errors}')
    print(*results,sep='\n',flush=True)
    if failures:
        raise AssertionError(results)
    return results

def paired(pool):
    return tuple(pool.map(state,(host,guest)))

def together(action,delay=.55):
    send(action,.003,guest)
    send(action,delay)

def crossing(pool,reverse,expected,record):
    name='sprint' if reverse else 'walk'
    if reverse:
        send('k3 in',.01,guest)
        send('k3 out',.8)
        together('k3 switch',1.2)
    a,b=paired(pool)
    record(f'{name} start {a} {b}')
    def passed(r,out):
        return r.y>615 if out else r.y<460
    assert passed(a,not reverse) and passed(b,reverse),(a,b)
    assert a.x<0<b.x and a.side*b.side>0 and abs(b.side)>15,(a,b)
    if reverse:together('k3 run')
    together('walk on',.30)
    try:
        for _ in range(18):
            one,two=paired(pool)
            record(f'{name} moving {one} {two}')
            assert -185<one.x<0<two.x<185 and 82<one.z<113 and 82<two.z<113,(one,two)
            if passed(one,reverse) and passed(two,not reverse):break
    finally:
        together('walk off',.5)
        if reverse:together('k3 stop')
    time.sleep(.65)
    stable=paired(pool)
    for ha,cl in ((one,two),stable):
        assert passed(ha,reverse) and passed(cl,not reverse),(ha,cl)
        assert -185<ha.x<0<cl.x<185 and 82<ha.z<113 and 82<cl.z<113,(ha,cl)
        assert a.side*ha.side>0 and b.side*cl.side>0 and ha.stock==cl.stock==expected,(ha,cl)
    record(f'PASS {name} simultaneous crossing, settled {stable}')
    return a.side,b.side

def check_pair(expected,record=print):
    with ThreadPoolExecutor(max_workers=2) as pool:
        right=crossing(pool,False,expected,record)
        left=crossing(pool,True,expected,record)
        assert all(r*l<0 for r,l in zip(right,left)),(right,left)
    record(f'PASS K3 host and client camera sides {right} {left}')
    for row in check_network_floor(bay.folder):
        record('PASS '+row)

def run():
    flags=['-multiprocess','-NoSaveConfig','-NoAssetRegistryCacheWrite','-K3Visit','-HeistTest','-NoSteam']
    bay.start(host,'/Game/Pryors/Maps/PortoGaia?listen?Profile=0',f'-port={bay.args.port}','-MULTIHOME=127.0.0.1',*flags,render=True)
    bay.wait(host,'job=0 ',480)
    contents=(bay.folder/(host+'.log')).read_text(encoding='utf8',errors='replace')
    assert 'MARKET_HALL displays=18 products=15 stock=1051' in contents
    assert 'K3 River 356 at' in contents and 'K3 shell missing' not in contents
    time.sleep(4)
    send('k3 street',1.5)
    assert state().stock==1051
    shot('entrance')
    for side in ('west','east'):
        for down in (False,True):stairs(side,False,down)
    a=cross(True,False)
    cross(False,False)
    send('k3 switch',1)
    for side in ('west','east'):
        for down in (False,True):stairs(side,True,down)
    b=cross(True,True)
    cross(False,True)
    assert a*b<0,(a,b)
    send('k3 switch',1)
    take('cold',3*64+36)
    take('bay',13*64+35)
    send('k3 street',1)
    bay.start(guest,bay.endpoint+'?Profile=0',*flags,render=True)
    bay.wait(guest,'job=0 ',360)
    time.sleep(4)
    send('k3 pair',2)
    send('k3 out',.8,guest)
    assert state(guest).stock==1049
    check_pair(1049)
    print('PASS K3 both directions, shoulders, two pickups, late join and crossing',flush=True)

if __name__=='__main__':
    bay.folder=bay.OUTPUT/('k3-'+uuid.uuid4().hex[:12])
    bay.folder.mkdir()
    print(bay.folder,flush=True)
    try:run()
    finally:
        for game in bay.sessions.values():
            if game.poll() is None:game.terminate()
            game.wait(30)

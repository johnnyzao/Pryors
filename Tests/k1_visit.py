"""Run via Tools/RunTest.py -n 2 -- Tests/k1_visit.py --development --port 18676 [--network-only]."""
import re
import sys
import time
import uuid
import hashlib
from collections import namedtuple
from itertools import count
network_only='--network-only' in sys.argv
if network_only:sys.argv.remove('--network-only')
import open_bay as bay
from furniture_capture import capture_shot

seq=count()
Row=namedtuple('Row','x y z stock slot bag side')
pattern=re.compile('K1_CHECK '+r' '.join([r'(-?\d+)']*7))
host='shopper'
guest='visitor'

def send(action,delay=.5,who=host):
    bay.send(who,action,delay)

def state(who=host):
    path=bay.folder/(who+'.log')
    offset=path.stat().st_size
    send('k1 state'+str(next(seq)),.12,who)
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
    if not network_only:capture_shot(bay.folder,host,bay.send,name)

def check_network_logs(folder):
    bad=re.compile(r'ignoring server correction|could not resolve .*movement base|'
                   r'PryorsMarket_.*NOT Supported|CreateSavedMove: Hit limit|'
                   r'Fatal error:|Ensure condition failed|Market missing ',re.I)
    for who in (guest,host):
        log=(folder/(who+'.log')).read_text(encoding='utf8',errors='replace')
        assert 'MARKET_HALL displays=41 products=15 stock=2274' in log,who
        assert ('Welcomed by server (Level: /Game/Pryors/Maps/PortoGaia' if who==guest else 'Join succeeded:') in log,who
        errors=[line for line in log.splitlines() if bad.search(line)]
        if errors:raise AssertionError((who,len(errors),errors[0]))
        print(who,'PASS K1 no unsupported market base or ignored corrections',flush=True)

def floor(who,peer=False):
    path=bay.folder/(who+'.log')
    offset=path.stat().st_size
    send(('k1 peer' if peer else 'k1 floor')+str(next(seq)),.15,who)
    for _ in range(80):
        with path.open('rb') as f:
            f.seek(offset)
            match=re.search(rb'K1_FLOOR (-?\d+) (-?\d+) (-?\d+) (\d) (\d) (\d) (\S+)',f.read())
        if match:
            data=tuple(map(int,match.groups()[:6]))+(match[7].decode(),)
            print(who,'peer' if peer else 'local','floor',data,flush=True)
            assert data[3] and 80<data[2]<120,data
            if data[1]<740:assert data[4:6]==(1,1),data
            return data
        time.sleep(.15)
    raise TimeoutError((who,peer,'no floor sample'))

def compare_peers():
    floor(host)
    local,remote=floor(guest),floor(host,True)
    assert max(abs(a-b) for a,b in zip(local[:3],remote[:3]))<10,(local,remote)
    assert local[4:]==remote[4:],(local,remote)

def crossing(back):
    send('walk on',.01,guest)
    send('walk on',.4)
    def arrived(a,b):
        return (a.y>1060 and b.y<740) if back else (a.y<740 and b.y>1060)
    try:
        for _ in range(32):
            one,two=state(),state(guest)
            assert abs(one.x+95)<50 and abs(two.x-95)<50 and 80<one.z<120 and 80<two.z<120,(one,two)
            if arrived(one,two):break
    finally:
        send('walk off',.01)
        send('walk off',1,guest)
    one,two=state(),state(guest)
    assert arrived(one,two) and one.stock==two.stock==2272,(one,two)
    assert (max(one.side,two.side)<-20 if back else min(one.side,two.side)>20),(one,two)
    compare_peers()

def cross(inbound,fast):
    send('k1 '+('street' if inbound else 'inside'),1)
    if fast:send('k1 run')
    before=state()
    send('walk on',.35)
    try:
        for _ in range(24):
            now=state()
            if now.y<650 if inbound else now.y>1080:break
    finally:
        send('walk off',.3)
        if fast:send('k1 stop')
    assert abs(now.x)<185 and 65<now.z<145 and (now.y<650 if inbound else now.y>1080),(before,now)
    return before.side

def check_rack():
    send('k1 bay',1.25)
    before=state()
    send('walk on',1.2)
    try:
        at=state()
        time.sleep(.5)
        held=state()
    finally:
        send('walk off',.4)
    assert before.x-at.x>20 and -330<held.x<-290 and abs(at.x-held.x)<5,(before,at,held)
    assert abs(held.y+57)<12 and 85<held.z<110,held
    print('PASS K1 solid rack',flush=True)

def take(spot,target):
    send('k1 '+spot,1.3)
    for _ in range(20):
        send('k1 seek'+str(target),.4)
        before=state()
        if before.slot==target:break
    shot(spot)
    assert before.slot==target,(spot,before,target)
    send('tap use',1.25)
    after=state()
    assert after.stock==before.stock-1 and after.bag==before.bag+1 and after.slot!=target,(before,after)
    shot(spot+'-taken')

def solo():
    shot('entrance')
    send('k1 out',.8)
    send('walk on',2.4)
    send('walk off',.45)
    send('k1 in',1)
    shot('sign')
    # Complement the initial right-walk and left-sprint visit.
    a=cross(True,True)
    shot('inside-right')
    cross(False,True)
    send('k1 switch',1)
    b=cross(True,False)
    shot('inside-left')
    cross(False,False)
    assert a*b<0,(a,b)
    send('k1 switch',1)
    print('PASS K1 right sprint and left walk in both directions',flush=True)
    check_rack()

def run():
    flags=['-multiprocess','-NoSaveConfig','-NoAssetRegistryCacheWrite','-K1Visit','-HeistTest','-NoSteam']
    bay.start(host,'/Game/Pryors/Maps/PortoGaia?listen?Profile=0',f'-port={bay.args.port}','-MULTIHOME=127.0.0.1',*flags,render=not network_only)
    module=bay.sessions[host].pryors_module
    digest=hashlib.sha256(module.read_bytes()).hexdigest()
    print(host,bay.sessions[host].pid,module,digest,flush=True)
    bay.wait(host,'job=0 ',480)
    time.sleep(4)
    send('k1 street',1.5)
    assert state().stock==2274
    if not network_only:solo()
    take('cold',5*64+36)
    take('bay',18*64+35)
    send('k1 street',1)
    bay.start(guest,bay.endpoint+'?Profile=0',*flags,render=False)
    assert bay.sessions[guest].pryors_module==module and hashlib.sha256(module.read_bytes()).hexdigest()==digest
    print(guest,bay.sessions[guest].pid,module,digest,flush=True)
    bay.wait(guest,'job=0 ',360)
    time.sleep(4)
    send('k1 pair',2)
    send('k1 in',.5)
    send('k1 out',.8,guest)
    late=state(guest)
    if abs(late.y-470)>80 or abs(late.x-95)>50:
        send('k1 pair',2)
        send('k1 out',.8,guest)
        late=state(guest)
    assert late.stock==2272 and abs(late.x-95)<50 and abs(late.y-470)<80,late
    assert state().stock==2272
    compare_peers()
    crossing(False)
    send('k1 switch',.15)
    send('k1 switch',.5,guest)
    send('k1 out',.4)
    send('k1 in',.8,guest)
    crossing(True)
    check_network_logs(bay.folder)
    assert hashlib.sha256(module.read_bytes()).hexdigest()==digest
    print('PASS K1 two pickups, late join, both shoulders and two-way network crossing',flush=True)

if __name__=='__main__':
    bay.folder=bay.OUTPUT/('k1-'+uuid.uuid4().hex[:12])
    bay.folder.mkdir()
    print(bay.folder,flush=True)
    try:run()
    finally:
        for game in bay.sessions.values():
            if game.poll() is None:game.terminate()
            game.wait(30)

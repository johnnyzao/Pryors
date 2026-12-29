"""Run through Tools/RunTest.py -n 2 -- Tests/k2_visit.py --development --port 18678."""
import re
import time
import uuid
from collections import namedtuple
from itertools import count
import open_bay as bay
from furniture_capture import capture_shot

seq=count()
Row=namedtuple('Row','x y z stock slot bag side')
pattern=re.compile('K2_CHECK '+r' '.join([r'(-?\d+)']*7))
host='shopper'
guest='visitor'

def send(action,delay=.5,who=host):
    bay.send(who,action,delay)

def state(who=host):
    path=bay.folder/(who+'.log')
    offset=path.stat().st_size
    send('k2 state'+str(next(seq)),.12,who)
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
    send('k2 '+('street' if inbound else 'inside'),1)
    if fast:send('k2 run')
    before=state()
    send('walk on',.35)
    try:
        for _ in range(24):
            now=state()
            if now.y<965 if inbound else now.y>1350:break
    finally:
        send('walk off',.3)
        if fast:send('k2 stop')
    assert abs(now.x)<185 and 65<now.z<145 and (now.y<965 if inbound else now.y>1350),(before,now)
    return before.side

def verify_door():
    shot('entrance')
    a=cross(True,False)
    shot('inside-right')
    cross(False,False)
    send('k2 switch',1)
    b=cross(True,True)
    shot('inside-left')
    cross(False,True)
    assert a*b<0,(a,b)
    send('k2 switch',1)
    print('PASS K2 both directions and shoulders',flush=True)

def check_rack_collision():
    send('k2 bay',1)
    before=state()
    send('walk on',1)
    try:
        at=state()
        time.sleep(.5)
        held=state()
    finally:
        send('walk off',.3)
    assert before.x-at.x>20 and -220<held.x<-175 and abs(at.x-held.x)<5,(before,at,held)
    assert abs(held.y+667)<12 and 85<held.z<110,held
    print('PASS K2 solid rack',flush=True)

def take(spot,target):
    send('k2 '+spot,1.3)
    for _ in range(20):
        send('k2 seek'+str(target),.4)
        before=state()
        if before.slot==target:break
    shot(spot)
    assert before.slot==target,(spot,before,target)
    send('tap use',1.25)
    after=state()
    assert after.stock==before.stock-1 and after.bag==before.bag+1 and after.slot!=target,(before,after)
    shot(spot+'-taken')

def run():
    flags=['-multiprocess','-NoSaveConfig','-NoAssetRegistryCacheWrite','-K2Visit','-HeistTest','-NoSteam']
    bay.start(host,'/Game/Pryors/Maps/PortoGaia?listen?Profile=0',f'-port={bay.args.port}','-MULTIHOME=127.0.0.1',*flags,render=True)
    bay.wait(host,'job=0 ',480)
    contents=(bay.folder/(host+'.log')).read_text(encoding='utf8',errors='replace')
    assert 'MARKET_HALL displays=64 products=15 stock=3608' in contents
    assert 'Market missing /Game/Pryors/Environments/Interiors/CornerMarket/SM_K2Hall' not in contents
    time.sleep(4)
    send('k2 street',1.5)
    assert state().stock==3608
    import os
    network_only=os.environ.get('PRYORS_K2_NETWORK_ONLY')=='1'
    if not network_only and not os.environ.get('PRYORS_K2_SKIP_DOOR'):
        verify_door()
    if not network_only:
        check_rack_collision()
    take('cold',5*64+36)
    if not network_only:
        take('bay',12*64+35)
    send('k2 street',1)
    bay.start(guest,bay.endpoint+'?Profile=0',*flags,render=True)
    bay.wait(guest,'job=0 ',360)
    time.sleep(4)
    send('k2 pair',2)
    send('k2 out',.8,guest)
    start=state(guest)
    assert start.stock==(3607 if network_only else 3606),start
    assert abs(start.x-95)<20 and abs(start.y-760)<20 and 85<start.z<110,start
    send('k2 switch',1,guest)
    switched=state(guest)
    assert start.side*switched.side<0 and min(abs(start.side),abs(switched.side))>30,(start,switched)
    print('PASS K2 guest replicated stock and shoulders',flush=True)
    send('walk on',.01,guest)
    send('walk on',.35)
    for _ in range(14):
        one,two=state(),state(guest)
        assert abs(one.x+95)<40 and abs(two.x-95)<40 and 85<one.z<110 and 85<two.z<110,(one,two)
        if one.y<970 and two.y>1340:break
    send('walk off')
    send('walk off',.5,guest)
    assert one.y<970 and two.y>1340,(one,two)
    for who in (host,guest):
        lines=(bay.folder/(who+'.log')).read_text(encoding='utf8',errors='replace').splitlines()
        errors=[line for line in lines if ('PryorsMarket_' in line and 'NOT Supported' in line)
                or 'could not resolve the new relative movement base' in line]
        assert not errors,(who,len(errors),errors[:2])
    print('PASS K2 no unresolved movement bases or unsupported market components',flush=True)
    print('PASS K2 late join and crossing' if network_only else
          'PASS K2 rack collision, two pickups, late join and crossing',flush=True)

if __name__=='__main__':
    bay.folder=bay.OUTPUT/('k2-'+uuid.uuid4().hex[:12])
    bay.folder.mkdir()
    print(bay.folder,flush=True)
    try:run()
    finally:
        for game in bay.sessions.values():
            if game.poll() is None:game.terminate()
            game.wait(30)

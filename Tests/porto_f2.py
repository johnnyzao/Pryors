import json, math, collections
from pathlib import Path
root=Path(__file__).resolve().parents[1]
env=root/'Assets/Environments'
out=env/'Pharmacy/F2'
read=lambda p: json.loads(p.read_bytes())
names={0:'DrawerChest',9:'CashRegister',10:'ShopShelf',11:'GlassCase',15:'FilingCabinet',17:'PharmacyCabinet',18:'NursingCart',36:'Counter'}
boxes=[b for b in read(out/'level_collision.json')['boxes_cm'] if b[2]<190 and b[5]>5]
targets=[]
for i,p in enumerate(read(out/'fixtures.json')):
    name=names[p['model']]
    w,d,h=read(env/'Interiors'/name/'boxes.json')['size']
    x,y,z=-100*p['x'],100*p['y'],100*p['z']
    a=math.radians(p['yaw'])
    for side in ([1,-1] if name=='Counter' else [1]):
        targets.append((i,name,round((x+side*math.cos(a)*(d/2+74))/5)*5,round((y+side*math.sin(a)*(d/2+74))/5)*5))
    if p['yaw']%180==0:w,d=d,w
    q=[x-w/2,y-d/2,z,x+w/2,y+d/2,z+h]
    for b in boxes:
        if min(min(q[k+3],b[k+3])-max(q[k],b[k]) for k in range(3))>.5: raise AssertionError((i,name,q,b))
    boxes.append(q)
for r in (45,90):
    block=set()
    for a,b,_,c,d,_ in boxes:
        for x in range(math.floor((a-r)/5)*5,math.ceil(c+r+1),5):
            for y in range(math.floor((b-r)/5)*5,math.ceil(d+r+1),5):
                if max(a-x,0,x-c)**2+max(b-y,0,y-d)**2<r*r:block.add((x,y))
    queue=collections.deque([(0,-1550)])
    seen=set(queue)
    while queue:
        a,b=queue.popleft()
        for p in ((a+5,b),(a-5,b),(a,b+5),(a,b-5)):
            if abs(p[0])<1490 and -1600<p[1]<1300 and p not in block and p not in seen:
                queue.append(p)
                seen.add(p)
    assert all((0,y) in seen for y in range(-1500,1150,5))
    assert all((x,1050) in seen for x in (-720,720))
    print('Diameter',2*r,'central route',all((0,y) in seen for y in range(-1500,1150,5)),'rear bays',[(x,1050) in seen for x in (-720,720)])
    if r==45:
        print('missed targets of',len(targets),[t for t in targets if t[2:] not in seen])
        print('straight lanes',[(x,all((x,y) in seen for y in range(-1500,1150,5))) for x in (-130,130)])

        assert len(targets)==93 and all(t[2:] in seen for t in targets)
        assert all((x,y) in seen for x in (-130,130) for y in range(-1500,1150,5))
building=read(root/'Assets/Maps/PortoGaia/River/layout.json')['buildings'][431]
a,b,c,d=building['p'][:4]
plan=read(out/'placement.json')
assert math.dist(plan['origin_cm'],[(a[0]+c[0])*50,(a[1]+c[1])*50,building['base']*100])<.01
assert math.dist(a,b)>30.58 and math.dist(b,c)>26.91
assert abs(plan['yaw']-math.degrees(math.atan2(a[1]-b[1],a[0]-b[0])))<.001
source=(root/'Source/Pryors/Gameplay/Modes/Simulation/PryorsPortoF2.inl').read_text()
for p in read(out/'fixtures.json'):
    assert '{%d,%.1f,%.1f,%.1f,%d},'%(p['model'],-100*p['x'],100*p['y'],100*p['z'],p['yaw']) in source
assert source.count('FVector(')==25
print('PASS F2 pose, lights, fixtures and routes')

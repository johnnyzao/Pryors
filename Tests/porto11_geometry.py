"""Check both bookshop stair paths against the exported simple collision in centimetres."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT/'Assets/Environments/Porto11'
boxes = json.loads((ART/'collision.json').read_text())
routes = json.loads((ART/'routes.json').read_text())
for slot,path in json.loads((ART/'materials.json').read_text()).items():
    if slot!='P11_Atlas':
        assert (ROOT/'Content'/(path.removeprefix('/Game/')+'.uasset')).exists(),path
for x,y,z,w,d,h in boxes:
    assert min(w,d,h)>0 and abs(x)+w/2<=1700.1 and abs(y)+d/2<=1000.1,(x,y,z,w,d,h)
assert len(routes)==2
for route in routes:
    assert route[0][1]>1000 and route[-1][2]==408
    samples = 0
    last = None
    for start,end in zip(route,route[1:]):
        n = math.ceil(math.dist(start,end)/5)
        for i in range(n+1):
            x,y,z = [a+(b-a)*i/n for a,b in zip(start,end)]
            if y>1000:
                continue
            floors = [c+h/2 for a,b,c,w,d,h in boxes if abs(x-a)<=w/2+.01
                      and abs(y-b)<=d/2+.01 and abs(c+h/2-z)<30]
            assert floors,('missing floor',x,y,z)
            floor = max(floors)
            assert last is None or abs(floor-last)<=20,(last,floor,x,y)
            last = floor
            for a,b,c,w,d,h in boxes:
                # Sweep a 42 cm radius, 96 cm half-height capsule above the tread.
                dx = max(0,abs(x-a)-w/2)
                dy = max(0,abs(y-b)-d/2)
                dz = max(0,abs(floor+113-c)-h/2-54)
                assert dx*dx+dy*dy+dz*dz>=42**2-.01,('blocked',x,y,floor,a,b,c,w,d,h)
            samples+=1
    print('PASS',samples,'floor and clearance samples')

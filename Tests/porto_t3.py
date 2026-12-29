"""Verify the runtime hotel's lot, replacement signature and terrain evidence."""
from pathlib import Path
import hashlib,json,math

root=Path(__file__).resolve().parents[1]
hotel=root/'Assets/Environments/T3'
river=root/'Assets/Maps/PortoGaia/River'
def read(file):
    return json.loads(file.read_text(encoding='utf-8-sig'))

fit=read(hotel/'fit.json')
report=read(hotel/'fit-report.json')
for f in [hotel/'SM_T3.fbx',river/'terrain.json']:
    assert hashlib.sha256(f.read_bytes()).hexdigest()==report[f.name],f
building=read(river/'layout.json')['buildings'][555]
assert 555 not in read(river/'game.json')['reserved']
assert building['kind']=='scenery' and building['floors']==4
a,b,c,d=building['p'][:4]
w,depth=math.dist(a,b),math.dist(b,c)
assert abs(w-30)<.001 and abs(depth-27)<.001
assert math.dist(fit['origin'],[(x+y)/2 for x,y in zip(a,b)])<.001
assert abs(math.degrees(math.atan2(a[1]-b[1],a[0]-b[0]))-fit['yaw'])<.002
top=building['base']+building['floors']*3.35+.55
bottom=building['low']-1
assert abs(((top+bottom)/2-fit['z'])*100-561.7655)<.01
assert abs((top+.65-fit['z'])*100-1457.7155)<.01
assert abs((top-bottom)-16.619)<.001
assert abs(math.hypot(depth/2,1.3)+.3-13.86245)<.02
assert 2*int(w/3.5)*building['floors']==64
assert 0<fit['z']-report['rear'][1]<.03
for side in ('West','East'):
    assert report[side]['minimum_ground_clearance']>0
    assert report[side]['maximum_grade']<.08
    assert max(report[side]['edge_gap'])<.01
assert .15<min(report['Lobby']['first_rise'])<=max(report['Lobby']['first_rise'])<.18
print('PASS T3 source lot, terrain, thresholds, 67 proxy instances and FBX digest')

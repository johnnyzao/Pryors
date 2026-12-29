"""Check Porto lot 253 coordinates, solid volumes and fixture clearances."""
import json
import math
from pathlib import Path

base = Path(__file__).resolve().parents[1] / 'Assets/Maps/PortoGaia'
lot = json.loads((base/'River/layout.json').read_text(encoding='utf8'))['buildings'][253]
a,b,c,d,_ = lot['p']
assert lot['kind']=='scenery' and lot['floors']==4 and lot['base']==44.926
assert abs(math.dist(a,b)-21)<.002 and abs(math.dist(b,c)-20)<.002
entry = [p*.3+q*.7 for p,q in zip(a,b)]
assert math.dist(entry,(-284.978,-546.194))<.01
data = json.loads((base/'Porto27/manifest.json').read_text())
high, medium, low = data['triangles']
assert 0 < low < medium < high
for x,y,z,w,h,t in data['boxes']:
    assert abs(x)+w/2<=1050 and 0<=y-h/2<=y+h/2<=2000
    if z+t/2<=5 or z-t/2>=201:
        continue
    assert y-h/2>=782 or x+w/2<=-502 or x-w/2>=-338
props = json.loads((base/'Porto27/placements.json').read_text())
for path,x,y,z,yaw,sx,sy,sz,solid in props:
    assert path.startswith('/Game/Pryors/') and min(sx,sy,sz)>0
    assert abs(x)<1050 and 0<y<2000
    if solid:
        assert abs(x+420)>105 or y>805, (path,x,y)
print('Porto27 source PASS', entry, len(props), data['triangles'])

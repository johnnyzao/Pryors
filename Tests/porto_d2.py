"""Check the exact D2 scenery match and the exported terrain connection without Unreal."""
import gzip
import json
import math
from pathlib import Path

root = Path(__file__).resolve().parents[1]
src = root / 'Assets/Environments/PortoD2'
river = root / 'Assets/Maps/PortoGaia/River'
read = lambda file: json.loads(file.read_text('utf8'))
plan = read(river/'layout.json')
lot = plan['buildings'][402]
a,c,e,f = lot['p'][:4]
w,d = math.dist(a,c), math.dist(c,e)
assert abs(w-35)<.001 and abs(d-18)<.001
assert abs((lot['base']+lot['floors']*3.35+.55+lot['low']-1)/2-43.186)<.001
assert abs(math.hypot(d/2,1.3)+.3-9.394)<.005
assert int(w/3.5)*lot['floors']*2==40
assert math.dist(((a[0]+e[0])/2,(a[1]+e[1])/2),(105.491,358.7695)) < .001
yaw = math.atan2(c[1]-a[1],c[0]-a[0])
assert abs(math.degrees(yaw)+139.3298131655)<1e-6
for k in ('Shell','torch','aid','jack','workshop'):
    with gzip.open(src/(k+'.json.gz')) as stream:
        rows = json.load(stream)
    assert all(len(v)%24==0 and all(map(math.isfinite,v)) for v in rows.values())
    if k=='Shell':
        assert sum(len(v)//24 for v in rows.values())==2668
        stone=rows['stone']
    else:
        assert all(s.startswith('RGB') and len(s)==9 for s in rows)
terrain = read(river/'terrain.json')
p = terrain['positions']
q = terrain['indices']
def local(x,h,y):
    x,y=x-105.491,y-358.7695
    return (x*math.cos(yaw)+y*math.sin(yaw),y*math.cos(yaw)-x*math.sin(yaw),h-41.97)
pts=[local(*v) for v in zip(p[::3],p[1::3],p[2::3])]
faces=[(pts[i],pts[j],pts[k]) for i,j,k in zip(q[::3],q[1::3],q[2::3]) if abs(pts[i][0]+14)<25 and abs(pts[i][1]-9)<25]
ramp=[]
for i in range(0,len(stone),24):
    face=[tuple(t/100 for t in stone[j:j+3]) for j in (i,i+8,i+16)]
    if stone[i+5]>.9 and all(-17.201<x<-11.599 and .999<y<9.001 for x,y,z in face):
        ramp.append(face)
def height(triangles,x,y):
    for (a,b,h),(c,d,i),(e,f,j) in triangles:
        det=(c-a)*(f-b)-(d-b)*(e-a)
        if abs(det)<1e-8:continue
        u=((x-a)*(f-b)-(y-b)*(e-a))/det
        v=((y-b)*(c-a)-(x-a)*(d-b))/det
        if min(u,v,1-u-v)>-1e-6:return h+u*(i-h)+v*(j-h)
    raise AssertionError((x,y))
for ix in range(57):
    x=-17.2+ix*.1
    assert abs(height(ramp,x,9)-height(faces,x,9))<.002
    assert abs(height(ramp,x,1))<.001
    for iy in range(81):
        y=9-.1*iy
        assert height(ramp,x,y)>=height(faces,x,y)-.0001
print('D2 PASS | 43 placeholder components | 57 edge checks | 4617 ramp samples')

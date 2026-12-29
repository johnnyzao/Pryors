"""Verify the Vilar footprint, ground levels, material links and pedestrian routes."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / 'Assets/Maps/PortoGaia/River'
ART = ROOT / 'Assets/Environments/CafeVilar'


def load(path):
    return json.loads(path.read_text(encoding='utf8'))


def main():
    lot = load(RIVER/'layout.json')['buildings'][360]
    a,b,c = lot['p'][:3]
    assert lot['floors']==4 and lot['base']==45 and lot['kind']=='scenery'
    assert abs(math.dist(a,b)-25)<.01 and abs(math.dist(b,c)-14)<.01
    assert 360 not in load(RIVER/'game.json')['reserved']
    assert load(RIVER/'Facades/doors.json')['360/0'][0]==0
    for path in load(ART/'materials.json').values():
        assert path.startswith('/Game/Pryors/') and (ROOT/'Content'/(path[6:]+'.uasset')).is_file(),path
    boxes = load(ART/'collision.json')
    for x,y,z,w,d,h in boxes:
        assert min(w,d,h)>0 and abs(x)+w/2<=1250 and abs(y-700)+d/2<=700
        assert z-h/2>=-5 and z+h/2<=400
    terrain = load(RIVER/'terrain.json')
    p = terrain['positions']
    vertices = list(zip(p[::3],p[2::3],p[1::3]))
    idx = terrain['indices']
    triangles = []
    for i in range(0,len(idx),3):
        vs = [vertices[j] for j in idx[i:i+3]]
        xs,ys,_ = zip(*vs)
        if min(xs)<310 and max(xs)>277 and min(ys)<-660 and max(ys)>-683:
            triangles.append(vs)
    angle = math.atan2(a[1]-b[1],a[0]-b[0])
    co,si = math.cos(angle),math.sin(angle)

    def ground(x,y):
        wx = (a[0]+b[0])/2+(co*x-si*y)/100
        wy = (a[1]+b[1])/2+(si*x+co*y)/100
        for (u,v,z),(r,s,t),(l,m,n) in triangles:
            det = (s-m)*(u-l)+(l-r)*(v-m)
            if abs(det)<1e-8:
                continue
            k = ((s-m)*(wx-l)+(l-r)*(wy-m))/det
            j = ((m-v)*(wx-l)+(u-l)*(wy-m))/det
            if min(k,j,1-k-j)>=-1e-6:
                return (k*z+j*t+(1-k-j)*n-45)*100
        raise ValueError((x,y))

    levels = [ground(x,y) for x in (935,1040,1145) for y in (-150,-40,0,45,150)]
    print('Entry terrain cm',min(levels),max(levels))
    assert all(abs(z-3)<24 for z in levels)
    samples = [ground(x,y) for x in range(-1200,1201,50) for y in range(10,1400,50)]
    print('Dining room terrain cm',min(samples),max(samples))
    assert max(samples)<3
    def clear(x,y):
        return all(math.hypot(max(abs(x-cx)-w/2,0),max(abs(y-cy)-d/2,0))>=45
                   for cx,cy,z,w,d,h in boxes if z+h/2>5 and z-h/2<190)
    for x in range(960,1121,10):
        assert all(clear(x,y) for y in range(-120,1190,5)),x
    for y in (380,750,1160):
        assert all(clear(x,y) for x in range(-1090,1041,5)),y
    assert not clear(0,20) and not clear(0,970) and not clear(0,1380)
    print('PASS lot, surfaces, clear routes and barriers')


if __name__ == '__main__':
    main()

"""Static survey of the Porto 15 reservation, including both moving car envelopes."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / 'Assets/Maps/PortoGaia/River'
D = math.sqrt(17)


def local(x,y):
    return (-(x-110)-4*(y+274))/D,(-4*(x-110)+(y+274))/D


def surface():
    data=json.loads((RIVER/'terrain.json').read_text())
    points=[(*local(x,y),z) for x,z,y in zip(*[iter(data['positions'])]*3)]
    tris=[]
    for i,j,k in zip(*[iter(data['indices'])]*3):
        a,b,c=points[i],points[j],points[k]
        if 5<a[0]<55 and -10<a[1]<22:
            tris.append((a,b,c))
    def height(s,o):
        for (x,y,z),(u,v,w),(p,q,r) in tris:
            det=(u-x)*(q-y)-(v-y)*(p-x)
            if abs(det)<1e-10: continue
            b=((s-x)*(q-y)-(o-y)*(p-x))/det
            c=((o-y)*(u-x)-(s-x)*(v-y))/det
            if min(b,c,1-b-c)>=-1e-6:
                return z+b*(w-z)+c*(r-z)
        raise ValueError((s,o))
    return height


def check():
    height=surface()
    def ease(t):
        t=max(0,min(1,t))
        return t*t*(3-2*t)
    def offset(t,lane):
        return 7.65-lane*ease((min(t,1-t)-.25)/.14)
    gap=10
    for i in range(2401):
        t=i/2400
        x=24*t
        if abs(24-2*x)<=4.8:
            gap=min(gap,offset(1-t,-.85)-offset(t,2.6)-2.8)
        for lane in (2.6,-.85):
            o=offset(t,lane)
            assert 3.5<=o-1.4 and o+1.4<=10
            assert 15<=18+x-2.4 and 18+x+2.4<=45
            for dx in (-1.6,1.6):
                wheel=offset(t+dx/24,lane)
                assert 3.5<wheel-.8 and wheel+.8<10
            if x-2.4<3.56 or x+2.4>21.5:
                assert o-1.4>7.65-1.45
    assert gap>.64
    for x,n,drop in [(0,8,1.19),(24,6,1.22)]:
        end=19+x+n*.32
        assert end<=45 and drop/n<.21
        for o in (3.6,4.2,5.):
            assert abs(30.05+x*.25-drop-height(end,o))<.12
    for i in range(59):
        x=-2.5+.5*i
        for lane in (2.6,-.85):
            assert 30.05+.25*x-1.25-height(18+x,offset(x/24,lane))>.5
    layout=json.loads((RIVER/'layout.json').read_text())
    for i in [20,21,310,406]:
        pts=[local(*p) for p in layout['buildings'][i]['p']]
        assert min(o for s,o in pts)>10 or max(o for s,o in pts)<3.5 or min(s for s,o in pts)>45
    assert all(local(x,y)[0]>45 for x,y in [(118.422,-337.288),(116.108,-340.551),
                                              (137.317,-355.590),(139.631,-352.328)])
    print(f'PASS 2401 car pairs, minimum passing gap {gap:.3f} m, stair approaches, terrain and adjacent lots')


if __name__=='__main__':
    check()

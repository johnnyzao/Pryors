"""Exercise the actual street triangles on both sides of each Porto bridge mouth."""
from pathlib import Path
import json
import sys
import numpy as np

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent/'Pryors.uproject').exists())
sys.path.insert(0,str(ROOT/'Tools'))
from porto_joints import RIVER, Link, access, landings



def cut(faces, station, offsets):
    selected = faces[(faces[:,:,0].min(1)<=station)&(faces[:,:,0].max(1)>station)]
    heights = np.full(len(offsets),-np.inf)
    for tri in selected:
        ends = []
        for a,b in zip(tri,tri[[1,2,0]]):
            if (a[0]<=station)!=(b[0]<=station):
                ends.append(a+(b-a)*((station-a[0])/(b[0]-a[0])))
        a,b = sorted(ends,key=lambda q:q[1])
        if b[1]-a[1]<1e-8:
            continue
        inside = (a[1]-1e-5<=offsets)&(offsets<=b[1]+1e-5)
        height = a[2]+(b[2]-a[2])*(offsets[inside]-a[1])/(b[1]-a[1])
        heights[inside] = np.maximum(heights[inside],height)
    return heights


def junction(j,local,slots):
    """Check coverage once per sample and reject overlapping paint or ground."""
    lower = j.road['kind']=='lower'
    across = 21.99 if lower else 13.99
    end = 25.99 if lower else 11.99
    first = .01 if not isinstance(j,Link) else -2.99
    xs = np.arange(-across+.011,across,.077)
    ys = np.arange(first+.007,end,.083)
    count = np.zeros((len(xs),len(ys)),dtype=int)
    paint = count.copy()
    pavement = count.copy()
    for tri,k in zip(local,slots):
        pts = tri[:,[1,0]]*[1,-1]
        a,b = np.searchsorted(xs,[min(pts[:,0]),max(pts[:,0])])
        c,d = np.searchsorted(ys,[min(pts[:,1]),max(pts[:,1])])
        if a==b or c==d:
            continue
        selected = np.ones((b-a,d-c),dtype=bool)
        for (x,y),(u,v) in zip(pts,pts[[1,2,0]]):
            selected &= (xs[a:b,None]-x)*(v-y) >= (ys[None,c:d]-y)*(u-x)
        if k==3:
            paint[a:b,c:d] += selected
        else:
            count[a:b,c:d] += selected
            if k in (1,2):
                pavement[a:b,c:d] += selected
    inside = ys[None,:] > (np.maximum(0,(xs[:,None]*(-j.s)-10)/12) if lower else 0)
    if not lower:
        inside = np.ones_like(count,dtype=bool)
    assert np.all(count[inside]==1),(j.y,count.min(),count.max(),np.sum(count[inside]!=1))
    assert paint.max()==1 and not (paint*pavement).any(),j.y
    if lower:
        assert abs(j.y)==128
        # The quay remains open to the full 25.6 m between its two kerbs.
        assert not pavement[:,ys>11.1].any()
        assert not paint[:,ys>12].any()
        for sign in (-1,1):
            kerb = local[(slots==2)&(abs(local[:,:,1]).max(1)<22.01)&(abs(local[:,:,0]).max(1)<12)&(local[:,:,1].mean(1)*sign>0)]
            ends = kerb.reshape(-1,3)
            assert min(abs(ends[:,1]))<8.01 and max(abs(ends[:,1]))>21.99
            # Require one connected strip, including the long tangent segments.
            for slot in (1,2):
                strip = local[(slots==slot)&(abs(local[:,:,1]).max(1)<22.001)&
                              (abs(local[:,:,0]).max(1)<12)&(local[:,:,1].mean(1)*sign>0)]
                graph = {}
                for tri in strip:
                    keys = [tuple(a.round(5)) for a in tri]
                    for key in keys:
                        graph.setdefault(key,set()).update(keys)
                queue = [min(graph,key=lambda v:abs(v[1]))]
                visited = set()
                while queue:
                    v = queue.pop()
                    if v not in visited:
                        visited.add(v)
                        queue.extend(graph[v])
                assert max(abs(v[1]) for v in visited)>21.99
        assert np.all(pavement[(abs(xs)>8.4)&(abs(xs)<9.7),0])


def main():
    plan = json.loads((RIVER/'layout.json').read_text('utf8'))
    exits = list(access(plan))
    joints = exits+list(landings(plan))
    with (RIVER/'streets.bin').open('rb') as stream:
        blocks = [stream.read(36*int.from_bytes(stream.read(4),'little')) for _ in range(6)]
    for joint in joints:
        blocks = joint.trim(blocks)
    faces = np.concatenate([np.frombuffer(b,dtype='<f4').reshape(-1,3,3) for b in blocks]).astype(float)
    assert np.all(np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])[:,2]<0)
    slots = np.repeat(np.arange(6),[len(b)//36 for b in blocks])
    lo,hi = faces.min(1),faces.max(1)
    errors = []
    for j in joints:
        origin = np.array([j.x,j.y,j.z])
        span = np.array([32,32,2])
        nearby = ((lo<origin+span)&(hi>origin-span)).all(1)
        local = faces[nearby]-origin
        local = local@np.array([[j.c,-j.s,0],[j.s,j.c,0],[0,0,1]])
        if j.road["kind"] in ("lower","infante","link"):
            junction(j,local,slots[nearby])
        offsets = np.arange(-j.edge+.4,j.edge-.39,.1)
        if isinstance(j,Link):
            offsets = offsets[abs(offsets)<7.2]
            target = np.full(len(offsets),j.height(3))
            station = 3
        else:
            width = 9.6 if j.outer else j.half
            target = .09*np.clip((abs(offsets)-width)/.32,0,1)
            station = j.start
            if j.road["kind"]=="lower":
                target = .09*np.clip((abs(offsets)-7.92)/.075,0,1)
        edge = cut(local,station-.01,offsets)
        previous = cut(local,station-.51,offsets)
        gap = np.abs(edge-target)
        slope = np.abs(previous-edge)*2
        print(j.x,j.y,'missing',sum(~np.isfinite(edge)),'step mm',round(max(gap)*1000,3),'grade',round(max(slope),4))
        if max(gap)>.002 or max(slope)>.035:
            errors.append((j.x,j.y,offsets[gap>.002].round(2).tolist()))
        if j.outer:
            for slot, sample in [(0,[-9,-4,4,9]),(1,[-11,11]),(2,[-9.75,9.75])]:
                assert np.isfinite(cut(local[slots[nearby]==slot],station-.01,np.array(sample))).all(),(j.x,slot)
            batches = j.surface()
            assert set(batches)=={'Road','Setts','Granite'}
            assert {mat for mat,_,_ in j.boxes()}=={'White','Iron','Granite'}
            deck = np.array([j.local(*v) for group in batches.values() for v in group]).reshape(-1,3,3)
            assert np.allclose(cut(deck,station+.01,offsets),target,atol=.0001)
            road = [j.local(*v)[1] for v in batches['Road']]
            assert np.allclose([min(road),max(road)],[-9.6,9.6])
            assert not np.isfinite(cut(local,station+.05,offsets)).any()
    assert len(exits)==6 and len(joints)==14
    assert not errors,errors


def saved(folder):
    """Read the paired Unreal traces, including the untouched spans."""
    outer = ['north','ribeira-west','ribeira-east','gaia-west','gaia-east','south']
    widths = dict(upper=(11.2,14),lower=(8,10),arrabida=(7.5,10),
                  infante=(7,10),link=(7.5,10),rail=(0,2.25))
    for name in outer+[kind+'-'+bank for kind in widths for bank in ('porto','gaia')]:
        rows = dict(json.loads((folder/(name+'.json')).read_text()))
        if name.startswith('rail'):
            assert any(r[1] is not None and 'Maria Pia' in r[2] for r in rows[.05]),name
            continue
        half,edge = widths.get(name.split('-')[0],(9.6,12))
        if name.startswith('infante'):
            for station in (-12,-8,-6,-4,-1):
                for sample in rows[station]:
                    if abs(sample[0])<7:
                        assert sample[2]=='RiverGround2' and abs(sample[1]-400)<.65,(name,station,sample)
        stations = (4,8.95,9.05,11.95) if name=='north' else (-1,-.05,.05,1)
        lanes = set()
        for a,b,c,d in zip(*(rows[t] for t in stations)):
            offset = b[0]
            lateral = abs(offset)
            if lateral>edge-.6 or lateral<1:
                continue
            assert b[1] is not None and c[1] is not None,(name,offset)
            if name in outer:
                assert abs(b[1]-c[1])<.2,(name,offset)
                assert c[2].startswith('PortoAccess') and set(c[3])=={
                    'M_Ground_Road','M_Ground_Setts','M_Bridge_Granite'},name
                assert ('M_Ground_Road' if lateral<half else 'M_Bridge_Granite'
                        if lateral<half+.32 else 'M_Ground_Setts') in b[3],(name,offset,b)
            if name.startswith(('upper','lower','infante')) and lateral==3:
                assert 'M_Bridge_Approach' in c[3],(name,c)
            if half-.1<=lateral<half+.4:
                assert abs(b[1]-c[1]) < (1.6 if name.startswith('link') else .5),(name,b,c)
                continue
            lanes.add((offset>0,lateral>half))
            assert abs(b[1]-c[1]) < (1.6 if name.startswith('link') else .5),(name,offset,b,c)
            if lateral==3:
                grade_in = (b[1]-a[1])/(stations[1]-stations[0])
                grade_out = (d[1]-c[1])/(stations[3]-stations[2])
                assert abs(grade_out-grade_in)<4,(name,grade_in,grade_out)
                for sample in (b,c):
                    assert {'M_Ground_Road','M_Bridge_Road','M_Bridge_Approach'}.intersection(sample[3]),(name,sample)
        if name.startswith('link'):
            assert 'M_Bridge_Approach' in rows[8.95][len(rows[8.95])//2+12][3],name
        assert len(lanes)==4,name
    floors = json.loads((folder/'floors.json').read_text())
    assert len(floors)==54 and all(row[-1] is not None for row in floors)


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--saved':
        saved(Path(sys.argv[2]))
    else:
        main()

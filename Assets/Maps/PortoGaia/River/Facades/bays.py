"""Bake per-house joinery and per-room contents into an exact, unfiltered position table."""
import sys,json,math
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image

def assign(inventory):
    root=next(p for p in Path(__file__).resolve().parents if (p/'Pryors.uproject').is_file())
    folder=root/'Assets/Maps/PortoGaia/River/Facades'
    sys.path.insert(0,str(folder))
    import facades
    lots=json.loads((folder.parent/'layout.json').read_bytes())['buildings']
    source=[(i,p) for i,b in enumerate(lots) for k,p in facades.parts(i,b) if k.startswith(('Window','Door'))]
    sys.path.insert(0,str(folder.parents[1]/'Districts/Depth'))
    import gzip,depth
    source.extend((f['lot'],p) for f in json.loads(gzip.decompress(depth.FRONT.read_bytes())) for k,*p in f['parts'] if k.startswith('Window'))
    source.extend((401,p) for k,p in depth.rows() if k.startswith('Window'))
    tree=cKDTree([[100*v for v in p[:3]] for i,p in source])
    D,W=[],[]
    courts=[]
    for label,path,n,visible,*rest in inventory:
        if not visible or '/PortoV3/SM_' not in path:continue
        if label.startswith('PortoForecourts ') and ('/SM_Window' in path or path.endswith('SM_Door0')):
            courts.extend((path.endswith('SM_Door0'),p) for p in rest[-1])
            continue
        if path.endswith('SM_Door0'):D.extend(rest[-1])
        if '/SM_Window' in path:W.extend(rest[-1])
    points=np.array(D+W)
    distance,ids=tree.query(points[:,:3])
    print('match cm',distance.max(),sum(distance>.1))
    assert distance.max()<.1
    owners=np.array([source[j][0] for j in ids])
    homes=sorted(set(owners.tolist()))
    centres=np.array([np.mean(lots[i]['p'][:4],axis=0) for i in homes])
    neighbours=defaultdict(set)
    def link(i,j):
        if i!=j:
            neighbours[i].add(j)
            neighbours[j].add(i)
    for i,ns in zip(homes,cKDTree(centres).query(centres,k=6)[1]):
        for n in ns:link(i,homes[n])
    rooms=defaultdict(set)
    for group,start in ((D,0),(W,len(D))):
        xyz=np.array(group)[:,:3]
        tree=cKDTree(xyz)
        for i,p in enumerate(group):
            a=math.radians(p[3])
            c,s=math.cos(a),math.sin(a)
            nearest={}
            for j in tree.query_ball_point(xyz[i],3500 if not start else 1150):
                if j==i or math.cos(math.radians(p[3]-group[j][3]))<.88:continue
                dx,dy,z=xyz[j]-xyz[i]
                u,v=dx*c+dy*s,dy*c-dx*s
                if abs(v)>max(65,.16*abs(u)):continue
                if abs(z)<max(115,.22*abs(u)):side=1 if u>0 else -1
                elif abs(u)<110:side=2 if z>0 else -2
                else:continue
                nearest[side]=min(nearest.get(side,(math.inf,0)),(u*u+v*v+z*z,j))
            for _,j in nearest.values():
                link(owners[i+start],owners[j+start])
                if start:
                    rooms[i+start].add(j+start)
                    rooms[j+start].add(i+start)
    rng=np.random.default_rng(3112264)
    # Hue families for ivory, sand, salmon, oat and pearl plaster.
    frames=[[2,3,4,0,1],[1,2,4,0],[1,0,2,3],[2,4,3,1],[0,2,3,4]]
    shutter=[[0,1,2,4,3],[0,4,5,2],[0,3,5,1],[2,0,4,1],[0,1,2,4,5,3]]
    doors=[[0,2,6,4],[2,7,6,5],[1,6,7,3],[4,6,0,1],[3,4,5,1],[0,1,3,7]]
    style={}
    for i in sorted(homes,key=lambda i:-len(neighbours[i])):
        near=[style[j] for j in sorted(neighbours[i]) if j in style]
        candidates=[]
        for _ in range(72):
            sash=int(rng.choice(9,p=[.15,.10,.10,.16,.12,.12,.12,.115,.015]))
            frame=int(rng.choice(frames[i%5]))
            kind=int(rng.choice(3,p=[.47,.31,.22]))
            paint=int(rng.choice(shutter[i%5]))
            door=int(rng.choice(doors[paint]))
            age=2 if sash==8 else int(rng.choice(3,p=[.24,.68,.08]))
            if frame>=2 and paint!=[0,1,2][frame-2] and paint not in (3,5):continue
            score=sum(12*(sash==a)+2*(frame==b)+3*(paint==d)+2*(door==e)+(kind==c) for a,b,c,d,e,_ in near)
            candidates.append((score+rng.random(),(sash,frame,kind,paint,door,age)))
        style[i]=min(candidates)[1]
    assert all(style[i][:4]!=style[j][:4] for i in homes for j in neighbours[i])
    # Preserve the five original door designs at their surveyed locations.
    previous=json.loads((Path(__file__).parent/'door-index.json').read_bytes())
    picked={}
    for j in sorted(range(len(D),len(points)),key=lambda j:-len(rooms[j])):
        weights=np.array([20,16,15,12,16,12,8,1.],float)
        for k in rooms[j]:
            if k in picked:weights[picked[k]]=0
        picked[j]=int(rng.choice(8,p=weights/weights.sum()))
    assert all(picked[j]!=picked[k] for j in rooms for k in rooms[j])
    # Select one exposed, non-balcony pane per worn house. The ranking is
    # independent of instance order. Keep a matching intact four-light sash.
    keys=[path.rsplit('_',1)[-1] for label,path,n,visible,*rest in inventory
          if visible and not label.startswith('PortoForecourts ') and '/PortoV3/SM_Window' in path for _ in rest[-1]]
    assert len(keys)==len(W)
    def rank_at(point):
        x,y,z=np.rint(point[:3]).astype(int).tolist()
        return ((x*73856093 ^ y*19349663 ^ z*83492791)&0xffffffff,x,y,z)
    repair={}
    for j,key in enumerate(keys,len(D)):
        lot=int(owners[j])
        if style[lot][0]!=8 or key=='Window3' or abs(points[j,6]-1.29)<.001:continue
        rank=rank_at(points[j])
        if lot not in repair or rank<repair[lot][0]:repair[lot]=rank,j
    print('Single pane repairs',len(repair))
    packed=[]
    for j,p in enumerate(points):
        a,b,c,d,e,f=style[owners[j]]
        if j<len(D):
            position=','.join(map(str,np.rint(p[:3]*10).astype(int)))
            a=previous.get(position,(int(owners[j])+int(round(p[3]/90)))%5)
        elif abs(p[6]-1.29)<.001:a=9
        elif a==8:
            lot=int(owners[j])
            a=(8,13,14)[lot%3] if lot in repair and repair[lot][1]==j else 12
        # The two spare high bits of blue select a planting arrangement.
        arrangement=0
        if picked.get(j)==6:
            arrangement=rank_at(p)[0]%3
        packed.append([a+b*16,c+3*d+18*f,picked.get(j,0)+8*e+64*arrangement])
    # Reserve row zero for displacement vectors. A bucket has one vector
    # chosen offline to place every member on a different texel.
    assert sum(c[0]%16 in (8,13,14) for c in packed[len(D):])==len(repair)
    # Later forecourt batches must not reseed existing house or room choices.
    # Match the saved instances to their own site anchors in centimetres.
    if courts:
        anchors=[]
        for site in json.loads(gzip.decompress((folder.parents[1]/'Forecourts/sites.json.gz').read_bytes())):
            t=math.radians(site['yaw'])
            x,y=site['wall']
            for u,v,h in [(site['shape'][3],5,0)]+[(u,2.5,87) for u in site['windows']]:
                u*=site['hand']
                anchors.append((site['lot'],[x+math.cos(t)*u-math.sin(t)*v,
                                             y+math.sin(t)*u+math.cos(t)*v,site['height']+h]))
        extra=np.array([p for door,p in courts])
        delta,indices=cKDTree([xyz for lot,xyz in anchors]).query(extra[:,:3])
        assert delta.max()<.1,delta.max()
        more=[anchors[j][0] for j in indices]
        seen=defaultdict(set)
        for (door,p),lot in zip(courts,more):
            a,b,c,d,e,f=style[lot]
            a=lot%5 if door else 12 if a==8 else a
            room=0 if door else rank_at(p)[0]%6
            if not door:
                if len(seen[lot])==6:seen[lot].clear()
                while room in seen[lot]:room=(room+1)%6
                seen[lot].add(room)
            packed.append([a+b*16,c+3*d+18*f,room+8*e])
        print('Forecourt openings',len(courts))
        points=np.vstack([points,extra])
        owners=np.r_[owners,more]
    offsets=[]
    for j in range(3):
        m=np.sort(points[:,j]%64)
        span=np.diff(np.r_[m,m[0]+64])
        i=span.argmax()
        offsets.append(round(float((64-m[i]-span[i]/2)%64),4))
    q=np.floor((points[:,:3]+offsets)/64).astype(int)
    print('cells',len(q),len(np.unique(q,axis=0)))
    assert len(np.unique(q,axis=0))==len(q)
    for attempt in range(128):
        vec=rng.integers(1,510,(3,3))
        keys=(q@vec)%[512,512,509]
        if len(np.unique(keys,axis=0))==len(q):break
    else:raise ValueError('Unresolved cells')
    used=np.zeros((512,512),bool)
    used[0]=True
    table=np.zeros((512,512,3),np.uint8)
    for bucket in sorted(range(512),key=lambda b:-np.count_nonzero(keys[:,2]==b)):
        group=np.where(keys[:,2]==bucket)[0]
        for trial in range(500):
            delta=rng.integers(0,256,2)
            x,y=((keys[group,:2]+delta)%512).T
            if used[y,x].any():continue
            used[y,x]=True
            table[0,bucket,:2]=delta
            break
        else:raise ValueError('Bucket full')
    x,y=((keys[:,:2]+table[0,keys[:,2],:2])%512).T
    table[y,x]=packed
    assert np.array_equal(table[y,x],packed)
    Image.fromarray(table).save('T_OpeningIndex.png')
    Path('bays.json').write_text(json.dumps(dict(offset=offsets,hash=vec.tolist())))
    print('lots',len(homes),'doors',len(D),'windows',len(W),'links',sum(map(len,rooms.values()))//2)
    for n in zip(*style.values()):print(Counter(n))
    Path('review.json').write_text(json.dumps(dict(style=style,points=points.tolist(),owners=owners.tolist(),codes=packed,count=len(D))))
if __name__=='__main__':assign(json.loads(Path(sys.argv[1]).read_bytes()))


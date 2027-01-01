"""Audit triangle identity and traversable contacts against the surveyed mesh."""
from outer import *
from check import Surface
from water_field import crossings

def check(folder):
    base,original=coast_rim.read()
    header,payload=gzip.decompress((folder/'outer.gz').read_bytes()).split(b'\n',1)
    meta=json.loads(header)
    assert hashlib.sha256(payload).hexdigest()==meta['sha256']
    def batches(info,data):
        t=np.frombuffer(data,'<f4',count=sum(info['batches'])*9).reshape(-1,3,3)
        return np.split(t,np.cumsum(info['batches'])[:-1])
    old=batches(base,original)
    new=batches(meta,payload)
    assert np.array_equal(old[2],new[2]) and np.array_equal(old[3],new[3][:len(old[3])])
    print('Approved sand and granite positions, winding and slot IDs match')
    source=np.vstack(old[:3])
    target=np.vstack(new[:3]+new[4:7])
    assert np.isfinite(target).all() and len(source)==len(target)
    def order(t):
        return np.lexsort(t[:,:,:2].reshape(-1,6).T)
    a,b=source[order(source)],target[order(target)]
    assert np.array_equal(a[:,:,:2],b[:,:,:2])
    # Shared 3D vertices must still have exactly one destination.
    _,first,reverse=np.unique(a.reshape(-1,3),axis=0,return_index=True,return_inverse=True)
    assert np.array_equal(b.reshape(-1,3)[first][reverse.ravel()],b.reshape(-1,3))
    changed=(a!=b).any((1,2))
    t=b[changed].astype(float)/100
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    angles=np.degrees(np.arctan2(np.linalg.norm(n[:,:2],axis=1),-n[:,2]))
    print('Changed faces',len(t),'peak grade',angles.max(),'above 42',sum(angles>42))
    assert np.all(n[:,2]<0)
    assert (abs(t[:,:,1])>260).all()
    assert np.array_equal(crossings(a[changed]/100.,-.05),crossings(b[changed]/100.,-.05))
    print('Water-plane intersection unchanged')
    assert not (angles>44).any()
    layout=json.loads((RIVER/'layout.json').read_bytes())
    # All three vertices of a potentially affected face, including new stone.
    extra=np.vstack((new[3][len(old[3]):],new[7])).astype(float)/100
    impacted=Surface(np.vstack([t,extra]))
    sites=json.loads((RIVER/'game.json').read_bytes())
    anchors=[(o['x'],o['y']) for group in sites.values() for o in group if isinstance(o,dict) and 'x' in o]
    anchors.extend(row[:2] for group in json.loads((RIVER/'arrivals.json').read_bytes()) for row in group['slots'])
    points=np.array(anchors)
    assert not np.isfinite(impacted.trace(points)).any()
    for site in layout['buildings']:
        boundary=np.asarray(site['p'])
        overlap=((impacted.high>=boundary.min(0))&(impacted.low<=boundary.max(0))).all(1)
        if overlap.any():
            poly=boundary.astype(np.float32)
            footprint=cv2.convexHull(poly)
            assert not any(cv2.intersectConvexConvex(footprint,tri[:,:2].astype(np.float32))[0]>0 for tri in impacted.tri[overlap]),site
    for road in layout['access']:
        a0,a1=np.array(road['p'])[[0,-1]]
        u=a1-a0
        delta=impacted.tri[:,:,:2].reshape(-1,2)-a0
        assert np.min(np.linalg.norm(delta-np.clip((delta@u)/(u@u),0,1)[:,None]*u,axis=1))>40
    print('Protected buildings and anchors',len(layout['buildings']),len(anchors))
    # No material or position changes to the complete north-east sector.
    for old_batch,new_batch in zip(old[:3],new[:3]):
        def approved(batch):
            return batch[(batch[:,:,0]>0).all(1)&(batch[:,:,1]<0).all(1)]
        assert np.array_equal(approved(old_batch),approved(new_batch))
    print('Approved quadrant unchanged in every ground section')
    from water_field import rim_field
    atlas=cv2.imread(str(SHORE/'T_ShoreRim.png'))
    original=atlas.copy()
    original[:,:,0]=atlas[:,:,2]
    assert np.array_equal(atlas,rim_field(original,extra))
    assert np.array_equal(atlas[:,:,1],cv2.imread(str(RIVER/'T_Shore.png'))[:,:,1])
    print('Rim foam matches original field and added rock contacts')


    f=Surface(target.astype(float)/100)
    for x,y,dx,dy in sum([s[0] for s in STRETCHES],[]):
        q=np.array([x,y])+np.arange(0,340,.5)[:,None]*[dx,dy]
        h=f.trace(q)
        start=np.where(np.isfinite(h))[0][0]
        end=np.where((h< -1.65)&np.isfinite(h))[0][0]
        grade=np.degrees(np.arctan(np.abs(np.diff(h[start:end+1]))/.5))
        print('Route',x,y,start/2,end/2,'max grade',grade.max())
        assert np.isfinite(grade).all() and grade.max()<40 and h[start]>35
if __name__=='__main__':check(SHORE)




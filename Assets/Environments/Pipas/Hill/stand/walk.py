"""Stand-only geometric walk. Centimetres. Run through the shared gate, Python -B."""
import hashlib, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'ground'))
import sample
raw=(D.parent/'zone.json').read_bytes()
z=json.loads(raw)
spec=json.loads((D/'model/prop.json').read_bytes())
assert hashlib.sha256(raw).hexdigest()==spec['zone_sha256'],'rebuild after zone change'
audit=json.loads((D/'model/audit.json').read_bytes())
boxes=spec['meshes']['']['collision']
labels=audit['kinds']
assert len(labels)==len(boxes)
simple_count=len(boxes)
surface=json.loads((D/'model/stairs.json').read_bytes())
assert surface['zone_sha256']==spec['zone_sha256']
# Pair the exported triangles for the offline distance test only. Horizontal
# treads and risers are exact rectangles. An inclined rail's bounding volume
# conservatively covers its full height but never extends beyond its end.
v=np.array(surface['vertices_cm'])
faces=np.array(surface['faces'])
assert len(faces)==2*len(surface['patches'])
counts={}
for i,(name,kind) in enumerate(surface['patches']):
    ids=faces[2*i:2*i+2]
    assert ids[0,0]==ids[1,0] and ids[0,2]==ids[1,1]
    quad=v[ids].reshape(-1,3)
    a,b=quad.min(0),quad.max(0)
    if kind!='rail':
        assert np.count_nonzero(b-a)==2
        assert np.all((quad==a)|(quad==b))
    if kind=='tread':
        assert a[2]==b[2]
        counts[name]=counts.get(name,0)+1
    boxes.append({'centre_cm':(a+b)/2,'size_cm':b-a})
    labels.append(kind+':'+name)
assert counts=={s['name']:s['steps'] for s in z['stairs']}
print('PASS',sum(counts.values()),'treads on',len(counts),'flights')

origin=np.array(z['ring']['centre']+[z['ring']['height']])
def point(x,y,h): return np.round((np.array([x,y,h])-origin)*100,5)
def rect(r,h):
    a,b,c,d=r
    return point(a,b,h),point(c,d,h)
R=40
height=184
step=max(round(s['rise']*100,5) for s in z['stairs'])
assert step<=18
lo=np.array([b['centre_cm'] for b in boxes])-np.array([b['size_cm'] for b in boxes])/2
hi=2*np.array([b['centre_cm'] for b in boxes])-lo
# End caps must stop at a visible post, even outside the central paths.
before=json.loads((D/'before.json').read_bytes())['meshes']['']['collision']
before_k=json.loads((D/'before-audit.json').read_bytes())['kinds']
old_guards=[b for b,k in zip(before,before_k) if k=='guard']
new_guards=[b for b,k in zip(boxes,labels) if k=='guard']
assert len(old_guards)==len(new_guards)
posts=[np.array(b['centre_cm'][:2]) for b,k in zip(before,before_k) if k=='post']
for old,b in zip(old_guards,new_guards):
    assert old['centre_cm']==b['centre_cm']
    axis=int(np.argmax(old['size_cm'][:2]))
    assert b['size_cm'][axis]==old['size_cm'][axis]+10 and b['size_cm'][1-axis]==10
    for side in (-1,1):
        p=np.array(b['centre_cm'][:2])
        p[axis]+=side*(b['size_cm'][axis]/2-5)
        assert min(np.linalg.norm(p-q) for q in posts)<.001,('unbacked guard',p)
# Each inclined guard must stop exactly at the foot and top. In particular
# no continuation across an exit is allowed, even if a test lane misses it.
for s in z['stairs']:
    a=point(*s['foot'])
    tip=a[0]+s['direction'][0]*s['steps']*s['tread']*100
    rail=np.array([k=='rail:'+s['name'] for k in labels])
    assert rail.sum()==12
    assert np.allclose([lo[rail,0].min(),hi[rail,0].max()],sorted([a[0],tip]))
    inside=s['width']*50-8.5
    assert np.all((hi[rail,1]<=a[1]-inside+.001)|(lo[rail,1]>=a[1]+inside-.001))
    assert 2*inside>=4*R
print('PASS guard end stops',len(old_guards),'straight and',2*len(z['stairs']),'inclined')
side_block=np.array([not k.startswith(('tread:','riser:','soffit:')) and k!='deck' for k in labels])
walkable=np.array([k=='deck' or k.startswith('tread:') for k in labels])
# Spatial bins keep the ground query on the exact exported triangles.
contact=json.loads((D.parent/'ground/contact.json').read_bytes())
assert contact['zone_sha256']==spec['zone_sha256']
mesh=[[contact['vertices'][i] for i in f] for f in contact['faces']]
print('Ground contact triangles',len(mesh))
if mesh:
    bins={}
    for face in mesh:
        x,y,_=zip(*face)
        for i in range(math.floor(min(x)),math.floor(max(x))+1):
            for j in range(math.floor(min(y)),math.floor(max(y))+1):
                bins.setdefault((i,j),[]).append(face)
from functools import lru_cache
@lru_cache(maxsize=None)
def ground(x,y):
    a,b=origin[:2]+np.array([x,y])/100
    h=sample.interpolate(bins[(math.floor(a),math.floor(b))],a,b) if mesh else sample.height(a,b)
    return (h-origin[2])*100
for x,y,h,_ in audit['feet']:
    assert abs(h-ground(x,y))<2,('unsupported',x,y,h,ground(x,y))
print('Maximum foot contact error cm',max(abs(h-ground(x,y)) for x,y,h,_ in audit['feet']))
# Paths are designed from the layout, not from surviving collision.
stairs={s['name']:s for s in z['stairs']}
pads={p['name']:p for p in z['landings']}
lower,upper=[z['rows'][k] for k in ('lower','upper')]
U,V=rect(upper['rectangles'][0],upper['height'])
X=(U[0]+V[0])/2
arms=sorted([rect(r,lower['height']) for r in lower['rectangles']],key=lambda p:p[0][0])
A,B=arms.pop()
back=(A[0]+B[0])/2
way=z['way_up']
def flight(s):
    f=point(*s['foot'])
    return f,f+np.array([*np.multiply(s['direction'],s['tread']),s['rise']])*100*s['steps']
def line(a,b):
    return np.linspace(a,b,1+math.ceil(math.dist(a[:2],b[:2])/3))
def path(nodes,offset=0):
    # Right-angle mitres keep two lanes separated throughout each turn.
    pts=np.array(nodes,dtype=float)
    shift=np.zeros_like(pts)
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        dx,dy=(b-a)[:2]
        n=math.hypot(dx,dy)
        assert n>0
        side=np.array([-dy,dx])/n
        shift[i,:2]+=side
        shift[i+1,:2]+=side
    pts+=shift*offset
    return np.concatenate([line(a,b) for a,b in zip(pts,pts[1:])])

routes={}
for s,(p,q) in zip(('south','north'),sorted(arms,key=lambda t:t[0][1])):
    a,b=flight(stairs['original_'+s])
    pad=point(*pads[s]['centre'])
    # Bias the turn to the centre of the actual throat between the
    # last side post and the rear guard of the landing.
    pad[0]-=4
    middle=(p[1]+q[1])/2
    routes[s+' landing']=[a-[90,0,0],pad,[pad[0],middle,pad[2]],[pad[0]+110,middle,pad[2]]]
    c,d=flight(stairs['link_'+s])
    routes[s+' link']=[[X,c[1]+(120 if s=='south' else -120),d[2]],[X,c[1],d[2]],[c[0]+120,c[1],c[2]]]
south,north=sorted((p[1]+q[1])/2 for p,q in arms)
routes['lower U']=[[arms[0][0][0],south,A[2]],[back,south,A[2]],[back,north,A[2]],[arms[0][0][0],north,A[2]]]
routes['gallery']=[[X,U[1]+60,U[2]],[X,V[1]-60,U[2]]]
start=point(*way['centreline'][0])
end=point(*way['centreline'][-1])
routes['climb']=[start,[X,end[1],end[2]],[X,end[1]-140,end[2]]]
routes['climb north']=[start,[X,end[1],end[2]],[X,end[1]+140,end[2]]]
routes['fighters']=[point(*p) for p in z['fighters_way']['centreline'][-2:]]
routes['south exit']=[point(*p) for p in z['second_exit']['centreline'][:3]]
# Split straight segments at nominal elevation discontinuities independently of boxes.
flights=[(f,*flight(f)) for f in stairs.values()]
@lru_cache(maxsize=None)
def expected(x,y,under):
    if under:return ground(x,y)
    for f,a,b in flights:
        t=(x-a[0])/(b[0]-a[0])
        if -1e-8<=t<1 and abs(y-a[1])<=50*f['width']:
            return a[2]+100*f['rise']*(1+math.floor(max(0,t*f['steps']+1e-8)))
    for row in (lower,upper):
        for r in row['rectangles']:
            a,b=rect(r,row['height'])
            if a[0]<=x<=b[0] and a[1]<=y<=b[1]:return a[2]
    for pad in pads.values():
        if 'centre' not in pad:
            a,b=rect(pad['rect'],pad['height'])
            if a[0]<=x<=b[0] and a[1]<=y<=b[1]:return a[2]
            continue
        p=point(*pad['centre'])
        if np.all(abs(p[:2]-[x,y])<=np.array(pad['size'])*50):return p[2]
    if (way['bridge_start']-origin[0])*100-1e-6<=x<=end[0] and abs(y-end[1])<=way['bridge_width']*50:
        return end[2]
    return ground(x,y)

def walk(points,low=lo,high=hi,under=False):
    levels=np.array([expected(x,y,under) for x,y,_ in points])
    if np.max(abs(np.diff(levels)),initial=0)>step+.5:raise ValueError('discontinuous route')
    margin=1e6
    for offset in range(0,len(points),120):
        p=points[offset:offset+120,:2]
        z0=levels[offset:offset+120,None]
        near=((low[:,:2]<=p.max(0)+R+20)&(high[:,:2]>=p.min(0)-R-20)).all(1)
        l,h=low[near],high[near]
        delta=np.maximum(0,np.maximum(l[None,:,:2]-p[:,None,:],p[:,None,:]-h[None,:,:2]))
        xy2=np.sum(delta*delta,axis=2)
        floor=walkable[near][None,:] & (h[:,2]<=z0+2*step+.02)
        supported=np.any(floor & (xy2<.001) & (abs(h[:,2]-z0)<.1),axis=1)
        for j in np.flatnonzero(~supported):
            if abs(ground(*p[j])-z0[j,0])>2:
                raise ValueError(('gap',p[j],z0[j,0]))
        # Bottom hemisphere rides up the nosing of the next tread.
        lift=np.max(np.where(floor & (xy2<R*R),h[:,2]-R+np.sqrt(np.maximum(0,R*R-xy2)),z0),
                    axis=1,initial=-1e5)
        foot=np.maximum(lift[:,None],z0)
        dz=np.maximum(0,np.maximum(l[:,2]-(foot+height-R),foot+R-h[:,2]))
        dist=np.sqrt(dz*dz+xy2)-R
        if np.any(dist<-.05):
            i,j=np.unravel_index(dist.argmin(),dist.shape)
            idx=np.flatnonzero(near)[j]
            raise ValueError(('obstacle',p[i],z0[i,0],labels[idx],idx,round(dist[i,j],3)))
        margin=min(margin,float(np.min(dist[:,side_block[near]],initial=1e6)))
    return round(margin,2)
errors=[]
for name,nodes in routes.items():
    lanes=[path(nodes,k) for k in (-41,0,41)]
    gap=cKDTree(lanes[0][:,:2]).query(lanes[2][:,:2])[0].min()-2*R
    assert gap>=-.01
    try:
        m=min(walk(p,under=name=='fighters') for route in lanes for p in (route,route[::-1]))
        print('PASS',name,'samples',sum(map(len,lanes))*2,'pair clearance cm',round(gap,2),'side obstacle margin cm',m)
    except ValueError as ex:errors.append((name,str(ex)))
for name,row in z['rows'].items():
    pts=np.array([point(x,y,row['height']) for x,y in row['positions']])
    for i,p in enumerate(pts):
        try:walk(p[None,:])
        except ValueError as ex:errors.append((name,i+1,str(ex)))
    assert cKDTree(pts).query(pts,k=2)[0][:,1].min()>=2*R
print('Place checks',sum(len(r['positions']) for r in z['rows'].values()))
# Negative controls. Add a phantom guard to the landing, then remove a deck.
for remove in (False,True):
    l,h=lo.copy(),hi.copy()
    p=point(*pads['south']['centre'])
    idx=next(i for i,k in enumerate(labels) if k==('deck' if remove else 'guard') and
             (not remove or np.all((l[i,:2]<p[:2])&(h[i,:2]>p[:2]))))
    if remove:l[idx]+=1e5;h[idx]+=1e5
    else:l[idx]=p- [4,80,0];h[idx]=p+[4,80,100]
    try:walk(path(routes['south landing']),l,h)
    except ValueError as ex:
        assert ('gap' if remove else 'obstacle') in str(ex),str(ex)
        print('Control detected',ex)
    else:raise AssertionError('missed removed deck or phantom rail')
# Also check a missing step. A neighbouring nosing may still touch the
# hemisphere but does not count as a complete floor under the centre.
l,h=lo.copy(),hi.copy()
ids=[i for i,k in enumerate(labels) if k=='tread:original_south']
idx=ids[len(ids)//2]
l[idx]+=1e5
h[idx]+=1e5
try:walk(path(routes['south landing']),l,h)
except ValueError as ex:
    assert 'gap' in str(ex)
    print('Removed tread detected',ex)
else:raise AssertionError('missing tread passed')
print(simple_count,'boxes, one stair surface with',len(faces),'triangles,',len(audit['feet']),'supports')
for e in errors:print('FAIL',e)
sys.exit(bool(errors))


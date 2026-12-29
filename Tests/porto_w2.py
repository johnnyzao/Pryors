"""Check W2 against the current river data, saved map transforms and exported triangle stream."""
from pathlib import Path
import math, gzip, json, struct, hashlib
import numpy as np
root=Path(__file__).resolve().parents[1]
src=root/'Assets/Environments/PortoW2'
river=root/'Assets/Maps/PortoGaia/River'
read=lambda f:json.loads(f.read_text('utf8'))
b=read(river/'layout.json')['buildings'][509]
assert 509 not in read(river/'game.json')['reserved']
a,c,e,f=b['p'][:4]
centre=[(x+y)*.5 for x,y in zip(a,e)]
assert math.dist(centre,(-230.1375,453.5105))<1e-5
raw=(root/'Content/Pryors/Maps/PortoGaia.umap').read_bytes()
top=b['base']+b['floors']*3.35+.55
locations=[(*centre,(b['low']-1+top)/2)]
for side in [-1,1]:
    dx,dy=[(j-i)*side for i,j in zip(c,e)]
    locations.append((centre[0]+dx/4,centre[1]+dy/4,top+.65))
    for j in range(11):
        t=(j+.5)/11-.5
        for level in range(4):
            locations.append((centre[0]+t*(c[0]-a[0])+dx*.501,centre[1]+t*(c[1]-a[1])+dy*.501,b['base']+level*3.35+1.85))
assert len(locations)==91
for pos in locations:
    values=tuple(q*100 for q in pos)
    assert raw.count(struct.pack('<3d',*values))==1,pos
print('Saved PortoGaia 509: 91 exact unique transforms',hashlib.sha256(raw).hexdigest())
data=read(river/'terrain.json')
v=np.array(data['positions']).reshape(-1,3)[:,[0,2,1]]
angle=math.radians(.556184394)
co,si=math.cos(angle),math.sin(angle)
v[:,:2]=(v[:,:2]-[-230.0065,440.011])@np.array([[co,-si],[si,co]])
v[:,2]-=44.5
tri=v[np.array(data['indices']).reshape(-1,3)]
tri=tri[((tri.max(1)[:,:2]>=[-20.5,-6])&(tri.min(1)[:,:2]<=[20.5,27])).all(1)]
groups=json.loads(gzip.decompress((src/'geometry.json.gz').read_bytes()))
shell=np.array(groups['stone']).reshape(-1,3,5)[:,:,:3]/100
ramp=shell[(abs(shell[:,:,0])<=3.001).all(1)&(shell[:,:,1]>=0).all(1)&(shell[:,:,1]<=6).all(1)&(shell[:,:,2]<=.001).all(1)]
ramp=ramp[np.ptp(ramp[:,:,0],axis=1)>.1]  # Exclude the two vertical retaining faces.
assert len(ramp)==2304
assert np.all(np.cross(ramp[:,1]-ramp[:,0],ramp[:,2]-ramp[:,0])[:,2]<0)
def heights(faces,xy):
    a=faces[:,0]
    u=faces[:,1]-a
    v=faces[:,2]-a
    det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    assert (abs(det)>1e-10).all()
    results=[]
    for batch in np.array_split(xy,max(1,len(xy)//80)):
        x,y=(batch[:,None,:]-a[None,:,:2]).transpose(2,0,1)
        p=(x*v[:,1]-y*v[:,0])/det
        q=(u[:,0]*y-u[:,1]*x)/det
        z=np.where((p>=-1e-6)&(q>=-1e-6)&(p+q<=1.000001),a[:,2]+p*u[:,2]+q*v[:,2],-np.inf).max(1)
        assert np.isfinite(z).all()
        results.extend(z)
    return np.array(results)
points=np.array([(x,y) for x in np.linspace(-3,3,49) for y in np.linspace(0,6,61)])
ground=heights(tri,points).reshape(49,61)
deck=heights(ramp,points).reshape(49,61)
assert np.allclose(deck[:,0]-ground[:,0],-.008,atol=.0001)
assert np.min(deck[:,1:]-ground[:,1:])>0 and np.allclose(deck[:,-1],0)
assert np.max(abs(np.diff(np.maximum(ground,deck),axis=1)))<.019
outline=np.array([(x,y) for x in np.linspace(-20.5,20.5,165) for y in [-6,-3,-1,-.1,0,.1,27]]+[(x,y) for x in [-20.5,20.5] for y in np.linspace(0,27,109)])
perimeter=heights(tri,outline)
assert max(perimeter)<-.035
print('Threshold',len(points),'samples, max grade',np.diff(deck,axis=1).max()*10,'perimeter',len(outline),'min slab clearance',-max(perimeter))
boxes=read(src/'obstacles.json')
def route(points):
    radius=min(math.hypot(max(0,min(x,u)-a-w/2,a-w/2-max(x,u)),max(0,min(y,v)-b-h/2,b-h/2-max(y,v)))
        for (x,y),(u,v) in zip(points,points[1:]) for _,a,b,w,h in boxes)
    assert radius>.8,radius
    return round(2*radius,3)
print('Office',route([(0,0),(0,24)]))
for s in [-1,1]:
    print('Sales',route([(0,8.9),(17.65*s,8.9),(17.65*s,2.95),(11.1*s,2.95),(11.1*s,5.6)]))
    print('Stock',route([(0,8.95),(11.25*s,8.95),(11.25*s,15.8),(13*s,15.8),(13*s,20),(15.5*s,20),(15.5*s,24)]))
    print('Till',route([(0,12.85),(3.25*s,12.85),(3.25*s,13.35)]))
print('W2 static PASS')


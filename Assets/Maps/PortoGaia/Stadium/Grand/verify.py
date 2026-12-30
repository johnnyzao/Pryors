"""Check Grand.json.gz directly in Python with NumPy. No Blender or Unreal."""
import gzip
import json
from pathlib import Path

import numpy as np


levels, boxes = json.loads(gzip.decompress(Path(__file__).with_name('Grand.json.gz').read_bytes()))
a = np.array([b if len(b) == 7 else b+[0] for b in boxes])
lo, hi = a[:,:3]/100, a[:,3:6]/100
assert np.isfinite(a).all() and np.all(hi>lo)
centre, half = (lo+hi)/2, (hi-lo)/2
t = np.radians(a[:,6])
c, s = np.cos(t), np.sin(t)
floor = (hi[:,2] == 0)
blockers = (lo[:,2] < 2.3) & (hi[:,2] > 0)


def clearances(x,y):
    # Signed local box extents. A negative pair puts the sample inside the box.
    u = x[:,None]-centre[:,0]
    v = y[:,None]-centre[:,1]
    dx = np.abs(c*u+s*v)-half[:,0]
    dy = np.abs(c*v-s*u)-half[:,1]
    assert np.all(((dx<=.001) & (dy<=.001))[:,floor].any(axis=1)), 'unsupported route'
    return np.hypot(dx[:,blockers].clip(0),dy[:,blockers].clip(0)).min(axis=1)


angles = np.arange(4096)*np.pi/2048
edge = np.stack((33*np.cos(angles[::32]),39*np.sin(angles[::32])),axis=1)
assert len(edge) == 128 and floor.sum() >= 128
for rx,ry in ((31.6,37.6),(27.55,31.55)):
    free = clearances(rx*np.cos(angles),ry*np.sin(angles))
    print(f'Route {rx} x {ry} m, 4096 supported points, minimum clearance {free.min():.4f} m')
    assert free.min() > .60
for sign in (-1,1):
    for axis in (0,1):
        radius = np.linspace((27,31)[axis],(33,39)[axis],256)
        free = clearances(sign*radius*(1-axis),sign*radius*axis)
        print(f'Approach {sign:+d} {"XY"[axis]}, 256 supported points, minimum clearance {free.min():.4f} m')
        assert free.min() > .55
        # Gate 01 (-X) and gate 02 (+Y) pass through to the gallery.
        door = np.array([sign*(26,30)[axis]])
        clearance = clearances(door*(1-axis),door*axis)[0]
        assert clearance>1.16 if sign==2*axis-1 else clearance==0

def check_interior():
    data = json.loads(Path(__file__).with_name('interior.json').read_bytes())
    lights = np.array(json.loads(Path(__file__).with_name('lights.json').read_bytes()))
    assert len(lights)>=10 and lights.shape[1]==3
    assert np.isfinite(lights).all()
    assert len(data['routes'])>=6 and len(data['loot'])==3

    def offsets(points):
        u,v = (points[:,:2,None]-centre[:,:2].T).transpose(1,0,2)
        return np.abs(c*u+s*v)-half[:,0],np.abs(c*v-s*u)-half[:,1]

    # Nearest light to a box, including overhead lintels and both slab faces.
    dx,dy = offsets(lights)
    dz = np.abs(lights[:,2,None]-centre[:,2])-half[:,2]
    sep = np.sqrt(dx.clip(0)**2+dy.clip(0)**2+dz.clip(0)**2)
    assert sep.min()>.10,(lights[sep.min(axis=1).argmin()],sep.min())
    print(f'{len(lights)} free lamp points, minimum box separation {sep.min():.3f} m')

    tables = []
    for x,y,z,yaw in data['loot']:
        # Verify the full rectangular footprint with separating axes from both
        # boxes. The long table axis is local Y. Include the four floor contacts.
        assert z==0
        theta = np.radians(yaw)
        axes = np.array([[np.cos(theta),np.sin(theta)],[-np.sin(theta),np.cos(theta)]])
        h = np.array([.46,.74])
        corners = np.array([x,y])+(h*np.array([[-1,-1],[-1,1],[1,-1],[1,1]]))@axes
        assert np.min(clearances(*corners.T))>.08,(x,y,corners)
        axis_x,axis_y = np.column_stack((c,s)),np.column_stack((-s,c))
        spans = np.stack((axis_x,axis_y),axis=1)
        separation = np.abs((centre[:,:2]-[x,y])@axes.T)-h
        separation -= (np.abs(spans@axes.T)*half[:,:2,None]).sum(axis=1)
        dx,dy = offsets(np.array([[x,y,z]]))
        other = np.stack((dx[0],dy[0]),axis=1)-np.abs(spans@axes.T)@h
        assert (np.maximum(separation.max(axis=1),other.max(axis=1))[(lo[:,2]<1.20)&(hi[:,2]>0)]>.08).all(),(x,y)
        # Match the installer's long-face standing probe at +/- 108 cm.
        access = [np.array([x,y])+v*axes[0] for v in (-1.08,1.08)]
        valid = []
        for spot in access:
            dx,dy = offsets(spot[None,:])
            if ((dx[0,floor]<=0)&(dy[0,floor]<=0)).any():
                valid.append(clearances(*spot[:,None])[0])
        assert valid and max(valid)>.42,(x,y,valid)
        assert np.linalg.norm(np.array([x,y])-data['mission'][:2])>1.35
        tables.append((np.array([x,y]),axes,h))
    assert min(np.linalg.norm(p-q) for i,(p,_,_) in enumerate(tables) for q,_,_ in tables[:i])>8

    def walk(path,label,require_tables):
        samples = []
        for a,b in zip(path,path[1:]):
            a,b = np.array(a),np.array(b)
            samples.extend(np.linspace(a,b,1+int(np.ceil(np.linalg.norm(a-b)/.05))))
        points = np.array(samples)
        assert np.all(points[:,2]==0)
        free = np.concatenate([clearances(*batch[:,:2].T) for batch in np.array_split(points,5)])
        for p,axes,h in tables:
            gap = np.linalg.norm((np.abs((points[:,:2]-p)@axes.T)-h).clip(0),axis=1)
            if require_tables:
                assert gap.min()<.86,(label,p,gap.min())
            free = np.minimum(free,gap)
        # A cylinder 2.30 m high contains the 42 x 96 cm capsule at floor
        # level and at the coordinator's sweep height of 1.12 m. The half-step
        # margin covers every point between samples, including the turns.
        print(f'{label} minimum clearance including tables {free.min():.4f} m at {points[free.argmin()]}')
        assert free.min()>.42+.025
    for i,route in enumerate(data['routes']):
        assert route[0][0]<-26 and route[-1][1]>30
        walk(route,'Passage '+str(i+1),i<2)
    # From the sheltered side of the central pier into the objective recess.
    def local(i,d):
        a = i*np.pi/64
        return [(26-d)*np.cos(a),(30-d)*np.sin(a),0]
    walk([local(51,6.40),local(50,6.58),local(48,6.58),data['mission']],'Objective approach',False)
    check_hall(data,walk)

    # Measure each tread on the actual exported boxes and clear a 42 cm
    # standing capsule over the next riser in both directions of travel.
    for station,sign in ((28,1),(68,-1)):
        angle = station*np.pi/64
        tangent = np.array([-np.sin(angle),np.cos(angle)])
        base = np.array(local(station,4.7)[:2])
        points = base+sign*tangent*np.array([3.02,2.29,1.87,1.14])[:,None]
        dx,dy = offsets(points)
        under = (dx<=0)&(dy<=0)&(hi[:,2]<1.0)
        tread = np.where(under,hi[:,2],-np.inf).max(axis=1)
        assert np.allclose(tread,[0,.15,.30,.45]),tread
        for a,b,z in zip(points,points[1:],tread[1:]):
            dx,dy = offsets(np.linspace(a,b,40))
            nearby = np.hypot(dx.clip(0),dy.clip(0))<.42
            assert not np.any(nearby & (hi[:,2]>z+.16)&(lo[:,2]<z+2.08))
        print(f'Landing {station} contact heights {tread} m')


def check_hall(data,walk):
    """Test movement and view corridors against exported oriented boxes."""
    origin = np.array([-16.6,20.6,0])/np.sqrt(2)
    across = np.array([-1,-1,0])/np.sqrt(2)
    out = np.array([-1,1,0])/np.sqrt(2)

    def room(x,y):
        return origin+across*x+out*y

    # A central disk for movement and the follow camera measured to the
    # nearest vertical obstruction. The ceiling remains above the probe.
    point = room(0,-8.70)
    radius = clearances(*point[:2,None])[0]
    assert radius>=4
    print(f'Unobstructed centre diameter {radius*2:.2f} m')
    for r in (1,2,3,4):
        ring = point+np.outer(np.cos(angles[::16])*r,across)+np.outer(np.sin(angles[::16])*r,out)
        assert clearances(*ring[:,:2].T).min()>=radius-r-.001

    # Parallel centres one metre apart leave 16 cm between 84 cm bodies.
    # Sweep each side separately through all three openings and both ways
    # across the room. Include the link in front of the objective wings.
    for shift in (-.50,.50):
        for i in (41,48,55):
            angle = i*np.pi/64
            side = np.array([-np.sin(angle),np.cos(angle),0])
            crossing = [np.array([(26-d)*np.cos(angle),(30-d)*np.sin(angle),0])+shift*side
                        for d in (6.6,11.44)]
            walk(crossing,f'Portal {i} offset {shift:+.1f}',False)
        for v in (-6.32,-11.57,2.66,-19.97,-23.95):
            walk([room(x,v+shift) for x in (-3.92,3.92)],f'Crossing {v} offset {shift:+.1f}',False)
        for u in (-6.60,6.60):
            walk([room(u+shift,v) for v in (-11.43,-16.44)],f'Service portal {u} offset {shift:+.1f}',False)
        walk([room(shift,v) for v in (-15.61,-24.19)],f'Central service lane offset {shift:+.1f}',False)
    walk([room(-7.75,-19.97),room(-7.75,-24.04),room(7.75,-24.04),
          room(7.75,-19.97)],'Deep flank',False)
    # Both sides of the rear kiosk and the two return counter ends are
    # reachable independently of the loot and mission spawn decisions.
    for u,v in ((6.38,-7.22),(-6.38,-9.20)):
        lane = 3.92*np.sign(u)
        far = u+2.25*np.sign(u)
        walk([room(lane,v+1.68),room(far,v+1.68),room(far,v-1.68),
              room(lane,v-1.68)],'Return counter loop',False)

    def blocked(start,end,z):
        # Exact slab intersection in each KBoxElem local frame.
        use = (lo[:,2]<z)&(hi[:,2]>z)
        points = np.stack((start,end))[:,:2,None]-centre[use,:2].T
        x,y = points.transpose(1,0,2)
        q = np.stack((x*c[use]+y*s[use],y*c[use]-x*s[use]),axis=-1)
        direction = q[1]-q[0]
        fixed = np.abs(direction)<1e-8
        extent = half[use,:2]
        inside = (~fixed|(np.abs(q[0])<=extent)).all(axis=1)
        den = np.where(fixed,1,direction)
        aa,bb = (-extent-q[0])/den,(extent-q[0])/den
        enter = np.where(fixed,-np.inf,np.minimum(aa,bb)).max(axis=1)
        leave = np.where(fixed,np.inf,np.maximum(aa,bb)).min(axis=1)
        return (inside&(np.maximum(enter,0)<=np.minimum(leave,1))).any()

    assert not blocked(room(-5.95,-6.12),room(5.95,-6.12),1.60)
    assert not blocked(room(-7.75,-19.97),room(7.75,-19.97),1.60)
    for sign,v in ((-1,-18.14),(1,-21.78)):
        a,b = room(sign*5.2,v+1.6),room(sign*5.2,v-1.6)
        assert blocked(a,b,.92) and not blocked(a,b,1.60)
        assert blocked(room(sign*3.36,v+1.64),room(sign*3.36,v-1.64),1.60)
    for sign,v in ((1,-7.22),(-1,-9.20)):
        a,b = room(sign*5.7,v+1.64),room(sign*5.7,v-1.64)
        assert blocked(a,b,.92) and not blocked(a,b,1.60)
        assert blocked(room(sign*7.34,v+1.64),room(sign*7.34,v-1.64),1.60)
    goal = np.array(data['mission'])
    for p in (point,room(6,-.52),room(-6,-1.23),np.array([-26,0,0]),np.array([0,30,0])):
        assert blocked(p,goal,1.60),p
    assert not blocked(room(0,-2.16),goal,1.60)
    print('Sight lines PASS: low returns, solid shafts, crossfire and objective shielding')


check_interior()

counts = []
for lod,level in enumerate(levels):
    assert list(level) == ['Concrete','stone','steel','lamp','glass','navy','ivory','Grass']
    assert all(row and len(row)%24==0 for row in level.values())
    vertices = np.concatenate([np.array(row).reshape(-1,3,8) for row in level.values()])
    assert np.isfinite(vertices).all()
    xyz, normal, uv = vertices[:,:,:3]/100, vertices[:,:,3:6], vertices[:,:,6:]
    assert np.allclose(np.linalg.norm(normal,axis=2),1)
    first,second,third = xyz.transpose(1,0,2)
    cross = np.cross(second-first,third-first)
    assert np.all(np.einsum('ij,ij->i',cross,normal[:,0])>1e-8), 'degenerate or reversed triangle'
    ab, ac = uv[:,1]-uv[:,0], uv[:,2]-uv[:,0]
    assert np.all(np.abs(ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]) > 1e-10), 'collapsed UV area'
    assert np.allclose(xyz.min(axis=(0,1)),[-33,-39,-5])
    assert np.allclose(xyz.max(axis=(0,1))[:2],[33,39])
    assert np.all((xyz[:,:,0]/33)**2+(xyz[:,:,1]/39)**2<=1.00001)
    # Check every vertex on both edges of the skirt against the shared polygon.
    stone = np.array(level['stone']).reshape(-1,8)[:,:3]/100
    for z in (-5,0):
        rim = stone[stone[:,2]==z,:2]
        rim = np.unique(rim[(rim[:,0]/33)**2+(rim[:,1]/39)**2>.99999],axis=0)
        assert len(rim)==128
        assert np.linalg.norm(edge[:,None]-rim[None,:],axis=2).min(axis=1).max()<.00001
    glazing = np.array(level['glass']).reshape(-1,8)[:,:3]/100
    glazed = glazing[glazing[:,2]==.25]
    assert np.allclose((glazed[:,0]/26)**2+(glazed[:,1]/30)**2,1)
    expected = [i for i in range(128) if i%16!=8 and i not in (32,64)]
    facade = edge[expected]*[26/33,30/39]
    assert len(np.unique(glazed,axis=0))==len(facade)
    assert np.linalg.norm(facade[:,None]-glazed[None,:,:2],axis=2).min(axis=1).max()<.00001
    # The pitch finish reads centimetres from continuous local coordinates.
    grass = np.array(level['Grass']).reshape(-1,8)
    assert np.allclose(400*np.column_stack((grass[:,6],1-grass[:,7])), grass[:,:2],atol=.001)
    assert np.allclose(grass[:,2],454)
    assert np.allclose(np.abs(grass[:,:2]).max(axis=0),[1395,2095])
    assert np.all(xyz[:,:,2].max(axis=1)[(np.abs(first[:,0])<12.31)&(np.abs(first[:,1])<19)] < 6)
    if lod<2:
        # At both street LODs, all four plates must carry outward-facing
        # relief above the dark backboard, not just an empty mounting.
        letters = np.array(level['ivory']).reshape(-1,3,8)
        for angle in (np.pi,np.pi/2,0,-np.pi/2):
            out = np.array([np.cos(angle),np.sin(angle),0])
            right = np.array([np.sin(angle),-np.cos(angle),0])
            delta = letters[:,:,:3]-out*[2992,3440,0]
            depth, u, z = delta@out, delta@right, delta[:,:,2]
            relief = ((depth>24.31)&(depth<39)&(np.abs(u)<94)&(z>375)&(z<540)).all(axis=1)
            assert relief.sum()>25 and (letters[relief,:,3:6]@out).max()>.999
            assert np.ptp(z[relief])>140
    for sign in (-1,1):
        assert np.max(first[sign*first[:,0]>12,2])>26, 'arch missing'
    print(f'LOD{lod} {len(vertices)} triangles, top {xyz[:,:,2].max():.4f} m')
    counts.append(len(vertices))
assert len(counts)==3 and counts[0]>counts[1]>counts[2]
print(f'Grand offline PASS, {len(a)} simple boxes, eight slots, all three levels')

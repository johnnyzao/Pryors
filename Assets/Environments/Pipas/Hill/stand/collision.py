"""Compile simple stand boxes and one collision-only sheet for stair contacts.
No rendering, lighting or material changes. All coordinates in stand-local cm.
"""
from pathlib import Path
import math, json, hashlib, itertools, collections
D=Path(__file__).resolve().parent
M=D/'model'
read=lambda p: json.loads(p.read_bytes())
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def frozen():
    for line in (D/'visual.sha256').read_text().splitlines():
        sha,path=line.split('  ')
        assert digest(M/path).upper()==sha,path
    assert digest(D.parent/'zone.json')==read(M/'prop.json')['zone_sha256']
    assert read(D.parent/'zone.json')['version']==4
    print('PASS frozen Blender, GLB and FBX files and zone v4')

def compile_contacts(spec,audit):
    zone=read(D.parent/'zone.json')
    assert digest(D.parent/'zone.json')==spec['zone_sha256']
    cx,cy=zone['ring']['centre']
    cz=zone['ring']['height']
    old=spec['meshes']['']['collision']
    assert len(old)==len(audit['kinds'])
    boxes,kinds=[],[]
    # A straight rail contains its own uprights. Keep the end radius, never
    # a post pitch past the last post. Keep isolated load-bearing legs.
    for b,k in zip(old,audit['kinds']):
        if k not in ('deck','guard','leg','shelf'):continue
        x,y,h=b['centre_cm']
        w,d,a=b['size_cm']
        if k=='deck':
            h+=a/2
            a=22
            h-=a/2
        if k=='guard':
            if w>d:w,d=w+10,10
            else:w,d=10,d+10
        boxes.append(dict(centre_cm=[x,y,h],size_cm=[w,d,a]))
        kinds.append(k)
    # Merging columns across an 80 cm opening would add a wall below the stand.
    gaps=[math.dist(a[:2],b[:2])-10 for a,b in itertools.combinations(audit['feet'],2)]
    assert min(gaps)>80
    print('Minimum leg gap cm',min(gaps))
    vertices,indices,patches,lookup=[],[],[],{}
    def index(p):
        key=tuple(round(q,6) for q in p)
        if key not in lookup:
            lookup[key]=len(vertices)
            vertices.append(key)
        return lookup[key]
    def quad(kind,corners):
        a,b,c,d=map(index,corners)
        assert len({a,b,c,d})==4
        indices.extend([[a,b,c],[a,c,d]])
        patches.append([name,kind])
    def strip(kind,x0,h0,x1,h1,y0,y1):
        q=[(x0,y0,h0),(x1,y0,h1),(x1,y1,h1),(x0,y1,h0)]
        quad(kind,q if sign>0 else list(reversed(q)))
    for f in zone['stairs']:
        name=f['name']
        sign,dy=f['direction']
        assert not dy and abs(sign)==1
        fx,fy,fz=f['foot']
        x,y,h=[round(100*t,6) for t in (fx-cx,fy-cy,fz-cz)]
        n=f['steps']
        r,t,w=[round(f[k]*100,6) for k in ('rise','tread','width')]
        # A continuous plane cannot match both sides of any vertical riser.
        # A centred plane splits the error, a plane through the landings
        # misses the nose by a full rise. Keep each horizontal top exact.
        print(name,n,'steps, ramp error cm',r/2,'centred,',r,'at grade')
        lo,hi=y-w/2+.8,y+w/2-.8
        for i in range(n):
            xa,xb=x+sign*i*t,x+sign*(i+1)*t
            z=h+(i+1)*r
            strip('riser',xa,z-r,xa,z,lo,hi)
            strip('tread',xa,z,xb,z,lo,hi)
            if not name.startswith('approach'):
                # Overhead clearance below suspended flights. Ground backs the approach.
                strip('soffit',xb,z-6,xa,z-6,lo,hi)
        tip,top=x+sign*n*t,h+n*r
        # One closed sloping guard per side, cut vertically at each landing.
        for s in (-1,1):
            b=y+s*(w/2-5)
            l,u=b-3.5,b+3.5
            z0,z1=h-7,top-7
            strip('rail',x,z0+106,tip,z1+106,l,u)
            strip('rail',tip,z1,x,z0,l,u)
            strip('rail',x,z0,x,z0+106,l,u)
            strip('rail',tip,z1+106,tip,z1,l,u)
            for py in (l,u):
                q=[(x,py,z0),(tip,py,z1),(tip,py,z1+106),(x,py,z0+106)]
                quad('rail',q if (py==l)==(sign>0) else list(reversed(q)))
    spec['meshes']['']['collision']=boxes
    spec['stair_contact']='SM_FightHillSteps'
    data=dict(zone_sha256=spec['zone_sha256'],vertices_cm=vertices,faces=indices,patches=patches)
    (M/'stairs.json').write_text(json.dumps(data,separators=(',',':')))
    (M/'prop.json').write_text(json.dumps(spec,indent=2))
    (M/'audit.json').write_text(json.dumps(dict(kinds=kinds,feet=audit['feet'])))
    print('Boxes',len(old),'->',len(boxes),dict(collections.Counter(kinds)))
    print('One static stair surface:',len(vertices),'vertices',len(indices),'triangles')
    print('Live boxes',len(read(Path('Assets/Environments/Pipas/Stand/prop.json'))['meshes']['']['collision']))
if __name__=='__main__':
    frozen()
    compile_contacts(read(D/'before.json'),read(D/'before-audit.json'))
    frozen()

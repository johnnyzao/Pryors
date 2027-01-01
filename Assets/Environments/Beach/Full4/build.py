"""Build the named beach prop with Blender. Coordinates are metres, Z up."""
import sys,json,math,random,bpy
from math import sin,cos,pi,sqrt,atan2,degrees
from mathutils import Vector as V
from pathlib import Path
base=Path(__file__).resolve().parent
root=base.parents[3]
scripts=root/'.agents/skills/pryors-decor/scripts'
sys.path.insert(0,str(scripts))
from prop_kit import Kit
ID=sys.argv[-1]
d=base/ID
d.mkdir(exist_ok=True)
spec=json.loads((base/'sizes.json').read_text())[ID]
length,width,height,budget=spec
coll=[]
prop=dict(id=ID,content='Beach/Full4',size_cm=[width*100,length*100,height*100],budget=budget,family='Tide',atlas=2048,sheet='..',tile='x',meshes={'':dict(collision=coll)})
def save():(d/'prop.json').write_text(json.dumps(prop,indent=2))
save()
kit=Kit(str(d/'build.py'))
bpy.context.preferences.filepaths.save_version=0
Z=V((0,0,1))
X=V((1,0,0))
Y=V((0,1,0))
def collision(c,s,yaw=0,pitch=0,roll=0):
    if not lod:coll.append(dict(centre_cm=list(c),size_cm=list(s),yaw=yaw,pitch=pitch,roll=roll))
def railhit(a,b,w,h):
    axis=V(b)-V(a)
    collision((V(a)+V(b))/2,(axis.length,w,h),degrees(atan2(axis.y,axis.x)),degrees(atan2(axis.z,math.hypot(axis.x,axis.y))))
def face(q,k,uv=None,normals=None):
    rows.add(k)
    q=list(map(V,q))
    if uv is None:
        a=(q[1]-q[0]).length
        b=(q[-1]-q[0]).length
        if b>a and len(q)==4:
            q=q[1:]+q[:1]
            if normals is not None:normals=list(normals[1:])+list(normals[:1])
            a,b=b,a
        u=rng.randrange(2048)
        v=128*k+8
        uv=[(u,v),(u+max(3,a*375),v),(u+max(3,a*375),v+112),(u,v+112)][:len(q)]
    for j in range(1,len(q)-1):
        ids=[0,j,j+1]
        pts=[q[i].copy() for i in ids]
        for t in pts:t.x=-t.x
        n=-(pts[1]-pts[0]).cross(pts[2]-pts[0]).normalized()
        assert n.length>.9,(k,pts)
        ns=[n]*3 if normals is None else [V((-normals[i][0],normals[i][1],normals[i][2])).normalized() for i in ids]
        mesh.poly(pts,ns,[uv[i] for i in ids])
def cap(q,k):
    n=len(q)
    face(q,k,[(512+54*cos(2*pi*i/n),128*k+64+54*sin(2*pi*i/n)) for i in range(n)])
def join(a,b,k,closed=True):
    for i in range(len(a) if closed else len(a)-1):
        j=(i+1)%len(a)
        face([a[i],a[j],b[j],b[i]],k[i] if isinstance(k,list) else k)
def smoothjoin(a,b,k,closed=True):
    def radial(r):
        center=sum(map(V,r),V())/len(r)
        return [(V(v)-center).normalized() for v in r]
    na,nb=radial(a),radial(b)
    for i in range(len(a) if closed else len(a)-1):
        j=(i+1)%len(a)
        face([a[i],a[j],b[j],b[i]],k[i] if isinstance(k,list) else k,normals=[na[i],na[j],nb[j],nb[i]])
def beam(a,b,w,h,k=3,hit=False,ends=True):
    a,b=V(a),V(b)
    axis=(b-a).normalized()
    r=(Z.cross(axis) if abs(axis.z)<.999 else Y.copy()).normalized()
    z=axis.cross(r)
    p,q=[[v+r*(i*w/2)+z*(j*h/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]] for v in (a,b)]
    join(p,q,k)
    if ends:face(p[::-1],k);face(q,k)
    if hit:railhit(a,b,w,h)
def box(c,s,k=3,hit=False):
    a,b,h=s
    beam(V(c)-X*a/2,V(c)+X*a/2,b,h,k)
    if hit:collision(c,s)
def pipe(path,r,k,n=6,ends=True,hit=False):
    path=list(map(V,path))
    for i,p in enumerate(path):
        axis=(path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
        if not i:right=Y.copy() if abs(axis.y)<.9 else X.copy()
        up=axis.cross(right).normalized()
        right=up.cross(axis).normalized()
        radius=r[i] if isinstance(r,list) else r
        ring=[p+radius*(cos(j*2*pi/n)*right+sin(j*2*pi/n)*up) for j in range(n)]
        if i:
            join(prev,ring,k)
            if hit:railhit(path[i-1],p,radius*1.8,radius*1.8)
        elif ends:cap(ring[::-1],k)
        prev=ring
    if ends:cap(ring,k)
def build(level):
    global lod,mesh,rng
    lod=level
    rng=random.Random(44)
    mesh=kit.mesh()
    exec((d/'model.py').read_text(encoding='utf-8-sig'),globals())
    pts=[v for f in mesh.faces for v in f[0]]
    mn=V([min(v[i] for v in pts) for i in range(3)])
    mx=V([max(v[i] for v in pts) for i in range(3)])
    center=(mx+mn)/2
    center.z=mn.z
    scale=V([spec[i]/(mx[i]-mn[i]) for i in range(3)])
    print('FIT',level,scale,center)
    for _,ns,_ in mesh.faces:
        for i,n in enumerate(ns):ns[i]=V([n[j]/scale[j] for j in range(3)]).normalized()
    for v in pts:
        v-=center
        for i in range(3):v[i]*=scale[i]
    if not level:
        for b in coll:
            for i in range(3):
                b['centre_cm'][i]=(b['centre_cm'][i]-center[i]*(-1 if i==0 else 1))*100*scale[i]
                b['size_cm'][i]*=scale[i]*100
    return {'Body':(mesh,(0,0,0))}
rows=set()
kit.finish(build)
prop['rows']=sorted(rows)
save()
exec((scripts/'export_prop.py').read_text())


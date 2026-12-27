"""Blender 4.5. Model dimensions in cm, right/out/up from front. Run with -- neutral first."""
from pathlib import Path
from math import cos, sin, tau, pi, hypot
import sys, json, os
import bpy

HERE = Path(__file__).resolve().parent
PROJECT = next(p for p in HERE.parents if (p / 'Pryors.uproject').is_file())
sys.path.insert(0, str(PROJECT / '.agents/skills/pryors-decor/scripts'))
sys.dont_write_bytecode = True
from prop_kit import Kit, Mesh

# Islands all use a top-left origin, with a minimum 4 pixel margin.
R = dict(front=[6,6,244,132], back=[262,6,244,132],
         left=[6,149,78,132], right=[95,149,78,132],
         top=[184,149,253,88], finder=[449,149,56,39],
         dial=[449,199,56,56], lens=[6,292,112,112],
         base=[184,248,251,54], shoe=[184,314,58,46],
         release=[252,314,60,60], wheel=[322,314,60,60],
         brass=[392,314,113,26], lug=[392,351,113,24],
         teeth=[184,386,320,18], focus=[8,416,496,89])
R['finderBack']=[127,292,47,51]
R['edge']=[127,354,47,50]
(HERE/'regions.json').write_text(json.dumps(R,indent=2))
neutral = 'neutral' in sys.argv
if neutral:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit = Kit.__new__(Kit)
    kit.size=[512,512]
    kit.material=bpy.data.materials.new('M_HouseCamera')
    kit.material.use_nodes=True
    kit.material.use_backface_culling=True
else:
    kit=Kit(str(HERE/'build.py'))
bpy.context.preferences.filepaths.save_version = 0

def uv(name,u,v):
    x,y,w,h = R[name]
    return (x+u*w,y+v*h)

def coord(p): return (-p[1]/100,-p[0]/100,p[2]/100)
def normal(p): return (-p[1],-p[0],p[2])

def face(m,points,normals,name,base=None):
    if isinstance(normals,tuple): normals=[normals]*len(points)
    base=base or [(0,0),(1,0),(1,1),(0,1)]
    if len(points)>4:
        for i in range(1,len(points)-1):
            ids=[0,i,i+1]
            face(m,[points[k] for k in ids],[normals[k] for k in ids],name,[base[k] for k in ids])
        return
    m.poly([coord(p) for p in points],[normal(p) for p in normals],[uv(name,*q) for q in base])

def body(m,level):
    # Circular corners with real tangent continuity and a narrow brushed return on both edges.
    end=[6.02,6.02,6.5][level]
    radius=.85
    steps=2 if level==0 else 1
    rings=[(.15,0), (0,.16), (0,6.30), (.15,6.46)] if level==0 else [(0,0),(0,6.46)]
    loop=[]
    for i,(u,d,side) in enumerate(((end-radius,.1-radius,'front'),(-end+radius,.1-radius,'left'),(-end+radius,-4+radius,'back'),(end-radius,-4+radius,'right'))):
        for j in range(steps+1):
            a=(i+j/steps)*pi/2
            loop.append((u,d,cos(a),sin(a)))
    def at(i,b):
        u,d,x,y=loop[i]; inset,z=rings[b]
        return (u+x*(radius-inset),d+y*(radius-inset),z)
    def unit(i,b):
        x,y=loop[i][-2:]
        return (0,0,-1 if b==0 else 1) if len(rings)==4 and b in (0,3) else (x,y,0)
    for i in range(len(loop)):
        j=(i+1)%len(loop)
        # One unwrap around the wide faces, cut only at the two side seams.
        x0,d0,_=at(i,1)
        x1,d1,_=at(j,1)
        if abs(x0-x1)<.01:
            name='left' if x0<0 else 'right'
            U=lambda p: (.1-p[1])/4.1
        else:
            name='front' if d0+d1>-3.9 else 'back'
            U=lambda p: .5+(p[0] if name=='front' else -p[0])/(2*end)
        for k in range(len(rings)-1):
            corners=[(i,k),(j,k),(j,k+1),(i,k+1)]
            pts=[at(*c) for c in corners]
            face(m,pts,[unit(*c) for c in corners],name,[(U(p),1-p[2]/6.46) for p in pts])
    for b,h,name in ((0,-1,'base'),(-1,1,'top')):
        pts=[at(i,b) for i in range(len(loop))]
        face(m,pts,(0,0,h),name,[(.5+p[0]/(2*end),(p[1]+4)/4.1) for p in pts])

def tower(m,lod):
    # The sloped finder runs right through to the eyepiece at the back.
    x=1.18
    top=7.8 if lod==2 else 7.47
    profile=[(-2.01,6.46),(-1.28,top),(1.28,top),(2.01,6.46)]
    for sign,d in [(1,-.078),(-1,-3.82)]:
        pts=[(x+u,d,z) for u,z in profile]
        face(m,pts,(0,sign,0),'finder' if sign==1 else 'finderBack',[(.5+u*sign/4.02,1-(z-6.46)/(top-6.46)) for u,z in profile])
    for i,angle in enumerate([(-.82,0,.57),(0,0,1),(.82,0,.57)]):
        a,b=profile[i:i+2]
        pts=[(x+u,d,z) for (u,z),d in [(a,-3.82),(b,-3.82),(b,-.078),(a,-.078)]]
        face(m,pts,angle,'top',[(.5+p[0]/12.04,(p[1]+4)/4.1) for p in pts])
    # Thin raised flash foot.
    u0,u1=x-.88,x+.88
    d0,d1=-3.07,-.80
    if lod==2:
        return
    pts=[(u0,d0,7.8),(u1,d0,7.8),(u1,d1,7.8),(u0,d1,7.8)]
    face(m,pts,(0,0,1),'shoe')
    for i,n in enumerate([(0,-1,0),(1,0,0),(0,1,0),(-1,0,0)]):
        a,b=pts[i],pts[(i+1)%4]
        face(m,[a,b,(*b[:2],7.47),(*a[:2],7.47)],n,'edge')

def knobs(m,lod):
    if lod==2: return
    count=[8,6][lod]
    for x,d,r,z,region in [(-4.65,-1.92,.93,6.93,'dial'),(-2.17,-1.98,.93,7.20,'wheel'),(4.44,-1.69,.94,6.85,'release')]:
        unit=[(cos(tau*i/count),sin(tau*i/count)) for i in range(count)]
        ring=lambda i,h:(x+unit[i][0]*r,d+unit[i][1]*r,h)
        for i in range(count):
            j=(i+1)%count
            n,q=(*unit[i],0),(*unit[j],0)
            face(m,[ring(i,z),ring(j,z),ring(j,6.46),ring(i,6.46)],[n,q,q,n],'teeth',[(i/count,0),((i+1)/count,0),((i+1)/count,1),(i/count,1)])
        face(m,[ring(i,z) for i in range(count)],(0,0,1),region,[(.5+.5*a,.5+.5*b) for a,b in unit])

def lens(m,lod):
    count=[18,12,10][lod]
    # Profile in (distance to back of lens, radius). One continuous barrel unwrap.
    rings=[[(-.11,3.17),(3.62,3.09),(4,2.88),(4,2.01),(3.77,1.9)],
           [(-.11,3.17),(3.76,3.09),(4,2.88),(4,1.9)],
           [(-.11,3.17),(4,2.95)]][lod]
    def pt(i,b):
        d,r=rings[b]; a=tau*i/count
        return (1.18+r*cos(a),d,3.42+r*sin(a))
    def radial(i,b):
        u,d,z=pt(i,b); return (.5+(u-1.18)/5.96,.5-(z-3.42)/5.96)
    def side(i,d):
        a=tau*i/count
        return (cos(a)*d,0,sin(a)*d)
    for i in range(count):
        j=(i+1)%count
        for b in range(len(rings)-1):
            pts=[pt(i,b),pt(j,b),pt(j,b+1),pt(i,b+1)]
            if b<2:
                start=(0,.88)[b]; end=.88 if b==0 and lod<2 else 1
                n,q=side(i,1),side(j,1)
                raised=[(p[0]*.78,.626,p[2]*.78) for p in (q,n)]
                face(m,pts,[n,q,*(raised if b==1 else [q,n])],'focus',[(i/count,start),((i+1)/count,start),((i+1)/count,end),(i/count,end)])
            else:
                ns=(0,1,0) if b==2 else [(p[0]*.89,.456,p[2]*.89) for p in [side(i,-1),side(j,-1),side(j,-1),side(i,-1)]]
                face(m,pts,ns,'lens',[radial(i,b),radial(j,b),radial(j,b+1),radial(i,b+1)])
        # Convex crown of the optical element. The insert is opaque.
        if lod==0:
            ns=[(.26*cos(tau*k/count),.9656,.26*sin(tau*k/count)) for k in (i,j)]+[(0,1,0)]
            face(m,[pt(i,-1),pt(j,-1),(1.18,3.98,3.42)],ns,'lens',[radial(i,-1),radial(j,-1),(.5,.5)])
    if lod:
        face(m,[pt(i,-1) for i in range(count)],(0,1,0),'lens',[radial(i,-1) for i in range(count)])

def lugs(m,lod):
    if lod==2: return
    # Open strap loops anchored into each side. Hollow centres survive close views.
    for sign in (-1,1):
        if lod==1:
            pts=[(sign*6.50,d,z) for d,z in ((-2.44,6),(-2.44,4.87),(-1.35,4.87),(-1.35,6))]
            face(m,pts,(sign,0,0),'lug')
            for i,n in enumerate([(0,-1,0),(0,0,-1),(0,1,0),(0,0,1)]):
                a,b=pts[i],pts[(i+1)%4]
                face(m,[a,b,(5.99*sign,*b[1:]),(5.99*sign,*a[1:])],n,'lug')
            continue
        outline=[(-2.44,6.0),(-2.44,4.87),(-1.35,4.87),(-1.35,6.0)]
        inner=[(-2.19,6.0),(-2.19,5.12),(-1.60,5.12),(-1.60,6.0)]
        for i,(du,dz) in enumerate([(-1,0),(0,-1),(1,0)]):
            a,b=outline[i:i+2]; p,q=inner[i:i+2]
            def side(k,d):return (sign*((5.99 if k[1]==6 else 6.21) if d==-1 else 6.50),k[0],k[1])
            if i!=1:
                e,f=(a,p) if i==0 else (b,q)
                face(m,[side(e,-1),side(e,1),side(f,1),side(f,-1)],(0,0,1),'lug')
            for s in (-1,1):
                pts=[side(k,s) for k in [a,b,q,p]]
                face(m,pts,(s*sign,0,0),'lug')
            for (A,B),f in [((a,b),1),((p,q),-1)]:
                pts=[side(A,-1),side(B,-1),side(B,1),side(A,1)]
                face(m,pts,(0,du*f,dz*f),'lug')

def make(lod):
    mesh=Mesh()
    for part in (body,tower,knobs,lens,lugs): part(mesh,lod)
    return {'Body':(mesh,(0,0,0))}
if neutral:
    ob=kit._object(make(0)['Body'][0],'SM_HouseCamera_Body_LOD0',(0,0,0))
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'neutral.blend'))
    bpy.ops.export_scene.gltf(filepath=str(HERE/'neutral.glb'),export_tangents=True)
else:
    kit.finish(make)

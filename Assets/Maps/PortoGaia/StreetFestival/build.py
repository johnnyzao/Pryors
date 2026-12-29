"""Modular street festival. Inputs in centimetres, positive Y downhill."""
import bpy as b
from pathlib import Path
from math import sin,cos,pi
from mathutils import Vector
D=Path(__file__).parent
b.ops.wm.read_factory_settings(use_empty=True)
mat=b.data.materials.new('Festival')
mat.use_nodes=True
nodes=mat.node_tree.nodes
bs=nodes.get('Principled BSDF')
def link(a,k,c,i):
    mat.node_tree.links.new(a.outputs[k],c.inputs[i])
for j,key in enumerate(('Color','Normal','ORM')):
    t=nodes.new('ShaderNodeTexImage')
    t.location=(-800,-j*300)
    t.image=b.data.images.load(str(D/f'T_Festival_{key}.png'))
    if j:t.image.colorspace_settings.name='Non-Color'
    if j==0:link(t,0,bs,'Base Color')
    if j==1:
        n=nodes.new('ShaderNodeNormalMap')
        link(t,0,n,'Color')
        link(n,0,bs,'Normal')
    if j==2:
        n=nodes.new('ShaderNodeSeparateColor')
        link(t,0,n,'Color')
        link(n,1,bs,'Roughness')
        link(n,2,bs,'Metallic')
def face(k,p,uv=None):
    if uv is None:
        uv=[(0,0),(1,0),(1,1),(0,1)] if len(p)==4 else [(.5+.47*cos(i*2*pi/len(p)),.5+.47*sin(i*2*pi/len(p))) for i in range(len(p))]
    f.append(tuple(range(len(v),len(v)+len(p))))
    v.extend((x*.01,-y*.01,z*.01) for x,y,z in reversed(p))
    u.extend([((k%4+.025+.95*s)/4,1-(k//4+.975-.95*t)/4) for s,t in reversed(uv)])
def box(k,x,y,z,w,d,h,tilt=0):
    p=[(x+a*w/2,y+j*d/2,z+l*h/2+j*d/2*tilt) for l in (-1,1) for a,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    for q in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
        face(k,[p[i] for i in q])
def foot(x,y,z,r=5,k=5):
    base=-y*slope-5
    box(k,x,y,(base+z)/2,r,r,z-base)
def lathe(k,x,y,z,profile,m=8):
    rings=[[(x+r*cos(a*2*pi/m),y+r*sin(a*2*pi/m),z+h) for a in range(m)] for r,h in profile]
    for p,q in zip(rings,rings[1:]):
        for a in range(m):face(k,[p[a-1],p[a],q[a],q[a-1]])
    face(k,rings[-1])
def bottle(x,y,z):
    lathe(12,x,y,z,[(3.7,0),(3.7,16),(1.6,20),(1.6,27)],7)
    if not lod:
        lathe(1,x,y,z+4,[(3.85,0),(3.85,8)],7)
        lathe(13,x,y,z+27,[(1.9,0),(1.9,1.3)],7)
def table():
    box(8,0,0,77,376,84,5)
    for sign in (-1,1):
        y=sign*69
        box(7,0,y,45,375,31,5)
        box(0,0,sign*42,67,375,1,18)
        for x in (-153,153):
            foot(x,y,43,6)
            foot(x,sign*30,75,7)
        if lod<2:
            box(5,0,y,40,325,4,6)
            box(8,sign*188,0,67,1,84,18)
    for x in (-153,153):box(5,x,0,39,7,151,6)
    if lod==2:return
    for x in (-109,18,123):
        bottle(x,0,79.5)
        if lod:continue
        for sign in (-1,1):
            lathe(1,x+sign*11,sign*24,79.5,[(9,0),(12,2)],10)
            lathe(11,x+sign*31,sign*14,79.5,[(3,0),(4,10)],7)
    if not lod:
        lathe(13,-43,1,79.5,[(7,0),(10,15)],10)
        lathe(12,-43,1,94,[(8,0),(14,10),(10,19),(4,22)],10)
def stall():
    for x in (-184,184):
        for y in (-107,107):foot(x,y,263,7,6)
    for j in (-1,1):
        box(9 if red else 2,0,j*65,291,426,132,5,-j*.45)
        box(0 if red else 2,0,j*131,252,426,2,24)
        if lod<2:
            for i in range(18):
                x=(i-8.5)*23.6
                q=[(x+a,j*131,240+h) for a,h in [(-11.8,1),(-8,-6),(0,-9),(8,-6),(11.8,1)]]
                face(0 if red else 2,q if j<0 else q[::-1])
        box(6,j*184,0,257,6,222,6)
    box(6,0,0,323,430,5,5)
    box(1,0,-108,116,364,4,298)
    box(7,0,-82,108,360,51,7)
    box(7,0,-92,171,360,30,4)
    box(2 if red else 0,0,79,30,364,56,139)
    box(5,0,79,-8,366,58,51,-slope)
    box(6,0,79,102,379,68,6)
    box(14,86,108,53,80,2,77)
    for x in (-170,-89,0,174):box(7,x,108,48,5,3,98)
    if lod==2:return
    for x in range(-150,165,48):
        box(13,x,-83,126,40,32,28)
        if not lod:
            box(5,x,-66,131,18,3,5)
            for i in range(3):bottle(x+10*i-9,-88,173)
    for x in (65,115,146):
        lathe(1,x,79,105,[(11,0),(13,9)],10)
    if not lod:
        for i in range(6):bottle(-154+i*11,71,105)
        for x in (-115,0,115):
            box(5,x,69,252,1,1,61)
            lathe(1,x,69,215,[(4,0),(8,6),(6,13),(3,15)])
def sardine(x,y,phase):
    # Sections run from the caudal peduncle to the snout. The fish rests on its side.
    angle=.13*sin(phase)
    def point(a,d,h):
        return (x+a*cos(angle)-d*sin(angle),y+d*cos(angle)+a*sin(angle),95.65+h)
    sections=[(-10,.65,.6),(-6,2.25,2.2),(1,3.15,3.25),(6,2.65,2.85),(9,2,2),(11,.43,.65)]
    if lod:sections=sections[::2]+[sections[-1]]
    rings=[]
    for d,w,h in sections:
        rings.append([point(w*a,d,h*b) for a,b in [(-1,0),(-.74,.65),(0,1),(.74,.65),(1,0)]])
    for j,(r,s) in enumerate(zip(rings,rings[1:])):
        t=(sections[j][0]+10)/21
        end=(sections[j+1][0]+10)/21
        for i in range(4):
            face(15,[r[i],r[i+1],s[i+1],s[i]],[(t,i/4),(t,(i+1)/4),(end,(i+1)/4),(end,i/4)])
    face(7,rings[0][::-1])
    face(7,rings[-1])
    for side in (-1,1):
        p=[point(0,-8,.5),point(2.8*side,-14,.45),point(0,-12,.22)]
        face(7,p if side<0 else p[::-1])
    if not lod:
        a,d,h=point(.45,8,2.46)
        lathe(5,a,d,h,[(.58,0),(.49,.23)],6)
        face(7,[point(1,5,2.6),point(2.6,1,1.9),point(2.4,5,2.3)])
def grill():
    for x in (-74,74):
        for y in (-29,29):foot(x,y,80)
    box(5,0,0,81,170,75,23)
    box(10,0,0,93,163,70,2)
    box(5,0,-36,105,169,3,26)
    box(6,0,0,34,152,61,3)
    if lod==2:return
    for x in range(-80,82,4 if not lod else 12):box(6,x,0,95,1.1,70,1.1)
    for y in (-31,0,31):box(5,0,y,95,165,2,2)
    for i,x in enumerate(range(-70,71,14)):
        for y in (-15,15):
            if (i,y) in ((2,15),(9,-15),(6,15)):continue
            sardine(x+sin(i+y),y+1.6*cos(i+y),i+y)
    if not lod:
        for x in (-87,87):box(7,x,0,87,6,27,5)
        box(13,0,0,48,65,41,23)
def flags():
    for y in (-280,280):
        foot(0,y,492-slope*y,7)
        foot(0,y,36-slope*y,22)
    count=20
    def high(i):return 480-55*sin(pi*i/count)-slope*(-280+i*28)
    for i in range(count):
        y=-280+i*28
        a,h=high(i),high(i+1)
        if lod:
            p=[(0,y,a),(0,y+28,h),(0,y+28,h+2),(0,y,a+2)]
            face(5,p)
            face(5,[(x+.15,y,z) for x,y,z in p[::-1]])
        else:
            box(5,0,y+14,(a+h)/2,1.6,28,1.6,(h-a)/28)
        p=[(0,y+2,a-1),(0,y+26,h-1),(7*sin(4*i),y+12,min(a,h)-39-6*cos(i))]
        k=[0,3,2,1,4,3,0,2,4][i%9]
        face(k,p)
        face(k,[(x-.13,y,z) for x,y,z in p[::-1]])
for name,fn,slope in [('Table',table,.212),('Red',stall,.24),('Green',stall,-.175),('Grill',grill,.232),('Flags',flags,.22)]:
    red=name=='Red'
    for lod in range(3):
        v,f,u=[],[],[]
        fn()
        label='SM_Festival'+name+(f'_LOD{lod}' if lod else '')
        mesh=b.data.meshes.new(label)
        mesh.from_pydata(v,[],f)
        mesh.update()
        uv=mesh.uv_layers.new(name='Trim')
        for loop,coord in zip(uv.data,u):loop.uv=coord
        obj=b.data.objects.new(label,mesh)
        b.context.collection.objects.link(obj)
        mesh.materials.append(mat)
        b.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        b.context.view_layer.objects.active=obj
        print(label,len(mesh.loop_triangles))
        b.ops.export_scene.fbx(filepath=str(D/(label+'.fbx')),use_selection=True,bake_anim=False,axis_forward='-Y',axis_up='Z',path_mode='RELATIVE')
        obj.hide_render=bool(lod)
        obj.hide_set(bool(lod))
        obj.location.x=6*['Table','Red','Green','Grill','Flags'].index(name)
b.ops.file.pack_all()
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(D/'StreetFestival.blend'))

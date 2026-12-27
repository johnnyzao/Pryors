"""Blender 4.5. Drawing coordinates in cm. +u right, +v away from the visitor."""
from pathlib import Path
import math,json,sys
from math import sin,cos,pi,radians
import bpy
from mathutils import Vector,Matrix
D=Path(__file__).parent.resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
R=json.loads((D/'regions.json').read_text())
m=bpy.data.materials.new('M_Valuables')
m.use_nodes=True
m.use_backface_culling=True
nt=m.node_tree
shader=nt.nodes['Principled BSDF']
def node(t,x,y):
    a=nt.nodes.new('ShaderNode'+t)
    a.location=(x,y)
    return a
def tex(n,y):
    a=node('TexImage',-840,y)
    a.image=bpy.data.images.load(str(D/('T_Valuables_'+n+'.png')))
    if n!='BaseColor': a.image.colorspace_settings.name='Non-Color'
    return a.outputs[0]
connect=nt.links.new
connect(tex('BaseColor',390),shader.inputs['Base Color'])
orm=node('SeparateColor',-410,10)
connect(tex('ORM',55),orm.inputs[0])
connect(orm.outputs[1],shader.inputs['Roughness'])
connect(orm.outputs[2],shader.inputs['Metallic'])
n=node('NormalMap',-430,-350)
connect(tex('Normal',-270),n.inputs['Color'])
connect(n.outputs[0],shader.inputs['Normal'])
g=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
g.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
gn=node('Group',-180,-460)
gn.node_tree=g
connect(orm.outputs[0],gn.inputs[0])

def origin(x=0,y=0,z=0,rx=0,ry=0,rz=0):
    return Matrix.Translation(Vector((x,y,z))) @ Matrix.Rotation(radians(rz),4,'Z') @ Matrix.Rotation(radians(ry),4,'Y') @ Matrix.Rotation(radians(rx),4,'X')

def uv(t,u,v):
    x,y,w,h=R[t]
    return (x+1+u*(w-2))/1024,1-(y+1+v*(h-2))/1024
quad=[(0,1),(1,1),(1,0),(0,0)]
class Part:
    def __init__(self,name):
        self.name=name
        self.v=[];self.f=[];self.tex=[]
    def face(self,M,pts,t,uvs=quad):
        self.f.append(tuple(range(len(self.v),len(self.v)+len(pts))))
        for p,(u,v) in zip(pts,uvs):
            x,y,z=M@Vector(p)
            self.v.append((y*.01,-x*.01,z*.01))
            self.tex.append(uv(t,u,v))
    def make(self):
        name='SM_Valuables_'+self.name+'_LOD'+str(level)
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.v,[],self.f)
        assert not me.validate(),name
        me.materials.append(m)
        layer=me.uv_layers.new(name='UVMap')
        for i,k in enumerate(self.tex):layer.data[i].uv=k
        import bmesh
        bm=bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY',ngon_method='BEAUTY')
        bm.to_mesh(me)
        bm.free()
        obj=bpy.data.objects.new(name,me)
        collection.objects.link(obj)
        me.update()
        print(name,sum(len(f.vertices)-2 for f in me.polygons))
        return obj

def ring(w,d,z,c):
    a,b=w/2,d/2
    if not c: return [(-a,-b,z),(a,-b,z),(a,b,z),(-a,b,z)]
    return [(-a+c,-b,z),(a-c,-b,z),(a,-b+c,z),(a,b-c,z),(a-c,b,z),(-a+c,b,z),(-a,b-c,z),(-a,-b+c,z)]

def cap(M,pts,t,down=False):
    xx,yy,_=zip(*pts)
    if down:pts=pts[::-1]
    part.face(M,pts,t,[((x-min(xx))/(max(xx)-min(xx)),(max(yy)-y)/(max(yy)-min(yy))) for x,y,z in pts])

def strip(M,a,b,t,front=None,stretched=False):
    for i in range(len(a)):
        j=(i+1)%len(a)
        uvs=quad
        if stretched:
            u0=i/len(a);u1=(i+1)/len(a)
            uvs=[(u0,1),(u1,1),(u1,0),(u0,0)]
        part.face(M,[a[i],a[j],b[j],b[i]],front if i==0 and front else t,uvs)

def block(M,w,d,h,t,top=None,bevel=0,front=None,under=True):
    c=bevel if level==0 else 0
    a,b=ring(w,d,0,c),ring(w,d,h-c*.4,c)
    if under: cap(M,a,t,True)
    strip(M,a,b,t,front)
    if c:
        e=ring(w-c*.8,d-c*.8,h,c*.65)
        strip(M,b,e,t)
        b=e
    cap(M,b,top or t)

def rim(M,w,d,h,inset,inner):
    c=(.52,.35,0)[level]
    a=ring(w,d,0,c)
    cap(M,a,'wood',True)
    if level==0:
        b=ring(w,d,h-.13,c)
        strip(M,a,b,'wood','front' if inner=='shade' else None)
        a=ring(w-.26,d-.26,h,c*.86)
        strip(M,b,a,'edge')
    else:
        b=ring(w,d,h,c)
        strip(M,a,b,'wood','front' if inner=='shade' else None)
        a=b
    b=ring(w-inset*2,d-inset*2,h,c*.5)
    strip(M,a,b,'wood')
    a=ring(w-inset*2,d-inset*2,.37 if inner=='shade' else h-.28,c*.5)
    strip(M,b,a,'velvet' if inner=='shade' else 'wood')
    cap(M,a,inner)

def turn(M,rings,n,t,top=None,base=False):
    def circle(r,z):
        return [(r*cos(i*2*pi/n),r*sin(i*2*pi/n),z) for i in range(n)]
    a=circle(*rings[0])
    if base:cap(M,a,t,True)
    for k in rings[1:]:
        b=circle(*k)
        strip(M,a,b,t,stretched=True)
        a=b
    if top:cap(M,a,top)

def fittings():
    block(origin(0,-9.5,2.52,90),3.48,1.88,.085,'brass','lock',.12,under=False)
    if level==2:return
    for side in (-1,1):
        block(lid @ origin(side*9.3,-9.0,1.50),3.48,.9,.09,'brass','hinge',under=False)
        if level==0:turn(origin(side*9.3-1.74,8.52,5.09,0,90),[(.167,0),(.167,3.48)],8,'brass','brass',True)
    p0=Vector((-13.92,-2,4.52))
    p1=lid@Vector((-13.88,.35,1.54))
    delta=p1-p0
    block(origin(*((p0+p1)*.5),rx=math.degrees(math.atan2(delta.z,delta.y))),.64,delta.length,.07,'stay')

def rolls():
    for x in (-4.35,4):
        block(origin(x,0,.4),.46,17.1,4.77,'velvet',bevel=.16,under=False)
    for i in range(4):
        M=origin(-.175,-6.18+4.12*i,0)
        n=(6,4,2)[level]
        arcs=[(-2.06,1.24)]+[(-2.06*cos(pi*j/n),3.44+1.23*sin(pi*j/n)) for j in range(n+1)]+[(2.06,1.24)]
        for j,((y,z),(y1,z1)) in enumerate(zip(arcs,arcs[1:])):
            u0,u1=j/(n+2),(j+1)/(n+2)
            part.face(M,[(-3.946,y,z),(3.946,y,z),(3.946,y1,z1),(-3.946,y1,z1)],'roll',[(0,1-u0),(1,1-u0),(1,1-u1),(0,1-u1)])
    block(origin(9.01,0,.46),9.44,16.5,4.12,'velvet',bevel=.59,under=False)
    # Padded watch support. Keep the strap on the surface, even where it vanishes under the pad.
    M=origin(-9.24,0,3.4,0,90)
    n=(16,10,8)[level]
    def section(x,k):
        return [(-2.71*k*cos(2*pi*j/n),6.69*k*sin(2*pi*j/n),x) for j in range(n)]
    a=section(-4.23,.83)
    cap(M,a,'velvet',False)
    for x,k in [(-3.5,1),(3.5,1),(4.23,.83)]:
        b=section(x,k)
        strip(M,b,a,'velvet',stretched=True)
        a=b
    cap(M,a,'velvet',True)

def watch():
    n=(24,14,10)[level]
    M=origin(-9.24,0,3.4)
    arc=(32,20,16)[level]
    for i in range(arc):
        def p(j,x):
            a=2*pi*j/arc
            return (x,6.738*sin(a),2.737*cos(a))
        v0=(i%(arc//2))/(arc//2)
        v1=v0+2/arc
        part.face(M,[p(i,-1.05),p(i,1.05),p(i+1,1.05),p(i+1,-1.05)],'strap',[(0,1-v0),(1,1-v0),(1,1-v1),(0,1-v1)])
    W=origin(-9.24,-.58,6.32,6)
    rings=[(2.03,-.12),(2.18,.08),(2.18,.58),(2.04,.78),(1.86,.78),(1.81,.68)]
    if level: rings=[(2.1,-.12),(2.1,.69),(1.81,.72)]
    turn(W,rings,n,'gold','dial',True)
    if level<2:
        turn(W@origin(2.07,0,.32,0,90),[(.22,0),(.27,.29),(.22,.4)],8,'gold','gold')
        for sign in (-1,1):
            for end in (-1,1):
                block(W@origin(sign*1.12,end*2.08,-.32+end*.13,-end*17),.25,1.4,.45,'gold')

def solitaire():
    M=origin(-.17,0,4.04,90)
    n=(16,10,8)[level]
    turn(M,[(1.31,-.158),(1.44,-.13),(1.44,.13),(1.31,.158),(1.31,-.158)] if not level else [(1.4,-.14),(1.4,.14),(1.22,.14),(1.22,-.14)],n,'gold')
    turn(origin(-.17,0,5.33),[(.25,0),(.4,.26)],8,'gold','gold')
    M=origin(-.17,0,5.54)
    a=[(.38*cos(i*pi/4),.38*sin(i*pi/4),0) for i in range(8)]
    b=[(.235*cos((i+.5)*pi/4),.235*sin((i+.5)*pi/4),.255) for i in range(8)]
    for i in range(8):
        j=(i+1)%8
        part.face(M,[a[i],a[j],b[i]],'ice'+str(i%4),quad[:3])
        part.face(M,[b[i],a[j],b[j]],'ice'+str((i+1)%4),quad[:3])
    cap(M,b,'ice0')

def pendant():
    M=origin(9.03,-4.88,4.58)
    block(M,1.89,2.64,.26,'gold',bevel=.38,under=False)
    a=ring(1.59,2.34,.26,.31)
    b=ring(1.16,1.88,.48,.21)
    for i in range(8):
        j=(i+1)%8
        part.face(M,[a[i],a[j],b[j],b[i]],'gem'+str((3*i+i//3)%4))
    cap(M,b,'gem0')
    block(M@origin(0,1.57,.025),.36,.74,.36,'gold',under=False)
    n=(12,7,4)[level]
    for side in (-1,1):
        def link(i,dx):
            t=i/n
            return (dx+side*3.23*t,1.86+10.98*(.27*t+.73*t*t),.086)
        for i in range(n):
            part.face(M,[link(i,-.094),link(i,.094),link(i+1,.094),link(i+1,-.094)],'chain',[(0,1),(0,0),(1,0),(1,1)])
            if level==0:
                for s in (-1,1):
                    a,b=link(i,.094*s),link(i+1,.094*s)
                    pts=[(*a[:2],0),(*b[:2],0),b,a]
                    part.face(M,pts if s==1 else pts[::-1],'gold')

lods=[]
for level in range(3):
    collection=bpy.data.collections.new('LOD'+str(level))
    sc.collection.children.link(collection)
    lid=origin(0,9.98,5.205,79)@origin(0,9.5,0)
    part=Part('Case')
    rim(origin(),30,19,5,.88,'shade')
    rim(lid,30,19,1.5,1.14,'lining')
    fittings()
    rolls()
    objs=[part.make()]
    for name,builder in [('Watch',watch),('Ring',solitaire),('Necklace',pendant)]:
        part=Part(name)
        builder()
        objs.append(part.make())
    lods.append(objs)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(D/f'SM_Valuables_LOD{level}.glb'),export_format='GLB',use_selection=True,export_tangents=True,export_yup=True,export_image_format='AUTO')
    collection.hide_render=collection.hide_viewport=bool(level)
spec=dict(id='Valuables',family='Valuables',content='Interiors/LegendaryValuables',lod_screen=[1,.041,.013],size_cm=[30,24,24],meshes={})
for partname in ('Case','Watch','Ring','Necklace'):
    spec['meshes']['_'+partname]={'parts':[partname],'collision':[{'centre_cm':[0,0,2.5],'size_cm':[19,30,5]}] if partname=='Case' else []}
(D/'prop.json').write_text(json.dumps(spec,indent=2))
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Valuables.blend'))


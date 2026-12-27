import bpy as b, bmesh, math, sys, os
from math import *
from mathutils import Vector,Matrix
from pathlib import Path
import numpy as np
B=Path(__file__).resolve().parent
os.chdir(B)
b.ops.wm.read_factory_settings(use_empty=True)
S=b.context.scene
S.world=b.data.worlds.new("Sky")
S.world.color=(0.68,0.68,0.68)
S.unit_settings.system='METRIC'
def pos(t):
    u,y,v=t
    return Vector(((425-u)/120,y/120,(845-v)/120))
def group(name,p):
    o=b.data.objects.new(name,None)
    S.collection.objects.link(o)
    o.location=pos(p)
    o.empty_display_size=.15
    return o
def mat(name,c,r=.44,m=0,tex=None):
    a=b.data.materials.new(name)
    a.use_nodes=True
    a.diffuse_color=(*c,1)
    n=a.node_tree.nodes
    wire=a.node_tree.links.new
    bs=n.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*c,1)
    bs.inputs['Roughness'].default_value=r
    bs.inputs['Metallic'].default_value=m
    if tex:
        def img(s,y):
            path=B/('Enamel'+s+'.png') if tex=='Enamel' else next(p for p in B.parents if (p/'Pryors.uproject').is_file())/'Assets/Shared/Materials/Dock07'/tex/(tex+'_'+dict(Color='basecolor',Normal='normal',ORM='orm')[s]+'.png')
            i=n.new('ShaderNodeTexImage')
            i.location=(-840,y)
            i.image=b.data.images.load(str(path),check_existing=True)
            if s!='Color':i.image.colorspace_settings.name='Non-Color'
            return i.outputs[0]
        wire(img('Color',380),bs.inputs['Base Color'])
        norm=n.new('ShaderNodeNormalMap')
        norm.location=(-450,-310)
        wire(img('Normal',-300),norm.inputs['Color'])
        wire(norm.outputs[0],bs.inputs['Normal'])
        split=n.new('ShaderNodeSeparateColor')
        split.location=(-480,50)
        wire(img('ORM',40),split.inputs[0])
        wire(split.outputs[1],bs.inputs['Roughness'])
        wire(split.outputs[2],bs.inputs['Metallic'])
    return a
white=mat('Enamel',(.82,.80,.76),.34,0,'Enamel')
plain=mat('White trim',(.82,.8,.76),.35)
steel=mat('Steel',(.43,.42,.4),.31,.86,'steel')
rubber=mat('Rubber',(.024,.023,.023),.63,0,'rubber')
iron=mat('Blackened alloy',(.063,.063,.071),.34,.53)
blade=mat('Composite',(.038,.041,.046),.42,.16)
lining=mat('Cabin trim',(.092,.092,.093),.65)
fabric=mat('Cloth',(.048,.05,.058),.91)
shadow=mat('Recess',(.008,.009,.011),.65)
hot=mat('Exhaust',(.28,.225,.178),.35,.76)
glass=mat('Glass',(.105,.146,.169),.135,.19)
glass.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value=.32
glass.surface_render_method='BLENDED'
root=group('Fuselage',(425,0,845))
parent=root
def finish(o,name,a):
    o.name=name
    o.data.materials.append(a)
    o.parent=parent
    o.matrix_parent_inverse=Matrix.Translation(-parent.location)
    return o
def mesh(name,verts,faces,a,flip=False,smooth=True):
    me=b.data.meshes.new(name)
    me.from_pydata([pos(p) for p in verts],[],[f[::-1] for f in faces] if flip else faces)
    me.update()
    uv=me.uv_layers.new()
    for f in me.polygons:
        f.use_smooth=smooth
        axis=max(range(3),key=lambda j:abs(f.normal[j]))
        for k in f.loop_indices:
            u,y,v=verts[me.loops[k].vertex_index]
            uv.data[k].uv=((u-100)*3.75/4096,1-(v-460)*2.6/1024) if a==white else [(y/120,-v/120),(u/120,-v/120),(u/120,y/120)][axis]
    o=b.data.objects.new(name,me)
    S.collection.objects.link(o)
    return finish(o,name,a)
def grid(name,rows,a,flip=False,wrap=False,caps=False):
    n=len(rows[0])
    faces=[]
    for j in range(len(rows)-1):
        for i in range(n if wrap else n-1):
            k=j*n+i
            l=j*n+(i+1)%n
            faces.append((k,l,l+n,k+n))
    if caps:faces.extend([tuple(reversed(range(n))),tuple(range((len(rows)-1)*n,len(rows)*n))])
    return mesh(name,sum(rows,[]),faces,a,flip)
def box(name,p,d,a,bev=0,ang=0):
    b.ops.mesh.primitive_cube_add(size=1,location=pos(p))
    o=b.context.object
    for v in o.data.vertices:
        v.co=Vector([x*y/120 for x,y in zip(v.co,d)])
    o.rotation_euler.y=radians(ang)
    if bev:
        md=o.modifiers.new('Rolled edge','BEVEL')
        md.width=bev/120
        md.segments=3
        md.harden_normals=True
        b.ops.object.modifier_apply(modifier=md.name)
    return finish(o,name,a)
def tube(name,pts,r,a,n=10,caps=True):
    vec=list(map(Vector,pts))
    rows=[]
    for i,p in enumerate(vec):
        w=(vec[min(i+1,len(vec)-1)]-vec[max(i-1,0)]).normalized()
        u=w.orthogonal().normalized() if i==0 else (u-w*u.dot(w)).normalized()
        v=w.cross(u)
        radius=r[i] if isinstance(r,list) else r
        rows.append([tuple(p+radius*(u*cos(t)+v*sin(t))) for t in np.arange(n)*tau/n])
    return grid(name,rows,a,False,True,caps)
def rod(p,q,r,a=iron,n=10,name='Fitting'):return tube(name,[p,q],r,a,n)
def band(p,q,r,a):
    p,q=Vector(p),Vector(q)
    return tube('Collar',[p,p.lerp(q,.12),p.lerp(q,.88),q],[r*.89,r,r,r*.89],a,14)
def seq(lo,hi,n):return np.linspace(lo,hi,n+1)
def mix(a,b,t):return a+(b-a)*t
def curve(a,b,c,d):
    return [tuple((1-t)**3*Vector(a)+3*t*(1-t)**2*Vector(b)+3*t*t*(1-t)*Vector(c)+t**3*Vector(d)) for t in seq(0,1,12)]
def inter(x,arr):return float(np.interp(x,*zip(*arr)))

# All section coordinates are measured on the approved side plate.
levels=[(546,355,388,1,397),(548,308,344,30,447),(553,268,306,52,481),(560,246,279,70,509),(570,221,264,83,526),(585,197,251,96,537),(605,173,239,105,542),(630,149,226,111,546),(660,130,213,115,546),(690,121,202,116,542),(713,120,196,115,535),(729,123,193,113,528),(743,130,191,108,522),(750,136,190,103,515),(757,146,190,94,506),(764,163,197,80,492),(770,191,227,61,472),(774,245,273,33,448),(776,324,338,1,401)]
def section(v):
    return [float(np.interp(v,[p[0] for p in levels],[p[j] for p in levels])) for j in range(1,5)]
def side(s,u,v,ofs=0):
    nose,start,width,end=section(v)
    return (u,s*(width-5*((u-360)/185)**2+ofs),v)
def front(s,t,v,ofs=0):
    nose,start,w,end=section(v)
    return (nose+(start-nose)*(1-cos(t*pi/2)),s*(side(1,start,v)[1]+ofs)*sin(t*pi/2),v)
def aft(s,t,v):
    nose,start,w,end=section(v)
    tip=inter(v,[(546,397),(553,505),(570,551),(594,616),(607,653),(629,689),(662,698),(687,663),(706,620),(731,581),(755,540),(770,489),(776,401)])
    return (mix(end,tip,sin(t*pi/2)),side(s,end,v)[1]*cos(t*pi/2),v)
rows=sorted(set([v[0] for v in levels]+[554,556,559,562,565,567,575,580,581,583,586,590,595,600,610,620,640,650,668,674,677,679,680,683,696,720,733,738,741,745,748]))
for s in (1,-1):
    label='L' if s==1 else 'R'
    for va,vb,a in [(546,553,white),(553,750,glass),(750,776,white)]:
        vv=[v for v in rows if va<=v<=vb]
        grid('Windscreen' if a==glass else 'Chin',[[front(s,t,v) for t in seq(0,1,23)] for v in vv],a,s==1)
    grid('Canopy post',[[front(s,t,v,1.1) for t in [0,.034,.05]] for v in rows if 553<=v<=750],plain,s==1)
    for t in [.05,1]:
        tube('Screen bead',[front(s,t,v) for v in rows if 553<=v<=750],1.45,rubber,7)
    for v in [553,750]:
        tube('Header seal',[front(s,t,v) for t in seq(0,1,23)],1.2,rubber,7)
    grid('Aft shell',[[aft(s,t,v) for t in seq(0,1,20)] for v in rows],white,s==1)
    for va,vb in [(546,570),(750,776)]:
        grid('Cabin sill',[[side(s,u,v) for u in seq(section(v)[1],section(v)[3],22)] for v in rows if va<=v<=vb],white,s==1)
    for rear in [False,True]:
        def edge(v):
            start=section(v)[1]
            mid=372-(v-570)*.083
            return (mid,section(v)[3]) if rear else (start,mid)
        def aperture(v):
            if rear:
                return (inter(v,[(581,405),(583,398),(590,392),(668,382),(674,383),(680,392)]),inter(v,[(581,474),(586,502),(595,512),(620,525),(630,528),(640,526),(674,494),(680,481)]))
            return (inter(v,[(581,291),(586,271),(595,263),(610,253),(640,239),(690,218),(720,207),(733,206),(738,210),(741,218)]),inter(v,[(581,342),(586,350),(595,352),(733,320),(738,316),(741,309)]))
        bottom=680 if rear else 741
        vs=[v for v in rows if 570<=v<=750]
        glassrows=[v for v in vs if 581<=v<=bottom]
        parent=group('Door'+label+('R' if rear else 'F'),side(s,edge(625)[int(rear)],625))
        def region(v):
            start,end=edge(v)
            l,r=aperture(v)
            return list(seq(start,l,3))[:-1]+list(seq(l,r,10))[:-1]+list(seq(r,end,3))
        for lo,hi in [(570,581),(bottom,750)]:
            grid('Door skin',[[side(s,u,v) for u in region(v)] for v in vs if lo<=v<=hi],white,s==1)
        for indices,a in [(slice(0,4),white),(slice(3,14),glass),(slice(13,None),white)]:
            grid('Door window' if a==glass else 'Door surround',[[side(s,u,v) for u in region(v)[indices]] for v in glassrows],a,s==1)
        def outline(bounds,vv,offset):
            return [side(s,u,vv[0],offset) for u in seq(*bounds(vv[0]),10)]+[side(s,bounds(v)[1],v,offset) for v in vv[1:]]+[side(s,u,vv[-1],offset) for u in seq(*bounds(vv[-1]),10)[-2::-1]]+[side(s,bounds(v)[0],v,offset) for v in vv[-2::-1]]
        tube('Pressure seal',outline(aperture,glassrows,0),2.25,rubber,8)
        tube('Panel gap',outline(edge,vs,0),.66,iron,6)
        for v in [616,718]:
            u=edge(v)[int(rear)]
            box('Hinge',side(s,u,v,1),(6,3,10),steel,.7)
        u,v=(390,704) if rear else (345,701)
        box('Latch cup',side(s,u,v,1),(28,4,13),steel,1.9)
        box('Latch recess',side(s,u,v,3),(22,2,8),iron,.9)
        box('Latch',side(s,u,v,5),(21,4,4),steel,1.6)
        parent=root
    # Fitted overhead quarterlights
    vv=[553,554,556,559,562,565,567]
    strips=[]
    for v in vv:
        u0=section(v)[1]+6
        strips.append([side(s,u,v,1.25) for u in seq(u0,353-(v-553)*.9,8)])
    grid('Overhead shade',strips,blade,s==1)
    tube('Quarterlight rubber',strips[0]+[r[-1] for r in strips[1:]]+strips[-1][-2::-1]+[r[0] for r in strips[-2::-1]],1.15,rubber,7)
    for v in range(573,741,23):
        u,y,z=front(s,.017,v)
        rod((u+1,y,z),(u-1.3,y,z),.87,steel,7)
# Tail tube
def loft(name,sections,a,n=28):
    return grid(name,[[(x,w*cos(t),z+h*sin(t)) for t in np.arange(n)*tau/n] for x,z,w,h in sections],a,False,True,True)
loft('Boom',[(566,649,65,68),(607,647,59,57),(650,641,51,46),(710,637,42,39),(820,631,32,31),(900,624,24,24),(985,618,20,20),(1057,616,17,20),(1106,616,14,17),(1121,616,4,6)],white)
def foil(name,profiles,a):
    return grid(name,[[(mix(l,r,(1-cos(t))*.5),w*sin(t),z) for t in np.arange(20)*tau/20] for z,l,r,w in profiles],a,True,True,True)
foil('Vertical stabiliser',[(472,1129,1167,2),(475,1125,1170,5),(596,1047,1140,9),(630,1042,1134,9),(724,1079,1120,5),(729,1082,1118,2)],white)
for s in [1,-1]:
    grid('Tail plane',[[(1005+(50-abs(y)*.12)*cos(t)+abs(y)*.09,y,625+sin(t)*w) for t in np.arange(18)*tau/18] for y,w in [(0,7),(s*135,5),(s*149,4),(s*153,1)]],plain,s==1,True,True)

# Transmission, intake, engine and exhaust
loft('Doghouse',[(352,553,22,6),(376,549,52,15),(392,544,58,18),(440,546,68,23),(457,542,73,29),(464,541,75,30),(507,545,77,34),(546,553,72,35),(578,568,56,35),(595,581,40,30),(608,596,24,17)],white)
for s in (1,-1):
    for i in range(7):
        v=524+6*i
        points=[]
        for u,w,h,mid in [(492,76,33,544),(507,77,34,545),(525,75,34,549),(546,72,35,553)]:
            v1=v+(u-492)*.069
            points.append((u+i*.82,s*(w*sqrt(max(.02,1-((v1-mid)/h)**2))+1),v1))
        tube('Cooling slot',points,2.4,shadow,9)
        tube('Louvre',[(x,y,z-2.6) for x,y,z in points],.85,plain,7)
    box('Intake surround',(376,s*22,538),(22,42,15),plain,3)
    box('Ram intake',(365,s*22,538),(3,37,11),shadow,1)
    for y in range(8,45,8):rod((363.6,s*y,533),(363.6,s*y,543),.68,steel,6)
grid('Exhaust sleeve',[[(u,r*cos(t),566+r*sin(t)) for t in np.arange(32)*tau/32] for u,r in [(567,18),(605,16),(620,16),(637,17),(638,16),(637,14),(597,14)]],hot,False,True)
rod((601,0,566),(615,0,566),14.1,shadow,24)
for s in [1,-1]:
    # Skids and treads
    y=s*142
    tube('Runner',curve((142,y,822),(151,y,835),(155,y,839),(184,y,839))+[(598,y,839),(605,y,839)],[6]*14+[4.8],iron,14)
    for x,dx in [(239,18),(556,-32)]:
        tube('Arched strut',curve((x,y,839),(x+dx*.33,s*128,793),(x+dx*.6,s*110,759),(x+dx,s*62,757)),5.9,iron,14)
        band((x-10,y,839),(x+10,y,839),7.4,iron)
        band((x+dx*.76,s*91,759),(x+dx,s*62,757),8,plain)
        rod((x,s*149,838),(x,s*134,838),2.1,steel,8)
    for x in [300,476]:
        box('Step support',(x,y,832),(82,23,6),iron,1.3)
        box('Boarding step',(x,y,828),(80,25,5),steel,1.4)
        for k in range(-6,7):
            box('Tread',(x+k*5.7,y,825.3),(2,22,1.5),steel,.4)
# Interior
box('Footwell',(220,0,746),(110,149,10),lining,4)
box('Floor',(365,0,750),(300,185,10),lining,4)
box('Rear wall',(507,0,674),(12,181,135),lining,5)
for u in [289,467]:
    for s in [1,-1]:
        y=s*49
        box('Seat base',(u,y,730),(50,59,32),iron,4)
        box('Seat cushion',(u,y,710),(68,72,17),fabric,7)
        box('Seat back',(u+31,y,660),(18,73,100),fabric,8,-11)
        box('Head restraint',(u+42,y,606),(17,48,25),fabric,7,-9)
        for j in [1,-1]:
            yy=y+19*j
            tube('Shoulder belt',[(u+33,yy,614),(u+21,yy,628),(u+7,yy,694),(u-18,yy,704)],2.3,rubber,7)
            box('Harness clasp',(u+14,yy,660),(5,8,7),steel,1)
            box('Side bolster',(u+21,y+30*j,660),(18,12,93),fabric,5,-11)
    if u==289:
        for s in [1,-1]:
            y=s*49
            tube('Cyclic',[(238,y,747),(238,y,704),(260,y,674),(251,y,649)],2,iron)
            rod((260,y,674),(251,y,649),3.6,rubber)
            for k in [-1,1]:
                rod((202,y+k*12,721),(212,y+k*12,744),1.6,iron,8)
                box('Pedal',(202,y+k*12,721),(12,18,4),steel,1,25)
for j in range(6):
    box('Avionics vents',(163,0,672+4*j),(3,46,1.8),shadow,.5)
box('Instrument pedestal',(188,0,697),(49,72,97),lining,7)
box('Instrument panel',(215,0,681),(7,78,64),iron,3)
for j in range(4):
    for k in range(3):
        y,v=18*j-27,661+k*18
        rod((217,y,v),(221,y,v),7.6,steel,16)
        rod((221,y,v),(222,y,v),6.6,shadow,16)
        rod((222,y,v),(222,y+4*cos(j+k),v+4*sin(j+k)),.54,plain,5)
for i in range(7):rod((217,i*9-27,707),(223,i*9-27,707),1.6,steel,7)
# Hub and blade pivots
for v,w,a in [(525,32,iron),(518,25,steel),(512,17,iron),(506,13,steel),(496,18,steel)]:
    band((425,0,v+5),(425,0,v-3),w,a)
rod((425,0,511),(425,0,477),9,iron,18)
parent=group('MainRotor',(425,0,479))
band((425,0,488),(425,0,470),19,steel)
tube('Hub cap',[(425,0,463),(425,0,458),(425,0,454),(425,0,452)],[27,27,17,4],blade,24)
rod((425,0,460),(425,0,473),6,steel)
def airfoil(f,sections,a):
    return grid('Airfoil',[[f(r,chord*cos(t),rise+thick*sin(t)*(1+.25*cos(t))) for t in np.arange(16)*tau/16] for r,chord,thick,rise in sections],a,False,True,True)
for i in range(3):
    th=i*tau/3+.18
    def main(r,w=0,z=0):return (425+r*cos(th)-w*sin(th),r*sin(th)+w*cos(th),479+z)
    for r1,r2,w,a in [(9,28,10,iron),(22,32,11,steel),(31,48,7,iron),(38,56,8,steel),(53,72,6,iron)]:
        band(main(r1),main(r2),w,a)
    for r in [24,43,53]:rod(main(r,0,-10),main(r,0,10),3.5,steel,8)
    rod(main(21,8,1),main(20,-3,39),2.1,steel)
    band(main(21,8,1),main(20.8,5.8,8.6),3.7,iron)
    band(main(20.2,-.8,31.4),main(20,-3,39),3.7,iron)
    airfoil(main,[(61,6,4,0),(78,11,4.6,0),(145,11.8,4,1),(255,11.3,3.8,5),(370,10.6,3.4,12),(445,10,3.1,20)],blade)
    airfoil(main,[(445,10,3.1,20),(472,9,2.8,23),(482,5,1.5,25),(484,2,.8,25)],plain)
parent=root
band((1108,0,619),(1108,28,619),14,iron)
parent=group('TailRotor',(1108,37.2,619))
band((1108,24,619),(1108,46,619),9,steel)
for k in range(6):
    phi=k*tau/6
    x,z=1108+6*cos(phi),619+6*sin(phi)
    rod((x,45,z),(x,48,z),1.7,iron,6)
for s in [1,-1]:
    def tail(r,w=0,z=0):return (1108+s*(r*.321+w*.947),37.2-z,619+s*(-r*.947+w*.321))
    rod(tail(4),tail(31),4.6,iron)
    band(tail(13),tail(23),5.4,steel)
    airfoil(tail,[(20,4,2,0),(31,8,2.3,0),(87,8,2,0)],blade)
    airfoil(tail,[(87,8,2,0),(97,7,1.9,0),(99,5,1.5,0)],plain)
parent=root
# Ground shoes have a flat bearing area. Triangulate large end caps before tangent generation.
b.context.view_layer.update()
for o in S.objects:
    if o.type!='MESH': continue
    for v in o.data.vertices:
        p=o.matrix_world@v.co
        if p.z<0:
            p.z=0
            v.co=o.matrix_world.inverted()@p
    bm=bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
    if o.data.materials[0]==white:
        uv=bm.loops.layers.uv.active
        for f in bm.faces:
            coords=[loop[uv].uv.copy() for loop in f.loops]
            area=min(abs((coords[i]-coords[0]).cross(coords[i+1]-coords[0])) for i in range(1,len(coords)-1))
            same=any((a-b).length<1e-8 for i,a in enumerate(coords) for b in coords[i+1:])
            if o.name.startswith('Aft shell') and (area<1e-10 or same):
                for loop in f.loops:
                    loop[uv].uv.x+=.005*loop.vert.co.y
            elif abs(f.normal.y)<.003 or area<1e-10 or same:
                for loop in f.loops:
                    x,y,z=loop.vert.co
                    axis=max(range(3),key=lambda j:abs(f.normal[j]))
                    u,v=[(y,z),(x,z),(x,y)][axis]
                    loop[uv].uv=(.18+u*.009,.08+v*.009)
    bm.to_mesh(o.data)
    bm.free()
    if o.type=='MESH' and not o.data.uv_layers:print('NO UV',o.name)
b.context.view_layer.update()
print('TRIANGLES',sum(len(p.vertices)-2 for o in S.objects if o.type=='MESH' for p in o.data.polygons))
b.ops.file.pack_all()
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(B/'Helicopter.blend'))
b.ops.export_scene.gltf(filepath=str(B/'Helicopter.glb'),export_format='GLB',export_tangents=True,export_yup=True)


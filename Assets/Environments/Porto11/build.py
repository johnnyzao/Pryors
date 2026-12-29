"""Build the Porto lot 475 bookshop. Blender 4.5, UE centimetres, +Y street."""
import bpy, bmesh, json, sys, random
from math import sin, cos, pi, sqrt, atan2, hypot
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parent
R=D.parents[2]
sys.dont_write_bytecode=True
sys.path.insert(0,str(D.parent/'Pharmacy/surfaces'))
import surfaces
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
rng=random.Random(475)
C=-212.5
V,F,U,I,blocks=[],[],[],[],[]
materials={}
paths={}
prefix='/Game/Pryors/Environments/'
def material(k):
    if k not in materials:
        if k=='Atlas':
            m=bpy.data.materials.new('Atlas')
            m.use_nodes=True
            nt=m.node_tree
            bs=nt.nodes.get('Principled BSDF')
            for i,channel in enumerate(('BaseColor','Normal','ORM')):
                t=nt.nodes.new('ShaderNodeTexImage')
                t.image=bpy.data.images.load(str(D/('T_P11_Atlas_'+channel+'.png')))
                t.location=(-980,400-i*360)
                if i: t.image.colorspace_settings.name='Non-Color'
                if i==0: nt.links.new(t.outputs[0],bs.inputs['Base Color'])
                if i==1:
                    flip=nt.nodes.new('ShaderNodeRGBCurve')
                    flip.mapping.curves[1].points[0].location=(0,1)
                    flip.mapping.curves[1].points[-1].location=(1,0)
                    flip.mapping.update()
                    normal=nt.nodes.new('ShaderNodeNormalMap')
                    nt.links.new(t.outputs[0],flip.inputs['Color'])
                    nt.links.new(flip.outputs[0],normal.inputs['Color'])
                    nt.links.new(normal.outputs[0],bs.inputs['Normal'])
                if i==2:
                    sep=nt.nodes.new('ShaderNodeSeparateColor')
                    nt.links.new(t.outputs[0],sep.inputs[0])
                    nt.links.new(sep.outputs[1],bs.inputs['Roughness'])
                    nt.links.new(sep.outputs[2],bs.inputs['Metallic'])
            path='Porto11/M_P11_Atlas'
        else:
            m=surfaces.mat(k)
            path='Pharmacy/'+('M_Pharmacy_Glass' if k=='glass' else 'MI_Pharmacy_'+k)
            assert (R/'Content/Pryors/Environments'/(path+'.uasset')).exists(),path
        m.name='P11_'+k
        materials[k]=m
        paths[m.name]=prefix+path
    return list(materials).index(k)
def face(k,pts,uv=None):
    if uv is None:
        n=(Vector(pts[1])-Vector(pts[0])).cross(Vector(pts[2])-Vector(pts[0]))
        axis=max(range(3),key=lambda j:abs(n[j]))
        a,b=[j for j in range(3) if j!=axis]
        if k in ('red','walnut','brass','blue'):
            row=('red','walnut','brass','blue').index(k)
            z=[p[b] for p in pts]
            uv=[(p[a]/115,1-(903+32*row+17*(p[b]-min(z))/max(.001,max(z)-min(z)))/1024) for p in pts]
            k='Atlas'
        else:
            w,h=surfaces.span(k)
            uv=[(p[a]/(100*w),p[b]/(100*h)) for p in pts]
    I.append(material(k))
    F.append(list(range(len(V),len(V)+len(pts)))[::-1])
    V.extend(((x+C)/100,-y/100,z/100) for x,y,z in pts)
    U.extend(uv[::-1])
quads=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def cube(x,y,z,w,d,h):
    return [(x+i*w/2,y+j*d/2,z+l*h/2) for l in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
def block(x,y,z,w,d,h):
    blocks.append([x+C,y,z,w,d,h])
def box(k,x,y,z,w,d,h,col=False):
    if col: block(x,y,z,w,d,h)
    pts=cube(x,y,z,w,d,h)
    for f in quads: face(k,[pts[i] for i in f])
def beam(k,p,q,w,d=None,sides=4):
    a,b=Vector(p),Vector(q)
    v=(b-a).normalized()
    u=v.cross(Vector((0,0,1)) if abs(v.z)<.98 else Vector((1,0,0))).normalized()
    t=v.cross(u)
    rings=[]
    for c in (a,b):
        rings.append([tuple(c+u*(w*.5*cos(2*pi*i/sides))+t*((d or w)*.5*sin(2*pi*i/sides))) for i in range(sides)])
    face(k,rings[0][::-1])
    face(k,rings[1])
    for i in range(sides):
        j=(i+1)%sides
        face(k,[rings[0][i],rings[0][j],rings[1][j],rings[1][i]])
def chain(k,ps,w,sides=4):
    for p,q in zip(ps,ps[1:]): beam(k,p,q,w,sides=sides)
def arch(k,x,y,z,r,h,w,side=False):
    for s in (-1,1):
        ps=[]
        for i in range(8):
            a=pi*.5*i/7
            t=s*r*(1-sin(a)**1.65)
            ps.append((x,y+t,z+h*sin(a)) if side else (x+t,y,z+h*sin(a)))
        chain(k,ps,w)
def ring(k,x,y,z,r,w,count=16):
    chain(k,[(x+r*cos(i*2*pi/count),y,z+r*sin(i*2*pi/count)) for i in range(count+1)],w)
def print_panel(pts,rect):
    x,y,w,h=rect
    face('Atlas',pts,[(a/1024,1-b/1024) for a,b in [(x,y+h),(x+w,y+h),(x+w,y),(x,y)]])
# The main shop is flanked by sealed street wings within the same footprint.
L,H=-1700-C,1700-C
box('boards',0,0,-13,1320,2000,26,True)
box('plaster',0,-984,427,1320,32,854,True)
for s in (-1,1):
    box('plaster',s*648,0,425,24,1980,850,True)
    lo,hi=(L,-660) if s<0 else (660,H)
    x,w=(lo+hi)/2,hi-lo
    top=1120 if s<0 else 1260
    box('render',x,0,top/2-24,w,1900,top+48,True)
    box('roof',x,0,top+11,w,1910,22,True)
    for sy in (-1,1):
        yy=sy*951
        box('granite',x,yy,37,w,22,98)
        box('plaster',x,yy,top-12,w,35,28)
        for j in range(round(w/230)):
            xx=lo+w*(j+.5)/round(w/230)
            for i in range(3):
                zz=194+i*(top-205)/3
                box('granite',xx,yy+sy*12,zz,139,15,203)
                box('blue',xx,yy+sy*21,zz,115,6,178)
                box('paint',xx,yy+sy*25,zz,6,5,179)
                box('paint',xx,yy+sy*25,zz+19,114,5,6)
                box('granite',xx,yy+sy*22,zz-101,154,23,12)
                if (i+j)%3:
                    box('green',xx+38*sy,yy+sy*30,zz,37,5,179)
    for j in range(3):
        box('granite',x,961,j*340+335,w,26,15)
# Open, recessed entrance. Three display bays under the carved transom.
for s in (-1,1):
    box('granite',s*390,951,37,540,46,74,True)
    box('glass',s*390,949,208,504,6,268,True)
    box('glass',s*390,949,613,504,6,322,True)
    for a in (134,390,638):
        box('granite',s*a,955,408,32,60,816,True)
        for z,w,h in [(74,42,18),(330,46,21),(442,44,22),(780,47,19)]:
            box('plaster',s*a,958,z,w,65,h)
    for i in (260,514):
        x=s*i
        for z,h in ((202,251),(612,319)):
            box('walnut',x,962,z,10,15,h)
            box('walnut',x,962,z+25,225,15,10)
        arch('plaster',x,978,270,115,88,17)
        arch('plaster',x,978,618,112,148,19)
        for j in (-1,1): arch('granite',x+55*j,975,582,52,87,9)
        ring('plaster',x,979,692,30,10,12)
    box('walnut',s*119,942,168,12,65,336,True)
    box('walnut',s*123,823,158,12,190,316,True)
    for z in (36,164,293): box('brass',s*115,823,z,5,176,6)
    box('plaster',s*641,946,951,36,72,322)
    for z,w in ((895,52),(1010,44),(1090,48),(1125,23)):
        box('granite',s*641,948,z,w,72,17)
    beam('plaster',(s*641,948,1130),(s*641,948,1196),22,22,6)
box('glass',0,950,600,242,6,346,True)
for z,h,d,k in [(371,67,48,'walnut'),(420,34,72,'granite'),(785,35,53,'plaster'),(818,32,68,'granite')]:
    box(k,0,954,z,1316,d,h,True)
for j in range(-5,6):
    box('brass',j*112,981,371,9,6,42)
arch('plaster',0,982,621,117,148,20)
ring('plaster',0,978,664,53,13)
box('walnut',0,962,541,10,18,212)
# Stepped stone parapet and central tracery.
for j in range(-6,7):
    h=230-abs(j)*25
    box('plaster',j*98,949,830+h/2,98,51,h)
    box('granite',j*98,950,830+h,99,66,14)
    if abs(j)>=2:
        box('green',j*98,976,855+h*.27,39,4,h*.58)
        arch('granite',j*98,980,855+h*.42,24,h*.21,8)
for r,k in [(90,'granite'),(78,'walnut'),(62,'brass')]: ring(k,0,980,936,r,10,24)
for i in range(8):
    a=i*pi/4
    ring('granite',43*cos(a),982,936+43*sin(a),20,7,9)
for s in (-1,1):
    chain('granite',[(0,966,1120),(s*175,966,982),(s*370,966,964),(s*578,966,900)],23)
    for j in range(6):
        x=s*(145+80*j)
        box('plaster',x,962,1044-j*23,17,28,75)
        beam('granite',(x,962,1080-j*23),(x,962,1104-j*23),13)
# Two galleries and connecting floor sections.
for s in (-1,1):
    box('boards',s*473,0,394,326,1936,28,True)
    box('walnut',s*309,-40,384,20,800,49)
    for y in range(-420,361,195):
        box('walnut',s*315,y,190,26,30,380,True)
        for z,w in [(28,39),(300,33),(326,43),(366,52)]:
            box('wood',s*315,y,z,w,w,20)
        if y<350: arch('wood',s*315,y+97.5,304,97.5,70,17,True)
for y,d in ((646,572),(-704,528)):
    box('boards',0,y,394,620,d,28,True)
def railing(a,b):
    x,y,z=a
    dx,dy,dz=[v-u for u,v in zip(a,b)]
    n=max(1,round(hypot(dx,dy)/21))
    for h,w in ((8,11),(82,8),(94,14)):
        beam('walnut',(x,y,z+h),(x+dx,y+dy,z+dz+h),w,sides=6)
    for i in range(n+1):
        t=i/n
        u,v,h=x+dx*t,y+dy*t,z+dz*t
        width=13 if i in (0,n) else 6
        beam('wood',(u,v,h),(u,v,h+94),width)
        if i%2==0: box('brass',u,v,h+72,width+1,width+1,7)
    if dz==0: block(x+dx/2,y+dy/2,z+46,abs(dx)+9,abs(dy)+9,92)
for s in (-1,1):
    railing((s*310,-440,408),(s*310,360,408))
    railing((s*273,360,408),(s*310,360,408))
railing((-310,-440,408),(310,-440,408))
railing((-107,360,408),(107,360,408))
# A double return feeds both upper aisles. The reveals flare towards the threshold.
box('walnut',0,-165,192,548,210,22,True)
box('red',0,-165,203.5,547,210,1)
railing((-270,-263,204),(270,-263,204))
for s in (-1,1):
    railing((s*270,-263,204),(s*270,-60,204))
def step(i,branch):
    t=(i+.5)/12
    if branch:
        return branch*(192+18*sin(pi*t)),-60+420*t,204+(i+1)*17,156
    return 0,360-420*t,(i+1)*17,184+24*(1-t)**3
for b in (0,-1,1):
    edges={-1:[],1:[]}
    for i in range(12):
        x,y,z,w=step(i,b)
        box('walnut',x,y,z-15,w,35,26,True)
        box('red',x,y,z-1,w-9,35,2)
        box('brass',x,y+(16 if not b else -16),z-1.1,w-11,2,2)
        for s in (-1,1):
            u=x+s*(w/2-3)
            block(u,y,z+36,9,35,102)
            edges[s].append((u,y,z))
    for s,ps in edges.items():
        for i in range(0,12,3):
            p=ps[i]
            q=ps[i+3] if i<9 else (ps[-1][0],360 if b else -60,408 if b else 204)
            railing(p,q)
        chain('wood',[(x,y,z-17) for x,y,z in ps],24,6)
# Wall-height fitted book runs. Textured volumes have solid caps and recessed dividers.
for level in (0,408):
    for s in (-1,1):
        for j in range(9):
            y=-847+j*194
            x=s*610
            box('walnut',x,y,level+161,46,193,322,True)
            for side in (-1,1): box('wood',s*586,y+side*94,level+160,17,7,320)
            for row in range(7):
                z=level+29+row*39
                box('wood',s*581,y,z,18,183,5)
                a=rng.randrange(0,490)
                u=s*585
                print_panel([(u,y+s*90,z+2),(u,y-s*90,z+2),(u,y-s*90,z+39),(u,y+s*90,z+39)],(a,512+128*rng.randrange(3),520,127))
            box('wood',x,y,level+318,78,194,12)
            arch('wood',s*573,y,level+278,89,34,8,True)
    for j in range(-3,4):
        x=j*173
        box('walnut',x,-937,level+156,170,54,312,True)
        for row in range(7):
            z=level+29+row*39
            box('wood',x,-906,z,168,18,5)
            print_panel([(x+81,-909,z+2),(x-81,-909,z+2),(x-81,-909,z+39),(x+81,-909,z+39)],(rng.randrange(500),512+128*rng.randrange(3),508,127))
        box('wood',x,-928,level+318,173,72,12)
# Carved ceiling grid, central leaded skylight and clay roof.
box('roof',0,-7,851,1320,1952,26,True)
box('walnut',0,-7,829,1272,1920,18)
for j in range(-3,4): box('wood',j*194,0,812,17,1910,23)
for j in range(-5,6): box('wood',0,j*171,809,1260,18,25)
print_panel([(-295,-590,791),(-295,590,791),(295,590,791),(295,-590,791)],(1,1,1022,510))
for s in (-1,1):
    box('brass',s*300,0,789,13,1205,13)
    box('walnut',s*315,0,789,20,1240,37)
    box('brass',0,s*596,789,608,13,13)
    box('walnut',0,s*610,789,650,20,37)
    for y in range(-580,581,193):
        chain('wood',[(s*317,y,780),(s*402,y,724),(s*507,y,699),(s*586,y,676)],17)
for y in (-295,0,295): box('iron',0,y,788,590,4,5)
# Box collision, individual convex pieces, no automatic hull across the entrance.
mesh=bpy.data.meshes.new('SM_Porto11')
mesh.from_pydata(V,[],F)
for m in materials.values(): mesh.materials.append(m)
layer=mesh.uv_layers.new(name='Surface')
for loop,uv in zip(layer.data,U): loop.uv=uv
for f,index in zip(mesh.polygons,I): f.material_index=index
mesh.update()
bm=bmesh.new()
bm.from_mesh(mesh)
bmesh.ops.triangulate(bm,faces=list(bm.faces))
tiny=[f for f in bm.faces if f.calc_area()<1e-10]
assert not tiny,len(tiny)
bm.to_mesh(mesh)
bm.free()
mesh.update()
mesh.calc_tangents()
print('Tangents',sum(l.tangent.length<.95 for l in mesh.loops))
obj=bpy.data.objects.new(mesh.name,mesh)
bpy.context.scene.collection.objects.link(obj)
bpy.context.view_layer.objects.active=obj
obj.select_set(True)
for i,(x,y,z,w,d,h) in enumerate(blocks):
    name=f'UCX_SM_Porto11_{i:03d}'
    m=bpy.data.meshes.new(name)
    m.from_pydata([(u/100,-v/100,t/100) for u,v,t in cube(x,y,z,w,d,h)],[],[f[::-1] for f in quads])
    o=bpy.data.objects.new(name,m)
    bpy.context.scene.collection.objects.link(o)
    o.select_set(True)
    o.display_type='WIRE'
    o.hide_render=True
def route(b):
    pts=[(0,1080,0),(0,908,0),(0,550,0),(0,375,0)]
    pts+=[step(i,0)[:3] for i in range(12)]
    pts+=[(0,-157,204),(b*192,-157,204)]
    pts+=[step(i,b)[:3] for i in range(12)]
    pts+=[(b*192,492,408),(b*448,492,408),(b*448,-654,408),(0,-654,408)]
    return [[round(x+C,3),round(y,3),z] for x,y,z in pts]
views={'street':[[-1270,1420,206],[202,-766,167],[1250,2720,1110]],'room':[[-710,536,167],[250,-494,189],[227,804,672]],'detail':[[-679,195,609],[284,-656,575],[255,257,675]]}
for name,data in [('views',views),('materials',paths),('collision',blocks),('routes',[route(-1),route(1)])]:
    (D/(name+'.json')).write_text(json.dumps(data,indent=1))
assert obj.dimensions.x<=34.001 and obj.dimensions.y<=20.001,obj.dimensions[:]
bpy.ops.export_scene.fbx(filepath=str(D/'SM_Porto11.fbx'),use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',use_tspace=True,add_leaf_bones=False,bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',path_mode='STRIP')
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Porto11.blend'),compress=True,relative_remap=True)
print('COMPLETE',len(mesh.loop_triangles),len(paths),len(blocks),obj.dimensions[:],obj.bound_box[:])


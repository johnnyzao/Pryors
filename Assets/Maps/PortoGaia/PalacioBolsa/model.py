"""Palacio da Bolsa. Local metres, -Y towards the square. No map changes."""
import bpy, json, math, sys
from pathlib import Path
from math import pi,cos,sin,hypot
from mathutils import Vector
O=Path(__file__).resolve().parent
A=O.parents[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
def dump(name,d):
    (O/(name+'.json')).write_text(json.dumps(d,separators=(',',':')))
mats=[]; scales=[]; spec={}
def material(name,src,scale,tint):
    m=bpy.data.materials.new(name);m.use_nodes=True
    mats.append(m);scales.append(scale)
    if src=='roof':
        d=A/'Environments/Shared/Town'
        c,n,orm=[d/f'T_Town_RoofTile_{t}.png' for t in ('BaseColor','Normal','ORM')]
        dx=n;n=O/'roof_gl.png'
    elif src=='wood':
        d=A/'Environments/Pharmacy/surfaces/maps'
        c,n,orm=[d/f'wood_{t}.png' for t in ('basecolor','normal','orm')]
        dx=O/'wood_dx.png'
    else:
        d=A/'Shared/Materials/Dock07'/src
        c,n,orm,dx=[d/f'{src}_{t}.png' for t in ('basecolor','normal','orm','dx')]
    spec[name]=dict(albedo=str(c),normal=str(dx),orm=str(orm),baseColor=[*tint,1],roughness=1.,metallic=1.)
    nd=m.node_tree.nodes; link=m.node_tree.links.new
    bs=nd.get('Principled BSDF')
    def image(p,data,y):
        t=nd.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(p));t.location=(-1100,y)
        if data:t.image.colorspace_settings.name='Non-Color'
        return t.outputs[0]
    mul=nd.new('ShaderNodeMixRGB');mul.location=(-500,450);mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1;mul.inputs[2].default_value=(*tint,1)
    link(image(c,False,450),mul.inputs[1]);link(mul.outputs[0],bs.inputs['Base Color'])
    normal=nd.new('ShaderNodeNormalMap');normal.location=(-500,-300)
    link(image(n,True,-300),normal.inputs[1]);link(normal.outputs[0],bs.inputs['Normal'])
    sep=nd.new('ShaderNodeSeparateColor');sep.location=(-500,100);link(image(orm,True,100),sep.inputs[0])
    link(sep.outputs[1],bs.inputs['Roughness']);link(sep.outputs[2],bs.inputs['Metallic'])
    group=bpy.data.node_groups.get('glTF Material Output')
    if not group:
        group=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
        group.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
    oc=nd.new('ShaderNodeGroup');oc.node_tree=group;oc.location=(-230,-500);link(sep.outputs[0],oc.inputs[0])
for row in [('Granite','stone',.8,(.81,.81,.82)),('Render','wall',3,(1.,1.,1.)),('Trim','ivory',1.5,(1.,1.,1.)),('Iron','lamp',1,(.74,.44,.38)),('Glass','glass',1.6,(.62,.45,.4)),('Roof','roof',2,(.79,.215,.106)),('Door','wood',1.4,(.27,.36,.41))]:material(*row)
dump('materials',spec)
G,W,T,I,L,R,D=range(7)
vs=[]; fs=[]; ids=[]; col=[]
side=0
def transform(x,y,z):
    return [(x,y,z),(-y,x,z),(-x,-y,z),(y,-x,z)][side]
def poly(m,pts):
    fs.append(tuple(range(len(vs),len(vs)+len(pts))));ids.append(m);vs.extend(transform(*p) for p in pts)
def prism(m,p,y,d,back=True):
    # Counterclockwise polygon in the elevation plane.
    a=[(x,y-d/2,z) for x,z in p];b=[(x,y+d/2,z) for x,z in p]
    poly(m,a)
    if back:poly(m,b[::-1])
    for j in range(len(p)):poly(m,[a[j-1],b[j-1],b[j],a[j]])
def box(m,x,y,z,w,d,h,block=False,back=True):
    prism(m,[(x-w/2,z-h/2),(x+w/2,z-h/2),(x+w/2,z+h/2),(x-w/2,z+h/2)],y,d,back)
    if block:col.append(dict(center=transform(x,y,z),size=[w,d,h] if side%2==0 else [d,w,h]))
def panel(m,x,y,z,w,h):
    poly(m,[(x-w/2,y,z-h/2),(x+w/2,y,z-h/2),(x+w/2,y,z+h/2),(x-w/2,y,z+h/2)])
def beam(m,x,z,u,v,y,w,d):
    a=(v-z)*w/2/hypot(v-z,u-x);b=(x-u)*w/2/hypot(v-z,u-x)
    prism(m,[(x+a,z+b),(u+a,v+b),(u-a,v-b),(x-a,z-b)],y,d)
def ring(m,x,y,z,r,w,d,count=14,end=pi):
    def pt(i,k):return (x+k*cos(i*end/count),z+k*sin(i*end/count))
    for j in range(count):
        p=[pt(j,r),pt(j,r+w),pt(j+1,r+w),pt(j+1,r)]
        if not r:p=p[:3]
        a=[(u,y-d/2,v) for u,v in p];b=[(u,y+d/2,v) for u,v in p]
        poly(m,a);poly(m,[a[1],b[1],b[2],a[2]])
        if r:poly(m,[a[3],b[3],b[0],a[0]])
def lathe(m,x,y,profile,n=16):
    rows=[[(x+r*cos(2*pi*i/n),y+r*sin(2*pi*i/n),z) for i in range(n)] for z,r in profile]
    for a,b in zip(rows,rows[1:]):
        for i in range(n):poly(m,[a[i-1],a[i],b[i],b[i-1]])
    poly(m,rows[-1]);poly(m,rows[0][::-1])
def pediment(x,y,z,w,h,large=False):
    prism(G,[(x-w,z),(x+w,z),(x,z+h)],y,.32 if large else .16)
    for k in (-1,1):
        beam(T,x+k*w,z,x,z+h,y-.04,.14 if large else .07,.47 if large else .25)
        if large:beam(G,x+k*w*1.03,z+.15,x,z+h+.22,y-.06,.13,.61)
    box(T,x,y,z,2*w+.13,.53 if large else .29,.15 if large else .08)
def sash(x,y,z,w,h,rows):
    panel(L,x,y-.038,z,w,h)
    for k in (-1,1):
        box(G,x+k*(w/2+.065),y-.079,z,.13,.17,h+.21,back=False)
        box(T,x,y-.093,z+k*(h/2+.055),w+.1,.12,.11,back=False)
        panel(T,x+k*(w/2-.022),y-.062,z,.048,h)
    panel(T,x,y-.057,z,.047,h)
    for j in range(1,rows):panel(T,x,y-.058,z-h/2+j*h/rows,w,.037)
def balcony(x,y,w):
    box(G,x,y-.18,5.08,w+.1,.45,.12)
    for z in [5.22,5.74]:box(I,x,y-.385,z,w,.045,.045)
    for k in (-1,1):box(I,x+k*w/2,y-.2,5.74,.045,.39,.045)
    for j in range(11):
        u=x+w*(j/10-.5)
        box(I,u,y-.385,5.44,.024,.027,.61)
def bay(x,y,front,canopy):
    if not canopy:
        sash(x,y,2.18,1.,1.92,4)
        box(G,x,y-.091,1.12,1.37,.22,.11)
        if front:
            ring(L,x,y-.053,3.54,0,.52,.025,9)
            ring(G,x,y-.11,3.54,.52,.145,.22,10)
            for i in (1,2,3):beam(T,x,3.54,x+.52*cos(i*pi/4),3.54+.52*sin(i*pi/4),y-.093,.04,.05)
            box(T,x,y-.1,3.54,1.06,.1,.06)
        else:sash(x,y,3.99,1.,.72,2)
    sash(x,y,6.52,1.03,2.47,4)
    box(G,x,y-.105,7.92,1.48,.24,.14)
    if front:pediment(x,y-.145,8.05,.73,.265)
    sash(x,y,8.97,.91,.81,2)
    balcony(x,y,1.33)
def door(x,y,z,w,h):
    box(D,x,y-.04,z+h/2,w,.1,h)
    for k in (-1,1):
        u=x+w*k*.25
        for v in [.22,.71]:
            box(D,u,y-.116,z+h*v,w*.395,.075,h*.355)
            for e in (-1,1):box(I,u+w*.18*e,y-.164,z+h*v,.022,.023,h*.31)
        box(I,x+k*.092,y-.205,z+1.11,.045,.12,.265)
        box(I,x+k*w*.495,y-.121,z+h/2,.095,.17,h)
    box(I,x,y-.117,z+h/2,.052,.095,h)
# Shell, rustication, piano nobile and attic.
box(W,0,1.25,5,29.8,15.7,10,True)
for side in range(4):
    w,y,mid=(29.8,-6.6,0) if side==0 else (29.8,-9.1,0) if side==2 else (15.7,-14.9,1.25 if side==1 else -1.25)
    for z,h,d,m in [(.5,1,.19,G),(1.02,.12,.25,T),(4.85,.29,.26,G),(5,.1,.34,T),(9.83,.21,.24,G),(10.02,.18,.4,T),(10.19,.15,.48,G)]:
        box(m,mid,y-d/2+.01,z,w+d*1.98 if side%2==0 else w,d,h)
    for k in (-1,1):
        box(G,mid+k*(w/2-.25),y-.084,5.47,.67,.19,8.93)
        for j in range(9):box(G,mid+k*(w/2-.25),y-.125,1.21+j*.404,.71,.29,.38)
    if side==0:
        for k in (-1,1):
            box(G,9.52*k,y-.02,7.43,10.44,.052,4.76)
            for j in range(9):box(G,9.52*k,y-.01,1.22+j*.406,10.44,.073,.39)
            for j in range(6):bay(k*(5.17+1.62*j),y-.049,True,False)
            box(G,11.02*k,y-.095,7.5,.24,.22,4.79)
    else:
        n=13 if side==2 else 7
        for j in range(n):bay(mid+(j-n//2)*(w-1.6)/n,y,False,side==1 and j==n//2)
    if side==1:
        door(mid,y-.195,.035,1.68,3.72)
        box(G,mid,y-.185,3.88,2.08,.41,.21)
        for k in (-1,1):box(G,mid+k*.95,y-.146,1.9,.2,.3,3.8)
        for j in range(6):
            a=mid+(j-2.5)*.49
            box(I,a,y-.72,4.19,.036,1.33,.038)
            box(I,a,y-.73,4.149,.045,1.4,.045)
            if j<5:box(L,a+.245,y-.735,4.16,.46,1.4,.032)
        for j in range(2):
            box(I,mid,y-.09-1.3*j,4.16,2.56,.075,.09)
        for k in (-1,1):
            for j in range(7):
                t=j/6
                box(I,mid+k*1.19,y-.14-t*1.18,3.36+.77*t,.045,.24,.17)
# Roof hips and parapet.
side=0
p=[(-14.97,-6.67,10.24),(14.97,-6.67,10.24),(14.97,9.17,10.24),(-14.97,9.17,10.24)]
a=(-7.05,1.25,12.44);b=(7.05,1.25,12.44)
for pts in [[p[0],p[1],b,a],[p[1],p[2],b],[p[2],p[3],a,b],[p[3],p[0],a]]:poly(R,pts)
box(R,0,1.25,12.44,14.24,.19,.15)
for k in (-1,1):
    for j in range(6):
        x=k*(5.25+1.75*j)
        box(G,x,-6.77,10.53,1.02,.33,.56)
        for l in range(4):box(T,x+k*(.59+l*.155),-6.77,10.53,.077,.19,.54)
    box(G,k*9.72,-6.77,10.82,10.76,.39,.1)
# Five treads and enclosed entrance behind the projecting three-arched loggia.
for j in range(5):
    depth=3.28-j*.299
    box(G,0,-6.59-depth/2,.081*(j+1),8.96-j*.045,depth,.162*(j+1))
    col.append(dict(center=(0,-9.87+j*.299+(.1495 if j<4 else depth/2),.081*(j+1)),size=(8.96-j*.045,.299 if j<4 else depth,.162*(j+1))))
for x in (-2.64,0,2.64):
    door(x,-6.605,.81,1.98,3.55)
    sash(x,-6.61,6.65,1.29,2.68,4)
    sash(x,-6.61,8.96,1.12,.84,2)
    ring(G,x,-8.13,3.37,1.,.32,.56,16)
    # Masonry above each intrados.
    for j in range(16):
        t=j*pi/16;u=(j+1)*pi/16
        xa=x+cos(t);xb=x+cos(u)
        prism(G,[(xb,3.37+sin(u)),(xa,3.37+sin(t)),(xa,4.61),(xb,4.61)],-8.04,.34)
    for k in (-1,1):
        box(G,x+k*1.16,-8.032,4.0,.32,.346,1.26)
    for j in range(-6,7):
        h=2.54+(1-(j*.148)**2)**.5
        box(I,x+j*.148,-7.89,.81+h/2,.033,.036,h)
    for z in (1.01,2.54,3.34):box(I,x,-7.901,z,2,.05,.055)
    col.append(dict(center=(x,-7.89,2.32),size=(2,.055,3.02)))
for x in (-3.96,-1.32,1.32,3.96):
    box(G,x,-8.005,2.09,.64,.59,2.56,True)
    for j in range(7):box(G,x,-8.27,1+j*.35,.665,.19,.334)
    box(T,x,-8.04,3.32,.83,.77,.15)
    box(G,x,-8.04,5.47,.76,.76,.82)
    lathe(T,x,-8.04,[(5.84,.39),(5.97,.39),(6.03,.305),(6.16,.301),(9.38,.242),(9.45,.296),(9.54,.286),(9.66,.379)],20)
    box(G,x,-8.04,9.71,.78,.78,.13)
for k in (-1,1):
    box(G,k*4.12,-7.33,2.69,.325,1.5,3.76,True)
    box(G,k*4.12,-7.32,5.41,.295,1.45,.65)
    box(G,k*4.13,-6.74,7.36,.42,.34,4.8)
for z,w,d,h,m in [(4.68,8.65,1.86,.49,G),(4.97,8.98,2.02,.18,T),(5.18,8.7,1.93,.23,G),(9.94,8.83,1.98,.44,G),(10.23,9.21,2.12,.19,T)]:
    box(m,0,-6.6-d/2,z,w,d,h)
for x in (-2.64,0,2.64):
    box(T,x,-8.07,5.79,1.98,.31,.095)
    for j in range(8):lathe(G,x+(j-3.5)*.24,-8.07,[(5.28,.074),(5.46,.096),(5.63,.045),(5.77,.082)],6)
pediment(0,-8.31,10.36,4.52,1.51,True)
prism(G,[(-4.4,10.28),(4.4,10.28),(0,11.8)],-7.29,1.81)
ring(I,0,-8.51,10.99,0,.33,.06,24,2*pi)
ring(T,0,-8.558,10.99,.33,.128,.16,24,2*pi)
for k in (-1,1):
    for j in range(8):
        t=j/8
        beam(T,k*(.42+t*.98),11.09-.24*sin(t*pi/2),k*(.42+(t+.125)*.98),11.09-.24*sin((t+.125)*pi/2),-8.53,.1,.11)
# Four faces of the clock drum and lantern.
box(G,0,-3.84,12.76,3.24,3.24,4.26,True)
for z,w,h in [(12.12,3.48,.21),(14.79,3.54,.24),(14.99,3.76,.14),(15.26,3.35,.44)]:box(G,0,-3.84,z,w,w,h)
lathe(G,0,-3.84,[(15.37,1.49),(15.55,1.52),(15.68,1.41),(17.58,1.41),(17.7,1.55),(17.83,1.61),(17.92,1.53)],32)
lathe(I,0,-3.84,[(17.9,1.54),(18.04,1.56),(18.2,1.35),(18.37,.96),(18.48,.35),(18.67,.11),(18.82,.14),(18.97,.048),(19.83,.025)],24)
col.append(dict(center=(0,-3.84,16.75),size=(2.76,2.76,3.28)))
for side in range(4):
    x,y=[(0,-3.84),(-3.84,0),(0,3.84),(3.84,0)][side]
    for k in [-1,1]:
        box(T,x+k*1.38,y-1.65,13.43,.27,.15,2.4)
        box(G,x+k*1.38,y-1.65,14.55,.44,.28,.19)
    sash(x,y-1.63,13.18,.92,1.6,3)
    ring(L,x,y-1.67,14,0,.46,.05,12)
    ring(T,x,y-1.72,14,.46,.128,.19,12)
    ring(I,x,y-1.41,16.77,0,.66,.28,32,2*pi)
    ring(T,x,y-1.56,16.77,0,.566,.045,32,2*pi)
    def hand(t,l,r,w,d):
        beam(I,x+l*sin(t),16.77+l*cos(t),x+r*sin(t),16.77+r*cos(t),y-d,w,.02)
    for i in range(12):hand(i*pi/6,.408,.53,.048,1.592)
    hand(-pi/3,-.08,.32,.064,1.61);hand(pi/3,-.08,.45,.039,1.63)
side=0
mesh=bpy.data.meshes.new('PalacioBolsa')
mesh.from_pydata(vs,[],fs);mesh.update()
assert not mesh.validate()
for m in mats:mesh.materials.append(m)
uv=mesh.uv_layers.new(name='UVMap')
for f,m in zip(mesh.polygons,ids):
    f.material_index=m
    n=f.normal
    assert f.area>1e-8
    u=Vector((0,0,1)).cross(n)
    if u.length<.0001:u=Vector((1,0,0))
    u.normalize(); v=n.cross(u)
    for j in f.loop_indices:
        p=mesh.vertices[mesh.loops[j].vertex_index].co
        uv.data[j].uv=(u.dot(p)/scales[m],v.dot(p)/scales[m])
obj=bpy.data.objects.new(mesh.name,mesh);bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active=obj;obj.select_set(True)
# Weld equal coordinates; keep per-face UVs and hard edges.
import bmesh
bm=bmesh.new();bm.from_mesh(mesh)
bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.00001)
bmesh.ops.triangulate(bm,faces=bm.faces[:]);bm.to_mesh(mesh);bm.free();mesh.update();mesh.calc_loop_triangles()
mins=[min(p[i] for p in vs) for i in range(3)];maxs=[max(p[i] for p in vs) for i in range(3)]
assert mins[0]>=-16.5 and mins[1]>=-10 and mins[2]>=-1e-6 and maxs[0]<=16.5 and maxs[1]<=10
assert all(t.area>1e-9 for t in mesh.loop_triangles)
dump('collision',col)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(O/'PalacioBolsa.blend'))
bpy.ops.export_scene.gltf(filepath=str(O/'PalacioBolsa.glb'),export_format='GLB',export_tangents=True,export_yup=True,use_selection=True)
for j,c in enumerate(col):
    bpy.ops.mesh.primitive_cube_add(size=1,location=c['center']);o=bpy.context.object
    o.name=f'UCX_PalacioBolsa_{j:02d}';o.data.name=o.name;o.dimensions=c['size']
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.fbx(filepath=str(O/'PalacioBolsa.fbx'),use_selection=True,axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_anim=False,path_mode='STRIP')
stats=dict(vertices=len(mesh.vertices),triangles=len(mesh.loop_triangles),slots=list(spec),bounds=[mins,maxs],collision_boxes=len(col))
dump('report',stats);print(stats)

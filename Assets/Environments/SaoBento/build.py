"""Build the closed station in centimetres, +Y towards Rua dos Clerigos."""
import bpy, json
from pathlib import Path
from math import sin, cos, pi, sqrt
from mathutils import Vector
D = Path(__file__).parent
ROOT = D.parents[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
materials = {
    'Granite': ('PurpleJeweller/Building/M_PJ_Granite','stone',80),
    'Ashlar': ('PurpleJeweller/Building/M_PJ_Limestone','Limestone',180),
    'Iron': ('Electronics/M_ES_lamp','lamp',100),
    'Glass': ('Electronics/M_ES_glass','glass',160),
    'Zinc': ('Electronics/M_ES_gate','gate',200),
    'Ivory': ('Electronics/M_ES_ivory','ivory',150),
}
mats = {}
for key, (_,src,scale) in materials.items():
    m = mats[key] = bpy.data.materials.new(key)
    m.use_nodes = True
    nodes,link = m.node_tree.nodes,m.node_tree.links.new
    shader = nodes.get('Principled BSDF')
    folder = D.parent/'PurpleJeweller/Building/maps' if src == 'Limestone' else ROOT/'Assets/Shared/Materials/Dock07'/src
    for i,channel in enumerate(('basecolor','normal','orm')):
        n = nodes.new('ShaderNodeTexImage')
        n.location = (-880,300-350*i)
        n.image = bpy.data.images.load(str(folder/f'{src}_{channel}.png'))
        if i: n.image.colorspace_settings.name='Non-Color'
        if i==0: link(n.outputs[0],shader.inputs['Base Color'])
        if i==1:
            normal=nodes.new('ShaderNodeNormalMap')
            normal.location=(-470,0)
            link(n.outputs[0],normal.inputs[1])
            link(normal.outputs[0],shader.inputs['Normal'])
        if i==2:
            sep=nodes.new('ShaderNodeSeparateColor')
            sep.location=(-470,-300)
            link(n.outputs[0],sep.inputs[0])
            link(sep.outputs[1],shader.inputs['Roughness'])
            link(sep.outputs[2],shader.inputs['Metallic'])

G,A,I,V,R,W = materials
def face(k,pts):
    pts = [Vector((x,-y,z)) for x,y,z in pts[::-1]]
    norm=(pts[1]-pts[0]).cross(pts[2]-pts[0]).normalized()
    if norm.length<.9: raise ValueError(pts)
    u=Vector((1,0,0)) if abs(norm.z)>.99 else Vector((-norm.y,norm.x,0)).normalized()
    v=norm.cross(u)
    scale=materials[k][2]
    faces.append(list(range(len(verts),len(verts)+len(pts))))
    for p in pts:
        verts.append(p*.01)
        uv.append((u.dot(p)/scale,v.dot(p)/scale))
    slots.append(list(materials).index(k))

def frustum(k,x,y,z,w,d,h,tw,td):
    p=[(x+i*a/2,y+j*b/2,t) for a,b,t in ((w,d,z),(tw,td,z+h))
       for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    for ids in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
        face(k,[p[i] for i in ids])

def box(k,x,y,z,w,d,h):
    frustum(k,x,y,z,w,d,h,w,d)

def strip(k,pts,y,depth):
    # Positive x/z winding has its normal pointing towards -Y.
    face(k,[(x,y+depth,z) for x,z in reversed(pts)])
    if lod<2:
        for (x,z),(a,b) in zip(pts,pts[1:]+pts[:1]):
            face(k,[(x,y,z),(x,y+depth,z),(a,y+depth,b),(a,y,b)])

def bar(k,x,z,x1,z1,y,width,depth):
    dx,dz=x1-x,z1-z
    r=width*.5/sqrt(dx*dx+dz*dz)
    a,b=dz*r,-dx*r
    strip(k,[(x+a,z+b),(x1+a,z1+b),(x1-a,z1-b),(x-a,z-b)],y,depth)

def ring(k,x,y,z,r,w,depth,full=False):
    n=(16,10,6)[lod]*(2 if full else 1)
    for i in range(n):
        a,b=[j*pi*(2 if full else 1)/n for j in (i,i+1)]
        strip(k,[(x+s*cos(t),z+s*sin(t)) for s,t in [(r,a),(r+w,a),(r+w,b),(r,b)]],y,depth)

def clock(x,y,z):
    n=(32,20,12)[lod]
    strip(W,[(x+77*cos(i*2*pi/n),z+77*sin(i*2*pi/n)) for i in range(n)],y,7)
    ring(G,x,y,z,79,20,15,True)
    ring(I,x,y+7,z,73,7,10,True)
    if lod<2:
        for j in range(60 if not lod else 12):
            t=j*pi/(30 if not lod else 6)
            big=lod or j%5==0
            r=52 if big else 65
            bar(I,x+r*cos(t),z+r*sin(t),x+70*cos(t),z+70*sin(t),y+9,4 if big else 1.5,2)
    for dx,dz in [(-34,27),(53,31)]:
        bar(I,x-dx*.12,z-dz*.12,x+dx,z+dz,y+12,6,4)

def arch(x,y,b,s,r,door=False):
    n=(16,10,6)[lod]
    pts=[(x-r,b),(x+r,b)]+[(x+r*cos(j*pi/n),s+r*sin(j*pi/n)) for j in range(n+1)]
    strip(V,pts,y,5)
    ring(G,x,y,s,r,22,22)
    if lod<2:
        ring(I,x,y+5,s,r-7,7,5)
        for t in (pi/4,pi/2,3*pi/4):
            bar(I,x,s,x+r*cos(t),s+r*sin(t),y+6,5,4)
        if not lod:
            ring(I,x,y+7,s,r*.38,5,5)
            strip(A,[(x-12,s+r-4),(x+12,s+r-4),(x+19,s+r+33),(x-19,s+r+33)],y+18,10)
    for a in (-1,1):
        box(G,x+a*(r+11),y+11,b,22,22,s-b)
        if lod<2:
            box(A,x+a*(r+11),y+13,s-10,32,28,12)
            box(I,x+a*(r-3),y+7,b,7,8,s-b)
    box(I,x,y+8,s-5,2*r,8,10)
    box(I,x,y+8,b,8,8,s-b)
    if lod<2:
        for h in range(b+85,s-20,85):
            box(I,x,y+7,h,2*r,6,4)
        for a in (-1,1):
            box(I,x+a*r*.53,y+7,b,4,6,s-b)
    if door:
        box(I,x,y+10,b,2*r,12,25)
        if not lod:
            for a in (-1,1):
                box(I,x+a*12,y+17,b+85,4,6,48)
                for h in (85,129): box(I,x+a*12,y+13,b+h,5,12,5)
    else: box(G,x,y+12,b-14,2*r+58,30,15)

def casement(x,y,b,h,w,door=False):
    frame=I if door else W
    box(V,x,y+3,b,w,7,h)
    box(G,x,y+11,b+h,w+34,24,16)
    box(G,x,y+13,b-10,w+38,28,12)
    for a in (-1,1):
        box(A,x+a*(w*.5+7),y+9,b,15,20,h)
        box(frame,x+a*(w*.5-3),y+8,b,6,6,h)
    box(frame,x,y+9,b,6,8,h)
    box(frame,x,y+10,b+h*.68,w,8,7)
    if lod<2:
        for i in (-1,1):
            box(frame,x+i*w*.25,y+9,b,4,6,h)
        for t in (.33,.84):
            box(frame,x,y+9,b+t*h,w,6,4)
        if door:
            box(I,x,y+10,b,w,10,24)
            for i in (-1,1):
                box(I,x+i*11,y+17,b+85,4,6,48)
                for z in (85,129): box(I,x+i*11,y+13,b+z,5,12,5)

def pediment(x):
    box(A,x,752,1152,270,111,193)
    for a in (-1,1):
        box(G,x+a*118,810,1160,30,36,182)
        box(A,x+a*118,813,1315,45,43,23)
        box(G,x+a*164,788,1162,54,46,54)
    n=(16,10,6)[lod]
    points=[(x+153*cos(j*pi/n),1340+88*sin(j*pi/n)) for j in range(n+1)]
    strip(A,points,716,110)
    for p,q in zip(points,points[1:]):
        bar(G,*p,*q,815,20,26)
    clock(x,811,1250)
    if lod<2:
        for j in (-2,-1,0,1,2):
            bar(G,x,1343,x+j*32,1390-6*abs(j),830,10,11)

def side_windows():
    for a in (-1,1):
        for j in range(7):
            y=-805+226*j
            for z in (100,505,842):
                box(V,a*1703,y,z,8,107,210)
                box(G,a*1711,y,z-15,22,146,16)
                if lod<2:
                    for side in (-1,1):
                        box(G,a*1708,y+side*61,z,16,15,213)
                    box(A,a*1709,y,z+210,20,145,17)
                    box(I,a*1709,y,z,7,6,210)
                    box(I,a*1709,y,z+145,7,107,5)
        for i in range(6):
            x=a*(136+267*i)
            for z in (110,490):
                box(V,x,-943,z,133,8,239)
                box(G,x,-952,z-17,167,24,18)
                if lod<2:
                    box(I,x,-949,z,6,6,239)
                    box(I,x,-949,z+155,133,6,6)
                    box(G,x,-950,z+239,160,20,19)
                if not lod:
                    for side in (-1,1):
                        box(G,x+side*74,-948,z,15,16,239)

def build():
    box(A,0,-160,0,1960,1560,918)
    for z,h,d in [(0,72,1600),(340,24,1610),(859,22,1604),(890,37,1620)]:
        box(G,0,-160,z,1964,d,h)
    for j in range(-2,3):
        x=j*380
        casement(x,621,10,301,228,True)
        arch(x,621,420,666,136)
        if not lod:
            for a in (-1,1):
                for i in range(7):
                    box(G,x+a*146,632,5+47*i,42,27,45)
    for j in range(6):
        x=-950+j*380
        box(G,x,634,0,43,32,883)
        for z,h,w in [(0,92,58),(357,36,64),(810,31,56),(841,22,68)]:
            box(A,x,646,z,w,33,h)
    frustum(R,0,-160,927,1970,1610,208,1900,910)
    box(I,0,-160,1135,1930,934,13)
    # Behind the balustrade the roof rises to a longitudinal lantern.
    box(V,0,-160,1148,1810,394,86)
    frustum(R,0,-160,1234,1840,431,75,1790,35)
    if lod<2:
        for i in range(-8,9):
            box(I,i*108,-160,1148,9,408,86)
    if lod<2:
        for j in range(-14,15):
            box(G,66*j,646,859,22,44,41)
    for z in (927,998): box(G,0,628,z,1920,44,15)
    for j in range(-25,26):
        if lod==2 and j%5: continue
        box(A,38*j,628,942,29 if j%5==0 else 13,29,56)
    for a in (-1,1):
        x=a*1340
        box(A,x,-90,0,720,1700,1150)
        for z,h,m in [(0,75,24),(346,22,28),(760,24,25),(1100,18,24),(1135,32,38)]:
            box(G,x,-90,z,720+2*m,1700+2*m,h)
        for b in (-1,1):
            for y in (756,-936):
                box(G,x+b*326,y,0,63,42,1135)
                if not lod:
                    for j in range(22):
                        box(A,x+b*326,y+(24 if y>0 else -24),50*j,69,12,44)
        for j in (-1,0,1):
            xx=x+193*j
            casement(xx,761,10 if not j else 64,302 if not j else 248,119,not j)
            casement(xx,761,426,248,112)
            casement(xx,761,822,212,112)
            if lod<2:
                for h in (685,1052):
                    box(G,xx,776,h,139,32,14)
                    for sign in (-1,1):
                        box(G,xx+sign*50,776,h-23,14,30,24)
        pediment(x)
        frustum(R,x,-90,1167,763,1750,291,403,1390)
        frustum(I,x,-90,1458,423,1410,41,390,1377)
        if lod<2:
            for j in range(-4,5):
                box(I,x+j*40,603,1499,4,5,49)
            box(I,x,603,1548,362,7,6)
        for b in (-1,1):
            box(G,x+b*176,582,1457,29,29,66)
            frustum(I,x+b*176,582,1523,27,27,55,4,4)
    side_windows()

for lod in range(3):
    verts,faces,uv,slots=[],[],[],[]
    build()
    mesh=bpy.data.meshes.new(f'Station{lod}')
    mesh.from_pydata(verts,[],faces)
    for m in mats.values(): mesh.materials.append(m)
    layer=mesh.uv_layers.new(name='Surface')
    for loop in mesh.loops: layer.data[loop.index].uv=uv[loop.vertex_index]
    for p,s in zip(mesh.polygons,slots): p.material_index=s
    assert not mesh.validate()
    obj=bpy.data.objects.new('SM_SaoBento',mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    assert all(abs(p.x)<17.45 and abs(p.y)<9.95 for p in verts)
    print('STATION',lod,sum(len(f)-2 for f in faces))
    if not lod:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(D/'SaoBento.blend'))
    bpy.ops.export_scene.fbx(filepath=str(D/f'SM_SaoBento_L{lod}.fbx'),use_selection=True,
        object_types={'MESH'},use_tspace=False,bake_anim=False,apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_NONE')
    bpy.data.objects.remove(obj,do_unlink=True)
(D/'materials.json').write_text(json.dumps(materials,indent=2)+'\n')

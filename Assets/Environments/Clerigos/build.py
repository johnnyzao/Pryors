"""Clerigos in centimetres. Shared stone and window primitives adapted from SaoBento."""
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
    'Roof': ('/Game/Pryors/Art/Town/MI_Town_Roof_tile','RoofTile',250),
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
        path=folder/f'{src}_{channel}.png'
        if src=='RoofTile':
            path=D.parent/'Shared/Town'/('T_Town_RoofTile_'+('BaseColor','Normal','ORM')[i]+'.png')
        n.image=bpy.data.images.load(str(path))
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
    pts = [transform(*p) for p in pts]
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

def orient(x=0,q=0):
    global transform
    c,s=round(cos(q*pi/2)),round(sin(q*pi/2))
    transform=lambda u,v,z:(x+c*u-s*v,s*u+c*v,z)

def finial(x,y,z,h):
    frustum(G,x,y,z,h*.29,h*.29,h*.25,h*.2,h*.2)
    frustum(A,x,y,z+h*.25,h*.2,h*.2,h*.22,h*.3,h*.3)
    frustum(G,x,y,z+h*.47,h*.3,h*.3,h*.53,3,3)

def cross(x,z,h):
    box(I,x,0,z,9,10,h)
    box(I,x,0,z+h*.65,10,h*.62,10)

def tower():
    for q in range(4):
        orient(-1190,q)
        for z,w,h in [(0,650,850),(850,597,646),(1496,555,518),
                      (2014,516,504),(2518,465,408),(2926,389,380)]:
            if q==0:
                if z not in (2014,2926):
                    box(G,0,0,z,w,w,h)
                else:
                    for i in (-1,1):
                        for j in (-1,1):
                            box(G,i*(w-134)/2,j*(w-134)/2,z,134,134,h)
                    box(G,0,0,z+h-75,w,w,75)
                    box(I,0,0,z+h-178,20,20,108)
                    frustum(I,0,0,z+h-285,115,115,114,52,52)
                    box(I,0,0,z+h-300,125,125,17)
                box(G,0,0,z+h-28,w+65,w+65,28)
                if lod<2:
                    frustum(A,0,0,z+h-49,w+24,w+24,21,w+63,w+63)
                    box(G,0,0,z+4,w+36,w+36,23)
            for sign in (-1,1):
                u=sign*(w/2-52)
                box(G,u,w/2+6,z,70,26,h-28)
                if not lod:
                    box(G,u,w/2+18,z+58,41,20,h-144)
                    for t in (z+23,z+h-86):
                        box(A,u,w/2+12,t,86,42,29)
            if z in (2014,2926):
                r=w/2-134
                ring(G,0,w/2-42,z+h-75-r,r,45,64)
                for sign in (-1,1):
                    box(G,sign*(r+22),w/2-9,z,44,55,h-75-r)
                    finial(sign*(w/2-27),w/2-27,z+h,140)
            elif z==2518:
                clock(0,w/2,2720)
            elif z or q!=3:
                arch(0,w/2,z+120,z+h-195,62)
            else:
                arch(0,325,0,265,90,True)
                if lod<2:
                    ring(A,0,326,565,80,16,24,True)
                    box(G,0,345,506,17,18,127)
                    box(G,0,345,583,88,18,17)
    orient(-1190)
    box(G,0,0,0,691,691,64)
    for z,b,t,h in [(3306,342,228,106),(3412,228,245,48),(3460,245,95,142),(3602,95,52,97)]:
        frustum(G,0,0,z,b,b,h,t,t)
    cross(0,3699,201)

def build():
    tower()
    orient()
    box(W,-298,0,0,1150,898,928)
    box(G,-298,0,0,1156,920,85)
    box(G,-298,0,909,1190,950,39)
    frustum(R,-298,0,948,1196,965,193,1138,14)
    for q in (0,2):
        orient(-298,q)
        for x in range(-450,451,225):
            for z in (155,559):
                if lod<2:
                    box(G,x,457,z-16,154,26,248)
                    box(G,x,464,z-32,172,46,19)
                box(V,x,471,z,117,6,196)
                if not lod:
                    box(I,x,478,z,6,9,196)
                    for h in (65,130): box(I,x,478,z+h,117,9,6)
        for x in (-555,555): box(G,x,454,0,44,32,925)
    orient()
    # Elliptical nave, with a continuous stone footing and hipped tile roof.
    n=(32,20,12)[lod]
    def ellipse(z,r):
        return [(672+552*r*cos(i*2*pi/n),692*r*sin(i*2*pi/n),z) for i in range(n)]
    for k,z,t,r,s in [(G,0,92,1.02,1.02),(W,92,1280,1,1),
                      (G,1280,1325,1.04,1.04),(R,1325,1530,1.04,.52)]:
        a,b=ellipse(z,r),ellipse(t,s)
        for i in range(n):
            face(k,[a[i-1],a[i],b[i],b[i-1]])
        face(k,b)
        if z: face(k,list(reversed(a)))
    for q in (0,2):
        orient(672,q)
        for x in (-390,0,390):
            y=692*sqrt(1-(x/552)**2)
            box(G,x,y-14,0,45,72,1281)
        for x in (-196,196):
            arch(x,683,513,951,69)
    orient(1220,-1)
    box(G,0,-52,0,967,143,1340)
    for x in (-437,-225,225,437):
        box(G,x,29,0,60,55,1328)
        for z in (0,473,1230):
            box(A,x,40,z,88,70,45)
    arch(0,21,128,396,115,True)
    arch(0,22,650,947,136)
    for x in (-330,330): arch(x,22,646,956,48)
    for z in (560,1270,1330): box(G,0,39,z,1010,91,29)
    strip(G,[(-467,1359),(467,1359),(0,1650)],-40,94)
    for sign in (-1,1):
        bar(A,sign*474,1359,0,1650,56,30,38)
        for u in (237,447): finial(sign*u,39,1358,167)
    ring(A,0,55,1474,55,16,22,True)
    box(G,0,42,0,812,46,128)
    for i in range(8):
        box(G,0,81+32*i,0,812,32,128-16*i)
        for sign in (-1,1):
            box(G,sign*386,81+32*i,128-16*i,22,22,76)
    orient()
    for x in (-386,386):
        bar(G,1293,206,1550,78,x-17,21,34)
    cross(1220,1650,146)

for lod in range(3):
    verts,faces,uv,slots=[],[],[],[]
    build()
    mesh=bpy.data.meshes.new(f'Clerigos{lod}')
    mesh.from_pydata(verts,[],faces)
    for m in mats.values(): mesh.materials.append(m)
    layer=mesh.uv_layers.new(name='Surface')
    for loop in mesh.loops: layer.data[loop.index].uv=uv[loop.vertex_index]
    for p,s in zip(mesh.polygons,slots): p.material_index=s
    assert not mesh.validate()
    assert all(p.area>0 and p.normal.length>.99 for p in mesh.polygons)
    assert set(slots)==set(range(len(materials)))
    assert min(p.z for p in verts)==0 and max(p.z for p in verts)==39
    obj=bpy.data.objects.new('SM_Clerigos',mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    assert all(abs(p.x)<15.99 and abs(p.y)<7.5 for p in verts)
    print('CLERIGOS',lod,sum(len(f)-2 for f in faces))
    if not lod:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(D/'Clerigos.blend'))
    bpy.ops.export_scene.fbx(filepath=str(D/f'SM_Clerigos_L{lod}.fbx'),use_selection=True,
        object_types={'MESH'},use_tspace=False,bake_anim=False,apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_NONE')
    bpy.data.objects.remove(obj,do_unlink=True)
(D/'materials.json').write_text(json.dumps(materials,indent=2)+'\n')

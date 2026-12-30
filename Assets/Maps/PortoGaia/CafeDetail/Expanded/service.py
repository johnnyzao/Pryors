"""Common project kitchen, artwork and meal geometry adapted from CafeVilar. Coordinates in centimetres."""
import bpy, bmesh, json, sys, random
from pathlib import Path
from math import sin,cos,pi,radians
from mathutils import Vector
D=Path(__file__).resolve().parent
E=D.parents[3]/'Environments'
sys.dont_write_bytecode=True
sys.path.insert(0,str(E/'Pharmacy/surfaces'))
import surfaces

rng=random.Random(360)
root='/Game/Pryors/Environments/'
offset=(0,0)
slots={}
materials={}
boxes=[]
verts=[]
faces=[]
uv=[]
ids=[]
cache={}
regions=json.loads((E/'Homes/pieces/KitchenChair/regions.json').read_text())
def slot(name):
    if name not in slots:
        if name in ('Kitchen','Living'):
            path='Electronics/M_HomeKitchen' if name=='Kitchen' else 'Homes/Brick/M_BrickHomeLiving'
            m=bpy.data.materials.new(name)
            m.use_nodes=True
            nt=m.node_tree
            bs=nt.nodes.get('Principled BSDF')
            for tag in ('BaseColor','Normal','ORM'):
                t=nt.nodes.new('ShaderNodeTexImage')
                t.image=bpy.data.images.load(str(E/f'Homes/sheets/T_Home{name}_{tag}.png'))
                if tag=='BaseColor': nt.links.new(t.outputs[0],bs.inputs['Base Color'])
                else:
                    t.image.colorspace_settings.name='Non-Color'
                    if tag=='Normal':
                        n=nt.nodes.new('ShaderNodeNormalMap')
                        nt.links.new(t.outputs[0],n.inputs[1]);nt.links.new(n.outputs[0],bs.inputs['Normal'])
                    else:
                        n=nt.nodes.new('ShaderNodeSeparateColor')
                        nt.links.new(t.outputs[0],n.inputs[0]);nt.links.new(n.outputs[1],bs.inputs['Roughness']);nt.links.new(n.outputs[2],bs.inputs['Metallic'])
        elif name=='lamp':
            path='Interiors/CornerMarket/M_CM_Architecture_MarketDiffuser'
            m=bpy.data.materials.new(name);m.diffuse_color=(1,.87,.61,1)
        else:
            m=surfaces.mat(name)
            path='Pharmacy/'+('M_Pharmacy_Glass' if name=='glass' else 'MI_Pharmacy_'+name)
        m.name='CV_'+name
        slots[name]=root+path
        materials[name]=m
    return list(slots).index(name)
def face(k,pts,tex=None):
    if offset != (0,0):
        pts=[(x+offset[0],y+offset[1],z) for x,y,z in pts]
    if tex is None:
        n=(Vector(pts[1])-Vector(pts[0])).cross(Vector(pts[2])-Vector(pts[0]))
        axis=max(range(3),key=lambda a:abs(n[a]))
        a,b=[i for i in range(3) if i!=axis]
        if k in regions and k not in surfaces.MATERIALS:
            x,y,w,h=regions[k]
            def coord(p,i):
                z=[v[i] for v in pts]
                return .1+.8*(p[i]-min(z))/max(.0001,max(z)-min(z))
            tex=[((x+w*coord(p,a))/1024,1-(y+h*(1-coord(p,b)))/2048) for p in pts]
            k='Kitchen'
        else:
            u,v=surfaces.span(k) if k!='lamp' else (1,1)
            tex=[(p[a]/(100*u),(p[b]-(17 if k=='boards' else 309 if k=='fascia' else 0))/(100*v)) for p in pts]
    faces.append(list(range(len(verts),len(verts)+len(pts)))[::-1])
    verts.extend((x/100,-y/100,z/100) for x,y,z in pts)
    uv.extend(tex[::-1]);ids.append(slot(k))
def box(k,x,y,z,w,d,h,block=False,angle=0):
    if block: boxes.append([x+offset[0],y+offset[1],z,w,d,h])
    c,s=cos(angle),sin(angle)
    p=[(x+c*i*w/2-s*j*d/2,y+s*i*w/2+c*j*d/2,z+l*h/2) for l in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    for f in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
        face(k,[p[i] for i in f])
def spin(k,x,y,z,profile,N=12):
    rings=[[(x+r*cos(i*2*pi/N),y+r*sin(i*2*pi/N),z+dz) for i in range(N)] for dz,r in profile]
    face(k,rings[0][::-1])
    for a,b in zip(rings,rings[1:]):
        for i in range(N):face(k,[a[i-1],a[i],b[i],b[i-1]])
    face(k,rings[-1])
def home(key,x,y,z,yaw=0,scale=(1,1,1)):
    if key not in cache:
        with bpy.data.libraries.load(str(E/f'Homes/pieces/{key}/{key}.blend')) as (src,dst):
            dst.objects=[i for i in src.objects if i.endswith('_LOD0')]
        geo=[]
        for o in dst.objects:
            me=o.data
            for f in me.polygons:
                geo.append(([o.matrix_world @ me.vertices[i].co for i in f.vertices],[tuple(me.uv_layers[0].data[i].uv) for i in f.loop_indices]))
        points=[p for ps,t in geo for p in ps]
        low=[min(p[i] for p in points) for i in range(3)]
        high=[max(p[i] for p in points) for i in range(3)]
        print(key,low,high)
        cache[key]=(geo,(low[0]+high[0])/2,(low[1]+high[1])/2,low[2])
    geo,cx,cy,cz=cache[key]
    c,s=cos(radians(yaw)),sin(radians(yaw))
    def pos(q):
        a,b,h=-(q.x-cx)*100*scale[0],(q.y-cy)*100*scale[1],(q.z-cz)*100*scale[2]
        return x+c*a-s*b,y+s*a+c*b,z+h
    for ps,t in geo:
        face('Living' if 'Picture' in key or key=='HomePlant' else 'Kitchen',[pos(q) for q in ps[::-1]],t[::-1])

def drinks(x,y,z):
    spin('green',x,y,z,[(0,3.2),(15,3.3),(19,1.4),(25,1.3),(25.6,1.6)],9)
    spin('paint',x,y,z,[(5,3.4),(12,3.4)],9)
    spin('brass',x,y,z,[(25.5,1.65),(26.5,1.65)],9)
def menu(x,y,z):
    box('wood',x,y,z+1,19,6,2)
    box('paint',x,y,z+12,15,.55,20)
    for j in range(6):box('iron',x,y-.35,z+6+j*2.35,11 if j!=5 else 7,.2,.4 if j!=5 else 1.1)
    box('steel',x+18,y,z+5,12,8,10)
    box('linen',x+18,y,z+11,10,5,3)
def meal(x,y,z):
    spin('ceramic',x,y,z,[(0,11),(2.4,16),(2.9,16),(2.5,14.4),(1.2,11)],20)
    spin('orange',x,y,z,[(1.25,10.8),(1.8,12.1)],18)
    for h,k in enumerate(['bread','wood','orange','bread']):
        box(k,x,y,z+2.55+h*1.55,12.2+h*.06,12.2+h*.06,1.55,angle=.028*(h-2))
    # A thin slice folds onto all four edges. Leave some filling exposed.
    rim=[(-6,-6.45),(-3,-6.52),(0,-6.55),(3,-6.52),(6,-6.45),
         (6.45,-6),(6.52,-3),(6.55,0),(6.52,3),(6.45,6),
         (6,6.45),(3,6.52),(0,6.55),(-3,6.52),(-6,6.45),
         (-6.45,6),(-6.52,3),(-6.55,0),(-6.52,-3),(-6.45,-6)]
    top=[(x+u*.94,y+v*.94,z+8.7) for u,v in rim]
    bend=[(x+u,y+v,z+8.05) for u,v in rim]
    edge=[(x+u*1.015,y+v*1.015,z+4.4+1.4*sin(i*2.7+x)) for i,(u,v) in enumerate(rim)]
    face('bread',top)
    for low,high in [(edge,bend),(bend,top)]:
        for i in range(len(rim)):
            face('bread',[low[i-1],low[i],high[i],high[i-1]])
    spin('ceramic',x,y,z+8.7,[(0,4.4),(.45,4.2)],12)
    spin('orange',x,y,z+9.1,[(0,2.1),(1.15,1.55),(1.35,.86)],10)
    for j in range(13):
        a=j*.49
        box('bread' if j%3 else 'orange',x+10.5*cos(a),y+10.5*sin(a),z+2.5+j%3*.33,6.1,.94,.9,angle=a+1.4+rng.uniform(-.45,.45))

def finish(key):
    mesh=bpy.data.meshes.new(key)
    mesh.from_pydata(verts,[],faces)
    for m in materials.values():mesh.materials.append(m)
    layer=mesh.uv_layers.new(name='Surface')
    for loop,coords in zip(layer.data,uv):loop.uv=coords
    for f,index in zip(mesh.polygons,ids):f.material_index=index
    assert len(mesh.loops)==len(uv)
    mesh.update()
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    # Discard the near-collinear slivers produced by the typeface tessellator.
    paint=list(slots).index('paint') if 'paint' in slots else -1
    tiny=[f for f in bm.faces if f.calc_area()<1e-9 or
          (f.material_index==paint and f.calc_area()<1e-5 and
           f.calc_area()<.0002*max(e.calc_length() for e in f.edges)**2)]
    bmesh.ops.delete(bm,geom=tiny,context='FACES')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.calc_tangents()
    print('Invalid tangents',sum(loop.tangent.length<.9 for loop in mesh.loops))
    obj=bpy.data.objects.new(mesh.name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    assert len(mesh.uv_layers.active.data)==len(mesh.loops)
    
    return obj

def set_origin(x=0,y=0):
    global offset
    offset=(x,y)

def reset():
    for a in (verts,faces,uv,ids):
        a.clear()

def save_site(site,meta):
    for image in bpy.data.images:
        if image.source=='FILE' and not image.packed_file:
            assert Path(bpy.path.abspath(image.filepath)).is_file(),image.filepath

    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(D/(site+'.blend')),compress=True,relative_remap=True)
    (D/(site+'.json')).write_text(json.dumps(meta,indent=1)+'\n')
    print(site,meta['triangles'],len(meta['boxes']),len(meta['materials']))


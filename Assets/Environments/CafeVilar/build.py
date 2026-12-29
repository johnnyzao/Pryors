"""Blender 4.5 source for the fitted Cafe Vilar ground floor. Dimensions in UE centimetres."""
import bpy, bmesh, json, sys, random
from pathlib import Path
from math import sin,cos,pi,radians
from mathutils import Vector
D=Path(__file__).resolve().parent
E=D.parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(E/'Pharmacy/surfaces'))
import surfaces
bpy.ops.wm.read_factory_settings(use_empty=True)
rng=random.Random(360)
root='/Game/Pryors/Environments/'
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
    if block: boxes.append([x,y,z,w,d,h])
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
        face('Living' if 'Picture' in key else 'Kitchen',[pos(q) for q in ps[::-1]],t[::-1])
# Wall casing, frames, floor and jointed window reveals
box('wood',0,700,-2.5,2498,1398,5,True)
box('plaster',0,700,395,2498,1398,10,True)
box('plaster',0,1387,195,2450,24,390,True)
for x in (-1237,1237):
    box('plaster',x,700,195,24,1398,390,True)
    box('azulejo',x*.989,700,64,4,1350,128)
    box('wood',x*.987,700,130,6,1350,5)
    box('iron',x*.987,700,5,6,1350,10)
box('azulejo',0,1373,67,2450,4,134)
box('wood',0,1370,136,2450,6,5)
def joint(x,y,w,d):
    face('iron',[(x-w/2,y-d/2,.055),(x+w/2,y-d/2,.055),(x+w/2,y+d/2,.055),(x-w/2,y+d/2,.055)])
for y in range(38,1375,18):
    for j in range(7):joint(-1050+j*350,y,350,.23)
for j,y in enumerate(range(29,1368,18)):
    for x in range(-1200+(j*93)%240,1220,240):joint(x,y,.22,17.9)
box('granite',-169.5,17,22,2159,32,44)
boxes.extend([[-169.5,17,150,2159,32,300],[1209.5,17,150,79,32,300],[0,17,345,2498,32,90]])
box('render',0,21,345,2498,22,90)
for x,w in [(-1209.5,79),(-660,48),(-140,48),(380,48),(885,50),(1209.5,79)]:
    box('granite',x,20,150,w,34,300)
    for z in [12,288]: box('granite',x,20,z,w+min(4,2*(1249-abs(x))-w),38,22)
    for z in range(44,280,42):box('iron',x,2.9,z,w,.3,.45)
for a,b in [(-1170,-684),(-636,-164),(-116,356),(404,860),(910,1170)]:
    mid=(a+b)/2
    for x in ([a-3,b+3] if a==910 else [a+3,b-3]):box('iron',x,20,150,6,13,300)
    for z in [246,296]:box('iron',mid,20,z,b-a,13,8)
    if a<910:
        box('granite',mid,20,45,b-a,38,5)
        box('iron',mid,20,51,b-a,12,7)
        for x in [mid-(b-a)/6,mid+(b-a)/6]:box('iron',x,20,174,5,10,242)
        box('glass',mid,20,148,b-a-12,1,188)
    box('glass',mid,20,271,b-a-12,1,42)
for z in [303,378]:box('granite',0,19,z,2498,36,9)
box('fascia',0,8,340,2470,9,65)
for z in [311,369]:box('steel',0,3,z,2460,2,1.3)
# Raised metal lettering, outside view along +Y.
bpy.ops.object.text_add()
ob=bpy.context.object
t=ob.data;t.body='CAFÉ VILAR';t.align_x='CENTER';t.align_y='CENTER'
t.font=bpy.data.fonts.load(str(E.parent/'Interface/Fonts/BarlowCondensed-Bold.ttf'))
t.space_character=1.38;t.extrude=.016;t.bevel_depth=0;t.bevel_resolution=0;t.resolution_u=4
bpy.ops.object.convert(target='MESH')
for f in ob.data.polygons:
    pts=[ob.data.vertices[i].co for i in f.vertices]
    face('paint',[(-p.x*130,2.28-p.z*60,337+p.y*66) for p in pts][::-1])
bpy.data.objects.remove(ob,do_unlink=True)

# Kitchen and service line
box('iron',-355,975,8,1418,65,16)
box('boards',-355,975,58,1430,76,84)
box('wood',-355,975,100,1440,82,6)
box('granite',-355,975,105.5,1450,90,5)
boxes.append([-355,975,54,1450,90,108])
for x in range(-1065,360,88):box('wood',x,935,57,4,5,85)
box('steel',-355,921,24,1428,3,3)
for x in range(-1040,360,120):box('steel',x,929,24,2,18,2)
for x in range(-1000,335,90):
    home('KitchenStool',x,886,0,90)
    boxes.append([x,886,36,36,36,72])
for x in [-842,-219,404]:
    home('KitchenRunStone',x,1337,0,-90)
    boxes.append([x,1337,48,620,66,96])
for x in [-795,-660,-525]:
    home('KitchenHood',x,1335,204,-90,(1.27,1.3,1))
    box('steel',x,1310,218,134.8,81,18)
    for i in range(-60,61,6):box('iron',x+i,1310,208.8,2,69,.5)
    box('steel',x,1330,99,130,72,8)
    for i in range(-60,61,5):box('iron',x+i,1330,104,3,64,2)
for x in [-1095,-952,-215,-55,110,275,445,610]:home('KitchenShelf',x,1357,157,-90)
for x in [-1130,-210,420]:home('KitchenPots',x,1331,95,-90)
for x in [-935,70,540]:home('KitchenThings',x,1331,95,-90)
for x in [-935,-740,-510,-88,281]:
    for j in range(7):
        spin('ceramic',x,991,108+j*1.35,[(0,8),(1.2,12),(1.6,12.2)],14)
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
for x in [-1000,-630,-335,70,305]:
    menu(x,946,108);drinks(x+30,968,108)
for x in [-835,-280,-218,5]:meal(x,957,108)
# Two-group espresso assembly at the service end
box('iron',155,980,112,92,55,8)
box('steel',155,992,132,88,30,38)
box('steel',155,981,153,95,55,19)
box('iron',155,952,153,88,3,12)
for x in [129,155,181]:
    spin('steel',x,965,135,[(0,5),(4,7),(9,7)])
    box('iron',x+5,955,137,3,19,3,angle=.5)
    for i in [-6,0,6]:box('paint',x+i,950,154,3,1.5,3)
    for y in [974,987,1000]:spin('ceramic',x,y,162.5,[(0,3),(7,4.5)],10)
    spin('ceramic',x,966,116,[(0,3),(7,4.5)],10)
for x in range(115,201,4):box('steel',x,966,116,2,20,.25)
for x in [-960,-480,0,480,960]:
    for y in [370,965]:
        home('HomePendant',x,y,268)
        spin('lamp',x,y,267,[(0,17),(1.5,18)],16)
for j,x in enumerate([-1020,-660,-300,60,420,780]):
    for i,y in enumerate([220,550]):
        home('KitchenTable',x,y,0,90,(.53,.46,1))
        boxes.append([x,y,38,130,86,76])
        for a in [-1,1]:
            for dx in [-31,31]:
                cy=y+a*rng.uniform(53,64)
                home('KitchenChair',x+dx,cy,0,-90*a+rng.uniform(-7,7))
                boxes.append([x+dx,cy,47,44,44,94])
        menu(x-12,y+4,76)
        if (j+i)%2:drinks(x+46,y+6,76)
        if (j+i)%3==0:meal(x-32,y-20,76)
        if j==3:meal(x+27,y+20,76)
for side in [-1,1]:
    for i,y in enumerate([190,410,630,850,1070,1260]):
        home('HomePictureBay' if i%2==0 else 'HomePictureBoat',side*1223,y,155,180 if side==1 else 0)
for x in [830,1030]:home('HomePictureBay',x,1372,164,-90)
home('HomeClock',190,1371,263,-90)
# One section per shared material. Blender metres, UE scene conversion.
mesh=bpy.data.meshes.new('SM_CafeVilar')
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
tiny=[f for f in bm.faces if f.calc_area()<1e-9 or
      (f.material_index==slot('paint') and f.calc_area()<1e-5 and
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
assert all((E.parents[1]/'Content'/(path[6:]+'.uasset')).exists() for path in slots.values())
(D/'materials.json').write_text(json.dumps({'CV_'+k:v for k,v in slots.items()},indent=2))
(D/'collision.json').write_text(json.dumps(boxes,indent=1))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.export_scene.fbx(filepath=str(D/'SM_CafeVilar.fbx'),use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',use_tspace=True,add_leaf_bones=False,bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',path_mode='STRIP')
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'CafeVilar.blend'),compress=True,relative_remap=True)
print('COMPLETE',len(mesh.loop_triangles),len(slots),len(boxes),obj.dimensions[:])


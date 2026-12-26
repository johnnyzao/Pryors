"""Build the stationary exchange truck. Model in Unreal centimetres, +X nose, -Y serving side."""
import bpy, bmesh, sys, math
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix
from pathlib import Path
H=Path(__file__).resolve().parent
OUT=H.parents[2]/'output/trade-truck/body'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=4
sc.render.threads_mode='FIXED'
sc.render.threads=6
sc.cycles.use_denoising=True
sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Studio')
sc.world.use_nodes=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.52,.56,.63,1)
sc.view_settings.view_transform='AgX'
sc.view_settings.exposure=.5
paint,tire,steel,gun,glass,black,jade,brass,amber,warm,red,walnut,bronze,paper,slate,lcd=range(16)
material=bpy.data.materials.new('M_TradeTruck')
material.use_nodes=True
nodes=material.node_tree.nodes
link=material.node_tree.links.new
shader=nodes.get('Principled BSDF')
def tex(channel,x,y,linear=False):
    a=nodes.new('ShaderNodeTexImage')
    a.image=bpy.data.images.load(str(H/f'T_TradeTruck_{channel}.png'))
    a.location=(x,y)
    if linear:a.image.colorspace_settings.name='Non-Color'
    return a.outputs[0]
link(tex('BaseColor',-780,380),shader.inputs['Base Color'])
n=nodes.new('ShaderNodeNormalMap')
n.location=(-390,-230)
link(tex('Normal',-780,-260,True),n.inputs['Color'])
link(n.outputs[0],shader.inputs['Normal'])
s=nodes.new('ShaderNodeSeparateColor')
s.location=(-420,60)
link(tex('ORM',-780,50,True),s.inputs[0])
link(s.outputs[1],shader.inputs['Roughness'])
link(s.outputs[2],shader.inputs['Metallic'])
link(tex('Emission',-780,-590),shader.inputs['Emission Color'])
shader.inputs['Emission Strength'].default_value=3.5
verts=[]; faces=[]; colours=[]; levels=[]
group='Chassis'
def solid(v,f,col,bevel=0,level=0):
    start=len(verts)
    verts.extend((x*.01,-y*.01,z*.01) for x,y,z in v)
    faces.extend(tuple(i+start for i in face) for face in f)
    colours.extend([col]*len(f))
    levels.extend([level]*len(f))
    if bevel: bevels.append((start,len(verts),bevel*.01))
bevels=[]
def prism(points,a,b,col,axis=1,bevel=0,level=0):
    v=[]
    for h in (a,b):
        for p,q in points:
            u=[p,q];u.insert(axis,h);v.append(u)
    n=len(points)
    solid(v,[tuple(range(n)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],col,bevel,level)
def box(c,d,col,bevel=0,rot=(0,0,0),level=0):
    from mathutils import Euler
    R=Euler(tuple(map(radians,rot))).to_matrix()
    v=[Vector(c)+R@Vector((x*d[0]/2,y*d[1]/2,z*d[2]/2)) for z in (-1,1) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))]
    solid(v,[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],col,bevel,level)
def rod(a,b,r,col,n=10,r2=None,level=0):
    a,b=Vector(a),Vector(b)
    R=(b-a).to_track_quat('Z','Y').to_matrix()
    v=[p+R@Vector((size*cos(i*2*pi/n),size*sin(i*2*pi/n),0)) for p,size in [(a,r),(b,r if r2 is None else r2)] for i in range(n)]
    solid(v,[tuple(range(n)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],col,0,level)
def ring(c,r,w,col,axis=1,n=36,k=6,level=0):
    v=[];f=[]
    for i in range(n):
        t=i*2*pi/n
        for j in range(k):
            a=j*2*pi/k
            u=[cos(t)*(r+w*cos(a)),sin(t)*(r+w*cos(a))]
            u.insert(axis,w*sin(a));v.append(Vector(c)+Vector(u))
            p=i*k+j;q=((i+1)%n)*k+j
            f.append((p,q,((i+1)%n)*k+(j+1)%k,i*k+(j+1)%k))
    solid(v,f,col,0,level)
def stud(x,y,z,sign=-1,r=1.2,col=gun):
    rod((x,y,z),(x,y+sign*.95,z),r,col,7,r*.72,1)
def finish(name):
    global verts,faces,colours,bevels,levels
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    mesh.materials.append(material)
    for p,id in zip(mesh.polygons,colours):p.material_index=id
    bm=bmesh.new();bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    original=list(bm.verts)
    for start,end,rad in bevels:
        edges={e for v in original[start:end] for e in v.link_edges}
        bmesh.ops.bevel(bm,geom=list(edges),offset=rad,segments=1,affect='EDGES',clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    # Normalise each disconnected fitting independently for much higher close-up density.
    bm.verts.index_update()
    pending=set(bm.verts)
    bounds={}
    while pending:
        stack=[pending.pop()]
        for v in stack:
            for e in v.link_edges:
                w=e.other_vert(v)
                if w in pending:
                    pending.remove(w);stack.append(w)
        limits=[]
        for j in range(3):
            values=[v.co[j] for v in stack]
            lo,hi=min(values),max(values)
            limits.append(((lo+hi)*.5,max(.85,hi-lo)))
        for v in stack:bounds[v.index]=limits
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.to_mesh(mesh);bm.free()
    mesh.update()
    uv=mesh.uv_layers.new(name='Surface')
    for p in mesh.polygons:
        slot=p.material_index
        p.material_index=0
        row,col=divmod(slot,4)
        normal=p.normal
        axis=max(range(3),key=lambda j:abs(normal[j]))
        axes=[j for j in range(3) if j!=axis]
        for j in p.loop_indices:
            xyz=mesh.vertices[mesh.loops[j].vertex_index].co
            u,v=[xyz[a] for a in axes]
            # Continuous planar projection inside each swatch. Scale the largest panels by axis.
            def norm(j,x):
                centre,span=bounds[mesh.loops[jj].vertex_index][j]
                return .5+(x-centre)/span
            jj=j
            uv.data[j].uv=((col+.025+.95*norm(axes[0],u))/4,(3-row+.025+.95*norm(axes[1],v))/4)
    o=bpy.data.objects.new(name,mesh);sc.collection.objects.link(o)
    verts=[];faces=[];colours=[];bevels=[];levels=[]
    print(name,len(mesh.polygons),flush=True)
    return o

# Actual wheel clearances, frame rails, axles and weathersealed compartment.
for y in (71,195):box((-13,y,39),(629,14,17),black,1.5)
for x in (-184,213):
    for cy in (56,210):box((x,cy,67),(105,4,54),black,.7)
    rod((x,31,43),(x,235,43),7,gun,14)
    rod((x,114,43),(x,152,43),14,black,16)
for x in (-301,-104,40,130,282):box((x,133,35),(9,185,10),gun,1)
box((-14,133,40),(628,210,6),slate,1)
box((-25.5,133,280),(608,226,10),paint,1)
box((-25.5,133,284),(610,228,5),steel,1.2)
for x in range(-289,252,41):box((x,133,287),(4,210,1.6),gun,.5)
box((-326,133,156),(8,224,242),paint,1.1)


# Cab and rear bay have solid partitions. The visible booth is empty to the floor.
box((145,133,160),(6,217,234),walnut,.7)
box((-143,133,160),(6,217,234),walnut,.7)
box((0,239,160),(284,8,234),walnut,1)
for side in (-1,1):
    y=133+109*side
    box((-14,y,107),(628,8,25),paint,.65)
    box((-297,y,66),(62,8,59),paint,1)
    box((-252,y,66),(31,8,59),paint,1)
    box((14,y,66),(289,8,59),paint,1)
    box((284,y,66),(31,8,59),paint,1)
    for x in (-184,213):
        # Solid eyebrow between faceted wheel opening and the waist rail.
        pts=[(-56,39),(-53,65),(-35,87),(-24,94),(24,94),(35,87),(53,65),(56,39)]
        for (u,v),(q,w) in zip(pts,pts[1:]):
            if min(v,w)<94:prism([(x+u,v),(x+q,w),(x+q,95),(x+u,95)],y-3.95,y+3.95,paint)
            rod((x+u,y+side*5,v),(x+q,y+side*5,w),3.7,gun,8)
        box((x,133+side*81,91),(111,50,6),black,1)
    box((-230,y,197),(196,8,157),paint,1.6)
    prism([(132,117),(300,117),(300,163),(278,276),(132,276)],y-4,y+4,paint,1,1.3)
    box((0,y,261),(267,8,30),paint,1)
    if side==1:box((0,y,182),(267,8,128),paint,1)
    for x,l in ((-231,192),(207,144)) if side==-1 else ((-24,594),):
        for z,h in ((129,2.8),(124.5,1.3)):box((x,y+side*4.3,z),(l,.6,h),jade,.14)
    sy=y+side*4.1
    for z in (44,59,103,265):
        for x in range(-318,284,22):
            if (z<90 and min(abs(x+184),abs(x-213))<56) or (z>250 and x>269):continue
            stud(x,sy,z,side)
    for x in (-319,-138,138,245):
        for z in range(113,260,22):stud(x,sy,z,side)
    for x in (-316,264):
        box((x,sy+side,267),(12,2.4,8),black,.8)
        box((x,sy+side*2.7,267),(9,2,5.5),amber,.7)
    for x,w in [(-295,59),(14,282),(284,30)]:
        box((x,sy+side*.4,53),(w,.8,1.1),black)
    # Armoured inspection port.
    for width,height,depth,col in ((63,36,1.2,black),(60,33,2.3,gun),(49,24,3.2,black),(44,19,3.9,glass)):
        x=185;z=213;a=width*.5;b=height*.5;c=min(4,b*.36)
        pts=[(x+u,z+v) for u,v in [(-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),(a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c)]]
        prism(pts,sy,sy+side*depth,col,1,.4)
    for u in (-26,0,26):
        for v in (-13,13):stud(185+u,sy+side*2.4,213+v,side,1.05,steel)
    # Cab access panel, mirror bracket and rear rub strips.
    for start,end in [((226,103),(226,251)),((226,251),(275,251)),((275,251),(292,163)),((292,163),(292,103)),((292,103),(226,103))]:
        rod((start[0],sy,start[1]),(end[0],sy,end[1]),.6,black,6)
    box((243,sy+side,160),(16,3,5),black,1)
    box((243,sy+side*3,161),(13,2,2),steel,.4)
    for z in (151,219):
        rod((264,sy,z),(264,sy+side*15,z),1.3,steel)
        rod((264,sy+side*15,z),(264,sy+side*15,185),1.3,steel)
        box((264,sy,z),(6,3,9),gun,1)
    box((265,sy+side*12,185),(12,16,43),gun,2.3)
    box((258.6,sy+side*12,185),(1.6,13,38),glass,.75)
    for z in (97,237):box((-230,sy,z),(187,1,1.2),black)
finish('01 Armour and access panels')

# Nose, split glass and wipers. Lean follows the folded cab skin.
box((294,133,100),(12,222,127),paint,2)
prism([(300,159),(278,277),(269,277),(292,159)],21,245,paint,1,1)
box((300,133,137),(2,219,50),paint,.8)
box((300,133,75),(3,220,43),black,1)
box((299,133,46),(22,233,24),gun,2.1)
for y in (35,46,220,231):
    rod((309,y,46),(311,y,46),1.6,steel,6)
for y in (52,214):
    for width,height,x,col in [(37,29,301,gun),(33,26,302,black),(26,20,303,steel),(23,17,304,warm)]:
        box((x,y,78),(2.6,width,height),col,1)
    box((303,y,61),(3,18,4),amber,.7)
    ring((311,y+(-1 if y>100 else 1)*12,46),5,1.5,black,0,14,5)
for z in (63,69,75,81,87,93):box((302,133,z),(4,115,2.8),gun,.7)
for y in (79,187):
    for width,height,depth,col in ((104,95,0,black),(101,92,1.1,gun),(98,89,2,black),(95,86,3,glass)):
        box((289.8+depth,y,216),(2.4,width,height),col,1,rot=(0,-10.56,0))
    rod((303,y+24,166),(302,y-4,188),1.25,black,8)
    rod((302,y-24,180),(298,y+23,197),1.4,black,8)
    rod((303,y+24,166),(305,y+24,166),2.3,gun,8)
for y in (43,113,133,153,223):
    box((280, y,271),(4,12,6),black,1)
    box((282.4,y,271),(3,10,5),amber,.9)
# Rear emergency doors with lock rods and hinge straps.
box((-331,133,45),(16,231,20),gun,1.6)
for y in (82,184):
    box((-330.5,y,165),(2,100,212),black,.7)
    box((-332,y,165),(2,96,208),paint,.7)
    rod((-335,y,62),(-335,y,267),1.7,gun,10)
    for z in (68,112,227,262):box((-335,y,z),(6,9,5),steel,.8)
    box((-336,y+10,134),(5,26,4),steel,1)
    for z in (78,170,250):
        box((-333,133+(1 if y>130 else -1)*95,z),(5,18,7),gun,1)
    for z,col in ((65,red),(77,amber),(89,red)):
        box((-333,133+(1 if y>130 else -1)*105,z),(4,9,9),col,.8)
finish('02 Cab and rear doors')
# Four radial tyres, staggered shoulder blocks, raised lips and lug nuts.
for x in (-184,213):
    for side in (-1,1):
        cy=133+side*94
        def hub(radius,start,end,col,n=36):
            rod((x,cy+side*start,43),(x,cy+side*end,43),radius,col,n)
        hub(42.4,-14,14,tire,48)
        hub(39,-15,15,tire,48)
        ring((x,cy+side*14,43),36,2.3,tire,1,40)
        ring((x,cy+side*15,43),28,1.3,black,1,36)
        for i in range(40):
            a=2*pi*i/40
            box((x+42*cos(a),cy,43+42*sin(a)),(1.95,28,5.5),tire,0,(0,-i*9,0))
        hub(25,14.7,16,steel)
        hub(22.8,16,16.3,black)
        hub(19.8,16.3,17.4,gun)
        hub(15,17.4,18,steel)
        hub(8,18,20,gun,20)
        ring((x,cy+side*16.5,43),23.5,1.15,steel,1,32,5)
        for i in range(8):
            a=i*pi/4
            for r,d,w,col,n in [(18.2,17.4,2.6,black,10),(11.8,18.,1.4,gun,6)]:
                u=x+r*cos(a);v=43+r*sin(a)
                rod((u,cy+side*d,v),(u,cy+side*(d+.95),v),w,col,n)
finish('03 Wheel assemblies')
# Structural sill, weather seals, cantilevered awning, hinges and compressed struts.
box((0,26,123),(266,52,8),bronze,1.6)
box((0,2,123),(265,4.2,7.8),steel,.9)
box((0,22,118),(274,13,3),gun,.6)
for x in (-135,135):
    box((x,24,186),(6,12,125),gun,1)
    box((x,18,186),(2,1.5,120),steel,.3)
    box((x,68,186),(6,80,122),walnut,.8)
    rod((x,20,247),(x,-79,252),2.1,gun,8)
    rod((x,16,186),(x,-22,222),2.1,gun,10)
    rod((x,-21,221),(x,-51,250),1.27,steel,10)
    for y,z in [(16,186),(-51,250)]:
        box((x,y,z),(7,6,9),gun,.8)
        rod((x-4,y,z),(x+4,y,z),1.7,steel,8)
box((0,-31,250),(275,102,4.5),paint,1.2,(-2.9,0,0))
box((0,-81,252),(275,3,5),steel,.8)
rod((-137,18,247),(137,18,247),2.8,gun,14)
for x in (-115,-58,0,58,115):rod((x-8,18,247),(x+8,18,247),3.2,steel,12)
for x in range(-127,128,22):stud(x,15,118,-1,1,steel)
# Secure deposit boxes. Leave a generous standing area behind the workstation.
box((0,216,155),(277,49,206),black,1.4)
for i in range(8):
    x=33*(i-3.5)
    for j in range(5):
        z=119+j*28
        box((x,190,z),(31.6,6,26.8),bronze,.9)
        box((x,186.8,z),(29,1,24.3),walnut,.4)
        rod((x,186,z),(x,183,z),4,brass,12)
        rod((x,183,z),(x,182.5,z),2,black,10)
        box((x,182,z-1.6),(1,.9,3.8),black)
        box((x+9,186,z+8),(7,.9,2.6),bronze,.3)
for x in (-132,132):
    for z in (113,153,194,228):
        box((x,140,z),(19,94,4),bronze,.6)
        for y in (114,149,173):
            box((x,y,z+12),(18,21,19),walnut,1)
            box((x-(10 if x>0 else -10),y,z+13),(2,10,4),brass,.3)
# Warm pendants with two guard hoops and curved wire cages.
for x in (-76,76):
    y=55
    rod((x,y,239),(x,y,276),1.6,gun,10)
    rod((x,y,232),(x,y,242),15,bronze,20,5)
    rod((x,y,221),(x,y,232),10,warm,18,13)
    rod((x,y,218),(x,y,221),5,warm,18,10)
    for z,r in ((232,15),(225,13),(219,8)):ring((x,y,z),r,.72,brass,2,20,4)
    for i in range(6):
        a=i*pi/3
        rod((x+15*cos(a),y+15*sin(a),232),(x+8*cos(a),y+8*sin(a),219),.65,gun,6)
# Counting machine at viewer left. Separate roller bay, feed guides, display and switches.
box((99,29,131),(52,38,8),black,1.5)
for x in (77,121):
    prism([(11,132),(11,145),(20,155),(39,159),(47,155),(47,132)],x-4,x+4,gun,0,1.3)
box((99,37,145),(39,18,23),slate,1.8)
box((99,24,153),(38,16,4),gun,.8,(23,0,0))
box((99,23,155.3),(14,7,1),lcd,.32,(23,0,0))
for i in range(3):box((110+i*3,22,154.8),(2,3,1),amber if i==0 else black,.25,(23,0,0))
for x in (87,99,111):
    rod((x-5.8,19,139),(x+5.8,19,139),5.5,paper,14)
    rod((x-1,19,139),(x+1,19,139),5.7,gun,14)
box((99,13,135),(35,8,2),steel,.6)
finish('04 Exchange window and vault')
box((0,77,88),(41,36,8),tire,2.1)
box((0,77,83),(39,34,2),gun,.6)
rod((0,77,44),(0,77,83),4,gun,14)
rod((0,77,43),(0,77,46),17,gun,24)
ring((0,77,59),15,1.3,steel,2,20,6)
for s in (-1,1):rod((0,77,59),(s*15,77,59),1,gun,7)
finish('05 Teller stool')
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active=list(sc.objects)[0]
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(H/'SM_TradeTruck.blend'))
bpy.ops.object.join()
truck=bpy.context.object
truck.name=truck.data.name='SM_TradeTruck'
print('TRUCK',truck.dimensions[:],len(truck.data.polygons),len(truck.data.materials),flush=True)
print('atlas',sorted(set((int(u.uv.x*4),int(u.uv.y*4)) for u in truck.data.uv_layers[0].data)))
bpy.ops.export_scene.fbx(filepath=str(H/'SM_TradeTruck.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',bake_anim=False,use_tspace=True,path_mode='STRIP')
bpy.ops.export_scene.gltf(filepath=str(H/'SM_TradeTruck.glb'),use_selection=True,export_format='GLB',export_tangents=True)
def light(at,energy,size,color,aim=(0,-1.2,1.3)):
    bpy.ops.object.light_add(type='AREA',location=at)
    o=bpy.context.object;o.data.energy=energy;o.data.shape='DISK';o.data.size=size;o.data.color=color
    o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler()
light((4,4,7),980,4,(1,.86,.72))
light((-4,-5,6),1400,4,(.7,.85,1.))
for x in (-.76,.76):light((x,-.55,2.12),22,.39,(1,.59,.22),(x,-1.8,1.3))
bpy.ops.object.camera_add()
sc.camera=bpy.context.object
def render(name,at,aim,lens,width=1240,height=740):
    sc.camera.location=at
    sc.camera.rotation_euler=(Vector(aim)-Vector(at)).to_track_quat('-Z','Y').to_euler()
    sc.camera.data.lens=lens
    sc.render.resolution_x=width;sc.render.resolution_y=height
    sc.render.filepath=str(OUT/(name+'.png'))
    bpy.ops.render.render(write_still=True)
render('quarter',(7.7,10.6,2.44),(-.1,-1.2,1.4),65)
render('hatch',(.3,3.8,1.82),(0,-.8,1.79),46,1152,670)
render('back',(-8,-9,4.4),(0,-1.2,1.35),51,900,570)
render('front',(9,-1.3,1.7),(1,-1.3,1.4),60,740,740)
render('profile',(0,12,1.7),(0,-1,1.4),59,1170,620)
render('wheel',(3.7,2.1,.42),(2.13,-.29,.43),59,740,540)

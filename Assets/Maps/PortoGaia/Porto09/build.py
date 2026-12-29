"""City Hall and Aliados. Blender 4.5, metres, south is local +Y."""
from math import sin, cos, pi, atan2, hypot
from pathlib import Path
from collections import defaultdict
import bpy, bmesh, gzip, json
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
folder = Path(__file__).parent
groups = defaultdict(lambda: defaultdict(list))
collision = defaultdict(list)
part = 'Hall'
angle = 0
origin = (0,0)
def vertex(x,y,z):
    return (origin[0]+x*cos(angle)-y*sin(angle),origin[1]+x*sin(angle)+y*cos(angle),z)
def face(m,*points):
    groups[part][m].append([vertex(*p) for p in points])
def stack(m,rings,solid=False):
    for a,b in zip(rings,rings[1:]):
        for i in range(len(a)):
            face(m,a[i-1],a[i],b[i],b[i-1])
    face(m,*reversed(rings[0]))
    face(m,*rings[-1])
def box(m,x,y,z,w,d,h,solid=False):
    stack(m,[[(x+i*w/2,y+j*d/2,Z) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))] for Z in (z-h/2,z+h/2)])
    if solid: collision[part].append([*vertex(x,y,z),w,d,h,angle])
def crown(m,x,y,profile,n=12):
    stack(m,[[(x+r*cos(a*2*pi/n),y+r*sin(a*2*pi/n),z) for a in range(n)] for z,r in profile])
def hip(x,y,z,w,d,h,r):
    stack('Roof',[[(x+i*w*a/2,y+j*d*a/2,z+b) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))] for a,b in ((1,0),(r,h))])
def arch(m,x,y,z,r,R,d,start=0,end=pi,n=16):
    def p(i,r,j):
        a=start+(end-start)*i/n
        return (x+cos(a)*r,y+j*d/2,z+sin(a)*r)
    for i in range(n):
        for j in (-1,1):
            q=[p(i,r,j),p(i,R,j),p(i+1,R,j),p(i+1,r,j)]
            face(m,*(q if j<0 else reversed(q)))
        for k in (r,R):
            q=[p(i,k,-1),p(i+1,k,-1),p(i+1,k,1),p(i,k,1)]
            face(m,*(q if k==R else reversed(q)))
def spoke(m,x,y,z,a,r,R,w,d):
    def p(t,b,j):
        return x+t*cos(a)-b*sin(a),y+j*d/2,z+t*sin(a)+b*cos(a)
    stack(m,[[p(t,b,j) for b,j in ((-w/2,1),(w/2,1),(w/2,-1),(-w/2,-1))] for t in (r,R)])
def pane(x,y,z,w,h,roundtop=False,door=False):
    global part
    box('Oak' if door else 'Glass',x,y+.055,z+h/2,w,.13,h)
    for s in (-1,1):
        box('Trim',x+s*(w/2+.065),y+.10,z+h/2,.15,.23,h+.03)
    if roundtop:
        arch('Glass',x,y+.05,z+h,.008,w/2,.13)
        arch('Trim',x,y+.105,z+h,w/2,w/2+.15,.23)
        box('Trim',x,y+.16,z+h+w/2+.05,.22,.27,.29)
    else:
        box('Trim',x,y+.115,z+h+.075,w+.43,.29,.15)
    box('Trim',x,y+.16,z-.045,w+.5,.36,.115)
    part='Joinery'
    box('Iron',x,y+.132,z+h/2,.058,.045,h)
    for a in (.37,.74,1):
        box('Iron',x,y+.135,z+h*a,w,.048,.048)
    if roundtop:
        for i in range(1,6): spoke('Iron',x,y+.13,z+h,i*pi/6,.01,w/2,.038,.045)
    if door:
        for s in (-1,1):
            for k in range(3):
                box('Oak',x+s*w*.25,y+.144,z+h*(k+.5)/3,w*.39,.068,h*.265)
            box('Brass',x+s*.135,y+.218,z+1.12,.045,.086,.37)
    part='Hall'

# Rusticated wings, deep central entrance and two stepped mansards.
box('Block',0,-1.2,6.12,31.8,15.4,12.76,True)
for x in (-12.7,12.7):
    box('Block',x,-.73,6.43,6.42,16.37,13.36,True)
    hip(x,-.73,13.16,6.92,16.77,2.38,.69)
    for z,h,b in ((.42,1.04,.22),(4.5,.25,.23),(10.02,.34,.3),(12.66,.25,.31),(13,.24,.52)):
        box('Trim',x,-.73,z,6.44+b,16.42+b,h)
    for k in (-1,1):
        crown('Trim',x+k*2.7,7.15,[(13,.25),(13.66,.25),(13.75,.14),(13.94,.26),(14.16,.065)],8)
hip(0,-1.2,12.43,20.05,15.75,2,.73)
for z,h,d in ((.38,.98,.12),(4.48,.24,.28),(4.81,.12,.19),(9.96,.28,.2),(12.1,.18,.28),(12.38,.24,.52)):
    box('Trim',0,-1.2,z,19.03,15.44+d,h)
for i in range(-5,6):
    x=i*2.54
    y=7.455 if abs(i)>=4 else 6.5
    entry=i==0
    pane(x,y,.76 if entry else .86,1.8 if entry else 1.31,2.43,True,entry)
    pane(x,y,5.31,1.53,3.04,entry)
    if not entry:
        for mat,inner,outer,depth in [('Glass',.005,.59,.14),('Trim',.59,.78,.28)]:
            start=len(groups[part][mat])
            arch(mat,x,y+.11,9.33,inner,outer,depth,0,2*pi,16)
            for f in groups[part][mat][start:]:
                f[:]=[(a,b,9.33+(h-9.33)*.65) for a,b,h in f]
    for j in (-1,0,1):
        pane(x+.685*j,y,10.53,.47,1.04,True)
    crown('Trim',x+1.15,y,[(12.38,.21),(12.98,.16),(13.14,.085),(13.32,.19),(13.61,.032)],8)
    if abs(i)<=1:
        box('Trim',x,7.12,4.59,2.55,1.32,.27)
    if abs(i)>=4:
        box('Trim',x,y+.43,5.14,2.13,.97,.18)
        for t in range(-5,6):
            box('Iron',x+t*.19,y+.86,5.59,.04,.05,.79)
        box('Iron',x,y+.86,6.01,2.03,.08,.08)
for x in (-3.81,-1.27,1.27,3.81):
    for z,r in ((.73,.34),(4.11,.34),(4.32,.41)):
        box('Trim',x,7.19,z,2*r,2*r,.27)
    crown('Trim',x,7.19,[(.85,.32),(1,.31),(1.13,.255),(3.86,.215),(4.02,.32)],12)
    collision['Hall'].append([x,7.19,2.55,.55,.55,3.8,0])
for i in range(-6,6):
    x=(i+.5)*2.54
    y=7.53 if abs(i+.5)>=3.5 else 6.62
    box('Trim',x,y,7.3,.39,.39,4.96)
    for z in (5,9.52): box('Trim',x,y,z,.63,.54,.27)
box('Trim',0,6.885,.35,10.36,.88,.7,True)
# Lowest tread projects furthest.
for i in range(7):
    width=11.6-i*.21
    y=9.6-i*.35
    box('Trim',0,y,.05*(i+1),width,.35,.1*(i+1),True)
for x in (-5.77,5.77):
    box('Block',x,8.24,.5,.49,2.93,1,True)
    box('Trim',x,8.24,1.05,.59,3.02,.13)
for x in (-3.75,3.75):
    box('Trim',x,7.68,5.15,.42,.42,.96)
for j in range(-17,18):
    crown('Trim',j*.204,7.68,[(4.72,.085),(4.87,.05),(5.09,.088),(5.24,.045),(5.48,.07)],6)
box('Trim',0,7.68,5.54,7.89,.3,.13)
for side in (1,2,3):
    angle=side*pi/2
    for i in range(-5,6) if side==2 else range(-2,3):
        y=8.91 if side==2 else 15.91
        x=i*2.55 if side==2 else i*3.1
        if side!=2: x+=-.73 if side==1 else .73
        for z,h in ((1.04,2.46),(5.44,3.08),(10.44,1.12)): pane(x,y,z,1.25,h)
angle=0
# Clock tower, four open belfry elevations, lantern and corner pinnacles.
origin=(0,3.12)
box('Block',0,0,17.29,5.37,5.37,10.5,True)
for z,w,h in ((14.1,5.95,.36),(14.5,5.64,.18),(19.55,5.94,.36),(19.91,5.66,.2),(22.58,5.82,.31),(22.86,6.15,.19)):
    box('Trim',0,0,z,w,w,h)
for side in range(4):
    angle=side*pi/2
    for x in (-2.32,2.32):
        box('Trim',x,2.72,18.42,.5,.37,7.87)
        box('Trim',x,2.78,19.15,.75,.49,.33)
        crown('Trim',x,2.41,[(22.91,.35),(23.43,.34),(23.64,.19),(23.88,.28),(24.4,.035)],8)
    for x in (-.98,0,.98): pane(x,2.69,15.17,.65,2.87,True)
    arch('Dial',0,2.74,21.21,.002,.965,.13,0,2*pi,36)
    arch('Iron',0,2.78,21.21,.91,1.018,.14,0,2*pi,36)
    for i in range(12):
        spoke('Iron',0,2.83,21.21,i*pi/6,.705,.865,.068,.035)
    for a,l in ((pi*.82,.51),(pi*.19,.73)):
        spoke('Iron',0,2.88,21.21,a,-.12,l,.083,.05)
angle=0
box('Block',0,0,26.24,3.73,3.73,6.6,True)
for i in range(4):
    angle=i*pi/2
    pane(0,1.87,23.36,.74,1.01)
    pane(0,1.87,25,1.14,2.9,True)
    for x in (-1.6,1.6):
        crown('Trim',x,1.88,[(22.86,.34),(23.46,.34),(23.58,.22),(26.26,.22),(26.41,.4),(26.63,.43),(26.75,.28),(28.92,.17)],8)
    box('Trim',0,1.9,24.71,2.42,.34,.15)
angle=0
crown('Trim',0,0,[(28.96,2.51),(29.15,2.66),(29.33,2.29),(30.29,2.14),(30.44,2.26)],8)
for i in range(8):
    angle=(i+.5)*pi/4
    box('Iron',0,2.046,29.82,.67,.19,.86)
crown('Patina',0,0,[(30.43,2.16),(30.98,2.03),(31.62,1.64),(32.14,.99),(32.25,1.12),(32.72,.94),(33.13,.37),(33.78,.16)],16)
crown('Brass',0,0,[(33.71,.14),(33.93,.19),(34.08,.068),(34.65,.026)],8)
# Grounded paving, staggered joints and a border leading to the steps.
part='Aliados'
angle=0
origin=(0,0)
part='Apron'
box('Setts',0,11.01,-.029,14,2.42,.1,True)
for s in (-1,1): box('Trim',s*6.86,11.01,.018,.21,2.42,.014)
part='Aliados'
origin=(0,0)
angle=-atan2(6,41)
length=hypot(6,41)
for i in range(28):
    a,b=length*i/28,length*(i+1)/28
    w=7.65-.035*i
    box('Setts',0,(a+b)/2,-.035,w,b-a,.11,True)
    for s in (-1,1):
        box('Trim',s*(w*.5-.225),(a+b)/2,.016,.39,b-a-.013,.025)
        box('Iron',s*(w*.5-.515),(a+b)/2,.015,.066,b-a-.008,.021)
    if i%4==0: box('Trim',0,a+.14,.016,w-1.11,.26,.025)
# Editable material study. The engine binds the production instances in porto09.py.
def finish(key):
    existing=bpy.data.materials.get(key)
    if existing:return existing
    mat=bpy.data.materials.new(key)
    mat.use_nodes=True
    tree=mat.node_tree
    shader=tree.nodes.get('Principled BSDF')
    source={'Block':'stone','Trim':'stone','Iron':'lamp','Glass':'glass','Setts':'sidewalk',
            'Roof':'gate','Dial':'ivory','Oak':'wood','Brass':'steel','Patina':'steel'}[key]
    directory=folder.parents[2]/'Shared/Materials/Dock07'/source
    if key=='Oak':directory=folder.parents[2]/'Environments/Pharmacy/surfaces/maps'
    for row,suffix in enumerate(('basecolor','normal','orm')):
        tex=tree.nodes.new('ShaderNodeTexImage')
        tex.location=(-900,420-row*370)
        tex.image=bpy.data.images.load(str(directory/f'{source}_{suffix}.png'),check_existing=True)
        if row:tex.image.colorspace_settings.name='Non-Color'
        if row==0:tree.links.new(tex.outputs[0],shader.inputs['Base Color'])
        elif row==1:
            normal=tree.nodes.new('ShaderNodeNormalMap')
            normal.location=(-470,0)
            tree.links.new(tex.outputs[0],normal.inputs['Color'])
            tree.links.new(normal.outputs[0],shader.inputs['Normal'])
        else:
            split=tree.nodes.new('ShaderNodeSeparateColor')
            split.location=(-470,-300)
            tree.links.new(tex.outputs[0],split.inputs[0])
            tree.links.new(split.outputs[1],shader.inputs['Roughness'])
            tree.links.new(split.outputs[2],shader.inputs['Metallic'])
    return mat

# Export reversed winding for Unreal Geometry Script.
result={}
for key,slots in groups.items():
    result[key]={}
    for material,faces in slots.items():
        name=key+'_'+material
        mesh=bpy.data.meshes.new(name)
        vertices=[]
        indices=[]
        for f in faces:
            indices.append(list(range(len(vertices),len(vertices)+len(f))))
            vertices.extend(f)
        mesh.from_pydata(vertices,[],indices)
        assert not mesh.validate(),name
        obj=bpy.data.objects.new(name,mesh)
        obj.data.materials.append(finish(material))
        if key=='Aliados':
            obj.location=(6.68,12.24,0)
            obj.rotation_euler.z=-atan2(6.793,33.315)
        bpy.context.collection.objects.link(obj)
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00004)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        uv=mesh.uv_layers.new(name='Metric')
        output=[]
        for f in mesh.polygons:
            n=f.normal
            t=Vector((-n.y,n.x,0)).normalized() if abs(n.z)<.999 else Vector((1,0,0))
            b=n.cross(t)
            assert f.area>1e-8,name
            for j in reversed(f.loop_indices):
                v=mesh.vertices[mesh.loops[j].vertex_index].co
                scale={'Block':.8,'Setts':2,'Trim':.8,'Glass':1.6}.get(material,1)
                uv.data[j].uv=(v.dot(t)/scale,v.dot(b)/scale)
                output.append([round(c*100,4) for c in v]+[round(uv.data[j].uv.x,5),round(-uv.data[j].uv.y,5)])
        result[key][material]=output
        print(name,len(output)//3)
with gzip.GzipFile(str(folder/'geometry.json.gz'),'wb',mtime=0) as f:
    f.write(json.dumps(dict(groups=result,boxes=collision),separators=(',',':')).encode())
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Porto09.blend'),compress=True,relative_remap=True)


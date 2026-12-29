"""Blender background authoring script. Local dimensions in metres."""
import bpy, math, random
from math import sin, cos, pi, tau
from pathlib import Path
from mathutils import Vector

root = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
rng = random.Random(2507)
G,D,P,M,I,R,W,L = range(8)
names = 'Granite GraniteDark Paving Mortar Iron Red White Glass'.split()
materials = []
for name,base,tint in zip(names,['stone','stone','stone','wall','lamp','gate','wall','glass'],
    [(.68,.65,.6),(.27,.29,.28),(.83,.82,.78),(.18,.17,.16),(.23,.23,.23),(.72,.035,.016),(.98,.96,.91),(.74,.87,1)]):
    mat = bpy.data.materials.new(name)
    materials.append(mat)
    mat.diffuse_color = (*tint,1)
    mat.use_nodes = True
    nodes,link = mat.node_tree.nodes,mat.node_tree.links.new
    shader = nodes['Principled BSDF']
    def tex(channel,y):
        node=nodes.new('ShaderNodeTexImage')
        path=root.parents[2]/'Shared'/'Materials'/'Dock07'/base/f'{base}_{channel}.png'
        node.image=bpy.data.images.load(str(path),check_existing=True)
        if channel!='basecolor': node.image.colorspace_settings.name='Non-Color'
        node.location=(-900,y)
        return node.outputs[0]
    mix=nodes.new('ShaderNodeMixRGB')
    mix.location=(-400,350)
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=1
    mix.inputs[2].default_value=(*tint,1)
    link(tex('basecolor',350),mix.inputs[1])
    link(mix.outputs[0],shader.inputs['Base Color'])
    normal=nodes.new('ShaderNodeNormalMap')
    normal.location=(-400,-300)
    link(tex('normal',-300),normal.inputs['Color'])
    link(normal.outputs[0],shader.inputs['Normal'])
    split=nodes.new('ShaderNodeSeparateColor')
    split.location=(-400,0)
    link(tex('orm',0),split.inputs[0])
    link(split.outputs[1],shader.inputs['Roughness'])
    link(split.outputs[2],shader.inputs['Metallic'])

verts,faces,slots,hulls=[],[],[],[]
def part(m,v,f):
    if m is None:
        hulls.append((v,f))
        return
    offset=len(verts)
    verts.extend(v)
    faces.extend(tuple(offset+i for i in face) for face in f)
    slots.extend([m]*len(f))
def loft(m,rings):
    n=len(rings[0])
    f=[tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))]
    for j in range(len(rings)-1):
        for i in range(n):
            a,b=j*n+i,j*n+(i+1)%n
            f.append((a,b,b+n,a+n))
    part(m,sum(rings,[]),f)
def slab(m,xy,z,h):
    loft(m,[[(x,y,k) for x,y in xy] for k in (z,h)])
def box(m,x,y,z,a,b,c,bevel=0):
    def layer(k,d):
        return [(x+u*(a/2-d),y+v*(b/2-d),k) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    layers=[layer(z-c/2,0),layer(z+c/2-bevel,0)]
    if bevel: layers.append(layer(z+c/2,bevel))
    loft(m,layers)
def rod(m,a,b,r,n=8):
    axis=(Vector(b)-Vector(a)).normalized()
    u=axis.orthogonal().normalized()
    v=axis.cross(u)
    loft(m,[[tuple(Vector(p)+r*(cos(i*tau/n)*u+sin(i*tau/n)*v)) for i in range(n)] for p in (a,b)])
X=52.5
def ring(r,z,n=32,x=X,y=0):
    return [(x+r*cos((i+.5)*tau/n),y+r*sin((i+.5)*tau/n),z) for i in range(n)]
def turn(m,profile,n=32,x=X,y=0):
    loft(m,[ring(r,z,n,x,y) for z,r in profile])

# The shore ramp shares the threshold at x=0. Shear the local courses
# together to keep steps out of the walking surface and the collision.
box(None,-11,0,-1.9,22,6.5,3.8)
box(M,-11,0,-1.915,22,6.5,3.77)
for j in range(10):
    count=16+j%2
    step=22/count
    for k in range(count):
        box(P if rng.random()<.83 else G,-22+(k+.5)*step,(j-4.5)*.65,-.022,step-.01,.64,.044)
for j in range(5):
    start=-22+j*.96
    count=16-j
    step=-start/count
    box(M,start/2,2.7,.19+j*.38,-start,1.04,.38)
    box(None,start/2,2.7,.19+j*.38,-start,1.1,.38)
    for i in range(count):
        box(G if j else D,start+(i+.5)*step,2.7,.19+j*.38,step-.013,1.11,.368,.014)
for k in range(11):
    box(G,(k-10.5)*1.56,2.7,1.985,1.546,1.18,.19,.021)
box(None,-8.58,2.7,1.99,17.16,1.18,.18)
for z,r in [(.48,.019),(1.02,.031)]:
    rod(I,(-19,-3.1,z),(.08,-3.1,z),r)
box(None,-9.5,-3.1,.52,19,.09,1.04)
for i in range(8):
    x=-19+i*19/8
    box(I,x,-3.1,.027,.17,.16,.054,.01)
    turn(I,[(.05,.055),(.15,.047),(.18,.032),(.98,.026),(1,.043),(1.05,.042),(1.072,.022)],8,x,-3.1)
for side in [-1,1]:
    for j in range(5):
        for k in range(14):
            box(D if j>2 else G,(k-13.5)*22/14,side*3.25,-.28-.5*j,22/14-.015,.084,.485)
def grade(points):
    return [(x,y,z+min(0,x)*.89/22) for x,y,z in points]
verts=grade(verts)
hulls=[(grade(v),f) for v,f in hulls]

# The flared apron follows the tangent of the rounded head.
edge=[(0,-3.25),(44,-3.25)]+[(X+5.5*cos(i*pi/32),5.5*sin(i*pi/32)) for i in range(-16,17)]+[(44,3.25),(0,3.25)]
slab(M,edge,-5,-.029)
box(None,22,0,-2.5,44,6.5,5)
slab(None,edge[1:-1],-5,0)
# Clip paving courses to the changing apron width.
def clip(poly,k,bound,sign):
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        t=(a[k]-bound)*sign>=0
        if t: out.append(a)
        if t!=((b[k]-bound)*sign>=0):
            q=(bound-a[k])/(b[k]-a[k])
            out.append(tuple(a[j]+q*(b[j]-a[j]) for j in range(2)))
    return out
for j in range(-8,8):
    strip=clip(clip(edge,1,j*.7+.005,1),1,(j+1)*.7-.005,-1)
    x=-rng.random()
    while x<58:
        end=x+rng.uniform(1,1.65)
        tile=clip(clip(strip,0,x+.006,1),0,end-.006,-1)
        if len(tile)>=3:
            slab(P if rng.random()<.83 else G,tile,-.035,0)
        x=end
# Seaward coursing, including the wet strip and the arc.
for a,b in zip(edge,edge[1:]):
    p,q=Vector(a),Vector(b)
    d=q-p
    n=Vector((d.y,-d.x)).normalized()
    count=max(1,round(d.length/1.64))
    for j in range(6):
        for k in range(count):
            u,v=p+d*k/count,p+d*(k+1)/count
            t=n*rng.uniform(.025,.055)
            # Only the face and upper lip of these stones are exposed.
            low=-3.1+j*.51
            high=low+.496
            a1,b1=u+t,v+t
            a1.x=min(58,a1.x)
            b1.x=min(58,b1.x)
            part(D if j<3 else G,[(*a1,low),(*b1,low),(*b1,high),(*a1,high),(*u,high),(*v,high)],
                [(0,1,2,3),(3,2,5,4)])
# Right wall and heavy weathered coping.
box(M,22,2.7,.94,44,1.04,1.91)
box(None,22,2.7,.86,44,1.1,1.72)
for j in range(5):
    x=0
    while x<43.99:
        end=min(44,x+rng.uniform(1.05,1.85))
        if 44-end<.38: end=44
        box(G if j else D,(x+end)/2,2.7,.19+j*.38,end-x-.013,1.1+rng.uniform(0,.026),.368,.014)
        x=end
for k in range(28):
    box(G,(k+.5)*44/28,2.7,1.985,44/28-.014,1.18,.19,.021)
box(None,22,2.7,1.9,44,1.18,.36)
# Forged rail with shoes and collars, curved around the head.
path=[(.08,-3.1),(44,-3.1)]+[(X+5.34*cos(i*pi/16),5.34*sin(i*pi/16)) for i in range(-8,9)]+[(44,3.1)]
for a,b in zip(path,path[1:]):
    p,q=Vector(a),Vector(b)
    d=q-p
    n=Vector((d.y,-d.x)).normalized()*.045
    slab(None,[p-n,p+n,q+n,q-n],0,1.04)
    for z,r in [(.48,.019),(1.02,.031)]: rod(I,(*p,z),(*q,z),r)
    count=max(1,round(d.length/2.5))
    for i in range(count):
        x,y=p+d*i/count
        box(I,x,y,.027,.17,.16,.054,.01)
        turn(I,[(.05,.055),(.15,.047),(.18,.032),(.98,.026),(1,.043),(1.05,.042),(1.072,.022)],8,x,y)
# Irregular interlocking breakwater stones, below pedestrian level.
for side in [-1,1]:
    for j in range(49):
        x=1.5+j*.87
        y=side*rng.uniform(3.42,4.52)
        radius=rng.uniform(.72,1.24)
        z=rng.uniform(-2.28,-1.13)
        layer=[]
        for scale,k in [(.74,-3.7),(1,z-.5),(.68,z)]:
            layer.append([(max(.01,x+scale*radius*cos(i*tau/6)+rng.uniform(-.16,.16)),
                y+scale*radius*sin(i*tau/6)+rng.uniform(-.13,.13),k+rng.uniform(-.14,.14)) for i in range(6)])
        loft(D if j%5 else G,layer)

# Tapered stone tower. Courses break bond on alternating rows.
turn(None,[(0,2.2),(8.48,1.7)],16)
turn(D,[(0,2.2),(.26,2.2),(.33,2.13),(.65,2.13),(.75,2.04)],24)
turn(M,[(.7,1.99),(8.5,1.59)],32)
for j in range(21):
    z=.748+.365*j
    for i in range(16):
        a=(i+.5*(j%2))*tau/16
        b=a+tau/16
        layers=[]
        offset=rng.uniform(-.005,.009)
        for k,t in [(0,-.009),(.012,0),(.341,0),(.353,-.012)]:
            r=2.054-(z+k-.748)*.052+offset+t
            layers.append([(X+s*cos(angle),s*sin(angle),z+k) for angle,s in
                [(a+.003,r),(b-.003,r),(b-.003,r-.15),(a+.003,r-.15)]])
        loft(G,layers)
turn(G,[(8.39,1.69),(8.49,1.77),(8.56,1.77),(8.61,1.72),(8.78,1.95),(8.94,2.18),(9,2.22),(9.19,2.22)],32)
turn(D,[(9.185,2.24),(9.24,2.24),(9.28,2.19)],32)
turn(None,[(8.4,1.72),(9,2.24),(9.28,2.24)],20)
# White masonry porch with a shallow barrel vault.
front=X-3.46
box(W,front+1,0,1.48,2,2.04,2.96)
box(None,front+1,0,1.49,2,2.04,2.98)
def vault(m,x,depth,width,height):
    line=[(width*cos(i*pi/20),2.94+height*sin(i*pi/20)) for i in range(21)]
    loft(m,[[(k,y,z) for y,z in line] for k in (x,x+depth)])
vault(W,front-.038,2.16,1.065,.51)
vault(None,front,2,1.02,.5)
for j in range(3):
    for m in [G,None]:
        box(m,front-.53+j*.17,0,.085*(j+1),1.18-.34*j,1.86-j*.14,.17*(j+1),.012 if m!=None else 0)
for side in [-1,1]:
    box(D,front+.95,side*1.022,.177,2.01,.066,.354)
    box(G,front-.046,side*.608,1.61,.12,.17,2.23)
    box(R,front-.095,side*.486,1.61,.085,.081,2.2)
box(G,front-.043,0,2.802,.146,1.41,.2,.018)
box(I,front-.035,0,1.61,.08,1.08,2.24)
for i in range(10):
    box(R,front-.083,(i-4.5)*.09,1.61,.042,.087,2.12)
for k in [.573,2.645]:
    box(R,front-.099,0,k,.077,1.04,.079)
for k in [.89,2.32]:
    box(I,front-.126,-.345,k,.049,.33,.054)
    rod(I,(front-.147,-.501,k-.079),(front-.147,-.501,k+.079),.031)
box(I,front-.12,.33,1.53,.042,.073,.27)
rod(I,(front-.14,.33,1.59),(front-.21,.33,1.59),.022)
rod(I,(front-.21,.33,1.59),(front-.21,.172,1.59),.022)
for z in [4.6,7.13]:
    x=X-(2.054-(z-.748)*.052)
    box(G,x-.015,0,z,.215,.82,1.44,.012)
    box(D,x-.116,0,z,.046,.59,1.17)
    box(L,x-.14,0,z,.026,.44,1.035)
    for y in [-.244,.244]:
        box(R,x-.164,y,z,.064,.06,1.14)
    for k in [-.535,-.18,.18,.535]:
        box(R,x-.164,0,z+k,.059,.47,.045)
    box(G,x-.085,0,z-.68,.385,.93,.125,.014)

# Cast iron gallery and optical housing.
for j in range(24):
    a,b=j*tau/24,(j+1)*tau/24
    x,y=X+2.106*cos(a),2.106*sin(a)
    rod(I,(x,y,9.26),(x,y,10.31),.027)
    for k in [9.44,9.79,10.28]:
        rod(I,(x,y,k),(X+2.106*cos(b),2.106*sin(b),k),.029 if k>10 else .018)
turn(R,[(9.26,1.25),(9.39,1.25),(9.45,1.17),(10.16,1.17),(10.21,1.24),(10.3,1.24)],24)
turn(L,[(10.29,1.13),(11.69,1.13)],12)
for i in range(12):
    a=(i+.5)*tau/12
    x,y=X+1.128*cos(a),1.128*sin(a)
    rod(R,(x,y,10.27),(x,y,11.73),.051)
    for k in [10.78,11.23]:
        rod(I,(x,y,k),(X+1.128*cos(a+tau/12),1.128*sin(a+tau/12),k),.017)
turn(R,[(11.65,1.21),(11.74,1.21),(11.81,1.36),(11.89,1.36),(11.94,1.24)]+
    [(11.94+.87*sin(i*pi/20),1.24*cos(i*pi/20)) for i in range(1,10)]+[(12.84,.18),(12.98,.16)],32)
turn(None,[(9.28,1.25),(11.86,1.32),(12.85,.19)],16)
turn(R,[(13.13+.215*sin(i*pi/12),.217*cos(i*pi/12)) for i in range(-5,6)],16)
rod(I,(X,0,13.32),(X,0,14.54),.027)
for z,w in [(13.76,.4),(14.16,.28)]:
    rod(I,(X,-w,z),(X,w,z),.017)
    rod(I,(X-w,0,z),(X+w,0,z),.017)
def make(name,v,f):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(x,-y,z) for x,y,z in v],[],[tuple(reversed(p)) for p in f])
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    return obj
name='SM_Felgueiras'
model=make(name,verts,faces)
mesh=model.data
for mat in materials: mesh.materials.append(mat)
uv=mesh.uv_layers.new(name='Surface')
for poly,slot in zip(mesh.polygons,slots):
    poly.material_index=slot
    axis=max(range(3),key=lambda j:abs(poly.normal[j]))
    for idx in poly.loop_indices:
        x,y,z=mesh.vertices[mesh.loops[idx].vertex_index].co
        u,v=[(y,z),(x,z),(x,y)][axis]
        uv.data[idx].uv=(u*.5,v*.5)
assert not mesh.validate()
for i,(v,f) in enumerate(hulls):
    ob=make(f'UCX_{name}_{i:02}',v,f)
    ob.display_type='WIRE'
    ob.hide_render=True
bpy.context.view_layer.objects.active=model
bpy.context.view_layer.update()
print('Mesh',tuple(model.dimensions),'triangles',sum(len(p.vertices)-2 for p in mesh.polygons),'hulls',len(hulls))

bpy.ops.wm.save_as_mainfile(filepath=str(root/'Felgueiras.blend'),compress=True)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Felgueiras.blend'),compress=True)
bpy.ops.export_scene.fbx(filepath=str(root/(name+'.fbx')),axis_forward='-Y',axis_up='Z',
    apply_unit_scale=True,bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP',use_triangles=True)


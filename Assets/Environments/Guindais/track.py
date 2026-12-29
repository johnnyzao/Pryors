"""Guindais infrastructure. Local metres, X uphill, Y to the stairway."""
from pathlib import Path
from math import cos, sin, pi
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
verts,faces,slots=[],[],[]
names=['Granite','Frame','Steel','Floor','White','Light','Rubber']


def beam(mat,a,b,width,height):
    start,end=Vector(a),Vector(b)
    axis=(end-start).normalized()
    right=Vector((-axis.y,axis.x,0))
    if right.length<.0001: right=Vector((0,1,0))
    right.normalize()
    up=axis.cross(right)
    i=len(verts)
    for p in (start,end):
        for u,v in ((-1,-1),(1,-1),(1,1),(-1,1)):
            x,y,z=p+right*(width*u/2)+up*(height*v/2)
            verts.append((x,-y,z))
    for f in ((0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):
        faces.append(tuple(i+j for j in f))
        slots.append(names.index(mat))


def block(m,x,y,z,l,w,h):
    beam(m,(x-l/2,y,z),(x+l/2,y,z),w,h)


def offset(x,lane):
    t=max(0,min(1,(min(x,24-x)-6)/3.36))
    return lane*t*t*(3-2*t)


def rail(x,lane,y,z):
    return (x,offset(x,lane)+y,.25*x-1.25+z)


for lane in (2.6,-.85):
    for i in range(-10,106):
        x=i*.25
        if lane<0 and (x<6 or x>=18): continue
        for sign in (-1,1):
            for m,y,z,w,h in [('Steel',.7,-.032,.085,.064),('Frame',.7,-.115,.052,.11),
                              ('Frame',.7,-.18,.16,.03),('Frame',.96,-.41,.2,.3)]:
                beam(m,rail(x,lane,y*sign,z),rail(x+.25,lane,y*sign,z),w,h)
        beam('Rubber',rail(x,lane,0,-.12),rail(x+.25,lane,0,-.12),.038,.038)
        if i%2==0:
            beam('Frame',rail(x,lane,-1.13,-.25),rail(x,lane,1.13,-.25),.15,.095)
            for s in (-1,1):
                block('Steel',*rail(x,lane,.8*s,-.17),.09,.08,.08)
        if i%10==0:
            for s in (-1,1):
                u,v,w=rail(x,lane,.93*s,-.54)
                block('Granite',u,v,w-.55,.36,.33,1.12)
                block('Frame',u,v,w,.44,.44,.075)

# Maintenance steps along the west edge, outside the running gear.
for i in range(80):
    x=i*.3
    block('Floor',x,-1.96,.25*x-1.39,.31,.72,.12)
    if i%4==0:
        block('Frame',x,-2.27,.25*x-.85,.048,.048,1.06)
for h in (-.32,-.79):
    beam('Frame',(0,-2.27,h),(23.9,-2.27,5.975+h),.05,.05)

for x,z,n,drop in [(0,0,8,1.19),(24,6,6,1.22)]:
    # Front edge clears the sliding platform leaves by 3 cm.
    block('Granite',x,2.84,z-1.34,2,2.58,2.5)
    block('Floor',x,2.84,z-.06,2,2.58,.12)
    block('Steel',x,1.54,z-.025,1.6,.18,.05)
    for s in (-1,1):
        block('Frame',x+s*.91,1.61,z+1.24,.15,.13,2.48)
        block('White',x+s*1.73,1.63,z+1.22,1.47,.1,2.44)
        block('Granite',x+s*1.73,1.63,z-.97,1.47,.12,1.94)
        block('Frame',x+s*1.73,1.55,z+1.12,1.47,.055,.065)
    block('Frame',x,1.62,z+2.36,2,.19,.22)
    block('Light',x,1.73,z+2.37,1.38,.04,.055)
    block('White',x,2.81,z+2.64,4.98,2.64,.17)
    block('White',x,4.08,z+2.37,2.36,.07,.45)
    block('Frame',x,4.1,z+2.64,5,.075,.19)
    for a,b in [(-.94,1.81),(-.94,4.05),(.94,4.05)]:
        block('Frame',x+a,b,z+1.29,.087,.087,2.58)
    for h in (.48,1.03):
        block('Frame',x,4.05,z+h,1.92,.055,.055)
        block('Frame',x-.94,2.9,z+h,.055,2.33,.055)
    for i in range(n):
        xx=x+1+.32*(i+.5)
        top=z-drop*(i+1)/n
        block('Granite',xx,3.33,top-1.23,.32,1.58,2.46)
        block('Steel',xx+.137,3.33,top-.012,.045,1.57,.024)
        if i%2==0:
            for y in (2.59,4.06):
                block('Frame',xx,y,top+.51,.05,.05,1.02)
    for y in (2.59,4.06):
        beam('Frame',(x+1,y,z+1),(x+1+n*.32,y,z+1-drop),.055,.055)
    block('Frame',x+.96,2.07,z+.5,.06,.92,1)

# Dressed stone portal around the upper stop.
for x in (22.15,26.57):
    for s in (-1,1):
        block('Granite',x,1.78*s,6,.45,.28,4.85)
    for i in range(21):
        a,b=i*pi/21,(i+1)*pi/21
        beam('Granite',(x,1.78*cos(a),8.4+1.78*sin(a)),
             (x,1.78*cos(b),8.4+1.78*sin(b)),.45,.27)
for i in range(24):
    a=(i+.5)*pi/24
    # Longitudinal stone ribs leave the station face open for passengers.
    block('Granite',24.36,1.93*cos(a),8.4+1.93*sin(a),4.45,.265,.255)

mesh=bpy.data.meshes.new('SM_GuindaisLine')
mesh.from_pydata(verts,[],faces)
obj=bpy.data.objects.new(mesh.name,mesh)
bpy.context.collection.objects.link(obj)
for name in names:
    mesh.materials.append(bpy.data.materials.new(name))
for f,slot in zip(mesh.polygons,slots): f.material_index=slot
mesh.update()
uv=mesh.uv_layers.new(name='Surface')
for f in mesh.polygons:
    axis=max(range(3),key=lambda j:abs(f.normal[j]))
    for j in f.loop_indices:
        p=mesh.vertices[mesh.loops[j].vertex_index].co
        uv.data[j].uv=(p[(axis+1)%3],p[(axis+2)%3])
assert all(-3<=x<=27 and -2.35<=-y<=4.151 for x,y,z in verts)
for x,z in [(0,0),(24,6)]:
    bpy.ops.object.text_add(location=(x,-4.12,z+2.37),rotation=(pi/2,0,0))
    sign=bpy.context.object
    sign.data.body='Guindais'
    sign.data.align_x='CENTER'
    sign.data.align_y='CENTER'
    sign.data.size=.37
    sign.data.extrude=.005
    sign.data.resolution_u=3
    sign.data.materials.append(mesh.materials[1])
    bpy.ops.object.convert(target='MESH')
    glyphs=bpy.context.object
    glyphs.select_set(True)
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.join()
    obj.select_set(False)
obj.select_set(True)
bpy.context.view_layer.objects.active=obj
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'GuindaisLine.blend'))
bpy.ops.export_scene.fbx(filepath=str(HERE/'SM_GuindaisLine.fbx'),use_selection=True,
    axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',use_triangles=True,bake_anim=False,path_mode='STRIP')
print('GUINDAIS LINE',len(faces)*2,'triangles',list(obj.dimensions))

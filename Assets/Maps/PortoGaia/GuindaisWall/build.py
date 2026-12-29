"""Blender 4.5. Local metres, +X uphill, +Y towards the stairs in Unreal."""
from pathlib import Path
from mathutils import Vector
import bpy
import bmesh
import random

HERE = Path(__file__).resolve().parent
STONE = HERE.parents[2] / 'Shared/Materials/Dock07/stone'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
rng = random.Random(1601)
vertices, faces, slots = [], [], []


def loft(x, y, rings, cap=False):
    start = len(vertices)
    for k, (z, w, d, bevel) in enumerate(rings):
        a, b, r = w/2, d/2, bevel
        outline = [(-a+r,-b),(a-r,-b),(a,-b+r),(a,b-r),
                   (a-r,b),(-a+r,b),(-a,b-r),(-a,-b+r)]
        vertices.extend((x+u, -y-v, z) for u, v in outline)
        if k:
            for i in range(8):
                p = start+8*(k-1)+i
                q = start+8*(k-1)+(i+1)%8
                faces.append((p,q,q+8,p+8))
    faces.extend([tuple(range(start,start+8)),tuple(range(len(vertices)-8,len(vertices)))])
    slots.extend([int(cap)]*(len(faces)-len(slots)))


def course(x, y, width, depth, bottom, top, trim=False):
    r = .018 if trim else .031
    loft(x, y, [(bottom,width,depth,r),(top-r,width,depth,r),
                (top,width-r*1.35,depth-r*1.35,r*.5)], trim)


def tooth(x, y, z, side=False):
    w, d = rng.uniform(.465,.49), .46
    h = rng.uniform(.87,.916)
    if side:
        w, d = d, w
    course(x,y,w,d,z-.012,z+.43,True)
    tip = (.41,.05) if side else (.05,.41)
    loft(x,y,[(z+.427,w-.018,d-.018,.023),(z+.505,w-.025,d-.025,.024),
              (z+h,*tip,.012)],True)


# Square lower tower, five merlons across the river end. Open crown.
for x,z in [(-11,9.24),(11,11.22)]:
    course(x,0,3.88,3.88,-1.2,z)
    for sign in (-1,1):
        course(x,sign*1.695,3.88,.49,z-.05,z+.53)
        course(x+sign*1.695,0,.49,2.9,z-.05,z+.53)
        for i in range(-2,3):
            tooth(x+sign*1.695,i*.845,z+.53,True)
        for i in range(-1,2):
            tooth(x+i*.845,sign*1.695,z+.53)

# The walk rises by eleven shallow steps behind the outer parapet.
for i in range(12):
    x, z = -8.305+i*1.51, 6.27+.18*i
    course(x,0,1.51,2.12,-1.2,z)
    course(x,.81,1.51,.5,z-.034,z+.54)
    for offset in (-.378,.378):
        tooth(x+offset,.81,z+.54)
    for j in range(2):
        course(x+(j-.5)*.753,-.25,.748,1.596,z-.034,z+.061,True)

mesh = bpy.data.meshes.new('SM_GuindaisWall')
mesh.from_pydata(vertices,[],faces)
assert not mesh.validate()
obj = bpy.data.objects.new(mesh.name,mesh)
bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
for name in ('Ashlar','Coping'):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    shader = nodes.get('Principled BSDF')
    for i,channel in enumerate(('basecolor','normal','orm')):
        n = nodes.new('ShaderNodeTexImage')
        n.location = (-800,380-i*400)
        n.image = bpy.data.images.load(str(STONE/f'stone_{channel}.png'),check_existing=True)
        if i:
            n.image.colorspace_settings.name = 'Non-Color'
        if i==0:
            link(n.outputs[0],shader.inputs['Base Color'])
        if i==1:
            m = nodes.new('ShaderNodeNormalMap')
            m.location = (-460,0)
            link(n.outputs[0],m.inputs['Color'])
            link(m.outputs[0],shader.inputs['Normal'])
        if i==2:
            s = nodes.new('ShaderNodeSeparateColor')
            s.location = (-460,-410)
            link(n.outputs[0],s.inputs[0])
            link(s.outputs[1],shader.inputs['Roughness'])
            link(s.outputs[2],shader.inputs['Metallic'])
    mesh.materials.append(mat)
for p,k in zip(mesh.polygons,slots):
    p.material_index = k
bm = bmesh.new()
bm.from_mesh(mesh)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
assert all(e.is_manifold for e in bm.edges)
bm.to_mesh(mesh)
bm.free()
mesh.update()
uv = mesh.uv_layers.new(name='Metric80')
for p in mesh.polygons:
    assert p.area>1e-7
    n = p.normal
    t = Vector((0,0,1)).cross(n).normalized() if abs(n.z)<.86 else Vector((1,0,0))
    b = n.cross(t).normalized()
    t = b.cross(n)
    for j in p.loop_indices:
        v = mesh.vertices[mesh.loops[j].vertex_index].co
        uv.data[j].uv = (v.dot(t)/.8,v.dot(b)/.8)
assert all(abs(x)<13 and abs(y)<2 for x,y,z in vertices)
fbx = str(HERE/'SM_GuindaisWall.fbx')
bpy.ops.export_scene.fbx(filepath=fbx,use_selection=True,axis_forward='-Y',axis_up='Z',
                         mesh_smooth_type='FACE',use_triangles=True,bake_anim=False,path_mode='STRIP')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'GuindaisWall.blend'))
bpy.ops.wm.open_mainfile(filepath=str(HERE/'GuindaisWall.blend'))
assert len([i for i in bpy.data.images if i.packed_file])==3
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx,use_image_search=False)
obj = bpy.context.selected_objects[0]
assert len(obj.data.uv_layers)==1 and len(obj.data.materials)==2
print('PORTO16 FBX PASS',len(obj.data.polygons),list(obj.dimensions))

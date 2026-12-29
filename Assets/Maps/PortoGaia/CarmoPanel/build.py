"""Run in Blender 4.5 from the project root. All dimensions in metres."""
from pathlib import Path
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[2]
TILES = ASSETS / "Environments/Pharmacy/surfaces/maps"
STONE = ASSETS / "Shared/Materials/Dock07/stone"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0

# Convert the unique pigment to a mip-compatible texture. Ceramic relief uses a separate UV.
paint = bpy.data.images.load(str(HERE / 'Painting.png'))
paint.scale(2048, 1024)
paint.filepath_raw = str(HERE / 'T_Carmo_BC.png')
paint.file_format = 'PNG'
paint.save()
bpy.data.images.remove(paint)

def surface(name, base, maps, key):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    shader = nodes.get("Principled BSDF")
    for row, path in enumerate([base, maps/f'{key}_normal.png', maps/f'{key}_orm.png']):
        uv = nodes.new("ShaderNodeUVMap")
        uv.uv_map = "Metric" if row else "Paint"
        uv.location = (-1120, 360-row*380)
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(path))
        tex.location = (-890, 360-row*380)
        link(uv.outputs[0], tex.inputs[0])
        if row:
            tex.image.colorspace_settings.name = 'Non-Color'
        if row == 0:
            link(tex.outputs[0], shader.inputs['Base Color'])
        elif row == 1:
            normal = nodes.new('ShaderNodeNormalMap')
            normal.uv_map = 'Metric'
            normal.location = (-460, -30)
            link(tex.outputs[0], normal.inputs['Color'])
            link(normal.outputs[0], shader.inputs['Normal'])
        else:
            split = nodes.new('ShaderNodeSeparateColor')
            split.location = (-460, -390)
            link(tex.outputs[0], split.inputs[0])
            link(split.outputs[1], shader.inputs['Roughness'])
            link(split.outputs[2], shader.inputs['Metallic'])
    return mat

verts, faces, coords = [], [], []
def quad(points, uv):
    start = len(verts)
    verts.extend(points)
    faces.append(tuple(range(start, start+4)))
    coords.extend(uv)

# Looking toward Blender +Y, positive X is on the viewer's right.
quad([(-7.2,-.038,.24),(7.2,-.038,.24),(7.2,-.038,7.44),(-7.2,-.038,7.44)],
     [(0,0),(1,0),(1,1),(0,1)])
# Mitred granite surround. Drip edge, convex nose, fillet, quirk, inner chamfer and bed.
def ring(inset, depth):
    x = 7.44-inset
    return [Vector((s*x, -depth, 3.84+t*(3.84-inset))) for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))]
profile = [(0,0),(0,.084),(.009,.098),(.031,.12),(.059,.12),(.077,.105),
           (.079,.094),(.093,.084),(.161,.084),(.18,.071),(.196,.071),
           (.201,.082),(.216,.082),(.24,.054),(.24,.038)]
distance = 0
for a,b in zip(profile,profile[1:]):
    p,q = ring(*a), ring(*b)
    delta = (Vector(a)-Vector(b)).length
    for i in range(4):
        j = (i+1)%4
        u,v = (p[j]-p[i]).length/1.6,(q[j]-q[i]).length/1.6
        y,z = distance/.8,(distance+delta)/.8
        quad([p[i],p[j],q[j],q[i]],[(-u,y),(u,y),(v,z),(-v,z)])
    distance += delta

mesh = bpy.data.meshes.new("SM_CarmoPanel")
mesh.from_pydata(verts, [], faces)
mesh.update()
assert not mesh.validate()
obj = bpy.data.objects.new(mesh.name, mesh)
bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
mesh.materials.append(surface('CarmoCeramic', HERE/'T_Carmo_BC.png', TILES, 'azulejo'))
mesh.materials.append(surface('CarmoGranite', STONE/'stone_basecolor.png', STONE, 'stone'))
for poly in mesh.polygons:
    poly.material_index = int(poly.index > 0)
    assert poly.area > .0001
assert mesh.polygons[0].normal.y < -.999
for layer in ('Paint','Metric'):
    dst = mesh.uv_layers.new(name=layer)
    for i,(u,v) in enumerate(coords):
        dst.data[i].uv = (12*u,6*v) if i<4 and layer=='Metric' else (u,v)
mesh.uv_layers.active_index = 0
mesh.uv_layers[0].active_render = True
bpy.context.view_layer.update()
assert all(abs(a-b)<.00001 for a,b in zip(obj.dimensions,(14.88,.12,7.68)))
fbx = str(HERE/'SM_CarmoPanel.fbx')
bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, axis_forward='-Y', axis_up='Z',
                         mesh_smooth_type='FACE', use_triangles=True, bake_anim=False, path_mode='STRIP')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'CarmoPanel.blend'))
bpy.ops.wm.open_mainfile(filepath=str(HERE/'CarmoPanel.blend'))
assert len([i for i in bpy.data.images if i.packed_file])==6
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx, use_image_search=False)
mesh = bpy.context.selected_objects[0].data
assert len(mesh.uv_layers)==2 and len(mesh.polygons)==114
assert [m.name for m in mesh.materials]==['CarmoCeramic','CarmoGranite']
print('Carmo FBX OK:',len(mesh.polygons),'triangles', list(bpy.context.selected_objects[0].dimensions))

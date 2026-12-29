"""Build the Infante span in metres. Run in a factory-startup background Blender."""
from pathlib import Path
import bpy
import sys
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[1]
HALF = 148.13
LOW = '--low' in sys.argv
LOD = 2 if '--lod2' in sys.argv else 1 if '--lod1' in sys.argv else 0
NAME = 'InfanteLow' if LOW else 'Infante'
EXPORT = NAME + (f'_LOD{LOD}' if LOD else '')
STATIONS = [i*HALF/32 for i in range(-32,33)]
SLOTS = dict(Concrete=3.0, Road=3.0, Walk=2.0, Granite=.8, Iron=1.0, White=1.0)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
verts, faces, slots, hulls = [], [], [], []


def bend(point):
    x,y,z = point
    if LOW:
        # Linear interpolation on common stations keeps pavement and UCX coincident.
        index = max(0, min(63, int((y+HALF)*32/HALF)))
        a,b = STATIONS[index:index+2]
        t = (y-a)/(b-a)
        z = z if z >= -.105 else -.105 + .38*(z+.105)
        z += 7*((1-t)*(1-(a/HALF)**2)**2+t*(1-(b/HALF)**2)**2)
    return x,y,z


def structure_level(y, elevation):
    """Invert the deck transform for elements set out from the river datum."""
    return (elevation - 4 - bend((0,y,0))[2] + .105)/.38 - .105


def solid(points, polygons, material, collision=False):
    points = [bend(p) for p in points]
    if collision and not LOD:
        hulls.append((points, polygons))
    if material:
        offset = len(verts)
        verts.extend(points)
        faces.extend(tuple(offset + i for i in f) for f in polygons)
        slots.extend([list(SLOTS).index(material)] * len(polygons))


def sweep(sections, material, collision=False):
    # Counterclockwise section in XZ, swept toward +Y.
    n = len(sections[0])
    polys = [tuple(range(n)), tuple(reversed(range((len(sections)-1)*n, len(sections)*n)))]
    for k in range(len(sections)-1):
        for i in range(n):
            a, b = k*n+i, k*n+(i+1)%n
            polys.append((a, a+n, b+n, b))
    solid(sum(sections, []), polys, material, collision)


def profile(points, y0, y1, mat, collision=False):
    cuts = [y0]+[y for y in STATIONS if LOW and y0+.0001 < y < y1-.0001]+[y1]
    rings = [[(x,y,z) for x,z in points] for y in cuts]
    sweep(rings,mat,collision and len(rings)==2)
    if collision and len(rings)>2:
        for a,b in zip(rings,rings[1:]):
            sweep([a,b],None,True)


def box(x, y, z, width, length, height, mat, collision=False):
    a,b,c,d = x-width/2, x+width/2, z-height/2, z+height/2
    profile([(a,c),(b,c),(b,d),(a,d)], y-length/2,y+length/2,mat,collision)


def stripe(x, y, width, length, mat='White', z=.007):
    a,b = y-length/2,y+length/2
    cuts = [a]+[v for v in STATIONS if LOW and a+.0001<v<b-.0001]+[b]
    for u,v in zip(cuts,cuts[1:]):
        solid([(x-width/2,u,z),(x+width/2,u,z),(x+width/2,v,z),(x-width/2,v,z)],
              [(0,1,2,3)],mat)


# Tapered cantilevers and a recessed, chamfered central box girder.
profile([(-4.65,-3.76),(4.65,-3.76),(5.05,-3.36),(5.28,-1.05),
         (9.98,-.49),(9.98,-.105),(-9.98,-.105),(-9.98,-.49),
         (-5.28,-1.05),(-5.05,-3.36)],-HALF,HALF,'Concrete')
box(0,0,-.055,14,2*HALF,.11,'Road')
box(0,0,-.27,20,2*HALF,.54,None,True)
box(0,0,-2.14,9.9,2*HALF,3.2,None,True)


def arch(y):
    t = (y/116)**2
    z = -3.49-20.2*t
    w = 4.65 + 1.65*t
    bottom = z - 1.18 - .44*t
    if LOW:
        # The arch has its own rise. It must land on the two exposed springing blocks.
        level = 9.36 - 7.94*t**.84
        z = structure_level(y, level)
        bottom = structure_level(y, level - .60 - .25*t)
    return [(-w+.18,y,bottom),(w-.18,y,bottom),(w,y,bottom+.18),
            (w,y,z),(-w,y,z),(-w,y,bottom+.18)]


segments = (64,32,16)[LOD]
sweep([arch(i*116/segments) for i in range(-segments,segments+1)], 'Concrete')
for i in range(-16,16):
    sweep([arch(i*116/16),arch((i+1)*116/16)],None,True)

for s in (-1,1):
    # Three blades per half over the curved slab, and the two end bents.
    for station in (58,87,116,132):
        floor = arch(station)[0][2]+.83
        if station >= 116:
            floor = structure_level(station,.42) if LOW else -45.85
        top = -3.87
        depth = 1.18 if station < 116 else 2.15
        box(0,s*station,(floor+top)/2,8.35,depth,top-floor,'Concrete',True)
        box(0,s*station,-3.815,8.52,depth+.26,.12,'Iron')
        if station >= 116:
            if LOW:
                # Flat stone footing, independent of the slope of the roadway.
                for width,length,base,cap,finish in [
                        (13.25,5.6,-1.2,.51,'Granite'),
                        (12.85,4.2,.49,.98,'Concrete')]:
                    rings = []
                    for y in (s*station-length/2,s*station+length/2):
                        rings.append([(x,y,structure_level(y,z)) for x,z in
                                      [(-width/2,base),(width/2,base),(width/2,cap),(-width/2,cap)]])
                    sweep(rings,finish,True)
            else:
                box(0,s*station,-44.71,12.5,5.6,2.4,'Granite',True)
        if station == 116 and not LOW:
            box(0,s*station,-24.95,12.75,4.2,2.65,'Concrete',True)
    # Infill where the shallow crown joins the soffit.
    if LOW:
        box(0,s*14.5,-4.53,8.9,29,1.58,'Concrete',True)
    else:
        box(0,s*14.5,-4.28,8.9,29,1.08,'Concrete',True)

    box(s*8.5,0,.075,3,2*HALF,.15,None,True)
    box(s*8.465,0,.022,2.49,2*HALF,.256,'Walk')
    for x,w in ((7.11,.22),(9.855,.29)):
        a,b = s*x-w/2,s*x+w/2
        profile([(a,-.105),(b,-.105),(b,.13),(b-.02,.15),(a+.02,.15),(a,.13)],
                -HALF,HALF,'Granite')
    box(s*9.8,0,.765,.15,2*HALF,1.23,None,True)
    box(s*9.8,0,.238,.27,2*HALF,.176,'Concrete')
    for height in ((.43,.60,.77,.94,1.11),(.55,.99),())[LOD]:
        box(s*9.8,0,height,.034,2*HALF,.036,'Iron')
    x = s*9.8
    profile([(x-.064,1.26),(x+.064,1.26),(x+.064,1.335),(x+.04,1.36),
             (x-.04,1.36),(x-.064,1.335)],-HALF,HALF,'Iron')
    pitch = (2*HALF-.22)/124
    for i in range(0,125,(1,2,4)[LOD]):
        y = -HALF+.11+i*pitch
        box(x,y,.792,.084,.072,.95,'Iron')
        if not LOD:
            box(x,y,.343,.18,.165,.04,'Iron')
        if not LOD and i%4 == 2:
            box(s*9.984,y,-.273,.024,.46,.098,'Iron')
            box(s*9.938,y,-.565,.084,.18,.18,'Iron')
    stripe(s*.113,0,.115,2*HALF)
    stripe(s*6.736,0,.125,2*HALF)
    for i in range(-16,17):
        stripe(s*3.42,i*9,.12,3)
    # Expansion strips and kerb inlets.
    for y in (s*132,s*145):
        stripe(0,y,14,.12,'Iron',.012)
    for i in ([] if LOD else range(-11,12)):
        y = i*12+3
        stripe(s*6.88,y,.192,.55,'Iron')
        for j in range(-3,4):
            stripe(s*6.88,y+j*.065,.175,.023,'Granite',.01)


def mesh_object(name, points, polygons):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points,[],polygons)
    mesh.update()
    assert not mesh.validate(), name
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def material(name, family):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    surface = nodes.get('Principled BSDF')
    def texture(channel, row):
        if family:
            path = ASSETS/'Shared/Materials/Dock07'/family/f'{family}_{channel}.png'
        else:
            suffix = dict(basecolor='diff', normal='nor_gl', orm='arm')[channel]
            path = ASSETS/'Environments/Foz/Models/Studies/KnollPolyHaven/Textures'/f'brushed_concrete_{suffix}_1k.jpg'
        node = nodes.new('ShaderNodeTexImage')
        node.location = (-780,row)
        node.image = bpy.data.images.load(str(path))
        if channel != 'basecolor':
            node.image.colorspace_settings.name = 'Non-Color'
        return node.outputs[0]
    links.new(texture('basecolor',300),surface.inputs['Base Color'])
    normal = nodes.new('ShaderNodeNormalMap')
    normal.location = (-400,-330)
    links.new(texture('normal',-330),normal.inputs['Color'])
    links.new(normal.outputs[0],surface.inputs['Normal'])
    channels = nodes.new('ShaderNodeSeparateColor')
    channels.location = (-400,0)
    links.new(texture('orm',0),channels.inputs[0])
    for i,label in ((1,'Roughness'),(2,'Metallic')):
        links.new(channels.outputs[i],surface.inputs[label])
    return mat


obj = mesh_object(NAME,verts,faces)
mesh = obj.data
for name,family in zip(SLOTS,[None,'road','sidewalk','stone','lamp','white']):
    mesh.materials.append(material(name,family))
uv = mesh.uv_layers.new(name='Metric')
for face,slot in zip(mesh.polygons,slots):
    face.material_index = slot
    normal = face.normal
    axis = max(range(3),key=lambda j: abs(normal[j]))
    u,v = (axis+1)%3,(axis+2)%3
    sign = 1 if normal[axis] > 0 else -1
    assert face.area > 1e-6
    for loop in face.loop_indices:
        p = mesh.vertices[mesh.loops[loop].vertex_index].co
        uv.data[loop].uv = Vector((p[u]*sign,p[v]))/list(SLOTS.values())[slot]
for i,(points,polygons) in enumerate(hulls):
    hull = mesh_object(f'UCX_{NAME}_{i:03d}',points,polygons)
    hull.display_type = 'WIRE'
    hull.hide_render = True
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
if not LOD:
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/f'{NAME}.blend'),compress=True)
bpy.ops.export_scene.fbx(filepath=str(HERE/f'{EXPORT}.fbx'),object_types={'MESH'},
                         apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Y',axis_up='Z',
                         mesh_smooth_type='FACE',bake_anim=False,path_mode='STRIP')
print('INFANTE',tuple(obj.dimensions),len(mesh.loop_triangles),'triangles',len(hulls),'hulls')

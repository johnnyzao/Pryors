"""Rebuild both approaches with Blender 4.5 in background mode."""
from pathlib import Path
import bpy
from mathutils import Vector
import math

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
OUT = HERE

SLOTS = dict(Concrete=('brushed_concrete', 3), Road=('road', 3), White=('white', 1),
             Iron=('lamp', 1), Walk=('sidewalk', 2), Granite=('stone', .8))
L = 171.42


def material(name):
    family, _ = SLOTS[name]
    directory = ROOT / 'Assets/Shared/Materials/Dock07' / family
    files = [directory / f'{family}_{ch}.png' for ch in ('basecolor', 'normal', 'orm')]
    if name == 'Concrete':
        directory = ROOT / 'Assets/Environments/Foz/Models/Studies/KnollPolyHaven/Textures'
        files = [directory / f'{family}_{ch}_1k.jpg' for ch in ('diff', 'nor_gl', 'arm')]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    shader = nodes['Principled BSDF']
    maps = []
    for i, path in enumerate(files):
        tex = nodes.new('ShaderNodeTexImage')
        tex.location = (-880, 400 - i * 370)
        tex.image = bpy.data.images.load(str(path))
        if i:
            tex.image.colorspace_settings.name = 'Non-Color'
        maps.append(tex.outputs[0])
    normal = nodes.new('ShaderNodeNormalMap')
    normal.location = (-400, 40)
    channels = nodes.new('ShaderNodeSeparateColor')
    channels.location = (-410, -310)
    link(maps[0], shader.inputs['Base Color'])
    link(maps[1], normal.inputs['Color'])
    link(normal.outputs[0], shader.inputs['Normal'])
    link(maps[2], channels.inputs[0])
    link(channels.outputs[1], shader.inputs['Roughness'])
    link(channels.outputs[2], shader.inputs['Metallic'])
    return m


FACES = [(3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)]


def mesh(name, vertices, faces):
    data = bpy.data.meshes.new(name)
    data.from_pydata([tuple(v * 100) for v in vertices], [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return obj


NAME = 'SM_ArrabidaLinks'
ENDS = {-1: (386,34.37), 1: (416,37.75)}
PIERS = [(-4,-238,7.45),(2,-294,19.44),(-6,-343,26.93),(-6,-370,31.77),
         (0,254,10.),(-4,272,13.99),(-7,366,29.81),(-6,395,34.58)]


def ease(t):
    t = min(1,max(0,t))
    return t*t*(3-2*t)


def profile(y):
    d = abs(y)
    end, target = ENDS[1 if y>0 else -1]
    x = -5.8*ease((d-L)/(330-L))
    z = 45+(target-45)*ease((d-L)/(end-L))
    return x,z


def prism(a,b,left,right,bottom,top,slot,collision=False,visible=True,absolute=False,taper=False):
    # Cross sections stay in world XZ. Mirror Unreal Y before ordering the rings.
    assert right>left and top>bottom and a!=b
    points = []
    for z in (bottom,top):
        y1,y2 = sorted((a,b), reverse=True)
        for y,x in ((y1,left),(y1,right),(y2,right),(y2,left)):
            ox,oz = (0,0) if absolute else profile(y)
            drop = 0
            if taper:
                stop = ENDS[1 if y>0 else -1][0]-3
                drop = max(0,(abs(y)-stop+3)/3)*(top+.008)
            points.append(Vector((ox+x,-y,oz+z-drop)))
    if visible:
        start = len(verts)
        verts.extend(points)
        faces.extend(tuple(i+start for i in f) for f in FACES)
        ids.extend([list(SLOTS).index(slot)]*6)
    if collision:
        hulls.append(mesh(f'UCX_{NAME}_{len(hulls):03}',points,FACES))


def approach(sign):
    end,_ = ENDS[sign]
    stop = end-3
    cuts = [L,330,stop-3,stop,end,end+3]
    stations = [L]
    for first,last in zip(cuts,cuts[1:]):
        count = math.ceil((last-first)/9)
        stations.extend(first+(last-first)*i/count for i in range(1,count+1))
    for first,last in zip(stations,stations[1:]):
        a,b = sign*first,sign*last
        prism(a,b,-10,10,-.92,-.12,'Concrete')
        prism(a,b,-10,10,-.92,0,'Road',True,False)
        width = 7.5 if first<stop-3 else 10
        prism(a,b,-width,width,-.12,0,'Road')
        if first>=stop:
            continue
        prism(a,b,-.22,.22,0,.36,'Granite',taper=True)
        prism(a,b,-.125,.125,.36,.48,'Iron',taper=True)
        prism(a,b,-.22,.22,0,.48,'Granite',True,False,taper=True)
        for s in (-1,1):
            def rail(x,w,low,high,slot,hit=False,show=True):
                prism(a,b,s*x-w/2,s*x+w/2,low,high,slot,hit,show,taper=high>0)
            rail(8.75,2.5,-.12,.15,'Walk',True)
            rail(7.61,.22,0,.154,'Granite')
            rail(9.84,.32,.15,.33,'Concrete')
            rail(9.84,.18,.15,1.37,'Iron',True,False)
            for h in (.57,.92,1.31):
                rail(9.84,.114,h-.045,h+.045,'Iron')
            for x in (.46,7.21):
                rail(x,.13,0,.012,'White')
            for offset in (2.65,8.15):
                rail(offset,.78,-2.58,-.92,'Concrete')
                rail(offset,1.16,-2.635,-2.425,'Concrete')
            # Paint follows the longitudinal grade with one dash per nine metres.
            dash = L+3+math.floor((first-L-3)/9)*9
            while dash<last:
                p,q = max(first,dash),min(last,dash+3)
                if q-p>.005:
                    prism(sign*p,sign*q,s*3.75-.0675,s*3.75+.0675,0,.012,'White')
                dash += 9
    count = math.ceil((stop-L-3)/2.35)
    for i in range(1,count+1):
        y = sign*(L+(stop-L-3-.1)*i/count)
        for s in (-1,1):
            x = 9.84*s
            prism(y-.058,y+.058,x-.053,x+.053,.29,1.32,'Iron')
            prism(y-.092,y+.092,x-.102,x+.102,.325,.395,'Iron')
    for d in range(180, int(stop-3),30):
        y = sign*d
        for s in (-1,1):
            x = s*9.49
            prism(y-.13,y+.13,x-.13,x+.13,.15,1.09,'Iron',True)
            prism(y-.058,y+.058,x-.058,x+.058,1.09,8.22,'Iron')
            prism(y-.055,y+.055,s*8.6-.935,s*8.6+.935,8.09,8.2,'Iron')
            prism(y-.175,y+.175,s*7.64-.48,s*7.64+.48,8.04,8.21,'Iron')
            prism(y-.145,y+.145,s*7.64-.375,s*7.64+.375,8,8.04,'White')


def support(x,y,ground):
    ox,z = profile(y)
    assert abs(x-ox)<8.7 and abs(y)>215
    prism(y-1.2,y+1.2,x-1.2,x+1.2,ground-2,z-3.1,'Concrete',True,absolute=True)
    prism(y-1.28,y+1.28,x-1.32,x+1.32,ground-.3,ground+.45,'Granite',True,absolute=True)
    prism(y-1.15,y+1.15,ox-9.16,ox+9.16,z-3.84,z-2.56,'Concrete',True,absolute=True)
    prism(y-1.18,y+1.18,x-1.8,x+1.8,z-4.25,z-3.74,'Concrete',True,absolute=True)
    prism(y-.7,y+.7,-9.4,9.4,-2.6,-.92,'Concrete')


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.scale_length=.01
bpy.context.preferences.filepaths.save_version=0
verts,faces,ids,hulls = [],[],[],[]
for sign in ENDS:
    approach(sign)
for pier in PIERS:
    support(*pier)
obj = mesh(NAME,verts,faces)
data = obj.data
for slot in SLOTS:
    data.materials.append(material(slot))
uv = data.uv_layers.new(name='Surface')
for poly,idx in zip(data.polygons,ids):
    poly.material_index=idx
    n = poly.normal
    t = Vector((1,0,0)) if abs(n.z)>.9 else Vector((-n.y,n.x,0)).normalized()
    b = n.cross(t)
    scale = list(SLOTS.values())[idx][1]
    for loop in poly.loop_indices:
        v = verts[data.loops[loop].vertex_index]
        uv.data[loop].uv = (v.dot(t)/scale,v.dot(b)/scale)
assert not data.validate() and min(p.area for p in data.polygons)>0
assert set(ids)==set(range(6))
obj.select_set(True)
bpy.context.view_layer.objects.active=obj
bpy.context.view_layer.update()
print(NAME,2*len(faces),'triangles',len(hulls),'hulls',list(obj.dimensions))
bpy.ops.export_scene.fbx(filepath=str(HERE/(NAME+'.fbx')),object_types={'MESH'},
    axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_anim=False,
    mesh_smooth_type='FACE',path_mode='STRIP',use_triangles=True)
for hull in hulls:
    hull.hide_render=True
    hull.hide_set(True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'ArrabidaLinks.blend'))




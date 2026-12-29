"""Rebuild the three metric bridge meshes with Blender 4.5 in background mode."""
from pathlib import Path
import bpy
from mathutils import Vector
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / 'output/porto19-art'
OUT.mkdir(parents=True, exist_ok=True)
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


def solid(points, slot, hit=False, visible=True):
    if visible:
        start = len(verts)
        verts.extend(points)
        faces.extend(tuple(i + start for i in f) for f in FACES)
        ids.extend([list(SLOTS).index(slot)] * 6)
    if hit and not lod:
        hulls.append(mesh(f'UCX_SM_Arrabida_{len(hulls):03}', points, FACES))


def box(x, y, z, w, d, h, slot='Concrete', hit=False, visible=True):
    assert min(w, d, h) > 0
    solid([Vector((x+i*w/2, y+j*d/2, z+k*h/2)) for k in (-1,1)
           for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]], slot, hit, visible)


def beam(a, b, w, h, slot='Concrete', hit=False):
    a, b = Vector(a), Vector(b)
    direction = (b-a).normalized()
    across = direction.cross(Vector((0,0,1))).normalized()
    up = across.cross(direction)
    solid([p + across*i*w/2 + up*k*h/2 for k in (-1,1)
           for p,i in [(a,-1),(a,1),(b,1),(b,-1)]], slot, hit)


def crown(y):
    return 40.9 - 36.3*(y/150)**2


def arch(x, n, collision=False):
    def ring(y):
        h = 3.15 + 1.65*(y/150)**2
        return [Vector((x+i*2.7,y,crown(y)+k*h/2)) for k in (-1,1) for i in (-1,1)]
    for i in range(n):
        a,b = ring(300*i/n-150), ring(300*(i+1)/n-150)
        points = [a[0],a[1],b[1],b[0],a[2],a[3],b[3],b[2]]
        if collision:
            solid(points,'Concrete',True,False)
        else:
            start = len(verts)
            verts.extend(points)
            for j,f in enumerate(FACES):
                if (j==2 and i) or (j==4 and i<n-1):
                    continue
                faces.append(tuple(start+idx for idx in f))
                ids.append(0)


def structure():
    box(0,0,44.48,20,2*L,.8)
    box(0,0,44.94,15,2*L,.12,'Road')
    box(0,0,44.54,20,2*L,.92,hit=True,visible=False)
    box(0,0,45.18,.44,2*L,.36,'Granite',True)
    box(0,0,45.42,.25,2*L,.12,'Iron',True)
    for side in (-1,1):
        x = side*5.4
        arch(x,(96,48,24)[lod])
        arch(x,16,True)
        for offset in (2.65,8.15):
            box(side*offset,0,43.25,.78,2*L,1.66)
            if lod < 2:
                box(side*offset,0,42.47,1.16,2*L,.21)
        for k in range(-9,10):
            y = k*15
            z = crown(y)+1.4
            if abs(k) >= 2:
                for dx in (-1.92,1.92):
                    box(x+dx,y,(z+42.55)/2,1.05,1.04,42.55-z,hit=True)
                if lod < 2:
                    box(x,y,z+.32,5.1,1.26,.55)
        for bank in (-1,1):
            y = bank*150
            box(x, y, 1.25,8,12,6.5,'Granite',True)
            box(x, y, 4.25,7.6,10,.75)
            box(x, y,23.4,3.8,4.2,38,hit=True)
            # Narrow lift housings stand outside the deck. Both footways stay clear.
            tx = side*10.88
            box(tx,y,23.9,1.84,5.2,50.2,hit=True)
            box(tx,y,49.12,2.1,5.55,.32,hit=True)
            box(side*10.25,y,1,3.45,7,5,'Granite',True)
            for dy in (-2.28,2.28):
                box(side*11.83,y+dy,25.9,.16,.46,45.4)
            if lod<2:
                for dy in (-1.29,-.86,-.43,0,.43,.86,1.29):
                    box(side*11.81,y+dy,25.9,.07,.17,36.8,'Granite')
                box(side*11.81,y,46.6,.08,3.3,3.2,'Granite')
                for dy in (-1.14,0,1.14):
                    box(side*11.86,y+dy,46.6,.08,.17,2.7)
                for dy in (-2.61,2.61):
                    box(tx,y+dy,46.5,1.25,.04,2.65,'Iron')
                    for j in range(5):
                        box(tx,y+dy*1.012,45.53+j*.48,1.26,.06,.085,'Granite')
        footway(side)
    for k in range(-10,11):
        y = 15*k
        box(0,y,43.23,18.55,1.12,1.72)
        box(0,y,crown(y),5.45,1.08,1.86,hit=True)
        if k<10:
            for s in (-1,1):
                beam((s*2.8,y,crown(y)),(-s*2.8,y+15,crown(y+15)),.74,.94)
    for y in (-163,163):
        box(0,y,43.23,18.55,1.12,1.72)


def footway(s):
    box(s*8.75,0,45.015,2.5,2*L,.27,'Walk',True)
    box(s*7.61,0,45.074,.22,2*L,.16,'Granite')
    box(s*9.84,0,45.24,.32,2*L,.18)
    box(s*9.84,0,45.76,.18,2*L,1.22,'Iron',True,False)
    for z in ((45.57,45.92,46.31) if lod<2 else (46.31,)):
        box(s*9.84,0,z,.114,2*L,.09,'Iron')
    count = (146,74,38)[lod]
    for i in range(count+1):
        y = (2*i/count-1)*(L-.1)
        box(s*9.84,y,45.79,.105,.115,1,'Iron')
        if not lod:
            box(s*9.84,y,45.36,.205,.185,.07,'Iron')
    for x in (.46,7.21):
        box(s*x,0,45.006,.13,2*L,.012,'White')
    for k in range(-18,19):
        box(s*3.75,k*9,45.006,.135,3,.012,'White')
    for k in range(-5,6):
        y=k*30
        if abs(k)==5:
            continue
        x=s*9.49
        box(x,y,49.19,.115,.115,8.1,'Iron')
        beam((x,y,52.95),(s*7.93,y,53.79),.105,.105,'Iron')
        box(s*7.64,y,53.79,.96,.35,.17,'Iron')
        if lod<2:
            box(s*7.62,y,53.69,.75,.29,.04,'White')
            box(x,y,45.62,.26,.26,.94,'Iron',True)
            box(x,y,45.21,.36,.36,.12,'Granite')
    if not lod:
        for k in range(-18,19):
            y=k*9
            box(s*8.71,y,45.154,1.97,.019,.008,'Granite')
            for j in range(7):
                box(s*7.36,y+j*.05,45.005,.19,.021,.01,'Iron')
        for y in (-149.4,149.4):
            box(s*3.85,y,45.006,6.6,.12,.012,'Iron')


report = []
for lod in range(3):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.scale_length = .01
    bpy.context.preferences.filepaths.save_version = 0
    verts, faces, ids, hulls = [], [], [], []
    structure()
    name = 'SM_Arrabida' + (f'_LOD{lod}' if lod else '')
    obj = mesh(name,verts,faces)
    data = obj.data
    for key in SLOTS:
        data.materials.append(material(key))
    uv = data.uv_layers.new(name='Surface')
    for poly,idx in zip(data.polygons,ids):
        poly.material_index = idx
        n = poly.normal
        t = Vector((-n.y,n.x,0)).normalized() if abs(n.z)<.99999 else Vector((1,0,0))
        b = n.cross(t)
        scale = list(SLOTS.values())[idx][1]
        for loop in poly.loop_indices:
            v = verts[data.loops[loop].vertex_index]
            uv.data[loop].uv = (v.dot(t)/scale,v.dot(b)/scale)
    assert not data.validate() and min(p.area for p in data.polygons)>0
    assert set(ids)==set(range(6))
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.context.view_layer.update()
    report.append(dict(name=name,triangles=2*len(faces),hulls=len(hulls),bounds_cm=list(obj.dimensions)))
    bpy.ops.export_scene.fbx(filepath=str(HERE/(name+'.fbx')),object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_anim=False,
        mesh_smooth_type='FACE',path_mode='STRIP',use_triangles=True)
    if not lod:
        for hull in hulls:
            hull.hide_render=True
            hull.hide_set(True)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Arrabida.blend'))
print(report)
(OUT/'report.json').write_text(json.dumps(report,indent=2))


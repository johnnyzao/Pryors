"""Blender 4.5 source and optional technical inspection by the shared room generator."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import interior as room

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
out = room.ROOT / 'output/PurpleHouse/Interior'
out.mkdir(parents=True,exist_ok=True)
mats = {}


def material(key):
    family, colour = key.split(':')
    name = family if family in room.SHEETS else key
    if name in mats:
        return mats[name]
    mat = bpy.data.materials.new(name)
    mats[name] = mat
    mat.use_nodes = True
    tree = mat.node_tree
    b = tree.nodes['Principled BSDF']
    if family in room.SHEETS or family in ('Plaster','Stone'):
        prefix = room.SHEETS.get(family, room.ENV/'Shared/Town') / ('T_'+family if family in room.SHEETS else 'T_Town_' + ('Plaster' if family=='Plaster' else 'Concrete'))
        def image(channel):
            node = tree.nodes.new('ShaderNodeTexImage')
            node.image = bpy.data.images.load(str(prefix)+'_'+channel+'.png',check_existing=True)
            node.image.colorspace_settings.name = 'sRGB' if channel == 'BaseColor' else 'Non-Color'
            return node.outputs[0]
        tree.links.new(image('BaseColor'),b.inputs['Base Color'])
        sep = tree.nodes.new('ShaderNodeSeparateColor')
        tree.links.new(image('ORM'),sep.inputs[0])
        tree.links.new(sep.outputs[1],b.inputs['Roughness'])
        tree.links.new(sep.outputs[2],b.inputs['Metallic'])
        normal = tree.nodes.new('ShaderNodeNormalMap')
        source = image('Normal')
        if family not in room.SHEETS:
            reverse = tree.nodes.new('ShaderNodeVectorMath')
            reverse.operation = 'MULTIPLY_ADD'
            reverse.inputs[1].default_value = (1,-1,1)
            reverse.inputs[2].default_value = (0,1,0)
            tree.links.new(source,reverse.inputs[0])
            source = reverse.outputs[0]
        tree.links.new(source,normal.inputs['Color'])
        tree.links.new(normal.outputs[0],b.inputs['Normal'])
    else:
        rgba = (*room.linear(colour),1.)
        b.inputs['Base Color'].default_value = rgba
        b.inputs['Roughness'].default_value = {'Glass':.18,'Gloss':.34}.get(family,.68)
        if family == 'Glow':
            b.inputs['Emission Color'].default_value = rgba
            b.inputs['Emission Strength'].default_value = 1.6
    return mat


def loc(p):
    return (-p[0]/100,p[1]/100,p[2]/100)


def create(level,num,name="Interior"):
    vs, ns, uv, indices, materials = [],[],[],[],[]
    for key in level:
        mat = material(key)
        if mat not in materials:
            materials.append(mat)
        for pos,n,tex,_ in room.corners(level,key):
            vs.append(loc(pos))
            ns.append((-n[0],n[1],n[2]))
            if room.slot(key) in ('Stone','Plaster'):
                tex = ((pos[1] if abs(n[0])>.9 else pos[0])/300, (pos[1] if abs(n[2])>.9 else pos[2])/300)
            uv.append((tex[0],1-tex[1]))
        indices.extend([materials.index(mat)]*(len(level[key])//18))
    data = bpy.data.meshes.new('SM_'+name+'_LOD'+str(num))
    data.from_pydata(vs,[],[(i,i+2,i+1) for i in range(0,len(vs),3)])
    layer = data.uv_layers.new(name='UVMap')
    for loop in data.loops:
        layer.data[loop.index].uv = uv[loop.vertex_index]
    for mat in materials:
        data.materials.append(mat)
    for face,index in zip(data.polygons,indices):
        face.material_index = index
        face.use_smooth = True
    data.normals_split_custom_set_from_vertices(ns)
    obj = bpy.data.objects.new(data.name,data)
    sc.collection.objects.link(obj)
    obj.hide_render = num>0
    obj.hide_set(num>0)
    print(name,data.name,len(data.polygons),flush=True)
    return obj


def light(where, watts, size, colour, to=None):
    data = bpy.data.lights.new('Inspection light','AREA' if to else 'POINT')
    data.energy = watts
    data.color = colour
    obj = bpy.data.objects.new(data.name,data)
    sc.collection.objects.link(obj)
    obj.location = loc(where)
    if to:
        data.shape='DISK'
        data.size = size
        obj.rotation_euler = (Vector(loc(to))-obj.location).to_track_quat('-Z','Y').to_euler()
    else:
        data.shadow_soft_size = size


def inspect():
    # The envelope and loot actors are inspection context only. They are never part of the static room.
    for model,x,y,z,yaw in room.CACHE:
        name = ('DrawerChest','Nightstand','Wardrobe','KitchenCabinet','Fridge','Bookcase',None,'SmallSafe')[model]
        file = room.FURNITURE / name / 'final' / ('SM_'+name+'_LOD0.glb')
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(file))
        for obj in set(bpy.data.objects)-before:
            if obj.parent:
                continue
            from mathutils import Matrix
            obj.matrix_world = Matrix.Translation(loc((x,y,z))) @ Matrix.Rotation(math.radians(-yaw),4,'Z') @ obj.matrix_world
    shell = room.kit.Mesh(0)
    shell.faces=room.Faces()
    shell.box('Plaster:cloud',-450,-450,0,-430,450,632)
    shell.box('Plaster:cloud',1360,-450,0,1380,450,632)
    for y0,y1,z0 in ((-450,-300,0),(-300,-100,254),(-100,450,0)):
        shell.box('Plaster:cloud',430,y0,z0,450,y1,308,True)
    for x0,y0,x1,y1 in ((-430,-450,1360,235),(-430,235,620,425),(1230,235,1360,425),(-430,425,1360,450)):
        shell.box('Plaster:cloud',x0,y0,308,x1,y1,328,True)
    shell.box('Plaster:cloud',-450,-450,632,1380,450,648,True)
    for y in (-450,450):
        for a,b in ((-430,-375.5),(-150.5,-68),(68,169),(357,470),(862,899.5),(1320.5,1360)):
            shell.box('Plaster:cloud',a,y-1,0,b,y+1,632)
        for x,w in ((-263,225),(263,188),(666,392),(1110,421)):
            for h in (0,324):
                shell.box('Plaster:cloud',x-w/2,y-1,h,x+w/2,y+1,h+98)
                shell.box('Plaster:cloud',x-w/2,y-1,h+244,x+w/2,y+1,h+308,True)
                light((x,y*1.07,h+195),224,1.7,(.88,.93,1.),(x,0,h+120))
        shell.box('Plaster:cloud',-68,y-1,244 if y<0 else 0,68,y+1,632,True)
    create(shell.faces,0)
    for x,y,z in room.LIGHTS+room.EXTENSION_LIGHTS:
        light((x,y,z-15),56,.42,(1,.89,.76))
    sc.world = bpy.data.worlds.new('Inspection sky')
    sc.world.color = (.85,.89,.97)
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 3
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage = 800,450,100
    sc.render.image_settings.file_format='PNG'
    sc.view_settings.exposure=1
    bpy.ops.object.camera_add()
    cam=sc.camera=bpy.context.object
    cam.data.angle = math.radians(94)
    views = (('Family',(492,-215,174),(1090,-133,109)),
             ('Stair',(535,170,174),(999,318,236)),
             ('Landing',(1295,329,501),(810,178,415)),
             ('Suite',(41,87,495),(-256,-185,441)),
             ('Study',(1023,28,494),(1101,-301,440)),
             ('Twins',(363,34,482),(507,-241,420)),
             ('Kitchen',(20,-381,175),(-280,-127,108)),
             ('Bedroom',(20,96,164),(-231,292,97)),
             ('Lounge',(-12,-374,163),(278,-132,111)),
             ('Storage',(-66,361,148),(333,140,109)),
             ('Counter',(-270,-255,145),(-412,-186,118)),
             ('Doorway',(-153,4,125),(73,-354,177)))
    for title,where,to in views:
        if '--contacts' in sys.argv and title not in ('Stair','Landing','Lounge'):
            continue
        cam.location=loc(where)
        cam.rotation_euler=(Vector(loc(to))-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=str(out/(title+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    for i,faces in enumerate(room.build()):
        create(faces,i)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Interior.blend'))
    if '--inspect' in sys.argv:
        inspect()

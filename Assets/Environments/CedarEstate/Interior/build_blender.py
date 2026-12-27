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
out = room.ROOT / 'output/CedarEstate/Interior'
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
    """Unreal room and separate interactive actors. Envelope stand-in only for Blender lighting."""
    inventories = {0:"DrawerChest",1:"Nightstand",2:"Wardrobe",3:"KitchenCabinet",4:"Fridge",5:"Bookcase",
                   7:"SmallSafe",8:"LargeSafe",14:"Locker",15:"FilingCabinet",21:"WoodCrate"}
    from mathutils import Matrix
    cache={}
    for model,x,y,z,yaw in room.CACHE:
        key=inventories[model]
        file=room.FURNITURE/key/'final'/('SM_'+key+'_LOD0.glb')
        if model not in cache:
            before=set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=str(file))
            cache[model]=[(o,o.matrix_world.copy()) for o in set(bpy.data.objects)-before if not o.parent]
            objects=cache[model]
        else:
            objects=[(o.copy(),mat) for o,mat in cache[model]]
            for o,_ in objects:
                sc.collection.objects.link(o)
        for obj,mat in objects:
            obj.matrix_world=Matrix.Translation(loc((x,y,z))) @ Matrix.Rotation(math.radians(-yaw),4,'Z') @ mat
    shell=room.kit.Mesh(0)
    shell.faces=room.Faces()
    for z in (4,364):
        for i,s in enumerate(room.kit.Room(shell,3602,2102,336,3,136).s):
            xs=(-1590,-1330,-960,-700,-285,285,700,960,1330,1590) if i==3 else (
                (-1590,-1330,-830,-285,285,830,1330,1590) if i==1 else (-745,-455,455,745))
            holes=[]
            for x in xs:
                if i==3 and x<-1150 and z==4:
                    continue
                u=s.U(x)
                w=84 if abs(x) in (285,830) else 60
                holes.append((u-w,z+100,u+w,z+263))
                for j in range(1,4):
                    v=z+100+j*40
                    s.block(room.WOOD,u-w,v-2,u+w,v+2,0,3)
                for j in (-1,0,1):
                    t=u+w*.5*j
                    s.block(room.WOOD,t-2,z+100,t+2,z+263,1,5)
                point=s.at(u,z+192,-40)
                light(point,170,1.9,(.86,.94,1.),s.at(u,z+136,238))
            s.wall(room.WALL,0 if z==4 else 340,z+336,holes)
            if i==3:
                u=s.U(0)
                s.block(room.WOOD,u-68,z,u+68,z+240,0,2)
                if z==4:
                    u=s.U(-1460)
                    for j in range(-4,5):
                        s.block("Flat:petrol",u+j*51-25,z,u+j*51+25,z+285,0,4)
        for y in (0,-525,575):
            for x in (-1420,-818,0,818,1420):
                light((x,y,z+215),68,.95,(.98,.93,.84))
    for x,y,z,reach,cd in room.LAMPS:
        light((x,y,z),cd*2,.4,(1.,.88,.75))
    create(shell.faces,0,"InspectionShell")
    sc.world=bpy.data.worlds.new("Inspection sky")
    sc.world.color=(1.,1.,1.)
    sc.render.engine="CYCLES"
    sc.cycles.samples=4
    sc.cycles.max_bounces=3
    sc.cycles.use_denoising=True
    sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=1104,621,100
    sc.render.image_settings.file_format='PNG'
    sc.view_settings.exposure=.44
    bpy.ops.object.camera_add()
    cam=sc.camera=bpy.context.object
    cam.data.angle=math.radians(92)
    views=(("Hall",(32,-827,172),(0,28,246)),
           ("Gallery",(59,922,531),(-65,-294,249)),
           ("Cellar",(-1437,152,171),(-1570,644,95)),
           ("Dining",(-563,-521,171),(-970,-695,119)),
           ("Bedroom",(-1559,-176,527),(-1325,-673,469)),
           ("Kitchen",(-948,239,178),(-805,853,102)),
           ("Office",(1302,578,533),(1691,313,452)),
           ("Garage",(-1485,-198,166),(-1410,-830,98)),
           ("Library",(1241,-355,177),(1605,-619,119)),
           ("Landing",(-357,-684,527),(109,275,323)),
           ("Stair",(281,-11,168),(-70,444,208)),
           ("Music",(1140,498,158),(708,628,110)))
    for title,where,to in views:
        if '--' in sys.argv and title not in sys.argv[sys.argv.index('--')+1:]:
            continue
        cam.location=loc(where)
        cam.rotation_euler=(Vector(loc(to))-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=str(out/(title+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    for i,faces in enumerate(room.build()):
        create(faces,i)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Interior.blend'))
    if '--inspect' in sys.argv:
        inspect()

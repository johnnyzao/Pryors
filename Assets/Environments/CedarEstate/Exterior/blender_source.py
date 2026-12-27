"""Build the portable review mesh and packed source from the same LODs as Unreal.

blender --background --factory-startup --python-exit-code 1 --python blender_source.py
"""
from pathlib import Path
import math
import sys
import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cedar_shell as house

EVIDENCE = house.ROOT / "output/CedarEstate/Exterior"
EVIDENCE.mkdir(exist_ok=True, parents=True)
SHARED = house.ROOT / "Assets/Environments/Shared/Town"
TILES = {house.TRIM: ("Plaster", 300, "FFF9F2"),
         house.STONE: ("Concrete", 76, "9E958C"), house.TILE: ("RoofTile", 200, "CB704C"),
         house.PAVING: ("Paving", 200, None), house.WALL: ("Plaster", 218, "D4AE74")}
ORIGIN = Vector((-5500,13200,0))


def rgb(colour):
    return [((int(colour[k:k+2],16)/255+.055)/1.055)**2.4 for k in (0, 2, 4)]


def pixels(source, kind):
    path = SHARED / f"T_Town_{source}_{kind}.png"
    image = bpy.data.images.load(str(path))
    if kind != "BaseColor":
        image.colorspace_settings.name = "Non-Color"
    if tuple(image.size) != (1024,1024):
        image.scale(1024,1024)
    values = np.empty(1024*1024*4, "f4")
    image.pixels.foreach_get(values)
    bpy.data.images.remove(image)
    rgb_data = values.reshape(1024,1024,4)[:,:,:3].copy()
    if kind == "BaseColor" and rgb_data.mean() > .61:
        rgb_data = ((rgb_data+.055)/1.055)**2.4
    return rgb_data


def packed(name, data, srgb=False):
    image = bpy.data.images.new(name, width=1024, height=1024, alpha=False, float_buffer=True)
    image.colorspace_settings.name = "Linear Rec.709" if srgb else "Non-Color"
    path = EVIDENCE / (name + ".png")
    rgba = np.ones((1024,1024,4), "f4")
    rgba[:,:,:3] = np.clip(data, 0, 1)
    # Save the baked linear values explicitly, independent of the scene view transform.
    if srgb:
        linear = rgba[:,:,:3]
        rgba[:,:,:3] = np.where(linear < .0031308, linear*12.92, 1.055*linear**(1/2.4)-.055)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(rgba.ravel())
    image.filepath_raw = str(path)
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)
    image = bpy.data.images.load(str(path))
    if not srgb:
        image.colorspace_settings.name = "Non-Color"
    image.pack()
    return image


def surface(key):
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    mat.use_backface_culling = True
    graph = mat.node_tree
    shader = graph.nodes["Principled BSDF"]
    if key not in TILES:
        family, name = key.split(":")
        shader.inputs["Base Color"].default_value = (*rgb(house.TINT[name]), 1)
        shader.inputs["Roughness"].default_value = {"Glass": .18,"Gloss": .34}.get(family,.6)
        shader.inputs["Metallic"].default_value = .35 if family == "Glass" else 0
        return mat
    source, size, tint = TILES[key]
    base = pixels(source,"BaseColor")
    c = base*np.array(rgb(tint))*2 if tint else base
    if key == house.WALL:
        grain = (base[:,:,:1]-.5)*4.3
        wear = np.clip((-grain-.09)/.18,0,1)
        patch = np.clip((grain+.01)*1.6+.1,0,1)
        c = (.574,.372,.155) + np.array([.093,.204,.281])*patch
        c *= np.clip(.976+grain*.68,.55,1.19) * (1.-.24*wear)
    if key == house.STONE:
        c = np.clip(.935+(base-.5)*7.2,.23,1.58)*np.array([.329,.291,.26])
    if key == house.TILE:
        c = np.clip(.95+(base-.5)*3.1,.22,1.35)*np.array([.406,.148,.07])
    n = pixels(source,"Normal")
    n[:,:,1] = 1 - n[:,:,1]
    orm = pixels(source,"ORM")
    if key in (house.STONE,house.TILE,house.WALL):
        n[:,:,:2] = .5 + (n[:,:,:2]-.5)*1.4
        orm[:,:,1] = np.clip(1.34-base[:,:,0],0,1) if key == house.STONE else .83
    def texture(label, values, height, colour=False):
        name = source + "_" + label
        tex = graph.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.get(name+".png") or packed(name, values, colour)
        tex.location = (-780, height)
        return tex.outputs["Color"]
    link = graph.links.new
    link(texture("BaseColor_"+str(tint),c,430,True),shader.inputs["Base Color"])
    normal = graph.nodes.new("ShaderNodeNormalMap")
    normal.location = (-350, 60)
    link(texture("Normal",n,50),normal.inputs["Color"])
    link(normal.outputs[0],shader.inputs["Normal"])
    split = graph.nodes.new("ShaderNodeSeparateColor")
    split.location = (-350,-280)
    link(texture("ORM",orm,-320), split.inputs[0])
    link(split.outputs[1],shader.inputs["Roughness"])
    link(split.outputs[2],shader.inputs["Metallic"])
    return mat


def part(group, key, values):
    data = np.reshape(values,(-1,6))
    mesh = bpy.data.meshes.new(key)
    mesh.from_pydata((data[:,:3]*.01).tolist(), [], [(j,j+1,j+2) for j in range(0,len(data),3)])
    mesh.update()
    uv = mesh.uv_layers.new(name="Surface")
    size = TILES.get(key, ("",100,""))[1]
    for loop in mesh.loops:
        p = Vector(data[loop.vertex_index,:3])
        n = Vector(data[loop.vertex_index,3:]).normalized()
        t = Vector((-n.y,n.x,0)).normalized() if abs(n.z)<.99999 else Vector((1,0,0))
        b = n.cross(t)
        p += ORIGIN
        uv.data[loop.index].uv = p.dot(t)/size,p.dot(b)/size
    mesh.materials.append(surface(key))
    ob = bpy.data.objects.new(key,mesh)
    group.objects.link(ob)
    return ob


def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    for level, faces in enumerate(house.build("Exterior")):
        group = bpy.data.collections.new(f"Exterior LOD {level}")
        sc.collection.children.link(group)
        for key, values in faces.items():
            ob = part(group,key,values)
            ob.select_set(level == 0)
        group.hide_render = group.hide_viewport = level != 0
    bpy.ops.export_scene.gltf(filepath=str(HERE/"Exterior.glb"),export_format="GLB",
                              export_tangents=True, use_selection=True)
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 5
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.render.resolution_percentage = 100
    sc.render.resolution_x, sc.render.resolution_y = 1660, 856
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 5
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.color = (.57,.64,.79)
    bpy.ops.object.light_add(type="SUN", location=(3,-10,10))
    sun = bpy.context.object
    sun.data.energy = 3.8
    sun.data.angle = .07
    sun.data.color = (1,.94,.84)
    sun.rotation_euler = Vector((-5,6,-6)).to_track_quat("-Z","Y").to_euler()
    bpy.ops.object.camera_add()
    sc.camera = bpy.context.object
    # Unreal sees -X on the right from the front. Mirror the proof only.
    sc.use_nodes = True
    tree = sc.node_tree
    flip = tree.nodes.new("CompositorNodeFlip")
    flip.axis = "X"
    tree.links.new(tree.nodes["Render Layers"].outputs["Image"],flip.inputs["Image"])
    tree.links.new(flip.outputs["Image"],tree.nodes["Composite"].inputs["Image"])
    def camera(pos,target,lens):
        sc.camera.data.lens = lens
        sc.camera.location = pos
        sc.camera.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat("-Z","Y").to_euler()
    views = {
        "front":((-10,-51,3.8),(0,-10,4.9),35),
        "porch":((-1.4,-27.5,1.8),(0,-13.7,3.65),32),
        "doorway":((-1,-17.25,1.69),(0,-10.5,1.57),31),
        "aerial":((-27,-43,26),(0,-2,3.8),34),
        "carriage":((-11,-20,1.76),(-14.6,-10.6,2.4),35),
        "rear":((28,51,9),(0,6,4.1),37),
        "shutters":((6,-17,2.2),(8.2,-10.5,2.65),37),
        "inside":((10,-4,1.65),(8.5,-10.5,1.76),33),
    }
    camera(*views["front"])
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"Exterior.blend"), compress=True)
    for name in (sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else views):
        camera(*views[name])
        sc.render.filepath = str(EVIDENCE / (name+".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    scene()

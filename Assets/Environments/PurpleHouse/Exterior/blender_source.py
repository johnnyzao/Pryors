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
import exterior as house

EVIDENCE = house.ROOT / "output/PurpleHouse/Exterior"
EVIDENCE.mkdir(exist_ok=True, parents=True)
SHARED = house.ROOT / "Assets/Environments/Shared/Town"
TILES = {"Wall:ivory": ("Plaster", 300, "FFF1DC"), "Wall:cloud": ("Plaster", 300, "FFF9F2"),
         "Stone:granite": ("Concrete", 68, "91897F"), "Roof:terracotta": ("RoofTile", 200, "CB704C"),
         "Floor:oak": ("OldBoards", 270, None), "Render:weather": ("Plaster", 185, "DAD0BA")}
ORIGIN = Vector((-6597, 2892, 0))


def rgb(colour):
    return [((int(colour[k:k+2],16)/255+.055)/1.055)**2.4 for k in (0, 2, 4)]


def pixels(source, kind):
    path = SHARED / f"T_Town_{source}_{kind}.png"
    if source=="OldBoards":
        path = house.ROOT / f"Assets/Environments/Homes/First/tex/T_OldBoards_{kind}.png"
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
    if source == "OldBoards":
        c = pixels(source,"BaseColor")*.8
        n = pixels(source,"Normal")
        n[:,:,1] = 1 - n[:,:,1]
        orm = pixels(source,"ORM")
    else:
        c = pixels(source,"BaseColor")*np.array(rgb(tint))*2
        if key == "Render:weather":
            grain = (pixels(source,"BaseColor")[:,:,:1]-.5)*3.9
            wear = np.clip((-grain-.16)/.13,0,1)
            patch = np.clip((-grain-.018)*2.1+.08,0,1)
            c = (.694,.613,.493) + np.array([-.272,-.286,-.275])*patch
            c *= np.clip(.988+grain,.57,1.14) * (1.-.26*wear)
        if key == "Stone:granite":
            c = np.clip(.945+(pixels(source,"BaseColor")-.5)*6.8,.29,1.54)
            c *= np.array([.186,.168,.146])
        n = pixels(source,"Normal")
        n[:,:,1] = 1 - n[:,:,1]  # The shared maps target DirectX.
        orm = pixels(source,"ORM")
        if key == "Stone:granite":
            n[:,:,:2] = .5 + (n[:,:,:2]-.5)*1.4
            orm[:,:,1] = np.clip(1.34-pixels(source,"BaseColor")[:,:,0],0,1)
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
    sc.cycles.samples = 4
    sc.cycles.max_bounces = 2
    sc.cycles.use_denoising = True
    sc.render.resolution_percentage = 100
    sc.render.resolution_x, sc.render.resolution_y = 1410, 760
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 5
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.color = (.55,.62,.7)
    bpy.ops.object.light_add(type="SUN", location=(3,-10,10))
    sun = bpy.context.object
    sun.data.energy = 3.2
    sun.data.angle = .065
    sun.rotation_euler = Vector((-4,5,-6)).to_track_quat("-Z","Y").to_euler()
    bpy.ops.object.camera_add()
    sc.camera = bpy.context.object
    sc.camera.data.lens = 46
    def camera(pos,target):
        sc.camera.location = pos
        sc.camera.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat("-Z","Y").to_euler()
    camera((4.65,-30.5,3.8),(4.65,0,4))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"Exterior.blend"), compress=True)
    for name, pos, target in [("front",(4.65,-30.5,3.8),(4.65,0,4)),
                              ("entrance",(1.23,-8.7,1.65),(1.2,-4.7,1.52)),
                              ("street",(-6,-27,2.1),(4.65,-2,3.7)),
                              ("room",(-1,-.3,1.7),(-2.2,-4.7,1.64)),
                              ("stairs",(8.3,-3.9,5.8),(9.1,3.3,3.2)),
                              ("back",(13,31,9.3),(4.65,1,3.9)),
                              ("balcony",(9,-17,4.5),(8.4,-5,4.5))]:
        camera(pos,target)
        sc.render.filepath = str(EVIDENCE / (name+".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    scene()

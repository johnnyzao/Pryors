"""Build the Guindais funicular modules in metres with a shared floor pivot."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
LIBRARY = ROOT.parents[2] / "Shared/Materials/Dock07"
parser = argparse.ArgumentParser()
parser.add_argument("--grade", type=float, default=.25)
parser.add_argument("--drop", type=float, default=1.25)
parser.add_argument("--gauge", type=float, default=1.4)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
grade, drop, gauge = args.grade, args.drop, args.gauge
normal = Vector((-grade, 0, 1)).normalized()
assert 0 <= grade <= .5 and .8 <= gauge <= 1.8
assert drop > 2.12 * grade + .22 + .36 / normal.z, "Insufficient clearance under the uphill sill"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system = 'METRIC'
materials = {}
parts = {}
slots = {
    "Cabin": ("Steel", "Frame", "Glass", "Rubber", "Light", "Floor"),
    "DoorLeft": ("Steel", "Frame", "Glass", "Rubber"),
    "DoorRight": ("Steel", "Frame", "Glass", "Rubber"),
    "Bellows": ("Rubber", "Steel"),
    "Chassis": ("Steel", "Frame", "Light"),
    "AxleDown": ("Steel", "Frame"),
    "AxleUp": ("Steel", "Frame"),
}


def material(name, source, tint, roughness, metallic, scale=1):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*tint, 1)
    tree = mat.node_tree
    shader = tree.nodes.get("Principled BSDF")
    mat["projection_m"] = scale
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    for channel in ("basecolor", "normal", "orm"):
        image = tree.nodes.new("ShaderNodeTexImage")
        image.image = bpy.data.images.load(str(LIBRARY / source / f"{source}_{channel}.png"), check_existing=True)
        if channel != "basecolor":
            image.image.colorspace_settings.name = "Non-Color"
        if channel == "basecolor":
            multiply = tree.nodes.new("ShaderNodeMixRGB")
            multiply.blend_type = "MULTIPLY"
            multiply.inputs[0].default_value = 1
            multiply.inputs[2].default_value = (*tint, 1)
            tree.links.new(image.outputs[0], multiply.inputs[1])
            tree.links.new(multiply.outputs[0], shader.inputs["Base Color"])
        elif channel == "normal":
            bump = tree.nodes.new("ShaderNodeNormalMap")
            bump.inputs["Strength"].default_value = .35
            tree.links.new(image.outputs[0], bump.inputs["Color"])
            tree.links.new(bump.outputs[0], shader.inputs["Normal"])
        else:
            split = tree.nodes.new("ShaderNodeSeparateColor")
            tree.links.new(image.outputs[0], split.inputs[0])
            for index, key, value in ((1, "Roughness", roughness), (2, "Metallic", metallic)):
                blend = tree.nodes.new("ShaderNodeMath")
                blend.operation = 'MULTIPLY_ADD'
                blend.inputs[1].default_value = .25
                blend.inputs[2].default_value = value * .75
                tree.links.new(split.outputs[index], blend.inputs[0])
                tree.links.new(blend.outputs[0], shader.inputs[key])
    if name == "Glass":
        shader.inputs["Alpha"].default_value = .14
        mat.surface_render_method = 'DITHERED'
    if name == "Light":
        shader.inputs["Emission Color"].default_value = (1, .92, .76, 1)
        shader.inputs["Emission Strength"].default_value = 1.7
    materials[name] = mat


material("Steel", "steel", (1.1, 1.13, 1.16), .4, .82)
material("Frame", "lamp", (.48, .54, .58), .46, .22)
material("Glass", "glass", (.7, .85, .95), .13, 0, 1.6)
material("Rubber", "rubber", (.76, .8, .83), .67, 0)
material("Light", "light", (1, .95, .9), .31, 0)
material("Floor", "rubber", (1.5, 1.48, 1.43), .72, 0)


def mesh(name, surface, vertices, faces, bevel=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(materials[surface])
    if bevel:
        edge = obj.modifiers.new("Edge radius", "BEVEL")
        edge.width = bevel
        edge.segments = 2
        edge.harden_normals = True
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=edge.name)
    parts.setdefault(group, []).append(obj)
    return obj


def box(name, surface, center, size, bevel=0, angle=0):
    x, y, z = center
    width, depth, height = (value / 2 for value in size)
    vertices = []
    for i in range(8):
        a = width if i & 1 else -width
        b = depth if i & 2 else -depth
        c = height if i & 4 else -height
        vertices.append((x + a * math.cos(angle) - c * math.sin(angle),
                         -y - b, z + a * math.sin(angle) + c * math.cos(angle)))
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
             (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return mesh(name, surface, vertices, faces, bevel)


def tube(name, surface, start, end, radius, sides=12):
    a, b = (Vector((x, -y, z)) for x, y, z in (start, end))
    direction = (b - a).normalized()
    u = direction.orthogonal().normalized()
    v = direction.cross(u)
    vertices = [p + radius * (u * math.cos(i * math.tau / sides) + v * math.sin(i * math.tau / sides))
                for p in (a, b) for i in range(sides)]
    faces = [tuple(reversed(range(sides))), tuple(range(sides, sides * 2))]
    for i in range(sides):
        j = (i + 1) % sides
        faces.append((i, j, j + sides, i + sides))
    obj = mesh(name, surface, vertices, faces)
    for face in obj.data.polygons[2:]:
        face.use_smooth = True


group = "Cabin"
box("Floor pan", "Steel", (0, 0, -.10), (4.8, 2.8, .16), .012)
box("Non-slip deck", "Floor", (0, 0, -.01), (4.77, 2.78, .02), .004)
box("Threshold", "Steel", (0, 1.395, -.01), (1.6, .01, .02), .002)
box("Roof", "Steel", (0, 0, 2.39), (4.8, 2.8, .18), .035)
box("Ceiling", "Frame", (0, 0, 2.292), (4.62, 2.6, .016), .004)
for side in (-1, 1):
    box("Ceiling strip", "Light", (0, side * .75, 2.275), (3.4, .06, .018), .006)
    for x in (-2.32, 2.32):
        box("Corner post", "Steel", (x, side * 1.32, 1.15), (.16, .16, 2.3), .018)
    for x in (-1.55, 1.55):
        box("Side pane", "Glass", (x, side * 1.27, 1.27), (1.38, .018, 1.98))
        box("Side apron", "Steel", (x, side * 1.27, .14), (1.38, .1, .28), .008)
    for x in (-.83, .83):
        box("Jamb", "Frame", (x, side * 1.27, 1.15), (.06, .08, 2.3), .005)
    box("Header", "Frame", (0, side * 1.27, 2.28), (4.48, .08, .06), .005)
    box("End pane", "Glass", (side * 2.32, 0, 1.27), (.018, 2.48, 1.98))
    box("End apron", "Steel", (side * 2.32, 0, .14), (.12, 2.48, .28), .008)
    box("End mullion", "Frame", (side * 2.32, -.38, 1.27), (.06, .055, 1.98), .005)
    box("End header", "Frame", (side * 2.32, 0, 2.28), (.08, 2.48, .06), .005)
    tube("End rail", "Steel", (side * 2.14, -.98, 1.03), (side * 2.14, .98, 1.03), .024)
    for y in (-.98, .98):
        tube("Rail upright", "Steel", (side * 2.14, y, 0), (side * 2.14, y, 1.03), .024)
        tube("Rail foot", "Frame", (side * 2.14, y, 0), (side * 2.14, y, .055), .042)
    for x in (-1.52, 1.52):
        tube("Side grip", "Steel", (x - .54, side * 1.13, 1.02), (x + .54, side * 1.13, 1.02), .022)
        for offset in (-.54, .54):
            tube("Grip bracket", "Frame", (x + offset, side * 1.13, 1.02),
                 (x + offset, side * 1.27, 1.02), .018)
box("Rear glass", "Glass", (0, -1.27, 1.27), (1.6, .018, 1.98))
box("Rear apron", "Steel", (0, -1.27, .14), (1.6, .1, .28), .008)
box("Door track", "Rubber", (0, 1.35, 2.28), (3.42, .08, .06), .005)
box("Vent housing", "Steel", (.45, 0, 2.565), (1.6, 1.32, .17), .032)
for side in (-1, 1):
    box("Vent recess", "Frame", (.45 + side * .78, 0, 2.56), (.04, 1.14, .105), .009)
    for y in (-.48, -.32, -.16, 0, .16, .32, .48):
        box("Vent fin", "Steel", (.45 + side * .802, y, 2.56), (.006, .018, .095))

for sign, group in ((-1, "DoorLeft"), (1, "DoorRight")):
    box("Pane", "Glass", (sign * .4, 1.345, 1.21), (.71, .018, 1.9))
    box("Kick plate", "Steel", (sign * .4, 1.345, .14), (.8, .05, .24), .005)
    box("Upper rail", "Steel", (sign * .4, 1.345, 2.205), (.8, .05, .09), .005)
    for x in (.0285, .7775):
        box("Stile", "Frame", (sign * x, 1.345, 1.21), (.045, .05, 1.9), .004)
    box("Seal", "Rubber", (sign * .006, 1.345, 1.21), (.012, .05, 1.9), .002)

group = "Bellows"
angle = math.atan(grade)
bottom = -drop + .36 / normal.z
vertices, faces = [], []
for step in range(25):
    fraction = step / 24
    offset = .038 if step % 2 else 0
    x, y = 2.08 + offset, 1.09 + offset
    for px, py in ((x, y), (-x, y), (-x, -y), (x, -y)):
        vertices.append((px, py, -.18 + fraction * (bottom + grade * px + .18)))
    if step:
        for i in range(4):
            a, b = 4 * (step - 1) + i, 4 * (step - 1) + (i + 1) % 4
            faces.append((a, a + 4, b + 4, b))
mesh("Folding skirt", "Rubber", vertices, faces)
box("Top flange", "Steel", (0, 0, -.195), (4.24, 2.24, .03), .004)
box("Lower flange", "Steel", (0, 0, bottom), (4.24 / normal.z, 2.24, .036), .004, angle)

for side in (-1, 1):
    group = "Chassis"
    box("Stringer", "Frame", (0, side * .94, bottom - .09 / normal.z),
        (4.4 / normal.z, .19, .18), .012, angle)
    for x in (-1.6, 1.6):
        group = "AxleDown" if x < 0 else "AxleUp"
        contact = Vector((x, side * gauge / 2, -drop + grade * x))
        center = contact + .23 * normal
        if side < 0:
            tube("Axle", "Frame", (center.x, -gauge / 2, center.z), (center.x, gauge / 2, center.z), .065)
        tube("Wheel tread", "Steel", center - Vector((0, .065, 0)), center + Vector((0, .065, 0)), .23, 24)
        flange = center - Vector((0, side * .078, 0))
        tube("Wheel flange", "Frame", flange - Vector((0, .013, 0)), flange + Vector((0, .013, 0)), .255, 24)
        tube("Bearing", "Frame", center - Vector((0, .19, 0)), center + Vector((0, .19, 0)), .10, 16)
        box("Axle mount", "Frame", (center.x, side * .9, center.z + .07), (.32, .22, .22), .012, angle)
    group = "Chassis"
    box("Bumper", "Steel", (side * 2.2, 0, bottom + side * 2.2 * grade - .09 / normal.z),
        (.13, 2.21, .19), .015, angle)
    for y in (-.89, .89):
        z = bottom + side * 2.2 * grade - .09 / normal.z
        tube("Lamp bezel", "Frame", (side * 2.24, y, z), (side * 2.32, y, z), .086, 20)
        tube("Headlamp", "Light", (side * 2.32, y, z), (side * 2.34, y, z), .068, 20)


def finish(name, objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = obj.data.name = "SM_Guindais" + name
    data = obj.data
    used = [slot.name for slot in data.materials]
    indices = [slots[name].index(used[f.material_index]) for f in data.polygons]
    data.materials.clear()
    for key in slots[name]:
        data.materials.append(materials[key])
    uv = data.uv_layers.new(name="Surface")
    for f, index in zip(data.polygons, indices):
        f.material_index = index
        scale = data.materials[index]["projection_m"]
        axis = max(range(3), key=lambda a: abs(f.normal[a]))
        u, v = ((1, 2), (0, 2), (0, 1))[axis]
        for loop in f.loop_indices:
            point = data.vertices[data.loops[loop].vertex_index].co
            uv.data[loop].uv = (point[u] / scale, point[v] / scale)
    data.uv_layers.new(name="Lightmap")
    data.uv_layers.active_index = 1
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(65), island_margin=.002, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    data.uv_layers.active_index = 0
    data.uv_layers[0].active_render = True
    data.calc_loop_triangles()
    assert obj.location.length == 0 and not data.validate(verbose=True)
    assert all(f.area > 1e-9 for f in data.polygons)
    assert all(math.isfinite(v) for layer in data.uv_layers for l in layer.data for v in l.uv)
    assert all(-.0001 <= v <= 1.0001 for l in data.uv_layers[1].data for v in l.uv), (
        name, min(v for l in data.uv_layers[1].data for v in l.uv), max(v for l in data.uv_layers[1].data for v in l.uv))
    for tri in data.loop_triangles:
        for layer in data.uv_layers:
            a, b, c = [layer.data[loop].uv for loop in tri.loops]
            assert abs((b - a).cross(c - a)) > 1e-12, (name, layer.name, tri.index)
    bpy.ops.export_scene.fbx(filepath=str(ROOT / (obj.name + ".fbx")), use_selection=True,
        object_types={'MESH'}, axis_forward='-Y', axis_up='Z', apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_NONE', mesh_smooth_type='FACE', path_mode='STRIP',
        bake_anim=False, add_leaf_bones=False, use_triangles=True)
    return {"triangles": len(data.loop_triangles), "slots": list(slots[name]),
            "bounds_m": [[round(min(v.co[i] for v in data.vertices), 5),
                          round(max(v.co[i] for v in data.vertices), 5)] for i in range(3)]}


report = {name: finish(name, objects) for name, objects in parts.items()}
assert report["Cabin"]["bounds_m"] == [[-2.4, 2.4], [-1.4, 1.4], [-.18, 2.65]]
for name, sign in (("DoorLeft", -1), ("DoorRight", 1)):
    bounds = report[name]["bounds_m"]
    assert bounds[0] == ([-.8, 0] if sign < 0 else [0, .8])
    assert bounds[1] == [-1.37, -1.32]
    assert bounds[2] == [.02, 2.25]
    assert min(abs(x + sign * .83) for x in bounds[0]) >= .8
for image in bpy.data.images:
    if image.source == 'FILE':
        image.pack()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "GuindaisCabin.blend"))
(ROOT / "report.json").write_text(json.dumps({"grade": grade, "drop_m": drop,
    "gauge_m": gauge, "modules": report}, indent=2) + "\n")

"""Rebuild the Porto railway crossing with Blender in background mode."""
import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--half-length", type=float, default=155)
parser.add_argument("--span", type=float, default=160)
parser.add_argument("--rise", type=float, default=37)
parser.add_argument("--foundation", type=float, default=-49)
parser.add_argument("--output", type=Path, default=HERE)
parser.add_argument("--blend-only", action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
end, half, rise, base = args.half_length, args.span / 2, args.rise, args.foundation
assert end > half + 50 and base < -rise - 5
args.output.mkdir(exist_ok=True, parents=True)
signs = (-1, 1)
slots = ("Iron", "Granite", "Rail", "Sleeper")
faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
         (2, 3, 7, 6), (3, 0, 4, 7)]


def mesh_object(name, points, quads):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([v * 100 for v in points], [], quads)
    mesh.update()
    assert not mesh.validate(), name
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def beam(p, q, width, depth=None, slot=0, collision=False, visible=True):
    """Closed rectangular member. The local grain runs between the two nodes."""
    a, b = Vector(p), Vector(q)
    axis = (b - a).normalized()
    cross = axis.cross(Vector((0, 0, 1) if abs(axis.z) < .99 else (1, 0, 0))).normalized()
    up = axis.cross(cross)
    u, v = cross * (width / 2), up * ((depth or width) / 2)
    points = [c + delta for c in (a, b) for delta in (-u-v, u-v, u+v, -u+v)]
    if collision and lod == 0:
        hulls.append(points)
    if not visible:
        return
    start = len(vertices)
    vertices.extend(points)
    scale = (.99, .8, 1., 1.8)[slot]
    for face in faces:
        polys.append(tuple(start + i for i in face))
        materials.append(slot)
        p0, p1, _, p3 = (points[i] for i in face)
        du, dv = (p1-p0).length / scale, (p3-p0).length / scale
        assert min(du, dv) > .001
        offset = (start * .000731) % 1
        uvs.extend(((offset, 0), (offset+du, 0), (offset+du, dv), (offset, dv)))


def box(x, y, z, length, width, height, **kw):
    beam((x-length/2, y, z), (x+length/2, y, z), width, height, **kw)


def plinth(x, top, length, width):
    box(x, 0, (base+top)/2, length, width, top-base, slot=1, collision=True)
    box(x, 0, top-.35, length+.44, width+.48, .7, slot=1)
    box(x, 0, base+2.6, length+.8, width+1., 5.2, slot=1)
    if lod != 2:
        box(x, 0, top-1.1, length+.21, width+.26, .24, slot=1)


def deck():
    length = end * 2
    box(0, 0, -.16, length, 4.5, .15)
    box(0, 0, -1.32, length, 4.5, 2.64, collision=True, visible=False)
    bays = round(length / (2.4 if lod < 2 else 4.8))
    for side in signs:
        y = side * 2.03
        box(0, y, -.34, length, .32, .25)
        box(0, y, -2.52, length, .36, .24)
        box(0, side*1.78, -.04, length, .87, .08, slot=3)
        box(0, side*2.18, .55, length, .12, 1.10, collision=True, visible=False)
        box(0, side*2.18, 1.09, length, .09, .085)
        if lod < 2:
            for h in (.38, .73):
                box(0, side*2.18, h, length, .045, .045)
        for i in range(bays):
            x, x1 = ((length-.32) * k / bays - end + .16 for k in (i, i+1))
            beam((x, y, -.34), (x1, y, -2.52), .13)
            if lod < 2:
                beam((x, y+.05, -2.52), (x1, y+.05, -.34), .12)
                box(x+.05, side*2.18, .51, .08, .08, 1.16)
            if not lod:
                box(x+.05, side*2.18, .035, .18, .14, .07)
                box(x+.05, side*2.18, 1.025, .115, .115, .065)
                box(x+.08, y, -1.42, .16, .21, 2.16)
            if side == 1 and not i % 2:
                box(x+.14, 0, -2.43, .22, 4.26, .26)
                if not lod:
                    beam((x, -2, -2.4), (min(end-.16, 2*x1-x), 2, -2.4), .12)
        rail = side * .87
        box(0, rail, .085, length, .075, .14, slot=2)
        if not lod:
            box(0, rail, .014, length, .15, .028, slot=2)
            box(0, rail, .154, length, .096, .039, slot=2)
    if lod < 2:
        count = round(length / (.69 if not lod else 1.38))
        for i in range(count):
            x = length * (i+.5) / count - end
            beam((x, -1.33, -.05), (x, 1.33, -.05), .245, .10, slot=3)
    else:
        box(0, 0, -.044, length, 2.65, .088, slot=3)
    for side in signs:
        x = side * (end-4.5)
        plinth(x, -2.64, 8.2, 7.6)
        box(side*(end-.34), 0, .66, .64, 4.5, 1.32, slot=1, collision=True)
        box(side*(end-.38), 0, 1.34, .76, 4.72, .12, slot=1)
        for y in (-.87, .87):
            beam((side*(end-3.1), y, .12), (side*(end-1.4), y, 1.03), .16)
            box(side*(end-1.4), y, .55, .18, .16, .98)
        box(side*(end-1.4), 0, 1, .24, 2.6, .28, slot=3, collision=True)


def arch():
    n = (40, 32, 24)[lod]
    def node(i, side, lower):
        t = 2*i/n - 1
        return (half*t, side*(2.08 + 4.1*t*t),
                -2.84 - rise*t*t - lower*(8.4*(1-t*t)+.18))
    for i in range(n):
        for side in signs:
            a, b = node(i, side, 0), node(i+1, side, 0)
            c, d = node(i, side, 1), node(i+1, side, 1)
            beam(a, b, .49, .58, collision=True)
            beam(c, d, .46, .54, collision=True)
            beam(a, d, .19)
            if lod < 2:
                beam(c, b, .175)
                if i:
                    beam(a, c, .18)
            if not lod and i:
                for x, y, z in (a, c):
                    box(x, y, z, .61, .57, .61)
        for lower in (0, 1):
            left, right = node(i, -1, lower), node(i, 1, lower)
            beam(left, right, .25)
            if lod < 2 or not lower:
                s = 1 if i % 2 else -1
                beam(node(i, s, lower), node(i+1, -s, lower), .16)
    for side in signs:
        plinth(side*half, -2.84-rise, 7.5, 14.4)
        for y in (-6.18, 6.18):
            box(side*half, y, -2.84-rise+.08, 1.6, 1.3, .48)
        # Two spandrel frames carry the deck between the crown and main piers.
        for t in (.5,):
            x, w, z = side*t*half, 2.08+4.1*t*t, -2.84-rise*t*t
            frame(x, z, w, 2)


def frame(x, bottom, width, tiers):
    def corner(i, u, v):
        f = i / tiers
        return (x+u*(1.15-.54*f), v*(width+(1.97-width)*f), bottom+(-2.61-bottom)*f)
    for u in signs:
        for v in signs:
            beam(corner(0,u,v), corner(tiers,u,v), .38, collision=True)
        for i in range(tiers):
            for reverse in (signs if lod < 2 else (1,)):
                beam(corner(i,u,reverse), corner(i+1,u,-reverse), .16)
                beam(corner(i,reverse,u), corner(i+1,-reverse,u), .14)
            beam(corner(i,u,1), corner(i,u,-1), .19)
            beam(corner(i,1,u), corner(i,-1,u), .19)
    box(x, 0, -2.68, 2.42, 4.9, .34)
    box(x, 0, bottom+.08, 2.77, width*2+.6, .38)


def link_surfaces(mesh):
    assets = HERE.parents[2]
    for mat, surface in zip(mesh.materials, ("lamp", "stone", "steel", "wood")):
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes.get("Principled BSDF")
        for i, channel in enumerate(("BaseColor", "Normal", "ORM")):
            if surface == "wood":
                path = assets / "Equipment/CashTable" / f"T_CashTable_Wood_{channel}.png"
            else:
                path = assets / "Shared/Materials/Dock07" / surface / f"{surface}_{channel.lower()}.png"
            tex = nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(str(path))
            tex.location = (-820, 400-i*340)
            if not i:
                links.new(tex.outputs[0], shader.inputs["Base Color"])
                continue
            tex.image.colorspace_settings.name = "Non-Color"
            if i == 1:
                normal = nodes.new("ShaderNodeNormalMap")
                normal.location = (-430, 60)
                links.new(tex.outputs[0], normal.inputs[1])
                links.new(normal.outputs[0], shader.inputs["Normal"])
            else:
                split = nodes.new("ShaderNodeSeparateColor")
                split.location = (-430, -280)
                links.new(tex.outputs[0], split.inputs[0])
                links.new(split.outputs[1], shader.inputs["Roughness"])
                links.new(split.outputs[2], shader.inputs["Metallic"])


def build(level):
    global lod, vertices, polys, uvs, materials, hulls
    lod = level
    vertices, polys, uvs, materials, hulls = [], [], [], [], []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = .01
    deck()
    arch()
    for side in signs:
        for x in (half, half+(end-half)*.46, half+(end-half)*.81):
            top = -rise-2.84 if x == half else -36.
            if x != half:
                plinth(side*x, top, 5.6, 9.2)
            frame(side*x, top, 3.96, 7)
    name = "SM_MariaPia" + (f"_LOD{lod}" if lod else "")
    obj = mesh_object(name, vertices, polys)
    assert max(abs(p.x) for p in vertices) <= end+.01
    assert max(abs(p.y) for p in vertices) < 9
    assert abs(min(p.z for p in vertices)-base) < .01
    mesh = obj.data
    for slot in slots:
        mesh.materials.append(bpy.data.materials.new(slot))
    mesh.polygons.foreach_set("material_index", materials)
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", [f for uv in uvs for f in uv])
    assert min(face.area for face in mesh.polygons) > .01
    assert set(materials) == set(range(4))
    for i, points in enumerate(hulls):
        mesh_object(f"UCX_{name}_{i:03d}", points, faces).hide_set(True)
    if not lod:
        link_surfaces(mesh)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(args.output / (name+".blend")), compress=True,
                                    relative_remap=True)
        if args.blend_only:
            return
        for material in mesh.materials:
            material.use_nodes = False
    for item in bpy.context.scene.objects:
        item.hide_set(False)
    bpy.ops.export_scene.fbx(filepath=str(args.output / (name+".fbx")), object_types={'MESH'},
                            axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE')
    print(name, "triangles", len(polys)*2, "hulls", len(hulls), "dimensions cm", tuple(obj.dimensions))


for level in range(1 if args.blend_only else 3):
    build(level)

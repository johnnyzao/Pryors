"""Build the approved ZINGUT pendant from special.js, in centimetres."""
import bpy
import math
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).parent
TAU = math.tau
METAL = 0xe9e5d7
SUGAR = 0xd4ff24
EDGE = 0x84b814
PULP = 0x7226a6


def linear(rgb):
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 for v in rgb.to_bytes(3, 'big'))


def build(level, segments, sides, arc, bevel):
    vertices, faces, colors = [], [], []

    def point(x, y, z):
        # Match the VX-9 export in metres. The FBX importer converts to centimetres.
        vertices.append((x * .01, -z * .01, y * .01))
        return len(vertices) - 1

    def face(indices, color):
        faces.append(indices)
        colors.append((*linear(color), 1. if color == METAL else 0.))

    def join(a, b, color):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            face((a[i], a[j], b[j], b[i]), color)

    def ring(y, z, radius, thickness, crosswise):
        rows = []
        for j in range(sides):
            angle = TAU * j / sides
            r = radius + thickness * math.cos(angle)
            row = []
            for i in range(segments):
                a = TAU * i / segments
                x, depth = r * math.cos(a), thickness * math.sin(angle)
                if crosswise:
                    x, depth = depth, -x
                row.append(point(x, y + r * math.sin(a), z + depth))
            rows.append(row)
        for j in range(sides):
            join(rows[j], rows[(j + 1) % sides], METAL)

    ring(0, -.6, .48, .135, True)
    ring(-.5, 0, .64, .114, False)
    ring(-1.4, 0, .5, .114, True)

    # The two quadratic curves cut the bite out of the outer circle.
    contour = [Vector((1.75 * math.cos(a), 1.75 * math.sin(a)))
               for a in (.92 + (TAU - .86) * i / arc for i in range(arc + 1))]
    for control, end in [((1.1, -.02), (1.18, .5)), ((.6, .65), (1.06, 1.4))]:
        start = contour[-1]
        for j in range(1, bevel + 2):
            t = j / (bevel + 1)
            contour.append(start * (1 - t)**2 + Vector(control) * (2 * t * (1 - t)) + Vector(end) * t*t)
    contour.pop()
    rows = []
    for side in (-1, 1):
        for j in range(bevel + 1):
            angle = math.pi * .5 * j / bevel
            offset = .12 * math.sin(angle)
            depth = side * (.3 + .1 * math.cos(angle))
            row = [point(v.x + offset * v.normalized().x, v.y - 3.6 + offset * v.normalized().y, depth)
                   for v in contour]
            if side > 0:
                rows.append(row)
            else:
                rows.insert(0, row)
    for i in range(len(rows) - 1):
        join(rows[i], rows[i + 1], EDGE if i == bevel else SUGAR)
    hole = []
    for depth in (-.4, .4):
        hole.append([point(.56 * math.cos(a), .56 * math.sin(a) - 3.6, depth)
                     for a in (v.angle_signed(Vector((1, 0))) for v in contour)])
    join(hole[1], hole[0], EDGE)
    join(rows[-1], hole[1], SUGAR)
    join(hole[0], rows[0], SUGAR)

    # Ten violet bands on each face, with the original 0.1 mm clearance.
    for sign in (-1, 1):
        for j in range(2, 12):
            rows = []
            for radius in (.7, 1.56):
                row = []
                for i in range(bevel + 1):
                    angle = j * math.pi / 6 + .04 + .29 * i / bevel
                    row.append(point(radius * math.cos(angle), radius * math.sin(angle) - 3.6, sign * .41))
                rows.append(row)
            for i in range(bevel):
                quad = (rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1])
                face(quad if sign > 0 else quad[::-1], PULP)
    mesh = bpy.data.meshes.new("ZingutCharm")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(material)
    layer = mesh.color_attributes.new(name="Finish", type="FLOAT_COLOR", domain="CORNER")
    # Vertex paint needs no texture, but the importer still builds a tangent basis.
    uv = mesh.uv_layers.new(name="UVMap")
    for polygon, color in zip(mesh.polygons, colors):
        polygon.use_smooth = color[3] == 1.
        axis = max(range(3), key=lambda k: abs(polygon.normal[k]))
        for index in polygon.loop_indices:
            layer.data[index].color = color
            p = mesh.vertices[mesh.loops[index].vertex_index].co
            uv.data[index].uv = (.5 + 8*p[(axis+1)%3], .5 + 8*p[(axis+2)%3])
    obj = bpy.data.objects.new("SM_ZingutCharm", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=str(ROOT / f"SM_ZingutCharm_LOD{level}.fbx"), use_selection=True,
                             axis_forward="-Y", axis_up="Z", bake_anim=False, mesh_smooth_type="FACE",
                             add_leaf_bones=False, path_mode="STRIP")
    print("ZINGUT", level, len(mesh.loop_triangles))
    obj.hide_set(level > 0)


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
material = bpy.data.materials.new("M_ZingutCharm")
for level, spec in enumerate([(18, 6, 40, 3), (12, 4, 30, 2), (8, 4, 20, 1), (6, 3, 14, 1)]):
    build(level, *spec)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "Charm.blend"), compress=True)

"""Build the approved GETAWAY pendant from special.js, in centimetres."""
import bpy
import math
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).parent
TAU = math.tau
METAL = 0xe9c9a1
FILM = 0x321f17


def linear(rgb):
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 for v in rgb.to_bytes(3, 'big'))


def build(level, segments, sides, arc):
    vertices, faces, colors = [], [], []

    def point(x, y, z):
        # Match the KA-47 export in metres. The FBX importer converts to centimetres.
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


    for i in range(3):
        ring(-.5-.8*i, 0, .57, .116, i%2==1)

    def circle(r, z, count, cx=0., cy=-4.5):
        return [point(cx+r*math.cos(TAU*i/count),cy+r*math.sin(TAU*i/count),z) for i in range(count)]

    # Film core and punched nickel flanges. Each fifth of the face is
    # tessellated independently so the five holes survive every LOD.
    discs = [circle(1.9,z,5*arc) for z in (-.20,.20)]
    join(discs[0],discs[1],FILM)
    face(discs[1],FILM)
    face(discs[0][::-1],FILM)
    for sign in (-1,1):
        radius=2.06
        depths=(.195*sign,.295*sign)
        rims=[circle(radius,z,5*arc) for z in depths]
        hubs=[circle(.27,z,5*arc) for z in depths]
        join(*rims[::sign],METAL)
        join(*hubs[::-sign],METAL)
        for k in range(5):
            angle=TAU*(k+.5)/5
            cx,cy=1.2*math.cos(angle),-4.5+1.2*math.sin(angle)
            holes=[]
            for j,z in enumerate(depths):
                ids=[(k*arc+i)%(5*arc) for i in range(arc+1)]
                boundary=[rims[j][i] for i in ids]+[hubs[j][i] for i in ids[::-1]]
                hole=[]
                for t in range(len(boundary)):
                    a=angle+TAU*(t-arc*.5)/len(boundary)
                    hole.append(point(cx+.552*math.cos(a),cy+.552*math.sin(a),z))
                holes.append(hole)
                join(*[boundary,hole][::(sign if j else -sign)],METAL)
            join(*holes[::-sign],METAL)
        if level<=1:
            outer=circle(1.965,.298*sign,5*arc)
            middle=circle(1.9,.38*sign,5*arc)
            inner=circle(1.835,.298*sign,5*arc)
            join(*[outer,middle][::sign],METAL)
            join(*[middle,inner][::sign],METAL)
        inner=circle(.222,.353*sign,segments)
        outer=circle(.395,.301*sign,segments)
        join(*[outer,inner][::sign],METAL)
        face(inner[::sign],FILM)

    mesh = bpy.data.meshes.new("GetawayReel")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(material)
    layer = mesh.color_attributes.new(name="Finish", type="FLOAT_COLOR", domain="CORNER")
    # Vertex paint needs no texture, but the importer still builds a tangent basis.
    uv = mesh.uv_layers.new(name="UVMap")
    for polygon, color in zip(mesh.polygons, colors):
        polygon.use_smooth = polygon.index < 3*segments*sides
        axis = max(range(3), key=lambda k: abs(polygon.normal[k]))
        for index in polygon.loop_indices:
            layer.data[index].color = color
            p = mesh.vertices[mesh.loops[index].vertex_index].co
            uv.data[index].uv = (.5 + 8*p[(axis+1)%3], .5 + 8*p[(axis+2)%3])
    obj = bpy.data.objects.new("SM_GetawayReel", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=str(ROOT / f"SM_GetawayReel_LOD{level}.fbx"), use_selection=True,
                             axis_forward="-Y", axis_up="Z", bake_anim=False, mesh_smooth_type="FACE",
                             add_leaf_bones=False, path_mode="STRIP")
    print("GETAWAY", level, len(mesh.loop_triangles))
    obj.hide_set(level > 0)


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
material = bpy.data.materials.new("M_GetawayReel")
for level, spec in enumerate([(14, 5, 7), (10, 4, 4), (7, 3, 3), (5, 3, 2)]):
    build(level, *spec)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "Reel.blend"), compress=True)

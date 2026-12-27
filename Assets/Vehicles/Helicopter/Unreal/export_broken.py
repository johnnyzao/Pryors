"""Split the approved main rotor into a broken hub and one loose blade. Run in Blender 4.5 with Helicopter.blend open."""
import json
import os
import re
from pathlib import Path
import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = Path(os.environ["PRYORS_FLIGHT_OUTPUT"])
STUBS = (.95, 1.55, 1.2)  # metres of blade left on the hub, uneven on purpose
scene = bpy.context.scene
hub = bpy.data.objects["MainRotor"]
pivot = hub.matrix_world.translation.copy()
graph = bpy.context.evaluated_depsgraph_get()


def copy(obj):
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)
    mesh.transform(Matrix.Translation(-pivot) @ obj.matrix_world)
    if obj.matrix_world.to_3x3().determinant() < 0:
        mesh.flip_normals()
    if mesh.uv_layers.active:
        mesh.uv_layers.active.name = "UVMap"
    else:
        uv = mesh.uv_layers.new(name="UVMap")
        for poly in mesh.polygons:
            axes = [(1, 2), (0, 2), (0, 1)][max(range(3), key=lambda k: abs(poly.normal[k]))]
            for i in poly.loop_indices:
                p = mesh.vertices[mesh.loops[i].vertex_index].co
                uv.data[i].uv = (p[axes[0]], p[axes[1]])
    return mesh


def cut(mesh, point, normal):
    """Keep the side the normal points away from and close the break."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    result = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                                    plane_co=point, plane_no=normal, clear_outer=True)
    edges = [e for e in result["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if edges:
        bmesh.ops.triangle_fill(bm, edges=edges, use_beauty=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()


hubs, blades = [], []
for obj in hub.children_recursive:
    if obj.type != "MESH" or obj.hide_render:
        continue
    mesh = copy(obj)
    if not obj.name.startswith("Airfoil"):
        hubs.append(mesh)
        continue
    centre = sum((v.co for v in mesh.vertices), Vector()) / len(mesh.vertices)
    blades.append((Vector((centre.x, centre.y, 0)).normalized(), mesh))
directions = []
for way, mesh in blades:
    if min(v.co.xy.length for v in mesh.vertices) < 1:
        directions.append(way)
assert len(directions) == 3
for i, way in enumerate(directions):
    mesh = next(m for w, m in blades if w.dot(way) > .99 and min(v.co.xy.length for v in m.vertices) < 1)
    stub = mesh.copy()
    slant = (way + Vector((-way.y, way.x, 0)) * .35 * (-1 if i == 1 else 1)).normalized()
    cut(stub, way * STUBS[i], slant)
    hubs.append(stub)
way = directions[0]
loose = []
for w, mesh in blades:
    if w.dot(way) < .99:
        continue
    if min(v.co.xy.length for v in mesh.vertices) < 1:
        cut(mesh, way * 1.2, -(way + Vector((-way.y, way.x, 0)) * .35).normalized())
    loose.append(mesh)
turn = Matrix.Rotation(-way.to_2d().angle_signed(Vector((1, 0))) * -1, 4, "Z")
if abs((turn @ way).x - 1) > 1e-4:
    turn = turn.inverted()
assert abs((turn @ way).x - 1) < 1e-4
for mesh in loose:
    mesh.transform(Matrix.Translation(Vector((-2.6, 0, 0))) @ turn)

report = {}
for name, meshes in (("SM_RotorBroken", hubs), ("SM_BladePiece", loose)):
    bpy.ops.object.select_all(action="DESELECT")
    objects = []
    for mesh in meshes:
        o = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(o)
        o.select_set(True)
        objects.append(o)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    bpy.ops.object.material_slot_remove_unused()
    o = bpy.context.view_layer.objects.active
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    bm.to_mesh(o.data)
    bm.free()
    for m in o.data.materials:
        m.name = re.sub(r"[^a-zA-Z0-9_]", "_", m.name)
    points = [(100 * v.co.x, -100 * v.co.y, 100 * v.co.z) for v in o.data.vertices]
    report[name] = dict(triangles=sum(len(p.vertices) - 2 for p in o.data.polygons), materials=[m.name for m in o.data.materials],
                        minimum=list(map(min, zip(*points))), maximum=list(map(max, zip(*points))))
    assert "FINISHED" in bpy.ops.export_scene.fbx(filepath=str(OUT / (name + ".fbx")), use_selection=True,
        object_types={"MESH"}, axis_forward="-Y", axis_up="Z", mesh_smooth_type="FACE",
        bake_anim=False, use_triangles=True, add_leaf_bones=False, path_mode="STRIP")
    print("BROKEN", name, report[name])
(OUT / "broken.json").write_text(json.dumps(report, indent=2))

if os.environ.get("PRYORS_BROKEN_VIEW"):
    for o in scene.objects:
        o.hide_render = o.name not in ("SM_RotorBroken", "SM_BladePiece")
    bpy.data.objects["SM_BladePiece"].location = (0, -1.7, 0)
    light = bpy.data.objects.new("Key", bpy.data.lights.new("Key", "SUN"))
    light.data.energy = 4
    light.rotation_euler = (.6, .3, 0)
    scene.collection.objects.link(light)
    cam = bpy.data.objects.new("View", bpy.data.cameras.new("View"))
    cam.location = (0, -5.2, 4.2)
    cam.rotation_euler = (.86, 0, 0)
    cam.data.lens = 34
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.world = bpy.data.worlds.new("Plain")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.6, .6, .6, 1)
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x, scene.render.resolution_y = 1200, 700
    scene.render.filepath = str(OUT / "broken.png")
    bpy.ops.render.render(write_still=True)

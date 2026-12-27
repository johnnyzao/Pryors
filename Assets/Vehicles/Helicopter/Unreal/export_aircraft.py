"""Export an evaluated copy of the three helicopter parts. Run in Blender 4.5."""
import hashlib
import json
import re
import os
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

OUT = Path(os.environ['PRYORS_FLIGHT_OUTPUT'])
SOURCE = Path(bpy.data.filepath)
assert SOURCE.is_file() and SOURCE.name == "Helicopter.blend"
scene = bpy.context.scene
scene.unit_settings.scale_length = 1
graph = bpy.context.evaluated_depsgraph_get()
graph.update()
parts = {"Body": [], "MainRotor": [], "TailRotor": []}
pivots = {"Body": Vector((0, 0, 0))}
for group in ["MainRotor", "TailRotor"]:
    pivots[group] = bpy.data.objects[group].matrix_world.translation.copy()

def engine_point(point):
    return [100 * point.x, -100 * point.y, 100 * point.z]

def upstream(socket, visited=None):
    if visited is None:
        visited = set()
    for link in socket.links:
        n = link.from_node
        if n in visited:
            continue
        visited.add(n)
        if n.type == 'TEX_IMAGE':
            return n.image
        for inp in n.inputs:
            found = upstream(inp, visited)
            if found:
                return found

images = {}
def record_material(mat):
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    out = dict(color=list(bsdf.inputs["Base Color"].default_value),
               alpha=bsdf.inputs["Alpha"].default_value,
               metal=bsdf.inputs["Metallic"].default_value,
               rough=bsdf.inputs["Roughness"].default_value,
               maps={})
    for key in ["Base Color", "Roughness", "Metallic", "Normal"]:
        img = upstream(bsdf.inputs[key])
        if img:
            if img.name not in images:
                name = "T_Flight_" + re.sub(r"[^a-zA-Z0-9_]", "_", Path(img.name).stem)
                path = OUT / (name + ".png")
                if img.packed_file and img.packed_file.data.startswith(b"\x89PNG"):
                    path.write_bytes(img.packed_file.data)
                else:
                    img.save(filepath=str(path))
                images[img.name] = name
            out["maps"][key] = images[img.name]
    return out

for obj in list(scene.objects):
    if obj.type not in ("MESH", "CURVE", "SURFACE", "FONT") or obj.hide_render:
        continue
    root = obj
    while root.parent and root.name not in parts:
        root = root.parent
    group = root.name if root.name in parts else "Body"
    parts[group].append(obj)

data = {"source_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(), "parts":{}, "materials":{}}
for material in bpy.data.materials:
    material.name = re.sub(r"[^a-zA-Z0-9_]", "_", material.name)
for group, originals in parts.items():
    name = "SM_" + group
    assert originals, group
    copies = []
    for obj in originals:
        evaluated = obj.evaluated_get(graph)
        mesh = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True, depsgraph=graph)
        if not len(mesh.polygons):
            continue
        transform = Matrix.Translation(-pivots[group]) @ evaluated.matrix_world
        mesh.transform(transform)
        if transform.to_3x3().determinant() < 0:
            mesh.flip_normals()
        if mesh.uv_layers.active:
            mesh.uv_layers.active.name = "UVMap"
        else:
            uv = mesh.uv_layers.new(name="UVMap")
            for poly in mesh.polygons:
                axes = [(1,2), (0,2), (0,1)][max(range(3), key=lambda k: abs(poly.normal[k]))]
                for i in poly.loop_indices:
                    point = mesh.vertices[mesh.loops[i].vertex_index].co
                    uv.data[i].uv = (point[axes[0]],point[axes[1]])
        mesh.update()
        copy = bpy.data.objects.new(obj.name + "_export", mesh)
        scene.collection.objects.link(copy)
        copies.append(copy)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in copies:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    if len(copies)>1:
        bpy.ops.object.join()
    bpy.ops.object.material_slot_remove_unused()
    export = bpy.context.view_layer.objects.active
    export.name = name
    mesh = export.data
    mesh.calc_loop_triangles()
    coords = [engine_point(v.co) for v in mesh.vertices]
    mats = []
    for mat in mesh.materials:
        assert mat, name
        if mat.name not in data["materials"]:
            data["materials"][mat.name] = record_material(mat)
        mats.append(mat.name)
    data["parts"][name] = dict(pivot=engine_point(pivots[group]), triangles=len(mesh.loop_triangles),
            minimum=list(map(min, zip(*coords))), maximum=list(map(max, zip(*coords))), materials=mats)
    print(name, data["parts"][name])
    assert "FINISHED" in bpy.ops.export_scene.fbx(filepath=str(OUT / (name+".fbx")), use_selection=True,
        object_types={"MESH"}, axis_forward="-Y", axis_up="Z", mesh_smooth_type="FACE",
        bake_anim=False, use_triangles=True, add_leaf_bones=False, path_mode="STRIP")
print("Flight materials", data["materials"])
(OUT / "manifest.json").write_text(json.dumps(data, indent=2))
print("FLIGHT_EXPORT_OK")


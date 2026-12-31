"""Build the low-cost Pipas plant trial from existing local atlas-backed FBXs."""
from pathlib import Path
import bmesh
import bpy
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "TreesV2"))
from wood import grow
import json
import random
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[4]
ASSETS = ROOT / "Assets/Environments/Street"
OUT = Path(__file__).resolve().parent / "fbx"
OUT.mkdir(parents=True, exist_ok=True)

SETS = {
    "SM_Oak": ("LandPlants/fbx/SM_LandRound", 4, "oak", "M_FoliageLand", "M_FoliageLandSolid", .55),
    "SM_Birch": ("LandPlants/fbx/SM_LandCork", 4, "birch", "M_FoliageLand", "M_BirchBark", .65),
    "SM_Cork": ("LandPlants/fbx/SM_LandCork", 4, "cork", "M_FoliageLand", "M_FoliageLandSolid", .65),
    "SM_Pine": ("LandPlants/fbx/SM_LandPine", 4, "pine", "M_FoliageLand", "M_FoliageLandSolid", .72),
    "SM_Olive": ("LotPlants/fbx/SM_LotOlive", 3, "olive", "M_Foliage", "M_FoliageSolid", .52),
    "SM_Rosemary": ("LandPlants/fbx/SM_LandHeath", 3, "rosemary", "M_FoliageLand", "M_FoliageLandSolid", None),
}

def deform(obj, kind):
    for vertex in obj.data.vertices:
        x, y, z = vertex.co
        if kind == "oak":
            canopy = max(0.0, min(1.0, (z - 120.0) / 360.0))
            vertex.co.x = x * (1.0 + .07 * canopy)
            vertex.co.y = y * (1.0 + .07 * canopy)
        elif kind == "birch":
            canopy = max(0.0, min(1.0, (z - 50.0) / 500.0))
            width = 1.0 - .18 * canopy
            radial = min(1.0, ((x / 260.0) ** 2 + (y / 220.0) ** 2) ** .5)
            drop = 52.0 * max(0.0, min(1.0, (z - 150.0) / 340.0)) * radial ** 1.7
            vertex.co.x = x * width
            vertex.co.y = y * width
            vertex.co.z = z * 1.16 - drop
        elif kind == "rosemary":
            vertex.co.x = x * 1.10
            vertex.co.y = y * 1.10
            vertex.co.z = z * .86

def remove_cores_and_layer_cards(mesh, solid_index, leaf_index, core_threshold, seed):
    bm = bmesh.new()
    bm.from_mesh(mesh.data)
    bm.faces.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.active
    assert uv_layer, "The atlas UV layer must be preserved."
    removed = [] if core_threshold is None else [f for f in bm.faces if f.material_index == solid_index and
        sum(loop[uv_layer].uv.y for loop in f.loops) / len(f.loops) > core_threshold]
    removed_tris = sum(len(f.verts) - 2 for f in removed)
    if removed:
        bmesh.ops.delete(bm, geom=removed, context="FACES_ONLY")
    bm.verts.ensure_lookup_table()
    orphans = [v for v in bm.verts if not v.link_faces]
    if orphans:
        bmesh.ops.delete(bm, geom=orphans, context="VERTS")
    bm.faces.ensure_lookup_table()
    cards = [f for f in bm.faces if f.material_index == leaf_index]
    rng = random.Random(seed)
    layered_count = round(len(cards) * .35)
    added_tris = 0
    for face in rng.sample(cards, min(layered_count, len(cards))):
        original = [face]
        result = bmesh.ops.duplicate(bm, geom=original)
        copies = [elem for elem in result["geom"] if isinstance(elem, bmesh.types.BMFace)]
        vertices = [elem for elem in result["geom"] if isinstance(elem, bmesh.types.BMVert)]
        if len(copies) != 1 or not vertices:
            continue
        centre = sum((v.co for v in vertices), vertices[0].co.copy() * 0.0) / len(vertices)
        normal = copies[0].normal.normalized()
        rotation = Matrix.Rotation(rng.uniform(-.35, .35), 3, normal)
        scale = rng.uniform(.72, .92)
        offset = normal * rng.uniform(2.0, 5.0)
        for vertex in vertices:
            vertex.co = centre + offset + rotation @ ((vertex.co - centre) * scale)
        added_tris += len(copies[0].verts) - 2
    bm.normal_update()
    bm.to_mesh(mesh.data)
    bm.free()
    mesh.data.update()
    return removed_tris, added_tris

report = {}
for index, (target, (source_stem, lod_count, kind, leaf_material, solid_material, threshold)) in enumerate(SETS.items()):
    report[target] = []
    for lod in range(lod_count):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        source = ASSETS / f"{source_stem}_L{lod}.fbx"
        bpy.ops.import_scene.fbx(filepath=str(source), use_custom_normals=True)
        meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
        assert len(meshes) == 1, (source.name, [obj.name for obj in meshes])
        mesh = meshes[0]
        slots = [mat.name if mat else "" for mat in mesh.data.materials]
        source_solid_material = "M_FoliageLandSolid" if kind == "birch" else solid_material
        assert source_solid_material in slots, (target, slots)
        leaf_index = slots.index(leaf_material) if leaf_material in slots else None
        solid_index = slots.index(source_solid_material)
        deform(mesh, kind)
        removed_tris = 0
        added_tris = 0
        if lod == 0 and leaf_index is not None:
            removed_tris, added_tris = remove_cores_and_layer_cards(mesh, solid_index, leaf_index, threshold, 9011 + index)
        if kind == "birch":
            mesh.data.materials[solid_index] = bpy.data.materials.get("M_BirchBark") or mesh.data.materials[solid_index].copy()
            mesh.data.materials[solid_index].name = "M_BirchBark"
        if threshold is not None:
            grow(mesh, kind, lod, "Trees")
        mesh.name = f"{target}_L{lod}"
        bounds = [[min(v.co[i] for v in mesh.data.vertices), max(v.co[i] for v in mesh.data.vertices)] for i in range(3)]
        tris = sum(len(poly.vertices) - 2 for poly in mesh.data.polygons)
        report[target].append({"tris": tris, "bounds_cm": bounds,
            "removed_core_triangles": removed_tris, "added_leaf_triangles": added_tris})
        bpy.ops.object.select_all(action="DESELECT")
        mesh.select_set(True)
        bpy.context.view_layer.objects.active = mesh
        dest = OUT / f"{target}_L{lod}.fbx"
        bpy.ops.export_scene.fbx(filepath=str(dest), use_selection=True, object_types={"MESH"},
            apply_unit_scale=True, use_mesh_modifiers=True, mesh_smooth_type="FACE",
            add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
        print(f"BUILT {dest.name} triangles={tris} removed_core={removed_tris} added_cards={added_tris}")

(Path(__file__).resolve().parent / "report.json").write_text(json.dumps(report, indent=2) + chr(10))






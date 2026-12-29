"""Build the Porto F1 pharmacy from the Blender triangle streams and collision manifest.
Use UnrealEditor-Cmd -ExecutePythonScript with the project test queue. No FBX axis guesses.
"""
from pathlib import Path
import json
import gzip
import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "Assets/Environments/Pharmacy"
SRC = BASE / "Hall"
TARGET = "/Game/Pryors/Environments/Pharmacy"
assets, edit, tools = ue.EditorAssetLibrary, ue.MaterialEditingLibrary, ue.AssetToolsHelpers.get_asset_tools()
meshes = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
assert meshes
prop = ue.MaterialProperty
manifest = json.loads((BASE / "surfaces/manifest.json").read_text())
with gzip.open(SRC / "geometry.json.gz", "rt") as file:
    rows = json.load(file)
import math
# Fit only the perimeter. The original street furniture belongs to the TestZone.
def fit(x,y,z):
    if abs(x)>1480: x=math.copysign(1480+(abs(x)-1480)*.194/.492,x)
    if y>1330: y=1330+(y-1330)*.199/.582
    if y<-1150: y=-1150+(y+1150)*1.999/3.984
    return [x,y,z]

del rows["sidewalk"]
for key,stream in rows.items():
    kept=[]
    for j in range(0,len(stream),25):
        tri=stream[j:j+25]
        if max(tri[2::8]) < -1490 and max(tri[3::8]) < 6:
            continue
        for i in (1,9,17):
            tri[i:i+3]=fit(*tri[i:i+3])
        kept.extend(tri)
    rows[key]=kept
slots = sorted(rows)
assert all(len(stream) % 25 == 0 for stream in rows.values())


def set_props(asset, **kwargs):
    for k, v in kwargs.items():
        asset.set_editor_property(k, v)
    return asset


def save(asset):
    assert assets.save_loaded_asset(asset, only_if_is_dirty=False), str(asset)


def existing(name):
    key = f"{TARGET}/{name}"
    return assets.load_asset(key) if assets.does_asset_exist(key) else None


def make_materials():
    shared = {"glass": "M_Pharmacy_Glass", "tube": "M_Pharmacy_Tube"}
    ready = {k: existing(shared.get(k, f"MI_Pharmacy_{k}")) for k in slots if k != "M_SteelProps"}
    if "M_SteelProps" in slots:
        ready["M_SteelProps"] = assets.load_asset("/Game/Pryors/Environments/Interiors/M_SteelProps")
    if all(ready.values()):
        return [ready[k] for k in slots]
    raise RuntimeError("Missing shared pharmacy material")


def geometry(level):
    mesh = ue.DynamicMesh()
    for index, key in enumerate(slots):
        points, normals, uv = [], [], []
        stream = rows[key]
        for offset in range(0, len(stream), 25):
            if stream[offset] < level:
                continue
            for i in (offset+1, offset+9, offset+17):
                points.append(ue.Vector(*stream[i:i+3]))
                normals.append(ue.Vector(*stream[i+3:i+6]))
                uv.append(ue.Vector2D(*stream[i+6:i+8]))
        if not points:
            # Keep material indices stable at all levels, as in the other town buildings.
            # Put the unused triangle inside the solid right party wall.
            z = 90 + index
            points = [ue.Vector(1484, 0, z), ue.Vector(1484, .5, z), ue.Vector(1484.5, 0, z)]
            normals = [ue.Vector(0, 0, 1)] * 3
            uv = [ue.Vector2D(0, 0), ue.Vector2D(0, 1), ue.Vector2D(1, 0)]
        buf = ue.GeometryScriptSimpleMeshBuffers()
        buf.vertices, buf.normals, buf.uv0 = points, normals, uv
        # Mirroring Blender X already made the triangles clockwise.
        buf.triangles = [ue.IntVector(j, j+1, j+2) for j in range(0, len(points), 3)]
        mesh.append_buffers_to_mesh(buf, index)
    return mesh


def main():
    ue.log("PORTO_F1_IMPORT begin")
    finishes = make_materials()
    ue.log("PORTO_F1_IMPORT materials ready")
    name = "SM_PortoF1"
    asset = existing(name)
    ok = ue.GeometryScriptOutcomePins.SUCCESS
    counts = []
    for level in range(3):
        mesh = geometry(level)
        counts.append(mesh.get_triangle_count())
        if not asset:
            options = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
            options.enable_collision = False
            asset, outcome = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh, TARGET+"/"+name, options)
            assert asset and outcome == ok
        opts, target = ue.GeometryScriptCopyMeshToAssetOptions(), ue.GeometryScriptMeshWriteLOD()
        opts.replace_materials, opts.new_materials, opts.new_material_slot_names = True, finishes, slots
        target.lod_index = level
        _, outcome = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh, asset, opts, target)
        assert outcome == ok
    assert meshes.set_lod_screen_sizes(asset, [1., .30, .125]) and meshes.get_lod_count(asset) == 3
    shapes = []
    for a, b, c, x, y, z in json.loads((BASE / "F1/collision_cm.json").read_text()):
        shapes.append(set_props(ue.KBoxElem(), center=ue.Vector((x+a)/2, (y+b)/2, (z+c)/2), x=x-a, y=y-b, z=z-c))
    body = asset.get_editor_property("body_setup")
    agg = set_props(body.get_editor_property("agg_geom"), box_elems=shapes, convex_elems=[])
    set_props(body, agg_geom=agg)
    save(asset)
    got = [asset.get_num_triangles(i) for i in range(3)]
    assert all(.97*y <= x <= y for x, y in zip(got, counts)), (got, counts)
    assert all(asset.get_material(i) for i in range(len(slots)))
    ue.log(f"PORTO_F1_IMPORT PASS triangles={got} boxes={len(shapes)} materials={len(slots)} bounds={asset.get_bounding_box()}")


main()

"""Import only the Porto H2 static shell, including fixed furniture."""
from pathlib import Path
import gzip
import json
import unreal as ue

SRC = Path(__file__).resolve().parent
TARGET = "/Game/Pryors/Environments/PortoH2"
assets = ue.EditorAssetLibrary
meshes = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
with gzip.open(SRC / "geometry.json.gz", "rt") as file:
    rows = json.load(file)
slots = sorted(rows)


def make_materials():
    result = []
    for key in slots:
        if key == "Pharmacy_glass":
            path = "Pharmacy/M_Pharmacy_Glass"
        elif key.startswith("Pharmacy_"):
            path = "Pharmacy/MI_" + key
        elif key.startswith("M_Home"):
            path = "Homes/MI_" + key[2:]
        else:
            path = "Interiors/" + key
        material = assets.load_asset("/Game/Pryors/Environments/" + path)
        assert material, path
        result.append(material)
    return result


def set_props(asset, **kwargs):
    for k, v in kwargs.items():
        asset.set_editor_property(k, v)
    return asset


def save(asset):
    assert assets.save_loaded_asset(asset, only_if_is_dirty=False), str(asset)


def existing(name):
    key = f"{TARGET}/{name}"
    return assets.load_asset(key) if assets.does_asset_exist(key) else None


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
            # Put the unused triangle inside the solid east wall.
            z = 90 + index
            points = [ue.Vector(790, 0, z), ue.Vector(790, .5, z), ue.Vector(790.5, 0, z)]
            normals = [ue.Vector(0, 0, 1)] * 3
            uv = [ue.Vector2D(0, 0), ue.Vector2D(0, 1), ue.Vector2D(1, 0)]
        buf = ue.GeometryScriptSimpleMeshBuffers()
        buf.vertices, buf.normals, buf.uv0 = points, normals, uv
        # The exporter already made the triangles clockwise.
        buf.triangles = [ue.IntVector(j, j+1, j+2) for j in range(0, len(points), 3)]
        mesh.append_buffers_to_mesh(buf, index)
    return mesh


def main():
    ue.log("PORTO_H2_IMPORT begin")
    finishes = make_materials()
    ue.log("PORTO_H2_IMPORT materials ready")
    name = "SM_PortoH2"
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
    for a, b, c, x, y, z in json.loads((SRC / "boxes.json").read_text()):
        shapes.append(set_props(ue.KBoxElem(), center=ue.Vector((x+a)/2, (y+b)/2, (z+c)/2), x=x-a, y=y-b, z=z-c))
    body = asset.get_editor_property("body_setup")
    agg = set_props(body.get_editor_property("agg_geom"), box_elems=shapes, convex_elems=[])
    set_props(body, agg_geom=agg)
    assert len(body.get_editor_property("agg_geom").get_editor_property("box_elems")) == 61
    save(asset)
    got = [asset.get_num_triangles(i) for i in range(3)]
    assert all(.97*y <= x <= y for x, y in zip(got, counts)), (got, counts)
    assert all(asset.get_material(i) for i in range(len(slots)))
    ue.log(f"PORTO_H2_IMPORT PASS triangles={got} boxes={len(shapes)} materials={len(slots)} bounds={asset.get_bounding_box()}")


main()

# Probe the imported package in the same queued editor. The map is never saved.
import runpy
runpy.run_path(str(SRC.parents[2] / "Tests/porto_h2.py"))

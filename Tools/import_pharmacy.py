"""Build the TestZone pharmacy from the Blender triangle streams and collision manifest.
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


def material(name):
    mat = existing(name)
    if mat:
        edit.delete_all_material_expressions(mat)
        return mat
    return tools.create_asset(name, TARGET, ue.Material, ue.MaterialFactoryNew())


def shader(mat, kind, x, y, **kwargs):
    return set_props(edit.create_material_expression(mat, kind, x, y), **kwargs)


def finish(mat):
    edit.set_material_usage(mat, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(mat)
    save(mat)
    return mat


def special(glass):
    mat = material("M_Pharmacy_Glass" if glass else "M_Pharmacy_Tube")
    set_props(mat, shading_model=ue.MaterialShadingModel.MSM_UNLIT)
    colour = ue.LinearColor(.28, .40, .42, 1) if glass else ue.LinearColor(3.2, 2.88, 2.40, 1)
    light = shader(mat, ue.MaterialExpressionConstant3Vector, -410, 0, constant=colour)
    assert edit.connect_material_property(light, "", prop.MP_EMISSIVE_COLOR)
    if glass:
        set_props(mat, blend_mode=ue.BlendMode.BLEND_TRANSLUCENT)
        alpha = shader(mat, ue.MaterialExpressionConstant, -410, 220, r=.14)
        assert edit.connect_material_property(alpha, "", prop.MP_OPACITY)
    return finish(mat)


def maps(key):
    out = {}
    for kind, compression in [("basecolor", "TC_DEFAULT"), ("normal", "TC_NORMALMAP"), ("orm", "TC_MASKS")]:
        path = BASE / "surfaces/maps" / Path(manifest[key][kind]).name
        assert path.is_file(), path
        task = set_props(ue.AssetImportTask(), filename=str(path), destination_path=TARGET, automated=True,
                         replace_existing=True, save=False)
        tools.import_asset_tasks([task])
        tex = existing(path.stem)
        assert tex, (key, kind, task.get_editor_property("imported_object_paths"))
        set_props(tex, srgb=kind == "basecolor", compression_settings=getattr(ue.TextureCompressionSettings, compression),
                  flip_green_channel=kind == "normal")
        save(tex)
        out[kind] = tex
    return out


def master(first):
    mat = material("M_Pharmacy_Surface")
    pins = {}
    for i, (kind, sampler) in enumerate([("basecolor", "COLOR"), ("normal", "NORMAL"), ("orm", "MASKS")]):
        pins[kind] = shader(mat, ue.MaterialExpressionTextureSampleParameter2D, -600, i * 320,
                            parameter_name=kind, texture=first[kind],
                            sampler_type=getattr(ue.MaterialSamplerType, "SAMPLERTYPE_" + sampler))
    for k, pin, field in [("basecolor", "RGB", prop.MP_BASE_COLOR), ("normal", "RGB", prop.MP_NORMAL),
                          ("orm", "R", prop.MP_AMBIENT_OCCLUSION), ("orm", "G", prop.MP_ROUGHNESS),
                          ("orm", "B", prop.MP_METALLIC)]:
        assert edit.connect_material_property(pins[k], pin, field)
    # A small diffuse contribution keeps the interior readable on the SM5 no-GI map.
    glow = shader(mat, ue.MaterialExpressionScalarParameter, -625, 970, parameter_name="Ambient", default_value=.016)
    mul = shader(mat, ue.MaterialExpressionMultiply, -275, 845)
    assert edit.connect_material_expressions(pins["basecolor"], "RGB", mul, "A")
    assert edit.connect_material_expressions(glow, "", mul, "B")
    assert edit.connect_material_property(mul, "", prop.MP_EMISSIVE_COLOR)
    return finish(mat)


def make_materials():
    shared = {"glass": "M_Pharmacy_Glass", "tube": "M_Pharmacy_Tube"}
    ready = {k: existing(shared.get(k, f"MI_Pharmacy_{k}")) for k in slots if k != "M_SteelProps"}
    if "M_SteelProps" in slots:
        ready["M_SteelProps"] = assets.load_asset("/Game/Pryors/Environments/Interiors/M_SteelProps")
    if all(ready.values()):
        return [ready[k] for k in slots]
    sheets = {key: maps(key) for key in slots if key not in ("M_SteelProps", "glass", "tube")}
    base = master(sheets["granite"])
    ready = {"M_SteelProps": assets.load_asset("/Game/Pryors/Environments/Interiors/M_SteelProps"),
             "glass": special(True), "tube": special(False)}
    for key, textures in sheets.items():
        name = f"MI_Pharmacy_{key}"
        item = existing(name) or tools.create_asset(name, TARGET, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
        edit.set_material_instance_parent(item, base)
        for k, tex in textures.items():
            edit.set_material_instance_texture_parameter_value(item, k, tex)
        strength = .19 if key in ("floor", "wood", "boards", "plaster", "paint") else .043
        edit.set_material_instance_scalar_parameter_value(item, "Ambient", strength)
        edit.update_material_instance(item)
        save(item)
        ready[key] = item
    assert all(ready[k] for k in slots), ready
    return [ready[k] for k in slots]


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
            points = [ue.Vector(1490, 0, z), ue.Vector(1490, .5, z), ue.Vector(1490.5, 0, z)]
            normals = [ue.Vector(0, 0, 1)] * 3
            uv = [ue.Vector2D(0, 0), ue.Vector2D(0, 1), ue.Vector2D(1, 0)]
        buf = ue.GeometryScriptSimpleMeshBuffers()
        buf.vertices, buf.normals, buf.uv0 = points, normals, uv
        # Mirroring Blender X already made the triangles clockwise.
        buf.triangles = [ue.IntVector(j, j+1, j+2) for j in range(0, len(points), 3)]
        mesh.append_buffers_to_mesh(buf, index)
    return mesh


def main():
    ue.log("PHARMACY_IMPORT begin")
    finishes = make_materials()
    ue.log("PHARMACY_IMPORT materials ready")
    name = "SM_PharmacyHall"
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
    save(asset)
    got = [asset.get_num_triangles(i) for i in range(3)]
    assert all(.97*y <= x <= y for x, y in zip(got, counts)), (got, counts)
    assert all(asset.get_material(i) for i in range(len(slots)))
    ue.log(f"PHARMACY_IMPORT PASS triangles={got} boxes={len(shapes)} materials={len(slots)} bounds={asset.get_bounding_box()}")


main()

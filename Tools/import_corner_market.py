"""Import the TestZone grocer. Run through RunTest with -ExecutePythonScript, in Development.

The model sources use metres in Blender, centimetres in the manifests,
with Blender (x, -y, z) corresponding to Unreal (x, y, z).
"""
import json
import os
import re
from pathlib import Path

import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Assets/Environments/CornerMarket"
DEST = "/Game/Pryors/Environments/Interiors/CornerMarket"
LIB, EDIT = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
SM = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
assert SM, "Use -ExecutePythonScript"
ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
P = ue.MaterialProperty
loaded = {}


def put(obj, **props):
    for key, value in props.items():
        obj.set_editor_property(key, value)
    return obj


def asset(path, name, options=None):
    assert path.is_file(), path
    task = put(ue.AssetImportTask(), filename=str(path), destination_path=DEST, destination_name=name,
               automated=True, save=False, replace_existing=True, replace_existing_settings=True)
    if options:
        put(task, options=options)
    TOOLS.import_asset_tasks([task])
    assert task.get_editor_property("imported_object_paths"), path
    value = LIB.load_asset(f"{DEST}/{name}")
    assert value, path
    return value


def texture(path, tag, directx):
    path = path.resolve()
    key = path, tag, directx
    if key not in loaded:
        tname = re.sub(r"[^a-zA-Z0-9_]", "_", path.stem)
        name = f"T_Market_{tname}_{tag}"
        tex = asset(path, name)
        c = ue.TextureCompressionSettings
        compression = {"base": c.TC_DEFAULT, "normal": c.TC_NORMALMAP, "orm": c.TC_MASKS}
        put(tex, srgb=tag == "base", compression_settings=compression[tag],
            flip_green_channel=tag == "normal" and not directx)
        assert LIB.save_loaded_asset(tex, False)
        loaded[key] = tex
    return loaded[key]


def material(folder, slot, spec):
    if "unreal" in spec:
        result = LIB.load_asset(spec["unreal"])
        assert result, spec
        return result
    name = f"M_CM_{folder.name}_{slot}"
    path = f"{DEST}/{name}"
    if LIB.does_asset_exist(path):
        mat = LIB.load_asset(path)
        EDIT.delete_all_material_expressions(mat)
    else:
        mat = TOOLS.create_asset(name, DEST, ue.Material, ue.MaterialFactoryNew())
    glass = spec.get("glass", False)
    put(mat, blend_mode=ue.BlendMode.BLEND_TRANSLUCENT if glass else ue.BlendMode.BLEND_OPAQUE,
        two_sided=bool(glass or spec.get("two_sided", False)))

    def node(cls, x, y, **props):
        return put(EDIT.create_material_expression(mat, cls, x, y), **props)

    def rgb(value, x, y):
        return node(ue.MaterialExpressionConstant3Vector, x, y, constant=ue.LinearColor(*value[:3], 1))

    def link(source, prop, pin=""):
        assert EDIT.connect_material_property(source, pin, prop), (name, pin, prop)

    tags = ue.MaterialSamplerType
    kinds = {"base": tags.SAMPLERTYPE_COLOR, "normal": tags.SAMPLERTYPE_NORMAL, "orm": tags.SAMPLERTYPE_MASKS}
    maps = {}
    for i, tag in enumerate(kinds):
        if tag in spec:
            file = folder / spec[tag]
            dx = tag == "normal" and (spec.get("normal_dx", False) or file.stem.lower().endswith("_dx"))
            maps[tag] = node(ue.MaterialExpressionTextureSample, -900, i*360, texture=texture(file, tag, dx),
                             sampler_type=kinds[tag])
    if "base" in maps:
        if "color" in spec:
            mul = node(ue.MaterialExpressionMultiply, -400, 0)
            assert EDIT.connect_material_expressions(maps["base"], "RGB", mul, "A")
            assert EDIT.connect_material_expressions(rgb(spec["color"], -660, 240), "", mul, "B")
            link(mul, P.MP_BASE_COLOR)
        else:
            link(maps["base"], P.MP_BASE_COLOR, "RGB")
    else:
        link(rgb(spec.get("color", [.44, .54, .58]), -450, 0), P.MP_BASE_COLOR)
    if "normal" in maps:
        link(maps["normal"], P.MP_NORMAL, "RGB")
    if "orm" in maps:
        for pin, prop in [("R", P.MP_AMBIENT_OCCLUSION), ("G", P.MP_ROUGHNESS), ("B", P.MP_METALLIC)]:
            link(maps["orm"], prop, pin)
    else:
        link(node(ue.MaterialExpressionConstant, -400, 300, r=spec.get("roughness", .09 if glass else .6)), P.MP_ROUGHNESS)
        if "metallic" in spec:
            link(node(ue.MaterialExpressionConstant, -400, 450, r=spec["metallic"]), P.MP_METALLIC)
    if glass:
        link(node(ue.MaterialExpressionConstant, -400, 560, r=spec.get("opacity", .12)), P.MP_OPACITY)
    if "emissive" in spec:
        link(rgb(spec["emissive"], -400, 700), P.MP_EMISSIVE_COLOR)
    EDIT.set_material_usage(mat, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    # UE 5.9 rejects explicit shader compilation in an editor without a renderer.
    # Save the graph here. The rendered Development test loads and compiles it.
    if "-nullrhi" not in ue.SystemLibrary.get_command_line().lower():
        EDIT.recompile_material(mat)
    assert LIB.save_loaded_asset(mat, False)
    return mat


def piece(family, name):
    folder = SOURCE / family
    data = json.loads((folder / "manifest.json").read_text(encoding="utf-8-sig"))
    row = name.startswith("SM_MarketRow")
    if family in ("Hall", "K1"):
        mats = {k: LIB.load_asset(v.get("unreal", f"{DEST}/M_CM_Architecture_{k}"))
                for k, v in data["materials"].items()}
        assert all(mats.values()), "Import Architecture before Hall"
    elif row or family == "Displays":
        mats = {"CornerStock": LIB.load_asset(f"{DEST}/M_CM_Stock_CornerStock")}
        assert mats["CornerStock"], "Import Stock before the shelf rows"
        if family == "Displays":
            data = data["pieces"][name]
    else:
        mats = {k: material(folder, k, v) for k, v in data["materials"].items()}
    options = put(ue.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True,
                  mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH, import_as_skeletal=False,
                  import_materials=False, import_textures=False, import_animations=False)
    put(options.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, build_nanite=False,
        generate_lightmap_u_vs=False, convert_scene=True, force_front_x_axis=False,
        normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    obj = asset(folder / f"{name}.fbx", name, options)
    for level in [1, 2]:
        file = folder / f"{name}_LOD{level}.fbx"
        if file.is_file():
            assert SM.import_lod(obj, level, str(file)) == level
    count = SM.get_lod_count(obj)
    if count == 3:
        assert SM.set_lod_screen_sizes(obj, data.get("screens", [1., .32, .12]))
    slots = [str(m.get_editor_property("material_slot_name")).split(".")[0]
             for m in obj.get_editor_property("static_materials")]
    ue.log(f"CORNER_MARKET {name} slots={slots}")
    if len(mats) == len(slots) == 1:
        # A single FBX material can come back as the default slot on reimport.
        slots = list(mats)
    for index, slot in enumerate(slots):
        assert slot in mats, (slot, list(mats))
        obj.set_material(index, mats[slot])
    assert slots and not set(mats).difference(slots), (name, slots)
    boxes = []
    for x, y, z, w, d, h in ([] if row else data.get("boxes", [])):
        assert min(w, d, h) > 0
        boxes.append(put(ue.KBoxElem(), center=ue.Vector(x, y, z), x=w, y=d, z=h))
    assert boxes or row or family == "Bottle" or name.startswith("SM_MarketGoods_")
    body = obj.get_editor_property("body_setup")
    agg = body.get_editor_property("agg_geom")
    if data.get("collision"):
        # The last hull is the pitched roof. Duplicating the walls as boxes would add a second hit.
        hulls = agg.get_editor_property("convex_elems")
        assert len(hulls) == len(data["collision"]), (len(hulls), len(data["collision"]))
    else:
        put(agg, box_elems=boxes, convex_elems=[])
    put(body, agg_geom=agg)
    assert LIB.save_loaded_asset(obj, False)
    b = obj.get_bounding_box()
    tris = [obj.get_num_triangles(i) for i in range(count)]
    ue.log(f"CORNER_MARKET {name} bounds={b.min}..{b.max} tris={tris} boxes={len(boxes)}")
    # Asymmetric details above the pavement and outdoor fruit verify the front axis.
    if family == "Architecture":
        assert 580 < b.max.y < 700 and -550 < b.min.y < -440 and 600 < b.max.z < 1100
    if row:
        assert b.min.z > -.01 and b.max.z < 31 and -52 < b.min.y < b.max.y < 52
    elif family == "Stock":
        assert b.max.y > 510 and b.min.y > -450 and b.max.z < 312
    if family == "Bottle":
        assert 21 < b.max.z < 26 and abs(b.min.z) < .1
    if family in ("Hall", "K1"):
        if family == "K1":
            assert 1039 < b.max.y < 1041 and -912 < b.min.y < -900 and 1309 < b.max.x < 1311
        else:
            assert 1550 < b.max.y < 1750 and b.min.y < -1480 and b.max.x >= 1800
    if family == "Displays":
        assert abs(b.min.z) < .2 and count == 3, name
        assert abs(b.max.z - data["size_cm"][2]) < .5, name
    ue.log(f"CORNER_MARKET PASS {name}")


if os.getenv("MARKET_GROUP") == "K1":
    piece("K1", "SM_K1Hall")

for group, mesh in [("Architecture", "SM_CornerMarket"), ("Stock", "SM_CornerStock"), ("Bottle", "SM_MarketBottle")]:
    if not os.getenv("MARKET_GROUP") or os.getenv("MARKET_GROUP") == group:
        piece(group, mesh)
if os.getenv("MARKET_GROUP") in (None, "Rows"):
    for variant in range(4):
        piece("Stock", f"SM_MarketRow{variant}")
if os.getenv("MARKET_GROUP") in (None, "Expansion"):
    piece("Hall", "SM_MarketHall")
    for mesh in json.loads((SOURCE / "Displays/manifest.json").read_text(encoding="utf-8-sig"))["pieces"]:
        piece("Displays", mesh)
ue.log("CORNER_MARKET IMPORT DONE")

"""Import the assembled brick owner's house into /Game/Pryors/Environments/Homes/Brick.

Run inside Unreal Editor with -ExecutePythonScript. Safe to repeat.
"""
from pathlib import Path
import json
import os
import unreal as u

HERE = Path(__file__).resolve().parent
DEST = "/Game/Pryors/Environments/Homes/Brick"
TOOLS = u.AssetToolsHelpers.get_asset_tools()
LIB = u.EditorAssetLibrary
EDIT = u.MaterialEditingLibrary
SM = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
assert SM, "Use -ExecutePythonScript so the static mesh editor subsystem exists"
u.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
C, S, P = u.TextureCompressionSettings, u.MaterialSamplerType, u.MaterialProperty


def put(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def import_file(file, name, options=None):
    task = put(u.AssetImportTask(), filename=str(file), destination_path=DEST,
               destination_name=name, automated=True, save=False,
               replace_existing=True, replace_existing_settings=True)
    if options:
        put(task, options=options)
    TOOLS.import_asset_tasks([task])
    asset = LIB.load_asset(f"{DEST}/{name}")
    assert asset, (file, name)
    return asset


def texture(family, tag):
    compression = {"BaseColor": C.TC_DEFAULT, "Normal": C.TC_NORMALMAP, "ORM": C.TC_MASKS}[tag]
    name = f"T_Brick{family}_{tag}"
    image = import_file(HERE / "tex" / f"T_{family}_{tag}.png", name)
    put(image, srgb=(tag == "BaseColor"), compression_settings=compression,
        flip_green_channel=(tag == "Normal"))
    assert LIB.save_loaded_asset(image, False)
    return image


def material(family):
    name = f"M_Brick{family}"
    path = f"{DEST}/{name}"
    if LIB.does_asset_exist(path):
        result = LIB.load_asset(path)
        EDIT.delete_all_material_expressions(result)
    else:
        result = TOOLS.create_asset(name, DEST, u.Material, u.MaterialFactoryNew())
    put(result, two_sided=(family == "OldMarks"))
    if family == "OldMarks":
        put(result, blend_mode=u.BlendMode.BLEND_TRANSLUCENT,
            translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE)
    node = lambda kind, x, y, **values: put(EDIT.create_material_expression(result, kind, x, y), **values)
    def connect(a, out, b, inp):
        assert EDIT.connect_material_expressions(a, out, b, inp), (family, out, inp)
    def output(a, pin, prop):
        assert EDIT.connect_material_property(a, pin, prop), (family, pin, prop)
    maps = {tag: node(u.MaterialExpressionTextureSample, -900, i*300,
                      texture=texture(family, tag), sampler_type=sample)
            for i, (tag, sample) in enumerate((
                ("BaseColor", S.SAMPLERTYPE_COLOR),
                ("Normal", S.SAMPLERTYPE_NORMAL),
                ("ORM", S.SAMPLERTYPE_MASKS)))}
    vertex = node(u.MaterialExpressionVertexColor, -650, 540)
    colour = node(u.MaterialExpressionMultiply, -350, 0)
    connect(maps["BaseColor"], "RGB", colour, "A")
    connect(vertex, "RGB", colour, "B")
    output(colour, "", P.MP_BASE_COLOR)
    output(maps["Normal"], "RGB", P.MP_NORMAL)
    output(maps["ORM"], "G", P.MP_ROUGHNESS)
    output(maps["ORM"], "B", P.MP_METALLIC)
    if family == "OldMarks":
        output(maps["BaseColor"], "A", P.MP_OPACITY)
    else:
        output(maps["ORM"], "R", P.MP_AMBIENT_OCCLUSION)
    if family == "OldRoom":
        # Here the vertex colour is only the light of the laptop screen.
        output(maps["BaseColor"], "RGB", P.MP_BASE_COLOR)
        glow = node(u.MaterialExpressionMultiply, -350, 500)
        connect(maps["BaseColor"], "RGB", glow, "A")
        connect(vertex, "R", glow, "B")
        output(glow, "", P.MP_EMISSIVE_COLOR)
    EDIT.set_material_usage(result, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    EDIT.recompile_material(result)
    assert LIB.save_loaded_asset(result, False)
    return result


def main():
    manifest = json.loads((HERE / "plan/build.json").read_text(encoding="utf-8"))
    families = sorted({slot[2:] for group in manifest["buckets"].values()
                       for slot in group["LOD0"]["materials"]})
    props_only = os.environ.get("BRICK_PROPS_ONLY") == "1"
    looks = {family: LIB.load_asset(f"{DEST}/M_Brick{family}") if props_only else material(family)
             for family in families}
    assert all(looks.values())
    names = sorted(manifest["buckets"])
    assert names == ["_Brick", "_Glass", "_Props", "_Trim", "_Wall"], names
    groups = manifest["buckets"] | manifest["moving"]
    for suffix in (["_Props"] if props_only else names + sorted(manifest["moving"])):
        asset_name = f"SM_Brick{suffix}"
        opts = put(u.FbxImportUI(), automated_import_should_detect_type=False,
                   import_mesh=True, import_as_skeletal=False,
                   mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,
                   import_materials=False, import_textures=False, import_animations=False)
        put(opts.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False,
            generate_lightmap_u_vs=False, build_nanite=False,
            normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,
            vertex_color_import_option=u.VertexColorImportOption.REPLACE)
        mesh = import_file(HERE / "fbx" / f"{asset_name}_LOD0.fbx", asset_name, opts)
        for lod in (1, 2):
            assert SM.import_lod(mesh, lod, str(HERE / "fbx" / f"{asset_name}_LOD{lod}.fbx")) == lod
        for index, slot in enumerate(mesh.get_editor_property("static_materials")):
            imported = str(slot.get_editor_property("imported_material_slot_name"))
            assert imported.startswith("M_"), (asset_name, imported)
            family = imported[2:]
            assert family in looks, (asset_name, imported, families)
            mesh.set_material(index, looks[family])
        assert SM.set_lod_screen_sizes(mesh, [1.0, .55, .2])
        assert SM.get_lod_count(mesh) == 3
        assert LIB.save_loaded_asset(mesh, False)
        actual = [mesh.get_num_triangles(i) for i in range(3)]
        expected = [groups[suffix][f"LOD{i}"]["triangles"] for i in range(3)]
        assert actual == expected, (asset_name, actual, expected)
        u.log(f"HOME_BRICK {asset_name} tris={actual}")
    u.log("HOME_BRICK_IMPORT PASS")
    u.SystemLibrary.quit_editor()


main()


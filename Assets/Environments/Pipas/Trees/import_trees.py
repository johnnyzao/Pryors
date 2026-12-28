"""Import the atlas-backed Pipas vegetation pilot into Unreal Development."""
from pathlib import Path
import json
import unreal as u

ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
SRC = ROOT / "Assets/Environments/Pipas/Trees"
DEST = "/Game/Pryors/Environments/Pipas/Trees"
SHARED = "/Game/Pryors/Environments/Plants"
LIB = u.EditorAssetLibrary
TOOLS = u.AssetToolsHelpers.get_asset_tools()
EDIT = u.MaterialEditingLibrary
SM = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
assert SM, "Use Unreal Editor with -ExecutePythonScript."

def put(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj

def load_mesh(file, name):
    task = put(u.AssetImportTask(), filename=str(file), destination_path=DEST,
        destination_name=name, automated=True, save=False, replace_existing=True,
        replace_existing_settings=True)
    opt = put(u.FbxImportUI(), automated_import_should_detect_type=False,
        import_mesh=True, import_as_skeletal=False,
        mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,
        import_materials=False, import_textures=False, import_animations=False)
    put(opt.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False,
        generate_lightmap_u_vs=False, build_nanite=False,
        normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    put(task, options=opt)
    TOOLS.import_asset_tasks([task])
    mesh = LIB.load_asset(f"{DEST}/{name}")
    assert mesh, file
    return mesh

def birch_bark():
    name = "M_BirchBark"
    path = f"{DEST}/{name}"
    material = LIB.load_asset(path)
    if not material:
        material = TOOLS.create_asset(name, DEST, u.Material, u.MaterialFactoryNew())
    EDIT.delete_all_material_expressions(material)
    put(material, blend_mode=u.BlendMode.BLEND_OPAQUE, two_sided=False)
    node = lambda cls, x, y, **values: put(EDIT.create_material_expression(material, cls, x, y), **values)
    join = lambda a, pin, b, target: EDIT.connect_material_expressions(a, pin, b, target)
    output = lambda a, pin, prop: EDIT.connect_material_property(a, pin, prop)
    sample = node(u.MaterialExpressionTextureSample, -1000, 0,
        texture=LIB.load_asset(f"{SHARED}/T_FoliageLandSolid_BaseColor"),
        sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR)
    pale = node(u.MaterialExpressionConstant3Vector, -700, 220,
        constant=u.LinearColor(.61, .60, .55))
    uv = node(u.MaterialExpressionTextureCoordinate, -1000, 760, coordinate_index=0)
    vcoord = node(u.MaterialExpressionComponentMask, -760, 760,
        r=False, g=True, b=False, a=False)
    join(uv, "", vcoord, "Input")
    threshold = node(u.MaterialExpressionConstant, -760, 980, r=.65)
    delta = node(u.MaterialExpressionSubtract, -500, 760)
    join(threshold, "", delta, "A")
    join(vcoord, "", delta, "B")
    span = node(u.MaterialExpressionMultiply, -280, 760, const_b=1000.0)
    join(delta, "", span, "A")
    alpha = node(u.MaterialExpressionSaturate, -80, 760)
    join(span, "", alpha, "Input")
    colour = node(u.MaterialExpressionLinearInterpolate, -320, 0)
    join(sample, "RGB", colour, "A")
    join(pale, "", colour, "B")
    join(alpha, "", colour, "Alpha")
    output(colour, "", u.MaterialProperty.MP_BASE_COLOR)
    normal = node(u.MaterialExpressionTextureSample, -1000, 340,
        texture=LIB.load_asset(f"{SHARED}/T_FoliageLandSolid_Normal"),
        sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    output(normal, "RGB", u.MaterialProperty.MP_NORMAL)
    orm = node(u.MaterialExpressionTextureSample, -1000, 1120,
        texture=LIB.load_asset(f"{SHARED}/T_FoliageLandSolid_ORM"),
        sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    output(orm, "R", u.MaterialProperty.MP_AMBIENT_OCCLUSION)
    output(orm, "G", u.MaterialProperty.MP_ROUGHNESS)
    output(orm, "B", u.MaterialProperty.MP_METALLIC)
    EDIT.set_material_usage(material, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    EDIT.recompile_material(material)
    assert LIB.save_loaded_asset(material, False)
    return material

MAT = {}
for key in ("M_FoliageLand", "M_FoliageLandSolid", "M_Foliage", "M_FoliageSolid"):
    MAT[key] = LIB.load_asset(f"{SHARED}/{key}")
MAT["M_BirchBark"] = birch_bark()
assert all(MAT.values()), "Approved shared foliage materials must be present."
REPORT = json.loads((SRC / "report.json").read_text())

SPECIES = [
    ("SM_Oak", 4, [1.0, .30, .09, .035], ("M_FoliageLand", "M_FoliageLandSolid"), (40, 40, 170, 0)),
    ("SM_Birch", 4, [1.0, .30, .09, .035], ("M_FoliageLand", "M_BirchBark"), (72, 72, 190, 0)),
    ("SM_Cork", 4, [1.0, .30, .09, .035], ("M_FoliageLand", "M_FoliageLandSolid"), (72, 72, 190, 0)),
    ("SM_Pine", 4, [1.0, .30, .09, .04], ("M_FoliageLand", "M_FoliageLandSolid"), (52, 48, 380, 7)),
    ("SM_Olive", 3, [1.0, .30, .09], ("M_Foliage", "M_FoliageSolid"), (44, 44, 185, 0)),
    ("SM_Rosemary", 3, [1.0, .10, .035], ("M_FoliageLand", "M_FoliageLandSolid"), None),
]

for name, count, screens, slots_expected, collision in SPECIES:
    mesh = load_mesh(SRC / "fbx" / f"{name}_L0.fbx", name)
    for lod in range(1, count):
        actual = SM.import_lod(mesh, lod, str(SRC / "fbx" / f"{name}_L{lod}.fbx"))
        assert actual == lod, (name, lod, actual)
    slots = [str(slot.get_editor_property("material_slot_name")).split(".")[0]
        for slot in mesh.get_editor_property("static_materials")]
    assert slots == list(slots_expected), (name, slots)
    for index, key in enumerate(slots):
        mesh.set_material(index, MAT[key])
    assert SM.set_lod_screen_sizes(mesh, screens)
    assert SM.get_lod_count(mesh) == count

    body = mesh.get_editor_property("body_setup")
    boxes = []
    if collision:
        width, depth, height, centre_x = collision
        boxes = [put(u.KBoxElem(), center=u.Vector(centre_x, 0, height / 2),
                     x=width, y=depth, z=height)]
    geometry = body.get_editor_property("agg_geom")
    put(geometry, box_elems=boxes, convex_elems=[])
    put(body, agg_geom=geometry)
    assert LIB.save_loaded_asset(mesh, False)

    got = [mesh.get_num_triangles(index) for index in range(count)]
    expected = [entry["tris"] for entry in REPORT[name]]
    assert got == expected, (name, got, expected)
    bounds = mesh.get_bounding_box()
    used = [[SM.get_lod_material_slot(mesh, lod, section)
        for section in range(mesh.get_num_sections(lod))] for lod in range(count)]
    box_count = len(body.get_editor_property("agg_geom").get_editor_property("box_elems"))
    assert box_count == (1 if collision else 0), (name, box_count)
    u.log(f"PIPAS_TREE {name} triangles={got} slots={slots} used={used} "
          f"bounds={bounds.min.to_tuple()}:{bounds.max.to_tuple()} "
          f"screen={SM.get_lod_screen_sizes(mesh)} collision={collision}")

u.log("PIPAS_TREES_IMPORT PASS")


"""Import the drawn textures of one car and make its MI_Car_<car>. "materials" instead of a car makes M_CarBody and M_CarLens again.
"sturm" rebuilds the approved Sturm coat from the installed atlas without reimporting textures.
"skins" makes M_CarSkin and every MI_Skin_<skin>, from Assets/Vehicles/<Car>/Skins, made by Tools/Atelier/CarBody/skin.py. It leaves the plain cars alone.

Run it with Tools/Atelier/CarBody/import_atlas.ps1 <car>, one at a time. Sources: Assets/Vehicles/<Car>/Atlas, made by Tools/Atelier/CarBody/game_car.py.
"""
import json
import os
from pathlib import Path

import unreal as u

ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
DIR = "/Game/Pryors/Art/Vehicles"
lib, edit, prop, S = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.MaterialProperty, u.MaterialSamplerType
tools = u.AssetToolsHelpers.get_asset_tools()
C = u.TextureCompressionSettings
KINDS = dict(Base=(True, C.TC_BC7, S.SAMPLERTYPE_COLOR), Normal=(False, C.TC_NORMALMAP, S.SAMPLERTYPE_NORMAL), Mask=(False, C.TC_BC7, S.SAMPLERTYPE_LINEAR_COLOR))
lib.make_directory(DIR + "/Atlas")
cars = {}
wanted = os.environ["PRYORS_CAR"]
materials, skins = wanted == "materials", wanted == "skins"
if wanted == "sturm":
    cars["lambo"] = {kind: lib.load_asset(f"{DIR}/Atlas/T_Lambo_{kind}") for kind in KINDS}
    assert all(cars["lambo"].values())
for folder in [] if skins or wanted == "sturm" else sorted((ROOT / "Assets/Vehicles").glob("*/Atlas")):
    car = folder.parent.name.lower()
    if not materials and car != wanted:
        continue
    cars[car] = {}
    for kind, (srgb, packed, _) in KINDS.items():
        name = f"T_{folder.parent.name}_{kind}"
        task = u.AssetImportTask()
        for k, v in dict(filename=str(folder / f"{name}.png"), destination_path=DIR + "/Atlas", destination_name=name, automated=True, replace_existing=True, save=False).items():
            task.set_editor_property(k, v)
        tools.import_asset_tasks([task])
        t = lib.load_asset(f"{DIR}/Atlas/{name}")
        t.set_editor_property("compression_settings", packed)
        t.set_editor_property("srgb", srgb)
        t.set_editor_property("lod_group", u.TextureGroup.TEXTUREGROUP_VEHICLE_NORMAL_MAP if kind == "Normal" else u.TextureGroup.TEXTUREGROUP_VEHICLE)
        if kind == "Normal":
            t.set_editor_property("flip_green_channel", False)  # drawn with green down already
        assert lib.save_loaded_asset(t, False)
        cars[car][kind] = t
assert cars or skins, wanted


def material(name, folder=DIR):
    path = f"{folder}/{name}"
    if lib.does_asset_exist(path):
        m = lib.load_asset(path)
        edit.delete_all_material_expressions(m)
        return m
    return tools.create_asset(name, folder, u.Material, u.MaterialFactoryNew())


def node(mat, kind, x, y, **values):
    e = edit.create_material_expression(mat, kind, x, y)
    for k, v in values.items():
        e.set_editor_property(k, v)
    return e


def custom(mat, code, size, x, y, **inputs):
    pins = []
    for name in inputs:
        pin = u.CustomInput()
        pin.set_editor_property("input_name", name)
        pins.append(pin)
    e = node(mat, u.MaterialExpressionCustom, x, y, inputs=pins, code=code, output_type=getattr(u.CustomMaterialOutputType, "CMOT_FLOAT%d" % size))
    for name, (source, pin) in inputs.items():
        assert edit.connect_material_expressions(source, pin, e, name), name
    return e


def finish(mat, links):
    for e, pin, p in links:
        assert edit.connect_material_property(e, pin, getattr(prop, "MP_" + p)), p
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat, False)
    s = edit.get_statistics(mat)
    print("BODY", mat.get_name(), "pixel", s.num_pixel_shader_instructions, "samples", s.num_pixel_texture_samples)


def linear(colour):
    part = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return u.LinearColor(*(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in part), 1)


def skin_material():
    """M_CarBody under a drawn skin. The second UV is the place on the sheet, centred on zero; -2 is the trim, -3 the cabin, -4 nothing. No coat: the skin covers it."""
    found = [(p, json.loads(p.read_text("utf8"))) for p in sorted((ROOT / "Assets/Vehicles").glob("*/Skins/*.json"))]
    selected = os.environ.get("PRYORS_SKIN_FILTER", "").split()
    if selected:
        found = [(path, own) for path, own in found if path.stem in selected]
        assert {path.stem for path, _ in found} == set(selected)
    assert found
    lib.make_directory(DIR + "/Skins")
    sheets = {}
    for path, own in found:
        name = f"T_Skin_{path.stem}"
        task = u.AssetImportTask()
        for k, v in dict(filename=str(path.parent / f"{name}.png"), destination_path=DIR + "/Skins", destination_name=name, automated=True, replace_existing=True, save=False).items():
            task.set_editor_property(k, v)
        tools.import_asset_tasks([task])
        t = sheets[path.stem] = lib.load_asset(f"{DIR}/Skins/{name}")
        for k, v in dict(compression_settings=C.TC_BC7, srgb=True, lod_group=u.TextureGroup.TEXTUREGROUP_VEHICLE, address_x=u.TextureAddress.TA_CLAMP, address_y=u.TextureAddress.TA_CLAMP).items():
            t.set_editor_property(k, v)
        assert lib.save_loaded_asset(t, False)
    if selected:
        # Keep the shared shader and all unrelated finishes intact.
        m = lib.load_asset(f"{DIR}/M_CarSkin")
        assert m
    else:
        m = material("M_CarSkin")
        m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_CLEAR_COAT)
        first = lib.load_asset(f"{DIR}/MI_Car_{found[0][1]['car']}")
        tex = {k: node(m, u.MaterialExpressionTextureSampleParameter2D, -1000, 300 * i, parameter_name=k, sampler_type=KINDS[k][2],
                       texture=edit.get_material_instance_texture_parameter_value(first, k)) for i, k in enumerate(KINDS)}
        place = node(m, u.MaterialExpressionTextureCoordinate, -1700, 950, coordinate_index=1)
        at = custom(m, "return Place+0.5;", 2, -1400, 950, Place=(place, ""))
        skin = node(m, u.MaterialExpressionTextureSampleParameter2D, -1000, 950, parameter_name="Skin", texture=sheets[found[0][0].stem], sampler_type=S.SAMPLERTYPE_COLOR)
        assert edit.connect_material_expressions(at, "", skin, "UVs")
        trim, cabin = (node(m, u.MaterialExpressionVectorParameter, -1000, y, parameter_name=n, default_value=u.LinearColor(.01, .01, .01, 1)) for n, y in (("Trim", 1250), ("Cabin", 1450)))
        lamps = node(m, u.MaterialExpressionVectorParameter, -1000, 1650, parameter_name="Lamps", default_value=u.LinearColor(0, 0, 0, 0), use_custom_primitive_data=True, primitive_data_index=4)
        vertex = node(m, u.MaterialExpressionVertexColor, -1000, 1900)
        power = node(m, u.MaterialExpressionScalarParameter, -1000, 2100, parameter_name="LampPower", default_value=9.)
        mask = dict(Shade=(tex["Mask"], "R"), Rough=(tex["Mask"], "G"), Metal=(tex["Mask"], "B"), Lacquer=(tex["Mask"], "A"))
        colour = custom(m, "float U=Place.x; float Lit=0.7+0.3*Shade;"
                           "return U>-1.5 ? Skin*Lit : U>-2.5 ? Trim*Lit : U>-3.5 ? Cabin*min(dot(Base,float3(0.3,0.5,0.2))/0.072,1.5) : Base;", 3, -500, 0,
                        Place=(place, ""), Base=(tex["Base"], "RGB"), Skin=(skin, "RGB"), Trim=(trim, ""), Cabin=(cabin, ""), Shade=mask["Shade"])
        # Roughness, metal and lacquer. The alpha of the skin goes from steel (0) by wet ink (.3) to matt (1): see pack in skin.py.
        surface = custom(m, "float U=Place.x;"
                            "if (U<-2.5) return float3(Rough,Metal,Lacquer);"
                            "if (U<-1.5) return float3(0.4,0,0.6);"
                            "float M=saturate(1-Finish/0.3);"
                            "float R=Finish<0.3 ? lerp(0.5,0.13,smoothstep(0.15,0.3,Finish)) : 0.13+0.73*(Finish-0.3)/0.7;"
                            "return float3(R,M,(1-smoothstep(0.42,0.72,R))*(1-M));", 3, -500, 400,
                         Place=(place, ""), Finish=(skin, "A"), Rough=mask["Rough"], Metal=mask["Metal"], Lacquer=mask["Lacquer"])
        split = {}
        for i, axis in enumerate("RGB"):
            split[axis] = node(m, u.MaterialExpressionComponentMask, -200, 350 + 100 * i, r=axis == "R", g=axis == "G", b=axis == "B", a=False)
            assert edit.connect_material_expressions(surface, "", split[axis], "")
        light = custom(m, LAMPS, 3, -500, 1650, Group=(vertex, ""), GroupA=(vertex, "A"), On=(lamps, ""), OnA=(lamps, "A"), Power=(power, ""))
        lacquer = node(m, u.MaterialExpressionConstant, -200, 800, r=.06)
        finish(m, ((colour, "", "BASE_COLOR"), (split["R"], "", "ROUGHNESS"), (split["G"], "", "METALLIC"), (tex["Normal"], "RGB", "NORMAL"), (light, "", "EMISSIVE_COLOR"),
                   (split["B"], "", "CUSTOM_DATA0"), (lacquer, "", "CUSTOM_DATA1")))
    for path, own in found:
        name = f"MI_Skin_{path.stem}"
        asset = f"{DIR}/Skins/{name}"
        i = lib.load_asset(asset) if lib.does_asset_exist(asset) else tools.create_asset(name, DIR + "/Skins", u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
        edit.set_material_instance_parent(i, m)
        car = lib.load_asset(f"{DIR}/MI_Car_{own['car']}")
        for kind, t in dict({k: edit.get_material_instance_texture_parameter_value(car, k) for k in KINDS}, Skin=sheets[path.stem]).items():
            edit.set_material_instance_texture_parameter_value(i, kind, t)
            assert edit.get_material_instance_texture_parameter_value(i, kind) == t, kind
        for part in ("trim", "cabin"):
            edit.set_material_instance_vector_parameter_value(i, part.capitalize(), linear(own[part]))
        edit.update_material_instance(i)
        assert lib.save_loaded_asset(i, False)
        print("BODY skin", path.stem, "on", own["car"], sheets[path.stem].blueprint_get_size_x(), sheets[path.stem].blueprint_get_memory_size() // 1024, "KB")


# What a lamp gives, by its group in the vertex colour and the numbers of the part.
LAMPS = "return Power*(Group.r*On.r*float3(1,0.93,0.82)+(Group.g*On.g*0.8+Group.b*On.b*1.3)*float3(1,0.015,0.01)+GroupA*OnA*float3(0.8,0.85,0.9)*0.6);"

def body_material(first, sturm=False):
    # Base: colour, with the paint in alpha. Mask: shade, roughness, metal, lacquer.
    # Per part, without a material of its own: numbers 0-3 the coat (alpha 0 keeps the drawn white), 4-7 the lamps front, tail, brake and reverse.
    # PaintPiece recognises the base name, so isolate the variant by package path.
    folder = DIR + "/Sturm" if sturm else DIR
    if sturm:
        lib.make_directory(folder)
    body = material("M_CarBody", folder)
    body.set_editor_property("shading_model", u.MaterialShadingModel.MSM_CLEAR_COAT)
    tex = {k: node(body, u.MaterialExpressionTextureSampleParameter2D, -900, 300 * i, parameter_name=k, texture=first[k], sampler_type=KINDS[k][2]) for i, k in enumerate(KINDS)}
    coat = node(body, u.MaterialExpressionVectorParameter, -900, 950, parameter_name="Coat", default_value=u.LinearColor(0, 0, 0, 0), use_custom_primitive_data=True, primitive_data_index=0)
    lamps = node(body, u.MaterialExpressionVectorParameter, -900, 1200, parameter_name="Lamps", default_value=u.LinearColor(0, 0, 0, 0), use_custom_primitive_data=True, primitive_data_index=4)
    vertex = node(body, u.MaterialExpressionVertexColor, -900, 1450)
    power = node(body, u.MaterialExpressionScalarParameter, -900, 1650, parameter_name="LampPower", default_value=9.)
    colour = custom(body, "return lerp(Base,Coat*(0.7+0.3*Shade),Own*Paint);", 3, -400, 0, Base=(tex["Base"], "RGB"), Paint=(tex["Base"], "A"), Coat=(coat, ""), Own=(coat, "A"), Shade=(tex["Mask"], "R"))
    light = custom(body, LAMPS, 3, -400, 1200,
                   Group=(vertex, ""), GroupA=(vertex, "A"), On=(lamps, ""), OnA=(lamps, "A"), Power=(power, ""))
    if sturm:
        lacquer = custom(body, "float cavity = 1.0 - Shade; return lerp(0.06, 0.12 + 0.12*cavity*cavity, Paint);",
                         1, -400, 700, Paint=(tex["Base"], "A"), Shade=(tex["Mask"], "R"))
    else:
        lacquer = node(body, u.MaterialExpressionConstant, -400, 700, r=.06)
    finish(body, ((colour, "", "BASE_COLOR"), (tex["Mask"], "G", "ROUGHNESS"), (tex["Mask"], "B", "METALLIC"), (tex["Normal"], "RGB", "NORMAL"), (light, "", "EMISSIVE_COLOR"),
                  (tex["Mask"], "A", "CUSTOM_DATA0"), (lacquer, "", "CUSTOM_DATA1")))

    return body


if materials:
    body = body_material(next(iter(cars.values())))
    # The cover of the lamps: almost clear, brighter at a grazing angle. Unlit, so it costs next to nothing.
    lens = material("M_CarLens")
    lens.set_editor_property("blend_mode", u.BlendMode.BLEND_TRANSLUCENT)
    lens.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
    edge = node(lens, u.MaterialExpressionFresnel, -700, 200, exponent=4., base_reflect_fraction=.04)
    sky = custom(lens, "return float3(0.42,0.50,0.60)*(0.25+Edge);", 3, -400, 0, Edge=(edge, ""))
    seen = custom(lens, "return 0.05+0.5*Edge;", 1, -400, 200, Edge=(edge, ""))
    finish(lens, ((sky, "", "EMISSIVE_COLOR"), (seen, "", "OPACITY")))
else:
    body = lib.load_asset(DIR + "/M_CarBody")
    assert body

if skins:
    skin_material()

for car, maps in cars.items():
    path = f"{DIR}/MI_Car_{car}"
    own = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(f"MI_Car_{car}", DIR, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    parent = body_material(maps, sturm=True) if car == "lambo" else body
    edit.set_material_instance_parent(own, parent)
    assert own.get_editor_property("parent") == parent
    for kind, t in maps.items():
        edit.set_material_instance_texture_parameter_value(own, kind, t)
        assert edit.get_material_instance_texture_parameter_value(own, kind) == t, kind
    edit.update_material_instance(own)
    assert lib.save_loaded_asset(own, False)
    print("BODY car", car, [(k, t.blueprint_get_size_x(), t.get_editor_property("srgb")) for k, t in maps.items()])
print("BODY PASS", wanted, len(cars))

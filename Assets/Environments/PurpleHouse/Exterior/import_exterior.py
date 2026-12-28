"""Run with -ExecutePythonScript or runpy.run_path(..., run_name="__main__")."""
import sys
from pathlib import Path
import unreal as ue

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[3] / "Tools")]
sys.path.insert(0, str(HERE.parent))
import HouseX
import exterior as house
import import_town_buildings as town

DESTINATION = HouseX.PACKAGE
SURFACES = "/Game/Pryors/Art/Town"

RENDER = """
float grain = (Base.r-.5)*3.9;
float wear = smoothstep(.16,.29,-grain);
float boundary = saturate((P.z-470.)/100.) + .42*saturate((80.-P.z)/64.);
float weather = saturate((-.018 - grain)*2.1 + boundary*.27);
float3 chalk = lerp(float3(.694,.613,.493),float3(.422,.327,.218),weather);
return chalk*clamp(.988+grain,.57,1.14) * (1.-.26*wear);
"""

STONE_UV = """
float2 axis = float2(-N.y, N.x);
float3 T = dot(axis,axis)<.0001 ? float3(1.,0.,0.) : float3(normalize(axis),0.);
float3 B = cross(N,T);
return float2(dot(P,T),-dot(P,B))/68.;
"""
STONE_NORMAL = """
float2 axis = float2(-N.y, N.x);
float3 T = dot(axis,axis)<.0001 ? float3(1.,0.,0.) : float3(normalize(axis),0.);
float3 B = cross(N,T);
return normalize(N*Bump.z+1.4*(Bump.x*T-Bump.y*B));
"""
STONE_COLOUR = """
float fleck = clamp(.945 + (Base.r-.5)*6.8,.29,1.54);
float age = .79 + .21 * saturate((P.z-4.)/47.);
return float3(.186,.168,.146)*fleck*age;
"""


def surface(stone=False, floor=False):
    """Private finishes. The common town surfaces stay unchanged."""
    name = "M_ExteriorStone" if stone else ("M_ExteriorOak" if floor else "M_ExteriorRender")
    path = DESTINATION + "/" + name
    edit, assets = town.edit, town.assets
    mat = assets.load_asset(path) if assets.does_asset_exist(path) else None
    if mat:
        edit.delete_all_material_expressions(mat)
    else:
        mat = town.tools.create_asset(name, DESTINATION, ue.Material, ue.MaterialFactoryNew())
    assert mat, path
    place = edit.create_material_expression(mat, ue.MaterialExpressionWorldPosition, -1400, 0)
    def code(source, output, x, y, inputs):
        expr = edit.create_material_expression(mat, ue.MaterialExpressionCustom, x, y)
        pins = []
        for label, _, _ in inputs:
            pin = ue.CustomInput()
            pin.set_editor_property("input_name", label)
            pins.append(pin)
        expr.set_editor_property("inputs", pins)
        expr.set_editor_property("output_type", output)
        expr.set_editor_property("code", source)
        for label, node, slot in inputs:
            assert edit.connect_material_expressions(node, slot, expr, label)
        return expr
    kind, prop = ue.CustomMaterialOutputType, ue.MaterialProperty
    position = [("P", place, "")]
    axis = [("N", edit.create_material_expression(mat, ue.MaterialExpressionVertexNormalWS, -1400, 180), "")]
    uv = code(STONE_UV.replace("/68.", "/68." if stone else ("/270." if floor else "/185.")),
              kind.CMOT_FLOAT2, -1100, 220, position + axis)
    def sample(kind_name, sampler, y):
        tex = edit.create_material_expression(mat, ue.MaterialExpressionTextureSample, -810, y)
        family = "Concrete" if stone else "Plaster"
        path = f"/Game/Pryors/Environments/Homes/First/T_FirstBoards_{kind_name}" if floor else f"{SURFACES}/T_Town_{family}_{kind_name}"
        texture = assets.load_asset(path)
        assert texture, kind_name
        tex.set_editor_property("texture", texture)
        tex.set_editor_property("sampler_type", sampler)
        assert edit.connect_material_expressions(uv, "", tex, "UVs")
        return tex
    base = sample("BaseColor", ue.MaterialSamplerType.SAMPLERTYPE_COLOR, 0)
    bump = sample("Normal", ue.MaterialSamplerType.SAMPLERTYPE_NORMAL, 380)
    inputs = position + [("Base", base, "RGB")]
    normals = axis + [("Bump", bump, "RGB")]
    recipes = ((STONE_COLOUR if stone else ("return Base*0.8;" if floor else RENDER), kind.CMOT_FLOAT3, 0, prop.MP_BASE_COLOR, inputs),
               ("return saturate(1.34-Base.r);" if stone else ('return .61;' if floor else 'return .83;'), kind.CMOT_FLOAT1, 200, prop.MP_ROUGHNESS, inputs),
               (STONE_NORMAL, kind.CMOT_FLOAT3, 400, prop.MP_NORMAL, normals))
    for recipe, output, y, channel, pins in recipes:
        result = code(recipe, output, -400, y, pins)
        assert edit.connect_material_property(result, "", channel)
    mat.set_editor_property("tangent_space_normal", False)
    edit.set_material_usage(mat, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(mat)
    assert assets.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def main():
    old_target, old_paint = town.TARGET, town.PAINT
    try:
        # Keep the town's importer and its checks intact. No shared material is edited.
        town.TARGET = DESTINATION
        town.PAINT = {**old_paint, **house.TINT}
        materials = {s: town.assets.load_asset(SURFACES + "/MI_Town_" + s)
                     for s in ("Wall_ivory", "Trim_cloud", "Stone_granite", "Roof_terracotta")}
        materials["Paint"] = town.assets.load_asset(SURFACES + "/M_Town_Paint")
        materials["Render_weather"] = surface()
        materials["Floor_oak"] = surface(floor=True)
        materials["Stone_granite"] = surface(stone=True)
        assert all(materials.values())
        town.building("Exterior", materials, source=house, prefix="SM_")
        ue.log("PURPLE_EXTERIOR ready")
    finally:
        town.TARGET, town.PAINT = old_target, old_paint


if __name__ == "__main__":
    main()

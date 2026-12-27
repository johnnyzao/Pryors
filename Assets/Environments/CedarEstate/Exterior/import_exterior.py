"""Run with -ExecutePythonScript or runpy.run_path(..., run_name="__main__")."""
import sys
from pathlib import Path
import unreal as ue

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import cedar_shell as house
sys.path.insert(0,str(house.ROOT / "Tools"))
import import_town_buildings as town

DESTINATION = "/Game/Pryors/Environments/CedarEstate"
SURFACES = "/Game/Pryors/Art/Town"

RENDER = """
float grain = (Base.r-.5)*4.3;
float wear = smoothstep(.09,.27,-grain);
float rain = saturate((.506-Streak.r)*12.);
float splash = saturate(1.-P.z/128.);
float edge = smoothstep(528.,698.,P.z);
float runoff = saturate(.78*edge+.7*splash);
float loss = saturate((grain+.01)*1.6+.1+rain*runoff*.48);
float3 lime = lerp(float3(.574,.372,.155),float3(.667,.576,.436),loss);
float3 surface = lime*clamp(.976+grain*.68,.55,1.19)*(1.-.24*wear);
return lerp(surface,surface*float3(.44,.49,.42),saturate((.15+rain*1.1)*runoff));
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
float fleck = clamp(.935 + (Base.r-.5)*7.2,.23,1.58);
float age = .79 + .21 * saturate((P.z-4.)/47.);
return float3(.329,.291,.26)*fleck*age;
"""


ROOF_COLOUR = """
float fired = clamp(.95+(Base.r-.5)*3.1,.22,1.35);
float shade = saturate(.35+(.5-Streak.r)*5.);
float3 oxide = lerp(float3(.49,.172,.074),float3(.248,.104,.062),shade);
return oxide*fired;
"""


def surface(stone=False, roof=False):
    """Private finishes. The common town surfaces stay unchanged."""
    name = "M_ExteriorStone" if stone else ("M_ExteriorRoof" if roof else "M_ExteriorRender")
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
    uv = code(STONE_UV.replace("/68.", "/76." if stone else ("/200." if roof else "/218.")),
              kind.CMOT_FLOAT2, -1100, 220, position + axis)
    def sample(kind_name, sampler, y, coords=uv):
        tex = edit.create_material_expression(mat, ue.MaterialExpressionTextureSample, -810, y)
        family = "Concrete" if stone else ("RoofTile" if roof else "Plaster")
        path = f"{SURFACES}/T_Town_{family}_{kind_name}"
        texture = assets.load_asset(path)
        assert texture, kind_name
        tex.set_editor_property("texture", texture)
        tex.set_editor_property("sampler_type", sampler)
        assert edit.connect_material_expressions(coords, "", tex, "UVs")
        return tex
    base = sample("BaseColor", ue.MaterialSamplerType.SAMPLERTYPE_COLOR, 0)
    bump = sample("Normal", ue.MaterialSamplerType.SAMPLERTYPE_NORMAL, 380)
    inputs = position + [("Base", base, "RGB")]
    if not stone:
        scale = "/float2(451.,473.)" if roof else "/float2(81.,451.)"
        rain = code(STONE_UV.replace("/68.", scale),kind.CMOT_FLOAT2,
                    -1100,640,position + axis)
        streak = sample("BaseColor",ue.MaterialSamplerType.SAMPLERTYPE_COLOR,690,rain)
        inputs.append(("Streak",streak,"RGB"))
    normals = axis + [("Bump", bump, "RGB")]
    colour = STONE_COLOUR if stone else (ROOF_COLOUR if roof else RENDER)
    recipes = ((colour, kind.CMOT_FLOAT3, 0, prop.MP_BASE_COLOR, inputs),
               ("return saturate(1.34-Base.r);" if stone else 'return .83;', kind.CMOT_FLOAT1, 200, prop.MP_ROUGHNESS, inputs),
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
                     for s in ("Paving_biscuit", "Trim_cloud")}
        materials["Paint"] = town.assets.load_asset(SURFACES + "/M_Town_Paint")
        materials["Render_ochre"] = surface()
        materials["Stone_granite"] = surface(stone=True)
        materials["Roof_terracotta"] = surface(roof=True)
        assert all(materials.values())
        town.building("Exterior", materials, source=house, prefix="SM_", screens=[1.,.51,.19])
        ue.log("CEDAR_EXTERIOR ready")
    finally:
        town.TARGET, town.PAINT = old_target, old_paint


if __name__ == "__main__":
    main()

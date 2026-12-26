"""Makes M_LiftLine, the amber light of the lines in the shaft. Run as a commandlet with -AllowCommandletRendering."""
import unreal as u
lib, edit = u.EditorAssetLibrary, u.MaterialEditingLibrary
DEST = '/Game/Pryors/Environments/Interiors'
m = lib.load_asset(f'{DEST}/M_LiftLine') if lib.does_asset_exist(f'{DEST}/M_LiftLine') else \
    u.AssetToolsHelpers.get_asset_tools().create_asset('M_LiftLine', DEST, u.Material, u.MaterialFactoryNew())
edit.delete_all_material_expressions(m)
m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT)
tone = edit.create_material_expression(m, u.MaterialExpressionConstant3Vector, -300, 0)
tone.set_editor_property('constant', u.LinearColor(3.2, 1.5, .3))
assert edit.connect_material_property(tone, '', u.MaterialProperty.MP_EMISSIVE_COLOR)
edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
edit.recompile_material(m)
assert lib.save_loaded_asset(m, False)
u.log('LINE PASS')

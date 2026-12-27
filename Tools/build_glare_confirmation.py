"""Bake the approved white cutout from the V3 icon, preserving its alpha."""
import unreal as ue

assets = ue.EditorAssetLibrary
source = "/Game/Pryors/Caldera/Icons2D/T_Grenade_Glare"
target = source + "_Confirmation"
icon = assets.load_asset(target) if assets.does_asset_exist(target) else assets.duplicate_asset(source, target)
assert icon
icon.set_editor_property("adjust_saturation", 0.0)
icon.set_editor_property("adjust_brightness", 25.0)
assert assets.save_loaded_asset(icon, only_if_is_dirty=False)
ue.log("GLARE_CUTOUT_SAVED " + icon.get_path_name())

"""Rebuild House X meshes, its private materials and the selected V3 key in a queued editor."""
from pathlib import Path
import runpy
import sys
import unreal as ue
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import HouseX

for script in HouseX.IMPORTERS:
    runpy.run_path(str(script), run_name='__main__')
for mesh in HouseX.MESHES:
    assert ue.EditorAssetLibrary.does_asset_exist(f"{HouseX.PACKAGE}/{mesh}"), mesh
ue.log(f"Imported {HouseX.NAME} into {HouseX.PACKAGE}")
if '-OnlyIcons=143' in ue.SystemLibrary.get_command_line():
    runpy.run_path(str(here.parents[1]/'Interface/Inventory/V3/import_icons.py'),run_name='__main__')
ue.log("PURPLE_HOUSE IMPORT PASS")

"""Run as an Unreal editor script with rendering. Only House Y packages are written."""
import importlib.util
import sys
from pathlib import Path
import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import HouseY
import quinta
from import_interior import geometry

spec = importlib.util.spec_from_file_location("quinta_import", HouseY.ROOT / "Tools/import_town_buildings.py")
town = importlib.util.module_from_spec(spec)
spec.loader.exec_module(town)
town.TARGET = HouseY.PACKAGE
town.slot, town.geometry = quinta.lib.slot, geometry
materials = {key:town.assets.load_asset(asset) for key,asset in quinta.MATERIALS.items()}
assert all(materials.values()), [key for key, mat in materials.items() if not mat]
for part in HouseY.MESHES:
    town.building(part,materials,quinta,"SM_",[1.,.4,.15],5.,.955)
    assert town.assets.does_asset_exist(HouseY.PACKAGE+"/SM_"+part)
ue.log("HOUSE_Y IMPORT PASS")

"""Unreal 5.9 -ExecutePythonScript. The only materials used here are already in the game."""
import sys
import importlib.util
from pathlib import Path
import unreal as ue

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0, str(HERE.parent))
import HouseX
import fittings as source
import import_interior

def main():
    spec=importlib.util.spec_from_file_location('purple_parts',source.room.ROOT/'Tools/import_town_buildings.py')
    town=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(town)
    town.TARGET=HouseX.PACKAGE
    town.slot,town.geometry=source.room.slot,import_interior.geometry
    materials={"Paint":town.assets.load_asset("/Game/Pryors/Art/Town/M_Town_Paint"),
               "SteelProps":town.assets.load_asset("/Game/Pryors/Environments/Interiors/M_SteelProps")}
    assert all(materials.values())
    for name in source.PARTS:
        town.building(name,materials,source,"SM_",[1.,.32,.12],0,.95)
    ue.log("PURPLE_FITTINGS PASS")

if __name__=="__main__":
    main()

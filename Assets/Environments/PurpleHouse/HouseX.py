"""House X modular asset. Placement, keys and loot belong to the game mode."""
from pathlib import Path

NAME = "HouseX"
SOURCE = Path(__file__).resolve().parent
# Existing package references are shared by deployed builds and the editor.
PACKAGE = "/Game/Pryors/Environments/PurpleHouse"
MESHES = ("SM_Exterior", "SM_Interior", "SM_Door", "SM_Letterbox")
IMPORTERS = (SOURCE / "Exterior/import_exterior.py",
             SOURCE / "Interior/import_interior.py",
             SOURCE / "Entrance/import_fittings.py")

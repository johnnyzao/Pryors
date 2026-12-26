# Plants of the plots

Trees, hedges, planters, vegetables, shrubs and tufts of the raidable plots. Models approved by the player on 25 December 2026. Imported as `Environments/Plants/SM_Lot*`, `SM_Planter*`, `SM_Pot*`, `SM_VegetableBed` and `SM_Tuft*`.

- Placed by `LotPlant` and `LotWeeds` in [PryorsNeighbourhoodWorks.inl](../../../../Source/Pryors/Visuals/PryorsNeighbourhoodWorks.inl): three olives, one cypress in five trees, the rest orange trees. Camellia hedges to the left of the gate, box to the right.
- Two materials for all: `M_Foliage` and `M_FoliageSolid`. The tone of each plant comes from its place.
- Three levels of detail each, triangles in `report.json`. Tufts stop being drawn at 35 m, have no shadow and stop nobody.
- Import: `import_lot_plants.py`, through `Tools/RunTest.py` with `-ExecutePythonScript`. Safe to repeat. It also imports [LandPlants](../LandPlants/README.md).

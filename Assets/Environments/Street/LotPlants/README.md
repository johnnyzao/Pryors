# Plants of the plots

Trees, hedges, planters, vegetables, shrubs and tufts of the raidable plots. Models approved by the player on 25 December 2026. Imported as `Environments/Plants/SM_Lot*`, `SM_Planter*`, `SM_Pot*`, `SM_VegetableBed` and `SM_Tuft*`.

- Placed by `LotPlant` and `LotWeeds` in [PryorsNeighbourhoodWorks.inl](../../../../Source/Pryors/Visuals/PryorsNeighbourhoodWorks.inl): three olives, one cypress in five trees, the rest orange trees. Camellia hedges to the left of the gate, box to the right.
- Two materials for all: `M_Foliage` and `M_FoliageSolid`. The tone of each plant comes from its place.
- Three levels of detail each, triangles in `report.json`. Tufts stop being drawn at 35 m, have no shadow and stop nobody.
- Import: `import_lot_plants.py`, through `Tools/RunTest.py` with `-ExecutePythonScript`. Safe to repeat. It also imports [LandPlants](../LandPlants/README.md).

## TestZone visual concealment trial

[Test bushes](../../../../Source/Pryors/Visuals/PryorsTestBushes.h) reuses the approved project shrub and its three LODs beside the gun shop. The 155, 245 and 315 cm plants have no collision. The local pawn or occupied car drives the fade. No AI, damage, player visibility or network state changes.

Each plant has a second crown at 96% size, rotated 90 degrees with the horizontal dimensions exchanged to cover gaps between opposite leaf cards. Both use the same local trigger. The inset crown fades completely and is hidden at the centre, preserving the original interior view. Check the large shrub from the entrance, both diagonals and the bench across the street.

The six TestZone components use LOD0 (115 triangles each) at both 94° and 85°. Other uses of the asset retain automatic LOD selection. [Bush cover](../../../../Source/Pryors/Visuals/PryorsBushCover.h) supplies the same volumes to the fade and the player tags. Below half exposure, clear the dot and any lingering name, including when aiming directly at the occupant. Check entry and exit from both sides of a listen session. No visibility collision is added.

Outside the occupied plant, use its original mesh materials. During the local fade, switch to `M_TestBush` and `M_TestBushSolid`. Both are unlit translucent materials drawn after motion blur, with the original base colours multiplied by 0.65. Square `BushCoverage` for opacity and multiply by the original leaf alpha on the two-sided leaf layer. Restore both mesh slots on exit. Temporal dithering caused smearing during camera rotation in the first trial. Check rotation from inside the large and medium plants as well as a stationary exterior view. No new textures or external assets.

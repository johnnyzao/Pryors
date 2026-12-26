# Plantation room, plant and pieces

Approved models of the plantation floor. Game assets: `/Game/Pryors/Environments/Plantation/`.

## Room (`Room/`)
One mesh, `SM_PlantationRoom`, three levels (1908 / 882 / 354 triangles), no collision: the boxes stay in the code.
Pivot at the middle of the floor. Sheet 2048, light of the fixed lamps in `T_PlantationRoomLight` (512, UV1).
Sources: `panels.py`, `sheet.py`, `light.py`, `build.py`. The relief maps are made by `panels.py` and are not kept here.

## Plant (`Plant/`)
`SM_PlantationPlant_<Stage>`, six stages with three levels each. Sources: `sheet.py`, then `build.py`.
Vertex colour R is how much a point sways; the scalar `Ventilation` turns it on.

## Furniture (`Objects/`) and fixed pieces (`Fixtures/`)
`SM_Plantation<Name>`, three levels each, no collision. Same axes, pivots and fronts as the `Farm` pieces they replace.
One sheet for each group: `T_PlantationProps_*` and `T_PlantationFixtures_*`. Sources: `sheet.py`, then `build.py`.

## Import
Run through the test queue, each with `-ExecutePythonScript` (see the header of `import_prop.py`):
1. `.agents/skills/pryors-decor/scripts/import_prop.py` with `PRYORS_PROP` = `Room`.
2. `.agents/skills/pryors-3d-assets/scripts/light-material.py` with `PRYORS_LIGHT_FOLDER` = `Room`,
   `PRYORS_LIGHT_FAMILY=PlantationRoom`, `PRYORS_LIGHT_PICTURE=T_PlantationRoomLight`,
   `PRYORS_LIGHT_DEST=Environments/Plantation`.
3. `Plant/import_plant.py`.
4. `import_kit.py`: furniture, fixed pieces, their materials and the copper of the pipes.

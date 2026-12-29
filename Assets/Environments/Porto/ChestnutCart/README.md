# Santa Catarina chestnut cart

The player approved [the cart](final/Cart.png) and [the counter](final/Counter.png) on 29 December 2026. See [production notes](final/CONTROL.md) for the four photo references, inferred parts, original lettering and PBR sources. Run the scripts from the final directory. The photo references are not distributed with the model.

The static cart faces the street at (22623, -61000, 4500) cm, yaw -4.0567 degrees. The 260 by 190 cm canopy covers a 190 by 74 cm counter. The three levels use 2330, 1158 and 266 triangles and a single 1024 atlas set. The decoration importer flips the normal green channel once. The existing Interiors cook directory includes the ChestnutCart subfolder.

Use Tools/porto32.py from the project root in the central installer. Call import_models() with rendering enabled, place() after the street surfaces, and verify(world) after reopening. Only the Porto32 actor is replaced. Tests/porto32.py is the isolated repeat-install check. It saves only the dedicated test level.

Central batch melhusxn saved and reopened the main PortoGaia map on 29 December 2026. All four ground samples were 4500 cm. Three counter contact sweeps and the pedestrian routes around the cart passed before and after reload. See output/porto-central/batch-melhusxn/shared.log and shared.json. The actor has no sales interaction.

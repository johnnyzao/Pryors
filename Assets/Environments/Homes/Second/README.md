# Second residence

The plan and original plot were approved on 25 December 2026. The finish, furniture and in-game appearance remain unreviewed by the player.

## Source and import

- Built locally from the Pryors house studies, with shared Ranch, First, garage and interior pieces. No Tripo generation. The original concepts and the working assemblies stay under output/bairro.
- The FBX groups and separate textures are the import sources. The packed Blender file and GLB are LOD0 inspection copies, before game lighting and material multipliers. Door leaves, the safe and movable garage sections are placed by the game.
- RanchRoof, RanchWall and RanchBoards are maps of this house only, drawn on 26 December to match the concept pictures. The names stay the same for the importer. The Ranch keeps its own.
- The manifest in plan/build.json records each material and mesh. The three exported levels contain 27316, 12248 and 4888 triangles respectively. Some small groups stop after the second level.
- Run import_models.py with Unreal Editor in Development via Tools/RunTest.py, using -ExecutePythonScript and -RenderOffscreen. Base colour is sRGB. ORM is linear. The importer flips OpenGL normal green once.
- PryorsNeighbourhoodSecond.inl owns the placement and collision tables. Run python Tests/residence_assets.py Second and python Tests/neighbourhood.py to check them.

## Detail checks

The material connection and variation tests cover the inspection copy. These thresholds still need visual review.

- TownPlaster (relief, shade, gloss, colour). Shared building finish. Keep the existing grain scale and response for consistency with the neighbouring buildings.
- TownConcrete (relief, shade, gloss, colour). Shared building finish. Keep the existing grain scale and response for consistency with the neighbouring buildings.
- RanchLino (relief). Shared building finish. Keep the existing grain scale and response for consistency with the neighbouring buildings.
- RanchWall (relief). Shared building finish. Keep the existing grain scale and response for consistency with the neighbouring buildings.
- OldRoom (relief). Shared building finish. Keep the existing grain scale and response for consistency with the neighbouring buildings.
- OldHouse (relief, shade). Shared building finish. Keep the existing grain scale and response for consistency with the neighbouring buildings.
- HomeBath (density, relief). Review under gameplay lighting before visual sign-off. The current import preserves the source sheet.
- HouseFurniture (relief, shade). Shared prop sheet. Retain the existing UVs and wear of the original piece.
- SteelProps (density, relief, shade, colour). Shared prop sheet. Retain the existing UVs and wear of the original piece.
- YardProps (density, relief, colour). Shared prop sheet. Retain the existing UVs and wear of the original piece.


## Second furniture repair, 26 December 2026

The outdoor workshop, its slab and equipment are absent. The side lane serves the container. The integrated garage retains its original collision envelope and the bench faces into the room. Its tool board hangs on the adjacent wall section clear of the window.

Static assemblies use a single floor pivot and the original local node transforms at every level. The garage workbench has a local -X front. The 45 cm lockers retain their door vents and handles, with folded zinc edges. The tables, wooden crates, hall chest, wardrobe and headboard use the OldRoom veneer and worn drawer islands of the living-room dresser at all three LODs. The grain follows the long axis of the panels and legs. Retain the painted kitchen fronts, hardware, crate battens and garage tools. The local steel and timber marks use the same sheet. Papers moved from the floor to the tables and dresser use OldLitter. No new textures, shared assets or interaction components. All sources are local Pryors assets. The seven Interior groups supersede the corresponding Furnish packages held by the running game. HomeBath, OldRoom and OldHouse keep their original names.

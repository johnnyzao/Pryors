# Third residence

The plan and original plot were approved on 25 December 2026. The widened workshop plot, finish, furniture and in-game appearance remain unreviewed by the player.

## Source and import

- Built locally from the Pryors house studies, with shared Ranch, First, garage and interior pieces. No Tripo generation. The original concepts and the working assemblies stay under output/bairro.
- The FBX groups and separate textures are the import sources. The packed Blender file and GLB are LOD0 inspection copies, before game lighting and material multipliers. Door leaves, the safe, movable garage sections and outdoor workshop are placed by the game.
- The manifest in plan/build.json records each material and mesh. The three exported levels contain 18143, 11323 and 5588 triangles respectively. Some small groups stop after the second level.
- Run import_models.py with Unreal Editor in Development via Tools/RunTest.py, using -ExecutePythonScript and -RenderOffscreen. Base colour is sRGB. ORM is linear. The importer flips OpenGL normal green once.
- PryorsNeighbourhoodThird.inl owns the placement and collision tables. Run python Tests/residence_assets.py Third and python Tests/neighbourhood.py to check them.

## Detail checks

The material connection and variation tests cover the inspection copy. These thresholds still need visual review.

- OldPlaster (relief, shade). Shared building finish. Keep the existing grain scale and response for consistency with the neighbouring buildings.
- OldTile (relief). Shared building finish. Keep the existing grain scale and response for consistency with the neighbouring buildings.
- OldBoards (relief). Shared building finish. Keep the existing grain scale and response for consistency with the neighbouring buildings.
- GarageFloor (colour). Shared building finish. Keep the existing grain scale and response for consistency with the neighbouring buildings.
- Town_Concrete (relief, shade, gloss, colour). Shared building finish. Keep the existing grain scale and response for consistency with the neighbouring buildings.
- OldMarks (relief, shade). Thin stain or paint overlay. Relief and cavity depth come from the surface beneath it.
- BanditMarks (shade). Thin stain or paint overlay. Relief and cavity depth come from the surface beneath it.
- SteelProps (density, relief, shade, colour). Shared prop sheet. Retain the existing UVs and source maps.
- OldRoom (relief). Shared building finish. Keep the existing grain scale and response for consistency with the neighbouring buildings.
- HouseFurniture now uses OldRoom. The wardrobe, headboard, dresser and bed rails share the dark veneer. Grain runs vertically on stiles and leaves, horizontally on rails. Keep the painted black dining set and desk, and reserve pale shipping timber for marked crates and pallets.

## Access and fittings, 26 December

- Keep the outdoor workshop. The container, lift, shaft and attached devices move 7.50 m towards the rear. The concrete extends back to Y -14.98 and retains the connection to the approach lane. Plot coordinates are in metres. The FBX assemblies retain their +1.52 m game offset.
- The side entrance moves 1.15 m towards the street, keeping a 1.60 m opening centred at Y -7.53. Steel trim, floor, render, plaster, marks and the runtime opening move together. The bedroom and west patio keep their original 2 m openings, thresholds and perimeter frames. Both use the complete hinged leaf supplied by the game. The redundant fixed half of each old sliding assembly was removed at every level.
- The existing local OldRoom, OldLitter and OldMarks sheets supply the exposed wood, damp, scuffs, newspapers and taped note. No new texture, lamp or material. Small marks and papers are limited to the two near levels. The original lighting and workshop kit remain in use.
- The active FBX names are those in plan/build.json. Access, Detail and Wear suffixes isolate revised packages from old packages held by open sessions. The fixed assembly has 18 groups sharing 17 material sheets. The retired packages are not additional placements.
- Technical comparison in output/third-access, including clearance.py, import.log, detailimport.log, wearimport.log and the original camera set. The player retains visual sign-off.

## Legacy source recovery

The retained SM_ThirdAccess_OldLitter and SM_ThirdAccess_OldMarks packages predate the current placement manifest. Their missing LOD0 sources were recovered from the project packages using Unreal 5.9 FBX export without collision or extra levels. Blender 4.5 verified 728 and 380 triangles respectively and one UV layer each. These exports preserve the stored geometry, not the original FBX byte streams. The historical import hashes remain unchanged. No mesh was reimported or added to the current placement plan.

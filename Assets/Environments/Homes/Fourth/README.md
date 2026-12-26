# Fourth residence

The plan and original plot were approved on 25 December 2026. The widened workshop plot, finish, furniture and in-game appearance remain unreviewed by the player.

## Source and import

- Built locally from the Pryors house studies, with shared Ranch, First, garage and interior pieces. No Tripo generation. The original concepts and the working assemblies stay under output/bairro.
- The FBX groups and separate textures are the import sources. The packed Blender file and GLB are LOD0 inspection copies, before game lighting and material multipliers. Door leaves, the safe, movable garage sections and outdoor workshop are placed by the game.
- The manifest in plan/build.json records each material and mesh. The three exported levels contain 21268, 10406 and 4497 triangles respectively. Some small groups stop after the second level.
- Run import_models.py with Unreal Editor in Development via Tools/RunTest.py, using -ExecutePythonScript and -RenderOffscreen. Base colour is sRGB. ORM is linear. The importer flips OpenGL normal green once.
- PryorsNeighbourhoodFourth.inl owns the placement and collision tables. Run python Tests/residence_assets.py Fourth and python Tests/neighbourhood.py to check them.

## Detail checks

The material connection and variation tests cover the inspection copy. These thresholds still need visual review.

- FourthWall (relief). Review under gameplay lighting before visual sign-off. The current import preserves the source sheet.
- FourthDrywall (relief, shade, gloss, colour). Review under gameplay lighting before visual sign-off. The current import preserves the source sheet.
- FourthTile (relief). Review under gameplay lighting before visual sign-off. The current import preserves the source sheet.
- FourthConcrete (relief, shade, gloss, colour). Review under gameplay lighting before visual sign-off. The current import preserves the source sheet.
- FourthCeiling (relief, shade, gloss, colour). Review under gameplay lighting before visual sign-off. The current import preserves the source sheet.
- OldLitter (relief, shade). Shared building finish. Keep the existing grain scale and response for consistency with the neighbouring buildings.
- BrickWorks (relief). Review under gameplay lighting before visual sign-off. The current import preserves the source sheet.
- HomeBedroom (density). Review under gameplay lighting before visual sign-off. The current import preserves the source sheet.
- HomeBath (relief). Review under gameplay lighting before visual sign-off. The current import preserves the source sheet.
- OldHouse (relief, shade). Shared building finish. Keep the existing grain scale and response for consistency with the neighbouring buildings.

## Fourth fittings and clearance, 26 December

- Garage garden door centre at (2.90, -3.00) in plot metres. In the archived modelling coordinate system its opening is at -7.28, 1.42 m closer to the front. Wall, siding and trim change together. Keep door indices 3 (small bedroom) and 5 (garage) and their 1.60 m width.
- The weight bench origin in the gate frame is (-14.87, -36.74, 0), yaw 90 degrees. The pad, uprights and bar have separate collision volumes. The supports meet the 28 mm bar. Plate faces use planar UVs with equal scale on both axes. Grips, red collars, metal sleeves and pad seams reuse the local FourthParts sheet. There are no new texture sets or slots.
- Both lanterns reuse the existing night switch and two 14 cd warm lights. The steel guards, brackets and cap are non-blocking instances. The final gravel runway extends 18 cm under the paving. The two concrete strips at the container are part of the vegetation exclusion and footstep plan.
- Evidence in output/fourth-fittings includes the 99 FBX checks, packed source check, Unreal import logs, door arcs, terrain samples and native captures. The source of the altered furniture and shell is in src/modelo there. Run Pryors.TestFourth with -FourthTest on an isolated owned Fourth profile in output, with both test doors initially shut.
- The two ground-floor tables share the House_OldRoom mesh at all three LODs. Both tables and the bed headboard use the OldRoom veneer of the three dressers (2.4 by 0.4 m, 600 by 100 texels). Divide the kitchen top into three boards and the coffee table into two, with longitudinal grain and separate vertical leg projections. The office retains its dark walnut panel and drawer artwork. The cream wardrobe, cupboard paint, stamped shipping cases and cardboard cartons keep their own surfaces. The slatted crates use a darker vertex tint on FourthParts. No extra texture or material is required.
- The approach continues to the workshop over the previous 3.2 m grass strip. Keep the two baked paths out of procedural grass placement. The four brick paths use the stone footstep family.

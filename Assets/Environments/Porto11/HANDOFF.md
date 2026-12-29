# Porto 11 · Bookshop on Rua dos Clérigos

Integrated on the shared PortoGaia map by central production. Keep lot 475 excluded from generic frontage regeneration. Call Tools/porto11.py place() before V3 and verify(world) after reopening. No lettering or real trade mark is added.

## Native verification

The isolated Development import and double placement in output/porto11-native/stage01 produced 39,118 / 15,648 / 7,824 triangles and eleven material sections. The shared installer raises the building 7 cm above the street datum and sets all three local lights to 85. The central save and reload in output/porto-central/batch-melhusxn/shared.log passed 651 floor and capsule samples before and after reopening, including both stair branches. These are geometry queries, not a multiplayer movement test.

Tests/porto11.py final01 shared-fixed and final02 shared-all ran through Tools/RunTest.py on the main level. See output/porto11-native for the fixed entrance, stairs and skylight shots and the nine benchmark views. At 1600 × 900 the nine frame medians ranged from 6.82 to 18.07 ms across 2,160 samples under concurrent machine load. No isolated incremental GPU cost was established. The wood floor clears the paving. Bright highlights remain under the gallery and in the central rosette, and a narrow board edge shows below the granite at street level.

## Construction

Lot 475, centre pivot at ground level, local +Y faces the pavement. The whole envelope including the two closed street wings is 34 × 20 × 13.30 m. The 13.2 m centre contains the two accessible floors. The clear entrance follows bay 3 at x = −212.5 cm. The main stair has 12 rises of 17 cm and a 35 cm going. Its 204 cm landing serves two flared returns, each with another 12 rises to the 408 cm gallery. The opening above the flight runs from y = −440 to +360 cm. Built-in book bays, brass nosings, carved tracery, the three rosettes, the open door leaves and the two return railings are fixed parts of the building.

The [documented photographic gallery](https://commons.wikimedia.org/wiki/Livraria_Lello) informed the pale tracery, red stair and stained skylight. No photograph, lettering, texture or external mesh was copied. The project street and cellar references are [Street](../../Maps/PortoGaia/River/Facades/Street.png) and [Cellar](../../Maps/PortoGaia/River/Facades/Cellar.png). Keep sober colours, stone bases, framed windows, projected sills, clay and plaster. The fitted book walls require full-height bays and immobile stock. The separate 94 × 34 × 195 cm domestic Bookcase has a moving panel and cannot cover this use.

## Rebuild

From the repository root, run `python -B Assets/Environments/Porto11/atlas.py` with NumPy, Pillow and SciPy. Set VTD_ROOT to the [VibeTextureDesigner 0.1.0 MIT checkout](https://github.com/ViniCortez/VibeTextureDesigner/tree/cd2ed2f5855dc8ad30f9e803f1d6fb8758ac8a28) or reuse the local pharmacy tool installation. The script creates the flat inputs under output/porto11-art, writes recipe.json and calls the Python layer compositor. Then run `blender -b --factory-startup --python-exit-code 1 -P Assets/Environments/Porto11/build.py` with Blender 4.5.15. Keep the adjacent Pharmacy sources available when opening the editable blend. The FBX follows the CafeVilar export convention, with the UE Y coordinate negated in Blender. Import as a single mesh with one convex hull per UCX object, default scale and no front-X override.

## Materials

Reuse [Pharmacy PBR](../Pharmacy/surfaces/README.md) with its existing UV spans and instances. The Dock07 stone base is 80 cm, render and plaster are 3 m, the shared clay roof tile is 2 m, boards are 1.2 × 0.8 m, wood is 1.2 × 0.6 m, glazing is 1.6 m and painted finishes are 1 m. See materials.json for exact paths. The shared catalogue has no bound-spine strip, leaded rosettes or matching red stair lacquer. The project-owned atlas uses one 1024-square set for those surfaces. Its top half covers the 11.8 × 5.9 m skylight, the following three 128-pixel strips map individual 1.62–1.80 m shelf runs, and the final four 32-pixel bands carry lacquer, walnut, brass and muted blue. The lead network affects normal and gloss. The recessed shelves have individually varied binding widths, gilding and heights.

Use sRGB BaseColor, linear DirectX Normal with no additional green flip and linear ORM. Red is reserved for inverse light transmission here, white on unlit details. The skylight emission is BaseColor × (1 − R) × 1.6. G and B are roughness and metallic. Two local lamps are planned at x = −212.5, y = ±485 and z = 315 cm, plus the upper light at x = −212.5, y = 0 and z = 715 cm.

## Checks and limits

Blender reported 39,118 visual triangles, 11 sections, 212 UCX objects, zero invalid tangents and no degenerate triangles. The three compressed texture files total 1,918,569 bytes. The two routes in routes.json use local floor coordinates in cm. A static check against collision.json found no obstruction at their sample points for radius 42 cm, height 185 cm and a 24 cm step allowance. This does not test continuous movement, the camera or the imported physics. The view positions in views.json are camera coordinates, not look targets. Check the frontage, both stairs and galleries, the ceiling, materials, LODs, frame time, draw calls, memory and multiplayer movement in Unreal Development before sign-off. The open stair uses separate tread and guard collision boxes. No test result in this file implies a map save or approval.


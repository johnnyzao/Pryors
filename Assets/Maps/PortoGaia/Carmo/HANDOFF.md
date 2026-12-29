# Porto 13 · Igreja do Carmo

Original reduced exterior for scenery lot 237, with a closed west portal. One instance, viewed from the steps at about 1 m and across the street. The model omits the neighbouring church and house. The sculpted silhouettes and the back elevation are simplified interpretations. There is no playable room.

The [front photograph](https://commons.wikimedia.org/wiki/File:Igreja-do-carmo-porto-facade.jpg) guided the paired niches, carved pilasters, ironwork, balustrade, broken pediment, four rooftop figures and cross. The [side view by Rui Meireles](https://www.agenda-porto.pt/media/portografia-fachada-da-igreja-do-carmo/) identifies the public-facing tile wall. Neither photograph is a texture. Compare the finishes with the approved Porto V3 [street](../River/Facades/Street.png) and [cellar](../River/Facades/Cellar.png) under daylight.

Run `blender -b --factory-startup --python-exit-code 1 -P Assets/Maps/PortoGaia/Carmo/build.py` from the root with Blender 4.5.15. This writes the packed editable source and the triangulated FBX, then reopens both. The build uses closed solids and metric tiled UV0. Separate solids can share a material and UV space. The first visual check found a cornice crossing the oculus. The final cornice rises around the grille.

## Placement

The origin is the lot centre at ground height. In Unreal the front faces -X. Total bounds are 30.785 × 20 × 25 m, including 1 m below grade. The highest point is the cross at 24 m. The main body spans X -13.6 to 15.2 m. The three front steps rise 15 cm each from X -15.30, -14.75 and -14.20 m. The importer builds eight collision boxes on the mesh for the nave, four pilasters and three steps. The installer places the panel anchor. Keep the 15 × 7.8 m rectangle on Y +10 at X ±7.5 and Z 0.84 to 8.64 m clear for [Porto 30](../CarmoPanel/). Its side wall stays plain until the separate panel is attached.

## Surface and cost

No new texture generation. The [Dock 07](../../../Shared/Materials/README.md) stone recipe from VibeTextureDesigner 0.1.0 repeats every 0.8 m. The other packed Blender maps come from the project [Pharmacy](../../../Environments/Pharmacy/surfaces/maps/) set. The granite uses 1.5 m, plaster 3 m, roof 2 m, wood and glass 1.6 m and iron 1 m. Colour is sRGB, normal is OpenGL and ORM is linear. Existing Unreal materials supply the engine normals. Do not invert the green channel again. Blender uses 1024² sets except wood 1024 × 512, iron 512² and glass 256².

The [importer](../../../../Tools/import_carmo.py) exposes `run()` and saves the mesh and a local MI_CarmoOak instance with the interior ambient fill reduced to .008 under `/Game/Pryors/Maps/PortoGaia/Carmo`. The seven slots reuse the Porto V3 coursed granite, Pharmacy granite, wood and iron, Town ivory render and terracotta, and Arrival dark glazing. The packed Blender maps approximate the Town and Arrival finishes. Unreal is the final material check. The mesh requests 100%, 47% and 14% levels at screen sizes 1, 0.35 and 0.14, without Nanite. Inspect the cross, statues and window bars across transitions.

The source round trip measured 27,304 triangles, 961,932 bytes for FBX and 20,827,270 bytes for the packed source. These sizes exclude Unreal packages. The first native close view exposed a continuous horizontal grain and faceted street-level figures. The corrected mesh has a raised bevel on each panel, vertical grain on the stiles, horizontal grain on rails and more definition in the faces, hands and robes. The exported triangles have no degenerate UVs. All 25 test rays hit the panel support at Y +10 m. Recheck native close and distant captures, material compilation, contact, collision, circulation and frame cost in the isolated installer before any shared integration.


## Isolated Development validation

Use Tools/porto13.py place() before V3, exclude 237 from facade regeneration and run porto_30_panel.install() afterwards. Reopen and call porto13.verify(world). Only the central installer saves the shared map. For a separate trial set CARMO_REFRESH=1 and run python Tools/RunTest.py -n 1 -- Tests/carmo_runtime.py portal wide street. The trial level is /Game/Pryors/Maps/Porto13/PortoGaia.

The final import measured 27,304 / 12,832 / 3,822 triangles. Two editor processes verified the 15, 30 and 45 cm treads, wall blocking and the west and south routes in output/carmo13-stage-b3_k_z7k. Captures under output are carmo13-portal-lko98agp, carmo13-wide-ijnft0sg and carmo13-street-2e7dvhe8. The control is carmo13-street-jal1gtji. At 1600 × 900 with a 60 FPS cap, median street frame time went from 17.26 to 19.60 ms, GPU from 5.11 to 5.24 ms and draw calls from 589 to 623.5. Concurrent tests prevent attribution to this building alone. Repeat in the combined map under controlled load. The niche sculptures still have simplified folds and arms at close range.

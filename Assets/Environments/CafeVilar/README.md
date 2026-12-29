# Cafe Vilar, lot 360

One static street module, with a 260 cm entrance and no interactive furniture. Check from 0.6 to 35 m. Use existing Homes furnishing silhouettes and atlas UVs, kitchen runs, hood, chairs, stools, pendants and framed river art. No new standalone prop, imported external art or unique texture set. The pictures are project illustrations, not historical photographs.

Keep stone piers and sills, deep reveals, letter thickness, joinery, foot rails, worktop edges and extractor geometry in the mesh. Keep floor joints, grain, glazed ceramic relief, foot scuffs, deposits along the fascia and brushed work surfaces in project materials. Pharmacy/surfaces documents the VTD recipes, project Dock07 granite and CC0 plastered_wall. Keep the 80 cm scuffed strip on vertical counter fronts only, leave the protected stone clean. Kitchen microdetail uses the existing HomeKitchen sheet. The front glazing uses the transparent Pharmacy material instead of opaque Dock07 glass. Do not rebake the existing atlases.

Run Blender 4.5 in background with build.py. The native material bindings and simple boxes in cm are in materials.json and collision.json. Keep UE scene conversion on and forced front X off. Check the doorway, both sides of the counter, lighting and sign legibility in Unreal before acceptance.

## Installation

The approved site is scenery lot 360 on Rua de Passos Manuel. Local X runs from p1 towards p0, Y into the building. The front midpoint is the pivot. The entrance at X 1040 cm is the only public approach. The floor is 3 cm above the surveyed pavement to clear the existing terrain. The upper three storeys, roof, cornice and upper window instances remain in their original batches. No stairs, rear access or separate gameplay items are added.

Run `python -B Tests/porto28.py` to check the source footprint and routes. Use `python -B Tools/RunTest.py -n 1 -- Tests/porto28_views.py LABEL review` with a fresh label to import, stage twice, reopen and run the native tests. Run a matching street control with a separate label beginning with `baseline` and the route `street`. Only compare street view 1 with the control, as the other cameras start inside the old solid building. The temporary map `/Game/Pryors/Maps/Porto28/PortoGaia` is for testing only.

Central integration calls `Tools/porto28.py` as a Python module, after the V3 pass. Call `place()` once on the current loaded level. The function checks the original batches before modifying them and does not save. After the coordinated save, call `verify(world)` on the reopened level. Keep the isolated map out of the release. Repeat the walk and views on the combined level. No shared map is written by the review command.

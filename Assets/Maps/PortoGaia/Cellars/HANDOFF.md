# Porto 08 — Gaia cellars

Only scenery lots 39, 458 and 459. No change to public ground, the square, garden, N1, quays or other lots. Three closed exterior meshes. Names are invented proper names, identical in both languages. No interactive or inventory item.

## Sources and scale

The project owns the original Blender geometry and lettering layout. References inspected for shape only: [river view](https://porto.travel/vila-nova-de-gaia/) and [lodge exteriors](https://www.portugalvisitor.com/portugal-city-guides/portugal-attractions/port-wine-lodges). No photo, logo or third-party mesh incorporated. Follow the V3 Street and Cellar references for barred openings, granite and pitched roofs.

Rebuild with Blender 4.5.15 in background using build.py. Cellars.blend shows the three objects spaced apart for inspection. Each FBX is exported separately at the origin before spacing. Pivot is the plan centre at base elevation. Local front is Blender -Y, Unreal +Y. Units are metres in Blender. Apply yaw from Tools/porto08.py, including the half turn on 458. Roof letters are 4.25, 3.65 and 3.15 m high respectively. The slope along the 39 frontage requires staggered gates. Gate bottoms extend below grade.

Reuse metric tiled UV0 with shared Dock07/stone VTD granite at 0.8 m and the project Pharmacy surface library for plaster, roof, wood, glass, iron, paint and granite. Blender packs 24 images, using OpenGL normal and linear ORM. No new texture import or bake. Unreal binds the eight existing Town, Arrival and Pharmacy surfaces by slot, including dark glass and light trim on the letters. Check material differences in daylight. One solid collision box per exterior to the eaves. Roof and sign access not designed for walking.

## Central integration

Use Tools/porto08.py run() to import the three FBX assets into /Game/Pryors/Maps/PortoGaia/Cellars. On the loaded level use place() before regenerating V3, excluding lots 39, 458, 459. Only the coordinator saves the shared map. verify(world) is read-only. Running the module as a script instead stages /Game/Pryors/Maps/Porto08/PortoGaia with double placement and reload. Never use the main entry point as the shared installer.

Blender reopen and FBX round trips passed with UVs, eight slots per mesh and no zero-area faces. lots.json records LOD0 counts. Static survey checked 173 V3 part positions and the six roof centres. Native import, three LODs, on-foot clearance, collision, appearance, frame timings and draw calls remain subject to queued Unreal Development validation. Check the three gates from the street and both sign groups from the Ribeira quay. Preserve the active garden, boats, market and cable car reservations.

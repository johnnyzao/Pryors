# Porto custody room

Room 3, riverside intake annex, selected on 1 January 2027. Approved for first entry with the immersive Cinema mix. Source/Pryors/UI/PryorsBookingSet.inl places the room in centimetres. The dynamic height print and board remain with the acting owner.

## Assembly

- Run surfaces.py, quay.py and rain.py from this folder, then build.py in Blender 4.5 in background mode through the shared gate. Custody.blend and the three FBX files are generated from the same deterministic geometry. The fixed kit uses one shared Interiors/M_SteelProps material, 4852 / 2958 / 2267 triangles. Preserve the silhouette of the cage, sash and bench across levels. No collision or moving parts. The floor is at zero.
- Existing shelf camera, Interiors desk and records file, police folder, stamp, Tide bags and Porto granite. New fixed pieces include tripod, cable and flash, reflector and stand, intake tray, watch, wallet, cup and ink pad, service conduit, window frame, mesh cage, steel slats, drain and skirting. No door.
- Third OldPlaster and Second TownConcrete provide the base response. Generic tiles cannot locate anchor stains, shoulder rubbing, the blue paint line at 39 cm, foot wear and the wet patch below the window. surfaces.py bakes those local masks. The 2560 by 1440 wall has 0.22 cm per pixel and its centre is 152 cm above the floor. The floor uses a single 510 cm span. The normal comes from TownConcrete. The importer flips green once.
- The distant river, bridge, boats, buildings and droplets use one original procedural matte behind 3D mullions. M_Quay uses Runoff.hlsl and a 512 square mask to animate falling beads and fading trails over the still bank. Run import_rain.py alone to refresh only the material and mask. Two slope samples distort one diffuse lookup. Dry glass leaves the view unchanged. The river has no distant parallax. No external images or fonts. The grate is shallow surface detail. There is no drain simulation.
- Import with Tools/RunTest.py and the editor's -ExecutePythonScript pointing at import_set.py. The only destination is /Game/Pryors/Art/Booking/Set. Confirm BOOKING_SET PASS and the new asset paths before recording. While imports are absent the old lamp, tripod and concrete remain available for the test build.
- Compare the 1.70 m clearance survey in output/entrada-cinematica/enxame/set against alvo/sala-3.png, Docs/Identity/Reference/basement.jpg and home.jpg. It uses simplified measurement geometry and neutral light. The first unlit position deliberately passes behind the camera. The switch-on and both ends of the turn must leave the face clear. Inspect the final in-engine feet, frame right tripod, partial cage occlusion, rain brightness and cup contact. The shelf camera strap and the flash lead must not float.

## Existing scene controls

- A 48 by 27 writing surface uses a 1280 by 720 print. The 48.2 by 27.2 backing is 1.08 thick. The height chart shares the plaster across the entire rear wall on a transient 2560 by 1440 print, with bleed beyond the room corners. The height marks run from 90 to 210 cm. Check physical alignment, grip margins and orientation in the engine.
- Street appearance and fitting are read once. The scene owns the actor, camera override and two transient 640 by 800 prints. No photograph is saved. The approved file already imports a portrait from a path in PryorsPoliceFile.cpp. Reusing the front view later would require an explicit persistence decision and a path for that profile.
- BookingCinema carries the switch, shutters and steps. Letters follow live input. Keep the original switch and flash for fallback.
- Review both characters, face and hair, fingers and feet at full resolution after changing the scene.
- Motion source: local licensed sample, M_Relaxed_Stand_Turn_090_L, pelvis and ankle measurements at 10 Hz. The step clock stretches the take. Endpoints are locked in floor space and the knees solved on the current mesh. Raw export stays outside the game.

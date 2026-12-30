# Stadium promenade and planted approaches

The [Grand stadium](../Grand/) and [district survey](../../Districts/plan.py) set the layout. [Street study 06](../../../../../Docs/Identity/Reference/PortoStreets06.jpg) governs granite, paving and understated street furniture. Keep the four main approaches clear.

## Promenade

Run `blender -b --factory-startup --python-exit-code 1 -P Assets/Maps/PortoGaia/Stadium/Apron/build.py` from the project root with Blender 4.5. The packed scene uses the existing [ground setts](../../../../Environments/Street/Ground/README.md) and [Pharmacy granite](../../../../Environments/Pharmacy/surfaces/README.md) with the Porto 14 border tint. Unreal reuses those three installed materials. No surface import is needed.

The 128 chords match the 33 × 39 m plaza radii. Its centre is (488, −541, 45.05) m with −33° yaw and unit scale. The hidden inner lap extends 20 cm below the rim at a 12 mm vertical offset. The outer 4.50 m follows the horizontal normal at each vertex. Both granite courses, their darker inset strips and the 16 transverse seams share vertices with the walkable surface. The toe closes into the terrain.

The [city installer](../../../../../Tools/porto_landmarks.py) calls `apron.build(ue)` and places the returned `SM_StadiumApron` at `apron.ORIGIN` in centimetres and `apron.YAW` in degrees. Its collision follows the 6,336 walking and 576 toe triangles. One geometry level keeps contact identical at every range.

## Forecourts

Call `forecourt.place(ue)` after the stadium and [street links](../../StreetLinks/) on the open level. Call `forecourt.verify(world)` after reloading. The module owns only the PortoForecourt tag. Foot heights come from floor traces at the centre and corners. The stone beds include a recessed soil surface, a coping and planted olive trees and rosemary. The two wooden seats retain separate contact volumes for the seat and backrest. Corujeira benches and cathedral lamps reuse the [Porto furniture group](../../../../Environments/Street/Porto35/README.md).

The two arrangements use 56 instances in ten batches. The verifier checks the installed transforms, materials, 76 pedestrian sweeps and 24 collision probes. There are no additional lights, sounds, interactions or gameplay labels.

## Offline survey on 29 December 2026

The exported promenade covers 1,128 m² in plan and stays inside the riverbank. Intersecting its triangles with the coast and street surfaces produced 45,950 sample points. The toe stands 14.2 to 17.9 mm above ground and the steepest face measures 26.43°. All three Grand levels cover at least 19.99 cm of the inner lap. The closest road corridor remains 21 cm away. The lowest toe is near (491.81, −499.21, 43.235) m.

The solid furniture clears the promenade by at least 3.31 m and the main axes by 7.96 m. The 412 sampled foot contacts penetrate the terrain by 5 to 27.1 mm. Recheck the walkable slope, eye-level views, collision and performance in the coordinator's Unreal session after any layout change.

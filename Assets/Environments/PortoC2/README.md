# C2 / Gaia / Calçada da Serra

## Coordinator contract

- Building 41 in the River layout. Reserve it in game.json. Replace its 71 scenery instances only. No site number is inferred from this building index.
- Apply ground.json as C2 through porto_ground_cuts after coastal shaping and before layer batching. Its 178 source triangles belong to layer zero. Retain the supplied outside fragments in their original slots. The structure owns the transition, foundation, side returns and retaining faces. Do not insert another floor.
- Load both /Game/Pryors/Environments/PortoC2/SM_C2Structure and /Game/Pryors/Environments/PortoC2/SM_C2Fittings before installing. Tools/porto_c2.py provides place() for the open PortoGaia level and verify() for readback after the common save. Tag PortoC2 covers two static mesh actors and six short-range lights. Only the common installer saves the map and terrain.
- The model origin is (18937,23646,1014.7) cm at yaw 15.676459 degrees. Local negative Y faces the street. The existing public slope is preserved. The sole entrance is 404 cm wide between the lower stone returns. No rear door. Side returns measure 365 cm, the rear return 295 cm. The retaining height above the cafe floor varies from 459 to 716 cm across the back.

## Geometry and tests

The stream geometry.json.gz contains local metres, UVs and material groups for the two meshes. Blender sources remain in output/porto-C2-life/C2_Fitted.blend. Export with Tools/porto_c2_export.py from Blender. Tools/porto_c2_ground.py rebuilds the adapter from the measured cut. Run python -B Tests/porto_c2.py for 325 vertical samples, 96 route rays, a counter collision check and the composed F1 and C2 road comparison.

Import Tools/import_porto_c2.py through the RunTest queue in Unreal Development. This creates only C2 packages and rehearses placement without saving the level. The rehearsal ignores the existing uncut bank. Run Tools/porto_c2.py as the queued Python script after installation to verify the actual saved bank and actors. Use the complete map for two-player testing, running, shoulder changes, turning, frame cost and interaction checks. Trace tests cannot establish these results.

The interior uses the project Market, Matine, Homes, ShopFurniture and PortoBridge families plus dedicated surface colours. Reference comparison follows Docs/Identity/README.md and Assets/Environments/CornerMarket/Concept.png. The decor and stock are static. No new economy, site ID, pickup, UI or audio is provided. Keep 10 tables and 40 chairs, 3.2 m rear openings and 2.276 m minimum measured seating clearance. The structure uses triangle collision. The detail mesh does not block players.

## Multiplayer regression

After the coordinated Development build run `python -B Tools/RunTest.py -n 2 -- python -B Tests/porto_c2_network.py` from the project root. The test uses an unattended NullRHI listen server and local client. Each peer loads the saved PortoGaia level and checks the eight tagged actors. The server stages two characters at the start of each route and moves them in opposite directions with character collision at 250 and 600 cm/s. Routes cover the entrance, front aisle, both partition openings, service area and exterior rear return. The client checks both directions across the entrance, the rear return, local floor contact and shoulder camera placement with and without aim. Inspect host.log, guest.log and hashes.json under output/porto-C2-integration/network-*. This is assisted traversal. It does not exercise human input or establish rendered quality.

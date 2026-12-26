# Vehicle workshop

The workshop belongs on the player's plot. Paints remain separate from skins. The ten-car study lives locally in `output/fleet-workshop`. Only the Kouki Touge (14) has a native pilot.

## Native pilot

The admin path is available independently. The residential path needs the playable neighbourhood, not just its layout and mesh files. The legacy bunker has no active plot and cannot grant access. In the residential implementation, the station loop calls InCircle, DrawCircles, Nearest and Open on PryorsKoukiBench. It suppresses interaction during raids. Home mode starts RunPryorsKoukiBenchTest for the isolated editor probe. The neighbourhood selects the third plot for this test.

With the playable neighbourhood installed, park your Kouki completely inside a home workshop, stop and get everyone out. Step into the floor circle on foot (no aiming required) and press Use (E by default) on Frame car. The nearest eligible car moves to the centre of the matching lift facing the floor circle and stays fixed there during the camera transition and editing. K > Vehicles > Kouki workshop allows administrators to bypass the location check. Compare shows the factory setup. Apply and save installs the draft and saves a local preset per social identity or offline profile. Escape discards the draft and releases the car. Local admin and TestZone deliveries restore the preset. There is no cloud sync, browser import or purchase flow.

The actor replicates InstalledWorkshop. Workshop is the local visual state. ServerWorkshop accepts builds on the owning connection in admin mode and checks ranges and occupancy. FKoukiBuild stores diameter and camber as integer tenths. PryorsKoukiParts adjusts the visible body and counter-transforms the wheel hubs. Stock collision, damage contacts, steering and grip remain unchanged. The replacement face ranges depend on the shipped Kouki FVC topology. Revalidate them on each mesh export.

For the floor circle, run My Base with -KoukiBenchTest -KoukiCapture=<absolute output directory> and an isolated third-house save. Check KOUKI BENCH PASS and both bench screenshots. Admin checks use TestZone with -KoukiWorkshopTest -KoukiCapture=<absolute output directory> in an isolated editor game. Check KOUKI probe PASS and inspect workshop.png. Use the paired Coast walkthrough with -RoadInput=14 -KoukiPeer for the replicated setup. The pilot checks in-memory save round trips, not persistence across machines. Dynamic clearance, long-term wear, damage and reconnection still need dedicated trials.

## What must transfer

| Option | Data to preserve | Native work and acceptance |
| --- | --- | --- |
| Paint | Recipe ID, custom colours, finish and wheel metal flag | Preserve five surface zones across distance levels. Verify the body, secondary colour, trim, wheels and cabin in Unreal without affecting lights or glass. |
| Parts | Vehicle and compatible rim, tyre, spoiler, side skirt and front lip IDs | Produce native meshes, pivots, attachment points and distance levels. Check the original part disappears where replaced and returns on reset. Never rely on browser triangle indices across exports. |
| Axle adjustments | Separate front and rear height and width offsets in mm, rim diameter offset in inches and signed camber in degrees, both angular and inch controls in 0.1 steps | Convert mm to cm and inches to cm once at the Unreal boundary. Negative camber places both wheel tops inward. Preserve outside diameter, contact and body pitch. Test steering, travel, bumps, damage and clearance at asymmetric limits on each model. |
| Save and network | Versioned build for each owned vehicle with stable model and option IDs | Validate on the server. Restore after reconnect and verify a second client, a late join and two separately owned cars of the same model. Copy legacy shared offsets to both axles and default missing camber to zero. |

## Existing boundaries

The preview uses `state.js` and `parts/parts.js`. Its local save is per model and browser origin. Three.js geometry, local storage and the browser UI require native implementations. Recheck the measured limits against native vehicles. Do not infer changes to grip or handling from visual settings.

Existing code to inspect includes `Source/Pryors/Visuals/Vehicles/PryorsFleetMeshes.cpp` for tyre geometry, `PryorsTyreMeshes.cpp` in the same folder and `Source/Pryors/Gameplay/Vehicles/PryorsCar.cpp` for replicated Coat. Coat alone does not represent a complete build.

Development pilot on 26 December 2026: the configured Kouki reached 1445.1 cm/s in the two-second steering probe. The host and client passed the paired Coast trial. The 108 stock road rows matched the baseline. The first two workshop captures exposed a dark paint issue. Preserving RGB on import by changing the cabin mask alpha fixed the Gema capture. See local evidence in `output/kouki-native/paint3/` (game.log, hash.txt and workshop.png), `peer-final.txt` and `road-before/` and `road-after/` under the same run root. The live TestZone opened the workshop for model 14 in bay 3.

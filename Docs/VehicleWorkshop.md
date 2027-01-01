# Vehicle workshop

## Storage module support

The [fleet table](OpenBay.md#transferring-inventory-during-the-visit) defines stock capacity. On the server, APryorsCar::StorageUpgrades accepts independent ExtraRows (six cells each) and ExtraCargo (one space each). Both default to zero. Motorcycles ignore both. The current inventory supports nine rows per tab. This is a technical display bound. No price, progression, installation menu or saved upgrade entitlement has been defined.

When installation is enabled, restore validated modules for the owned vehicle before loading its stock. Reject a reduction if it would hide items. Never grant upgrades from a client-supplied count. Tests/car_key.py checks all stock limits and independent increases in Unreal. Before releasing installation, verify saved ownership after reconnect and the same two counts for a passenger.

The workshop belongs on the player's plot. Paints remain separate from skins. The historical ten-car study is not required by the game.

## Fleet integration, 31 December 2026

The root implementation uses PryorsCarBench, PryorsCarWorkshop and PryorsWorkshopBuild. The workbench checks the rotated footprint of the actual model before parking and again at the selected lift. K > Vehicles > Car workshop targets the nearest eligible owned car. Motorcycles and aircraft are excluded. Police deliveries remain restricted to the admin catalogue. No ownership or price rules have changed.

| Models | Native controls | Limits and outstanding checks |
| --- | --- | --- |
| 14 | Pilot options below | The pilot retains its original geometry and material. The isolated drive probe reached 1445.1 cm/s. |
| 7, 10–13, 15–16 | Five colour zones, finishes, wheels, tyres, body kit and independent axle adjustments | Civilian skins cover workshop paint. Removing a skin reveals the saved finish. |
| 17, 18 | Civilian controls except the wing | The Hauler has two independently hinged rear doors. The Goliath has a vertical tailgate with only 10.1 cm of depth at its upper edge. Neither uses the shared boot wing. |
| 19–21 | Parts and Tuning only | The service livery is permanent. Loading an older preset strips only the paint fields. The server rejects non-factory colours, finish, recipe and rim finish even if the paint ID is zero. |

Use the loaded input face index at each of the four FVC levels. Rim removal includes unpainted spokes and caps. The finish mask is separate. The Sturm wing belongs to the Bay lid. Recheck all ranges after a mesh export. The stock path does not rebuild the car. Civilian workshop materials use the original atlas and FVS mapping plus a surface classification in UV1 with interpolated roof height at each corner. Police replacement wheels use plain black.

WorkshopBounds stores front and rear slider limits and arch clearance in centimetres. WorkshopRide resolves both axles from the larger compression on each side and reserves 55 cm times the absolute difference in rise divided by wheelbase for pitch. Models 7, 10 and 16 use the larger wheel angle rounded up in five degree steps. The other models use the steering envelope. The guard can reduce the visible drop under compression. The inverse wheel pose preserves simulated travel. These outer arch measurements do not certify every inner liner or damage state.

The original reflected save type and structs remain readable. Model 14 still uses `Kouki-v1-<identity>`. Other cars use `Workshop-v1-<model>-<identity>`. Presets are local per model, not per physical instance. Server installs check the requested model, build, operator, owner and occupancy. The Development test with -FleetWorkshopNet starts a listen server, connects one client, installs distinct builds on the Koloss and Scout, then connects a late client. Both clients must report WORKSHOP network received both. The joined run passed for each client. The isolated legacy fixture loaded paint 6 from a 3038-byte copy.

Run the Development automation cases `Pryors.Vehicles.WorkshopModels` and `Pryors.Vehicles.KoukiBench`. Add `-FleetWorkshopShots` to the TestZone command below for stock, full, side, limits and menu checks. Use `-WorkshopModel=11` to isolate one car and `-WorkshopFixture=<copy.sav>` for legacy loading. For photography, switch to My Base with the brick home selected (Home=5) in an isolated profile. Keep the two workshop test flags and add `-WorkshopPhotos` at 480 by 240 for six recipes per civilian model. Add `-WorkshopFinishes` to capture all thirty Tartan recipe and finish combinations. The six open-model images are loaded from Pryors/Fleet/WorkshopMenu/<model> or the original KoukiMenu folder. Both are under the staged Pryors/Fleet UFS directory.

Use `-FleetWorkshopNet` on a listen server and two clients for separate builds on 10 and 19. Connect the second client after installation. Keep results under output/oficina-carros. The earlier baseline measured 513.6 by 217 cm for Koloss, 477.9 by 213.6 for Hauler and 606.3 by 245 for Goliath. The first garage pass had 90 successful car rows, four yard probes and 18 failed motorcycle rows. The Development build of revision 3c7c786a in fixed copy 1 reproduced all 18 motorcycle parking failures with shared Content. Both builds stopped at -72.5 cm for 8 and -68.1 cm for 9. See output/oficina-carros/bikes.md.

### Root Development checks, 31 December

The ten civilian models have six 480 by 240 PNGs each. The original six pilot cards remain in place. The menu loaded six matching photographs on 11, 16 and 18, and none on 19 and 21. Both police menus passed the paint lock check. The thirty recipe and finish combinations on 11 retained the lamp and grille details.

WorkshopModels and KoukiBench passed. The paired Coast run passed on both peers and the pilot reached 1445.1 cm/s again. The twelve additional cars passed the travel probe with steering and uneven compression. The stock and modified captures cover both ends, the side and the axle limits. Use the actual seated camera to verify roof clearance. Assigning a driver only to test the siren does not position the character in a seat.

Run Pryors.TestWorkshopCamera on homes 2 through 5. The five lifts returned 1,800 clear views and 1,200 matching seat views. All 600 open road views and 32 walking views stayed unchanged. The helicopter view was clear and the 361 samples across the canopy edge returned to the original camera distance. Only the camera channel blocks on the added canvas surfaces.

## Native pilot (historical baseline)

In My Base, park your Kouki completely inside a home workshop, stop and get everyone out. On foot, face the tool board or tabletop and press Use (E by default) on Open workshop. The nearest eligible car in that bay moves to its lift and stays fixed during the camera transition and editing. The third house, fourth house and ranch use the yard workbench. The brick house has separate indoor and outdoor benches. The first two houses have no workshop. Raiders cannot use the bench. K > Vehicles > Car workshop allows administrators to bypass the location check. Compare shows the factory setup. Apply and save installs the draft and saves a local preset per social identity or offline profile. Escape discards the draft and releases the car. Local admin and TestZone deliveries restore the preset. There is no cloud sync, browser import or purchase flow.

The actor replicates InstalledWorkshop. Workshop is the local visual state. ServerWorkshop accepts builds on the owning connection in admin mode and checks ranges and occupancy. FKoukiBuild stores diameter and camber as integer tenths. PryorsKoukiParts adjusts the visible body and counter-transforms the wheel hubs. Stock collision, damage contacts, steering and grip remain unchanged. The replacement face ranges depend on the shipped Kouki FVC topology. Revalidate them on each mesh export.

For the workbench, run My Base with -KoukiBenchTest -KoukiCapture=<absolute output directory> and an isolated third-house save. Check KOUKI BENCH PASS and bench-old-spot.png, bench-against.png and bench-workshop.png. Verify the prompt in the middle and against the workbench, then check Use, lift alignment and Escape in both cases. Admin checks use TestZone with -KoukiWorkshopTest -KoukiCapture=<absolute output directory> in an isolated editor game. Check KOUKI probe PASS and inspect workshop.png. Use the paired Coast walkthrough with -RoadInput=14 -KoukiPeer for the replicated setup. The pilot checks in-memory save round trips, not persistence across machines. Dynamic clearance, long-term wear, damage and reconnection still need dedicated trials.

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

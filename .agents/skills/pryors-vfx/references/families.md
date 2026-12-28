# Transferring the method

These are engineering starting points. Check the current identity and ask for any open artistic decision. Use only the families relevant to the request. Code paths start in Source/Pryors.

## Brief for a new effect

Record the event and owner, visible origin, direction, surface or medium, viewer distance, repetition rate, interruption and recovery. For each visible layer identify its space, first readable moment, peak, end and maximum simultaneous instances. Write down what the viewer should still be able to see through the busiest frame. Define a failure case before tuning.

## Choose a nearby implementation

| Family | Start with | First checks |
|---|---|---|
| Muzzle, ejection, trail | Gameplay/Equipment/PryorsCombat.cpp, Gameplay/Vehicles/PryorsImpact.cpp, Visuals/Characters/PryorsCasings.cpp | Keep the visible muzzle origin, the single approved trail and cover occlusion. Separate shell movement from the weapon after ejection. Check both shoulders, rapid fire and the remote shooter. |
| Smoke, gas, blast | Gameplay/Equipment/PryorsCaldera.cpp | Trace actual detonation and ground contact. Separate immediate impulse from lingering volume. Keep the visual boundary consistent with existing gameplay and inspect a viewer inside, outside and behind cover. |
| Vehicle plume or exhaust | Gameplay/Equipment/PryorsDamage.cpp, Visuals/Vehicles/PryorsDriftFX.cpp | Follow the source while emitting, leave released residue in world space. Check idle, acceleration, reverse, stopping, despawn and moving observers. Check for duplicate emission on prediction replay. |
| Driving surfaces | Visuals/Vehicles/PryorsDriftFX.cpp, Tests/DriftFX.ps1 | Keep each wheel independent. Cross a verge at an angle and confirm old particles retain their material. Apply the project driving skill and matched baseline when driving is involved. |
| Tools, locks, electrical faults | Find the actual interaction state and socket in the gameplay owner. Search for Drill, Heist and Security. | Compare approach, powered contact, loss of contact, cancellation, completion and restart. Keep any deposit on the receiving object. |
| Leaks, fire and ambient emitters | Search the level owner, existing environment materials and placed effects | Bound simultaneous sources by relevance. Check a camera crossing the emitter, an occluder, streaming out and back, and removal of the source. |

## Three ways to catch convincing-looking mistakes

- Move the emitting object after a burst. A mark fixed to a door should travel with it. Detached chips should not. Check a rotating door as well as a translating vehicle.
- Interrupt immediately before contact and again immediately after. The first run should leave no impact. In the second, already released debris should finish without creating a second burst.
- Keep the camera and event seed fixed. Compare the first readable frame, peak spread and late residue. Then repeat with fresh seeds at gameplay distance. If the material reads only in slow motion or only by tint, change the shape, speed distribution or timing first.

For repeated effects estimate the live population from events per second, elements per event and lifetime. Add overlapping sources and test above that estimate. Inspect the response when a pool wraps. Budget translucent screen coverage, update time and draw calls separately. Record the test hardware, rendering settings and camera path with any measurements.

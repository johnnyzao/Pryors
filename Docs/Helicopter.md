# Civil helicopter

The solo test vehicle uses its own pawn and flight state. The road fleet and its network prediction are unchanged. The helicopter requires all three static meshes in /Game/Pryors/Art/Helicopter. It is not a garage purchase or a network vehicle.

## Try it in Development

In a private TestZone session, use K, Vehicles, Helicopter with a clear, level area ahead. Approach the side on foot. Use the car key (E by default) to board. The rotor spools up automatically. Release the cyclic to level out and slow down. Release climb or descent to settle at a hover. Land and wait until the skids stop sliding before pressing the car key to leave. Exit checks both sides for room.

| Action | Assisted | Independent |
| --- | --- | --- |
| Select via console | Pryors.FlightLayout 0 | Pryors.FlightLayout 1 |
| Climb and descend | Space and left Ctrl | W and S |
| Nose down and up | W and S | Numpad 8 and 5 or mouse |
| Bank left and right | A and D | Numpad 4 and 6 or mouse |
| Turn | Horizontal mouse | A and D |
| Look around | Hold right mouse | Hold right mouse |

The movement, jump, crouch, aim and car actions use the player's bindings. The four keypad alternatives are fixed. The console selection is temporary. Only the assisted profile is exercised by the native flight test.

## Landing and contact

On a low-speed approach the collective softens the last six metres of descent. This assistance fades between 6 and 12 m/s of horizontal speed. Bleed off forward speed first for a short landing. Carrying speed onto the pad produces a longer skid along the runners than across them. A hard arrival can briefly lift the skids again. Applying climb interrupts this rebound.

Four contact probes at the strut mounts test the ground against a common plane. The aircraft aligns on gentle slopes up to about 12 degrees. An unsupported rail can slip off an edge. Boarding and exit require at least a quarter second of continuous support, less than 0.35 m/s of horizontal speed and less than 5 degrees per second of yaw.

The nose, cabin, runners, tail boom, tail rotor and spinning main rotor check for obstacles. The aircraft is light, so a knock costs control. See Damage below. A substep uses up to three contacts so that a slide can continue along a wall or reach a corner.

The contact geometry is approximate. Six overlapping strips cover the main rotor's path above 15 percent speed. The tail rotor uses a sphere. These are movement checks for the aircraft. They do not simulate damage to people, or surface-specific friction.

## Damage

| Contact | Result |
| --- | --- |
| Main rotor touches anything while it turns | The three blades shatter and fly off. Lift and control are gone for good. The aircraft tumbles and falls |
| Tail rotor touches anything while it turns | It breaks off. The aircraft spins and neither pedal stops it. Lift remains, with reduced control at first |
| Body or runners above 0.6 m/s | The aircraft is thrown over and turned away from the contact. Between 40 and 100 percent of the control is lost and returns within 2.6 seconds |
| Body or runners above 9 m/s | The blades are lost too |
| Landing between 4 and 8.5 m/s | Some control is lost for a moment |
| Landing above 8.5 m/s | The blades are lost |

Gentle landings and sliding along a surface are not knocks. A wreck stays where it falls. It leans on its skids, or lies on its side after a steep fall, and cannot be boarded or repaired. The pilot can always leave it once it stops.

Impacts hurt the pilot, straight to health like a fall on foot. The airframe takes part of it: up to 18 km/h into the surface costs nothing, 36 km/h costs 13, 54 km/h 34, 72 km/h 62 and 90 km/h everything. Each impact counts, so a wall and then the ground add up. A fatal hit in the air leaves one point until the ground. The pilot then goes down beside the wreck. The rule is PryorsImpact::Cockpit.

SM_RotorBroken replaces the main rotor and SM_BladePiece is thrown three times. Both are cut from the approved rotor by Assets/Vehicles/Helicopter/Unreal/export_broken.py and installed by import_broken.py. The pieces fall and bounce without blocking anything and disappear after 25 seconds. The impact reuses the crash effects, the sounds GT_Crash and GT_Wreck, and the visual sound arc of the cars.

## Verification

- Compile Tests/flight.cpp as C++17 with assertions enabled. Keep its executable and object file under output. It tests control mixing, impact energy, landing assistance, rebound, skid travel and a fixed manoeuvre at six frame rates.
- Run `python Tools/RunTest.py -n 1 -- Tests/flight.py` after a Development build. It creates a level pad above the TestZone and exercises boarding, takeoff, forward flight, airborne exit refusal, landing and exit. It also tests soft and hard touchdowns, partial support, two slopes, a low step, a low ceiling, a nudge on the nose, the loss of the tail rotor, two main rotor strikes and a fall to the ground. It writes a new folder under output and requires both FLIGHT_CONTACT PASS and FLIGHT_TEST PASS.
- Add `--crash` to fly into a wall with the player keys, hold full climb during the fall and leave the wreck. It writes five captures and checks that the pilot survives with less health. Use `--fatal` for a weak pilot who must go down on the ground.
- Inspect the cabin, rotor pivots and ground clearance in a rendered session separately. The automated test does not validate appearance, audio or network play.

## Development evidence

Three private TestZone runs on 27 December 2026 passed with picture and the audio mixer on. UnrealEditor-Pryors.dll had SHA-256 `38de941b9c089e576541e1f34cdf9a3bb7e557baf27b49c8e55222fb2bf4d4f8`. The pad is an invisible collision fixture above the map. The test spawned the aircraft directly. The menu path was not exercised.

- `output/flight-test-1798413944048896100`: normal flight, landing and exit without losing health. A 6 m/s touchdown rebounds and settles. The aircraft settles on the 7 and 12 degree slopes with no measurable height error.
- `output/flight-test-1798413950664469300`, with `--crash`: the player keys fly it into a wall. The blades break, it falls about 24 m with full climb held, comes to rest and the pilot leaves. The wall cost 23 health and the ground 69, so 8 of 100 were left.
- `output/flight-test-1798413934800377000`, with `--fatal`: the same crash with 30 health. The pilot went down on the ground, not in the air.

All runs also cover a nudge on the nose, the loss of the tail rotor and a tail thrown against a ceiling at the fastest turn a knock can give. Tests/flight.cpp passed at six rates from 30 to 240 Hz. A 1.5 m/s knock tilts the aircraft 15 degrees and costs 1.4 m of height. A 5 m/s knock tilts it 64 degrees. Nobody has judged the sounds by ear.

## Scope

The flight tune is provisional. The model supports cyclic tilt, collective, yaw response, drag, independent world momentum and powered hover. The pilot is hidden during flight. Passenger seating, moving doors, fuel, repair, persistence and multiplayer are outside this first implementation.

# PRYORS · Locomotion on foot

## Surface swimming

The player chose treading water and forward swimming for Raven and Hush on
28 December 2026. The [four cycles](../Assets/Characters/Motion/Swim.md)
use a separate bank. The shared driver measures 147 cm from the mesh origin
to the waterline. The walk, run, jumps and retired gallery slots stay intact.

The movement component tests the water sheet in Porto and Marina during
predicted movement. The capsule centre travels 55 cm below the surface at up
to 180 cm/s. Shallow ground keeps the walking pose. A walkable slope returns
the player to land. There is no diving control. The player stows a gun on
entry and draws it on exit only if it was out before entering. The draw
clock gates the next shot. Both cycles use server time, with the amount of
forward stroke set by horizontal speed. The shoulder camera checks the
waterline and nearby cover.

For acceptance, walk into deep water, stop, reverse, return up the beach
and re-enter from a fall. Check entry and exit on both shoulders,
with empty hands, a pistol and a long gun. Test the original holster state
after exit, including a quick reversal. Verify the Marina recovery threshold
and check that the server and observer agree on the pose. The synthetic
TestZone trials do not cover the water meshes or the real shore.

Run the real shoreline round trip with
`python -B Tools/RunTest.py -n 3 -- Tests/swim_net.py --shore --city PortoGaia --body Raven`.
Use `-n 1` and append `--solo` for one player. Repeat with Hush and Marina.
The test starts on dry ground at the Porto beach or the third Marina pontoon
from the west. Its 3.4 m wide slipway descends 3.5 m over 14 m, reaching
below swimming depth. The runner walks out, swims, stops, turns and walks
back using movement input alone. Remote swimmers stop at the slope until
the walking update arrives so extrapolation cannot push them up the bank.

## Ground movement

Grenade carry uses the grenade steps of `Step.bin`, described below. Sprint and crouch retain their own banks. The arm swing follows the blended foot positions, so reversing or changing pace does not reset a separate arm clock. These changes do not alter capsule velocity, throw timing or the approved hand fit.

Ctrl crouches while it is held. Crouched is the lowest posture. The maximum crouched speed is 170 cm/s and the capsule half-height is 59 cm.

During the sprint, Ctrl also crouches. The key can be changed in Settings → Keys. The [slide was removed](Future/Slide/README.md).

**Walk, run and sprint, 28 December 2026.** The player approved a new walk, run and sprint on the study page, with empty hands, a long gun and a pistol, for Raven and for Hush. `Content/Pryors/Motion/Stride.bin` holds the 18 clips, and four standing arm poses, and `Tools/Atelier/BakeStride.mjs` writes them. They replace the walk of Gesture 11, its start and stop, and the 21 December run and sprint below. The crouched legs and torso and the standing poses stay. In development, `Pryors.Stride 0` shows the clips before it.

- **Weapon in hand:** moving, the arms follow the armed clip. Walking and running with a long gun, the free hand holds its handguard. In the sprint and with a pistol it swings. Standing still, the same hold settles in 0.3 s: a long gun stays in both hands across the chest and a pistol points down in the right hand. It replaces the raised carry by order of 28 December 2026. Aiming, shooting, reloading and throwing keep their own poses.
- **Weapon in hand, crouched:** the same low hold, never the raised one. Moving crouched folds the chest over the thighs, so with a long gun both arms turn up 36° about the shoulders and the weapon clears the legs. A pistol follows the arms of the walk.
- **Between two holds:** into and out of the sprint the arms, the place of each design and its clearance change together in 0.35 s. Halfway, `PryorsRifleHold::Cross` gives the elbow and the hand a little room past the arm and the head. Out of the sprint the free hand comes round to the front first and reaches for the handguard in the second half.
- **Other actions:** taking loot, drinking and breaking glass leave the weapon in the low hold. After an action that needs both hands, the weapon comes back straight to it.
- **Lowering the sights** takes 0.42 s with soft ends. Raising them is as quick as before.
- **Beside a wall,** the muzzle of a long gun rises towards the hold of the old raised carry, in front of the shoulder with the elbow under it, at 300° a second at most. The wrist stays inside its range and the forearm does not turn over.
- **Drawing and putting away standing, at a walk or a run:** only the arms leave the stride. The torso, the neck and the head stay with it. Two ramps in `FPryorsGesture10` drive the weapon arm: `Hip` brings the hand to the holster and `Rise` takes the weapon from there to the hold of the stride. They go on for a moment after the gesture's clock, which still decides when the weapon shows (36%) and when it can fire (0.56 s, 0.48 s with a pistol). The hand reaches the holster as the weapon shows, and the same ramp then lifts and raises it (`Lift`), so a draw is one movement. The clip underneath changes during the gesture without a pose blend (`bGestureOnly` in `PryorsRig.cpp`): a blend holds the arm still halfway and draws it twice. The sprint has no blend either. The fingers are closed on the grip before the weapon shows. With a long gun, the free hand lets go of the handguard first and takes hold of it last. The legs and the torso change to the armed clip, or back, once, halfway through the gesture. In the sprint the gesture plays its own keys and the hold of the stride takes the arm over while it still moves (`Takeover`, `KeysOut`), so the weapon makes one movement there too. A draw or a holster ends the way it started: `HoldPace` keeps the share of the sprint it began with when the sprint starts or ends in the middle of it.
- **Putting away in the sprint:** as soon as the weapon is out of sight, the body takes the empty-handed sprint and the arm goes from the holster into its swing. It used to keep the armed sprint for the hand-over, and the empty hand waited in the hold of the weapon.
- **Every rifle clear of the body:** the strides hold one long gun, and each design has its own stock and magazine. `PryorsRifleHold.inl` moves the arm and the weapon together, per design, for the walk, the run, the sprint and the holster, with its own sprint and holster for Raven and for Hush. In the sprint only the arm gives way, mostly the elbow, and the weapon keeps the angle of the clip: the player refused a version that turned it on its side. It replaces the upright elbow clearance over a stride, which bent the wrist up to 62° sideways in the sprint.
- **Hands on the weapon:** `PryorsCarryHands.inl` holds the approved hands of the nine standard weapons for both bodies: wrist, fingers and thumb, the same place on the weapon standing, in the walk, the run and the sprint. `PryorsSupportGrip::Carry` closes them last, over every other hand layer, by the share of the stride and the stand. The support hand follows only while it holds the handguard. Aiming, reloading, the bolt and the draw keep their own hands. The model leaves the hand socket while these hands are on and keeps the place the socket would give it, so the weapon does not move. With the MX7, the left elbow of Hush hangs clear of the waist. The R-38, the T-45, the LB-6 and the G-200 keep `PryorsTrialHands.inl`.
- **Steady weapon, 29 December 2026:** over a stride the forearm of the firing hand stays on one side of its range and the wrist trim leaves the hand alone (`Firm` in `SettleArm`), so the KA-47 no longer shakes in the sprint. `StockTurn` stands down by the same share as `ClearStock`. It also stands down over 0.12 s while a hand works the bolt or the magazine and while the weapon goes to or from the sights, because its new angle on every frame shook the AWX after each shot and the MK4-A, AWX, KA-47 and GR-12 in the reload. Elsewhere it works as before. On the frame the model leaves the hand socket, the turn limit starts from the socket, because the relative rotation is still the one in the hand. The AWX has its own sprint row, with the stock outside the elbow. Measured outside the engine, not seen in the game.
- **Weapon still in the sprint and the jump, 29 December 2026:** by order of the player, the sprint and every jump hold a long gun still and upright beside the firing shoulder, the barrel ahead and the firing elbow close to the body, never inwards. The sprint and its jump share one hold, so the weapon does not move when the feet leave the ground. The face stays ahead and level, and the trunk turns and leans less in the jump. `PryorsLeapHold.inl` has one hold per weapon and body for the jumps from the stand, the walk and the run, and one for the sprint, where the free arm swings with the clip. In the stride the shoulder keeps the sway of the clip (`Middle`, `Sway`) and the weapon rides with it without turning in the hand. `FPryorsMotionPlayer::LeapShare` brings the hold in over 0.3 s for the sprint and the standing jump and 0.16 s for the others, and stands down the stride's places of `PryorsRifleHold` and `PryorsWeaponRoom` by the same share. Where the stock would cross the forearm on the way in or out, `Ways` takes the weapon round it. The sprint rows of the draw, the holster and the sights in `PryorsWeaponRoom.inl` were fitted again over this hold. `Rooms` moves four of the sprint holds of Hush by up to 3 cm, because on the left shoulder the stock touched his hip. Pistols and empty hands only keep the face ahead. Measured outside the engine on the skins of both bodies: nothing goes in more than 0.1 cm in the sprint or its jump, on either shoulder. Drawing or putting away in the sprint still leaves up to 2.4 cm for about two frames on the G-200, and 1.2 to 1.5 cm on the LB-6, the AWX and Raven's G-200. The first moments of a draw in the sprint were fitted again: the weapon came out up to 10 cm inside the hip, now at most 1.2 cm, 2.2 cm on Raven's AWX. A draw interrupted in the sprint still touches for a few frames, up to 2.8 cm, 4.9 cm on the G-200 of Hush. Not seen in the game.
- **Hush:** his hips and legs are baked from his own body, not solved again on the shorter legs of the driver. His skin follows the rotations of the driver, so he moves as on the study page.

**Aimed steps, grenade steps and jumps, 28 December 2026.** Approved on a second study page. `Content/Pryors/Motion/Step.bin` holds 96 steps and `Leap.bin` 24 jumps. `Tools/Atelier/BakeSteps.mjs` writes both and `python Tests/steps.py` checks them. In development, `Pryors.Steps 0` shows the clips before them.

- **When:** while the body faces its aim, with a weapon or a grenade, the eight directions have their own step. The slow set is the aiming pace, 120 cm/s. The fast set, 251, is for shooting on the move without aiming. It comes in above 185 cm/s and leaves below 170. A fast step with a grenade uses the legs of the long gun's fast step.
- **Feet:** the planted foot moves at the speed of the ground. Before, it slipped 90 to 130 cm/s in every direction but forwards. All the steps load the left foot at the same phase, so a change of direction or pace keeps the feet. Where the feet cross, the shins stay at least 10 cm apart.
- **Upper body:** aiming keeps the approved pose of each weapon and the grenade keeps its hold beside the shoulder. Only the hips and the legs are new.
- **Jumps:** one take from the lift-off to the landing for each pace (standing, walk, run, sprint) and for empty hands, a long gun and a pistol. The time in the air follows the vertical speed of the capsule. The height and the speed do not change. A stride takes over at the moment and the phase stored in the clip. A step forwards cuts the standing landing 0.13 s after touchdown. The weapon keeps the hold of the pace through the whole jump, and the standing jump starts and ends in the standing hold with the feet of the idle. Landing on higher ground fades to the touchdown. Stopping in the air or on landing changes to the standing landing, and landing crouched goes straight to the low pose.
- **Sideways and backwards**, and when stepping off an edge, the body uses the standing jump. A drop shorter than 0.12 s, such as a kerb or a stair, does not interrupt the stride. A fall from a height keeps the previous fall and landing.

**Pace, 28 December 2026.** Sprint 510 cm/s, run 251 and slow walk 120, down from 640, 440 and 175. Aiming is 120 and crouching 170, down from 295 and 300. Reloading keeps 70% of the pace, stolen gold blocks the sprint and cocaine adds 15% to it. The values live in `PryorsFps::Pace`. The run cycle comes in above 185 cm/s and the sprint above 380. Movement spread follows the run. Wearing an item on the move is cancelled above 256 cm/s. The guards slow down in the same proportion: 120 on their round, 240 at a run and 137 sideways.

**Stride cadence, 21 December 2026, only without `Stride.bin`.** The Run and Sprint cycles of Gesture 11 follow the speed of the capsule between 0.75× and 1.4×. Measured on the study rig, their feet plant at 507 and 593 cm/s. Run plays at 0.87× at 440. Sprint keeps its original cadence at 640, 8% above the plant. The sprint cycle comes in above 560 cm/s. The poses do not change. The walk, side and back cycles keep their fixed cadence.

**Run and sprint, 21 December 2026, only without `Stride.bin`.** The player chose the Neutral run and sprint of the Game Animation Sample, the same family as the approved GASP jump. They replace the Run and Sprint cycles of Gesture 11 above and leave the walk, side, back and start or stop cycles alone. The clips live in `Content/Pryors/Motion/RunGASP.bin`. The cadence follows the capsule, about 183 steps a minute at 440 and 244 at 640. The planted foot moves at the speed of the source. In the engine it slips 3.2 cm at most per contact, against 7.9 before, and the hip and ankle stay inside the anatomy table. A sprint takes over from the running landing at phase 0.32 and a run at 0.86, on the same foot. In development, `Pryors.RunGASP 0` shows the old cycles. Without the file the game uses Gesture 11.

**Shooting while running.** A new fire click with the run key held cancels the sprint and shoots at once, on the ground or halfway through a jump. In the air the momentum is kept. On the ground the speed changes to normal running speed while you shoot. With the key still held, the sprint returns 0.45 s after the last shot. Pressing the run key again while shooting releases the trigger and resumes the sprint.

The trial `Tests/Walkthrough.ps1 -Scenario LocomotionTest -Render -Fps 60 -NoCapture` checks the change from sprint to crouch, crouched movement and the running jump. For the network, add `-Pair -LagMs 50` and repeat with `-ClientLocomotion`.

## Change of direction and shoulders with a weapon · 16 December 2026

Outside aiming the body turns towards the path. The visible rotation accelerates and brakes continuously, without changing the speed or the collision. While the body rotates, the legs use the forward stride. A new stride only comes in when the direction holds for 0.1 s and it continues in the same phase of the cycle. When aiming, the side steps and the backward step stay, swapped when the weapon is on the left shoulder.

With the weapon down, the torso, the neck and the arms follow the stride. When aiming, the chest opens towards the target and sits at 30° on the MK4-A and 12° on the PX9-S, without moving the hands or the weapon. These angles were studied in Clay Graph with the Thief skeleton and are in `AimChest`. The clavicles have a soft limit.

In the Bay, `-game -PryorsPoseMotionTest` goes through the poses on both shoulders, the reload and six quick key changes. Add `-PoseShots=<pasta>` to save images and look for `PRYORS_TEST` in the log.

## Approved reference and motion capture · 13 December 2026

The character uses motion capture from the [CMU Graphics Lab](https://mocap.cs.cmu.edu/), with funding from NSF EIA-0196217. BVH conversion by Bruce Hahne, distributed in the [CMU archive](https://github.com/una-dinosauria/cmu-mocap/tree/09a07f54f3bbb58797325f009282d0b2048a2871). The [usage note](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/READMEFIRST.txt#L156-L162) allows commercial projects. Keep these credits in the distribution.

| Recording | Original frames at 120 Hz | Application |
| --- | --- | --- |
| 09_01 | 8–96 | Forward running cycle, pelvis, torso, knees, ankles and foot orientation |

To regenerate the data, run `python -B Tools/BakeLocomotion.py` with NumPy and SciPy. The converter checks the SHA-256 signatures, resolves the BVH hierarchy, adapts the measurements to the skeleton and writes [the tracks at 60 Hz](../Source/Pryors/Visuals/Characters/PryorsMotionData.inl). The [character component](../Source/Pryors/Visuals/Characters/PryorsBodyMesh.cpp) interpolates this data directly in Unreal and adjusts the joints to the ground. Movement stays under the control of the simulation. There are no BVH files to load in the game and no new UAnimSequence sequences in the editor.

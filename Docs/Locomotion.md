# PRYORS · Locomotion on foot

Grenade carry uses the grenade steps of `Step.bin`, described below. Sprint and crouch retain their own banks. The arm swing follows the blended foot positions, so reversing or changing pace does not reset a separate arm clock. These changes do not alter capsule velocity, throw timing or the approved hand fit.

Ctrl crouches while it is held. Crouched is the lowest posture. The maximum crouched speed is 170 cm/s and the capsule half-height is 59 cm.

During the sprint, Ctrl also crouches. The key can be changed in Settings → Keys. The [slide was removed](Future/Slide/README.md).

**Walk, run and sprint, 28 December 2026.** The player approved a new walk, run and sprint on the study page, with empty hands, a long gun and a pistol, for Raven and for Hush. `Content/Pryors/Motion/Stride.bin` holds the 18 clips and `Tools/Atelier/BakeStride.mjs` writes them. They replace the walk of Gesture 11, its start and stop, and the 21 December run and sprint below. The crouch and the standing poses stay. In development, `Pryors.Stride 0` shows the clips before it.

- **Weapon in hand:** moving, the arms follow the armed clip. Walking and running with a long gun, the free hand holds its handguard. In the sprint and with a pistol it swings. Standing still, the weapon returns to the raised carry. Aiming, shooting, reloading, crouching and throwing keep their own poses.
- **Drawing and putting away at a walk or a run:** only the arms leave the stride. The torso, the neck and the head stay with it. Two ramps in `FPryorsGesture10` drive the weapon arm: `Hip` brings the hand to the holster and `Rise` takes the weapon from there to the hold of the stride. They go on for a moment after the gesture's clock, which still decides when the weapon shows (36%) and when it can fire (0.56 s, 0.48 s with a pistol). The fingers are closed on the grip before the weapon shows. With a long gun, the free hand lets go of the handguard first and takes hold of it last. The legs and the torso change to the armed clip once, at the end of the draw or the start of the holster. In the sprint and standing still, the gesture is the same as before.
- **Putting away in the sprint:** as soon as the weapon is out of sight, the body takes the empty-handed sprint and the arm goes from the holster into its swing. It used to keep the armed sprint for the hand-over, and the empty hand waited in the hold of the weapon.
- **Every rifle clear of the body:** the strides hold one long gun, and each design has its own stock and magazine. `PryorsRifleHold.inl` moves the arm and the weapon together, per design, for the walk, the run, the sprint and the holster, with its own sprint and holster for Raven and for Hush. In the sprint only the arm gives way, mostly the elbow, and the weapon keeps the angle of the clip: the player refused a version that turned it on its side. It replaces the upright elbow clearance over a stride, which bent the wrist up to 62° sideways in the sprint.
- **Hands on the weapon:** `PryorsCarryHands.inl` holds the approved hands of the nine standard weapons for both bodies: wrist, fingers and thumb, the same place on the weapon standing, in the walk, the run and the sprint. `PryorsSupportGrip::Carry` closes them last, over every other hand layer, by the share of the stride and the stand. The support hand follows only while it holds the handguard. Aiming, reloading, the bolt and the draw keep their own hands. The model leaves the hand socket while these hands are on and keeps the place the socket would give it, so the weapon does not move. With the MX7, the left elbow of Hush hangs clear of the waist. The R-38, the T-45, the LB-6 and the G-200 keep `PryorsTrialHands.inl`.
- **Hush:** his hips and legs are baked from his own body, not solved again on the shorter legs of the driver. His skin follows the rotations of the driver, so he moves as on the study page.

**Aimed steps, grenade steps and jumps, 28 December 2026.** Approved on a second study page. `Content/Pryors/Motion/Step.bin` holds 96 steps and `Leap.bin` 24 jumps. `Tools/Atelier/BakeSteps.mjs` writes both and `python Tests/steps.py` checks them. In development, `Pryors.Steps 0` shows the clips before them.

- **When:** while the body faces its aim, with a weapon or a grenade, the eight directions have their own step. The slow set is the aiming pace, 120 cm/s. The fast set, 251, is for shooting on the move without aiming. It comes in above 185 cm/s and leaves below 170. A fast step with a grenade uses the legs of the long gun's fast step.
- **Feet:** the planted foot moves at the speed of the ground. Before, it slipped 90 to 130 cm/s in every direction but forwards. All the steps load the left foot at the same phase, so a change of direction or pace keeps the feet. Where the feet cross, the shins stay at least 10 cm apart.
- **Upper body:** aiming keeps the approved pose of each weapon and the grenade keeps its hold beside the shoulder. Only the hips and the legs are new.
- **Jumps:** one take from the lift-off to the landing for each pace (standing, walk, run, sprint) and for empty hands, a long gun and a pistol. The time in the air follows the vertical speed of the capsule. The height and the speed do not change. A stride takes over at the moment and the phase stored in the clip. A step forwards cuts the standing landing 0.13 s after touchdown.
- **Sideways and backwards**, and when stepping off an edge, the body uses the standing jump. A fall from a height keeps the previous fall and landing.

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

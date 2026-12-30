## Mandatory anatomy of the animations

- No pose, key or intermediate frame may exceed the human joint range. Angles are measured from the reference pose:

  | Joint | Range |
  | --- | --- |
  | Hip | flexion from -20° to 120°, abduction from -25° to 45°, rotation of ±40° |
  | Knee | 0° to 150° |
  | Ankle | flexion from -20° to 50°, lateral tilt of ±20° |
  | Shoulder | extension up to 60°. The clavicle follows the elevation and protraction of the arm (scapulohumeral rhythm) |
  | Elbow | 0° to 145° |
  | Wrist | flexion from -70° to 75°, deviation of ±25°, pronation-supination of ±95° |
  | Neck | tilt from -60° to 50°, rotation of ±75°, lateral tilt of ±40° |
  | Spine | tilt from -35° to 70°, rotation of ±40°, lateral tilt of ±35° |

- The twist of the arm and thigh is shared among the twist bones. The forearm and the shin never rotate on themselves beyond the limit. The feet and toes do not twist to compensate for the leg.
- Share the twist of the forearm once, after the last layer that turns a hand (`PryorsSupportGrip::Forearm`). Shared earlier it goes stale and pinches the wrist. Never correct a wrist by turning the forearm under a hand that is already on its goal: the hand leaves the goal and takes the weapon into the arm. The up carry stays exactly as approved: do not move the weapon to improve a measurement.
- No part of the body enters another part of the same body, another character or the floor. Validate collisions on the visible mesh, with the proportions of that body and not only those of the driving skeleton, including the hands, fingers, feet and the grips between two characters. The tolerance is 1.2 cm, which corresponds to skin contact.
- In a contact between two characters, only one chases the other. The other keeps a target of its own, so that the limbs do not pull each other in a circle.
- Check every action, frame by frame, before showing a preview or integrating into Unreal. The reference is the checker of the knockdown study (`anatomia.js` in `output/knock-anim-1217/preview/`, also in `Caido-Estudo01.zip`). To explore or demonstrate joint ranges, *blending*, IK or transitions interactively before integration, it is recommended to use the `interactive-explainer` skill with limit overlays in `Debug` mode.

<a id="transição-obrigatória-entre-a-arma-e-a-animação"></a>
### Mandatory transition between the weapon and the animation

The **Palma** (plate, 2.0 s) and the **Ombro** (medic kit, 5.0 and 5.5 s) are the reference approved by the user on 20 December 2026 for the interaction with the weapon. All new or redone animations that occupy the hands follow this transition, on the way in and on the way out.

1. **Stow.** The weapon goes down to the holster in the hand, with the weapon swap gesture sped up (0.28 s, 1.45×). If the clip has slack at the start, like the cocaine, stow at the normal pace (0.40 s) and go without a pause from the holster to the object. The object only appears after the hand is empty.
2. **Gesture.** The hands work with the weapon out of sight. It never stays suspended, nor disappears or reappears in the hand.
3. **Draw.** Once the object is put away, the hands separate and the right one goes to the holster. The draw starts 0.2 s before the end of the use and finishes in the normal carry. The hands do not rush to meet on the weapon. If the end of the clip becomes hurried, slow it down and take the time from the central part of the gesture.

- The transition fits within the duration of the use and does not change the replicated clock. The owner and the observer see the same thing.
- The passages between the transition and the gesture blend the pose in 0.14 s, without jumps.
- A shot that interrupts the gesture returns the weapon to the hand immediately, without a draw. If the use continues after the shot, the weapon goes back to the holster (0.28 s) before the hands resume the gesture.
- The car repair, the cocaine, the vests and the Painkillers already follow the transition. Drink, food, syringe and revive are going to be redone and will adopt it then.
- Exception approved by the user on 22 December 2026: ADREX and ORVEX never put the weapon away. It stays in the up carry while the free hand drinks and the teeth pull the cap, mirrored on the left shoulder (`PryorsDrink.cpp`, solver in `PryorsDrinkSolver.inl`). An accepted shot cancels the drink and keeps the item, as it does for plates, medic kits, pills, cocaine and repair kits. Taking a grenade or changing weapon also cancels it and keeps the item (see [one action at a time](Game.md#one-hand-action)).
- Opening locked loot follows the same transition (`PryorsUnlock.cpp`, approved on 23 December 2026 as "Duas mãos"). There the arm also takes the weapon round the side, so that it does not cross the furniture. Closer than 48 cm to the front (50 crouched) the body first steps back up to 14 cm, one foot after the other, and comes forward again after the draw. The step takes at most 0.14 s of the wait. The approved stow and draw did not change for the other actions.
- **Limits on the arms start under the gestures.** Unlock, Terminal and glass are layered over the settled arms. Every limit that starts from the last pose shown (`SettleArm`, `StockTurn`, the raised/stride handoff, `ReleaseArms`) reads `ShownArms` in `FinalizeBoneTransform`, which is that pose without the gesture. From the pose on screen the same turn was added again on every frame, and the arm and the weapon spun. A new gesture layered there joins the `UnderGesture` condition.
- **A gesture that changes curve goes on from the angle shown.** Let go, started again or taken by a shot, the way round the side passes through `FPryorsAside`, never straight from one curve to the other. It turns the shoulder only, at most 27 degrees standing and 10 crouched, and only with long guns: from the low carry the old swing put the stock through the back. A pistol already hangs by the thigh.
- **A gesture asked again never starts from zero over itself.** The loot gesture keeps the one still on screen underneath (`FPryorsLootReach::Before`) until the hand has reached again. ADREX and ORVEX let the hand get home first and then join the new use. Restarting the clock alone dropped the whole pose in one frame.
- **The loot gesture keeps clear of body, bag and table.** Crouched it has its own strokes, with empty hands in front of the belly and with a gun along the side to the hip, and one more of each over a table. The elbow stays under the shoulder. Standing, only while the hand is behind, the collarbone sinks 7 degrees and the arm opens 8. The bag swings as far as each body and side need (`Hangs` in `PryorsWearPack.cpp`) and the strap has the same swing in the shapes `LootRight` and `LootLeft`. Measure the whole skin: arm against trunk, bag against both arms and the back, strap against the shoulder. Take the pace from footage of play, never from the length of a clip: a game may play it at another speed.
- Exception approved by the user: breaking the glass of a display never puts the weapon away (`PryorsSmash.cpp`). Since 28 December 2026 the free fist strikes, in place of the elbow of 23 December. The other hand keeps the weapon raised, and the robbery gesture follows at once. The body steps to the distance of the study before the blow and back after it. On the jewelry counter a standing runner breaks the top, a crouched one the front. The blow is counted from the end of the wait, so it lands in the same instant as the glass breaks. A shot, a reload or a throw takes the arms back.
- The sound of the gesture includes the stow and the draw and follows these times.
- In the code, add the item to `HasBeats` in `PryorsConsume.cpp`. `GestureBeat` gives the phase of the weapon and `HandProgress` the time of the clip. In other gestures, reuse the same principle and the clock of Gesto10.
- Film with `Tests/plate_gesture.py` (`--kit` for the kit, `--gesture repair`, `cocaine`, `vest` or `pills`) and compare the way in and the way out with the reference, frame by frame, standing still and running, from the front and over the shoulder. A preview without the weapon, such as the browser one, does not validate this transition.

### Validation of new or changed animations

- **The approved motion has regression tests, asked by the player on 29 December 2026.** Run them after any change to the strides, the jumps, the draw, the holds, the arms or a gesture over them. They compile the game's own code outside the engine and never open the game:
  - `python Tests/weapon_motion.py`: the draw and the holster in one movement, the sights on the target and at the approved height, crouched too, and the still hold of the sprint and the jump, for the 13 weapons and both bodies.
  - `python Tests/arm_layers.py`: the last layers of `FinalizeBoneTransform` over recorded strides. The weapon, the hands and the elbows must be where they were approved, frame by frame, on both shoulders, without spinning or shaking.
  - `python Tests/hand_before_weapon.py`: the free hand never takes a long gun that is still upright from the sprint, through jumps, long falls, stops and crouches in any order.
  - `python Tests/weapon_swap.py`: a weapon swapped for another goes away exactly like the same weapon put away, and the elbow neither twists nor jumps, for all 13 weapons, both bodies and both shoulders, from standing to the sprint, also with the keys pressed over and over.
  - `python Tests/wall_pose.py`: a raised weapon beside a wall goes across the chest without a jump, the left hand lets go of a long gun before its arm twists and takes hold again further out, for the 13 weapons and both bodies.
  - `python Tests/approved_motion.py`: the clips, the tables of holds and the bodies are the approved ones.
  - `Tests/stride.py`, `steps.py`, `smash.py`, `unlock.py` and `revive_motion.py` check each clip on its own.
- A failure names the weapon, the body, the pace and the moment. If the change was not meant, undo it. If it was, show it to the player first and only then run the same test with `--approve`, in the commit of the change. Never approve to make a test pass.
- The tests cut the code by its own text (`Tests/Motion/cut.py`). If a marker is gone, move it with the code. After changing the tests, `python Tests/Motion/proof.py` puts the old mistakes back one at a time and must see them all.
- **Not covered:** which clip the body picks (other than the holds of `hand_before_weapon.py`), the layers before the last ones (legs, torso, aim and reload), the pictures on screen, the feel in the hand and the network. Those are still checked in the game.
- Apply this rule to all animations. Use **GASPALS** as the technical reference for combining gestures with locomotion over the GASP mocap. Separate the layers by body region, preserve the stride and resolve the grips and contacts in the final pose. Use the [A/B carry](../../Docs/Identity/Gesture11.md) as the test reference. Variant B is still under evaluation and is not the default.
- In the TestZone, compare with the approved version under the same conditions. Check the visible mesh frame by frame, including entries, exits and blends. Use `Tests/amplitudes.py` and `Tests/skin.py` when compatible and measure the missing joints and contacts with a specific test. Keep the 1.2 cm limit. Confirm that each expected model appears in the capture and that the hands keep their grips.
- For each action, cover both shoulders and the applicable states, including rest, movement, sprint and aim. Test the compatible weapons, accessories, backpacks, utilities and bodies. Record the combinations checked, the absences and the failures.
- For networked actions, confirm in the TestZone with two clients that the player and the observer see the correct animation and transitions. Measure FPS and frame times A/B with rendering active, after warm-up, on the same machine, resolution, route and load. Record the conditions, repetitions and variation. Do not declare global approval from one sample or from a solo-only test.

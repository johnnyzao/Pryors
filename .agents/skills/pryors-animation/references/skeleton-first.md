# Skeleton first

Judge and build the body as bones before looking at the skin. Clothes, muscles and a bag hide the anatomy: with the skin on, a wrong shoulder, a chest that never turns or an elbow glued to the ribs passes as "a bit stiff". On a bare skeleton it shows at once. The user approved this method on 2026-12-27 after the loot reach only came right once both bodies were compared this way.

Use it for every new full-body or arm gesture, for a gesture that "looks wrong" without an obvious cause, and for any comparison with a reference the player indicated.

## Tool

[bone_figure.mjs](../scripts/bone_figure.mjs) has no dependencies. Run `node .agents/skills/pryors-animation/scripts/bone_figure.mjs` for its self-check.

- `boneFigure(THREE, names, parents)` draws the skeleton: **left limbs amber, right limbs blue, trunk bone**. Call `pose(positions)` each frame. Put it beside the skinned body, or in its place, with the same clock and camera.
- `readBody(get)` gives, in degrees, the turn of the hips and of the shoulders, the lean forward and aside, the raised shoulder and the bend of both elbows.
- `handFacing(get, side)` gives where the palm and the thumb side point.
- `fingerMarkers(THREE, names, side, opts)` (and pure-math `fingerSamples(get, side, opts)`) places red midline dots along the dorsal and palmar surfaces of each finger plus a larger blue landmark on the `_02` joint. Overlay them on the skinned hand in close-up sheets beside clean skin to spot finger twist, wrong bend axis and grip penetration immediately.

## Who follows whom

Each bone inherits the movement of the one before. Solve in this order and do not go on while a step is wrong:

```text
feet and hips  →  spine  →  chest  →  collarbone  →  upper arm  →  elbow  →  forearm twist  →  wrist  →  fingers
                              ├─ head (undoes the turn and keeps looking at the target)
                              └─ bag (hangs from the chest, never from a hand)
weapon: follows its hand
```

- A hand target alone is not a pose. The same wrist position fits a dead body and a living one. Decide hips, chest and shoulder first, then let IK place the arm.
- The whole body works for the hand. In a one-handed reach the hips stand turned, the chest opens further toward the target, the shoulder goes with it, and all of it returns as the hand comes back. In the approved loot reach the shoulders go from 47 to 32 degrees and the hips stay at 36.
- The elbow has its own path. State where it points at each end of the gesture. In front it opens to the side with the hand before the chest. Behind it rises and goes back.
- The free arm, the weapon and the bag keep their own parent. If one moves because another was animated, the hierarchy is wrong.

## Entry, loop and exit

Build a repeated action as three parts: an entry played once, a loop that lasts as long as the action, and an exit played once. The last pose of the entry is the first of the loop, and the exit starts from a pose the loop really passes through. Check position **and** speed at each join.

## Method

1. **Read.** Take five or six instants of the stroke: far reach, leaving, passing the hip, furthest back, returning. For each one write hip turn, shoulder turn, lean, elbow direction, hand height, palm direction.
2. **Block the bones.** Match those instants from the trunk outwards. No finger work yet.
3. **Look from every side.** Make a sheet with the instants in columns and **side, back, front and top** in rows. A gesture approved from the side can still be wrong from the back. Correct the axis that the good view does not show, and measure that the good view did not change.
4. **Time it.** One continuous curve for the whole loop, with hips, chest and shoulder slightly ahead of the hand. Check acceleration over the full period of every layer.
5. **Freeze the bones.** When the player approves the body, save that version. From then on compare every joint from the pelvis to the wrist: the difference must be 0.
6. **Hands last**, below, in close-up.
7. Put the skin, the clothes and the bag back. Measure contacts and joint limits on every body, standing and crouched.

## Hands

- Never guess the palm from a local axis. Compute it with `handFacing`. Mistaking the thumb side for the palm turned the hand some 50 degrees too far, thumb down, and read as crooked fingers.
- Reaching for something on a surface: palm down, thumb toward the middle of the body, back of the hand in line with the forearm, fingers almost straight and slightly apart. Beside or behind the hip: palm toward the body.
- Fix the forearm twist first, then the wrist, then the fingers. Crooked fingers are often a wrong twist seen from the front.
- On our rig the finger joints fold round local **-Z on both hands**. Bending the left hand round local Y distorts it.
- The rest pose of the fingers is already curled. "Open" needs a small negative bend, not zero.
- Fingers do not move together. Close from the little finger to the index, about 0.01 of the cycle apart, and open in the opposite order. Half closed while travelling, shut only at the end of the stroke.
- A finger bend is a rotation added to the rest rotation of that joint, never a rotation that replaces it.
- The hand trails the forearm a few degrees while it travels and catches up at each end. Without that it looks like a board.
- Look at the hand in close-up from the front, the side and above, on every body. For grips or suspect finger poses, make a multi-angle close-up sheet (palmar, dorsal, thumb side, pinky side, front/tips, top) pairing clean skin with `fingerMarkers`: a midline that spirals around a finger exposes axial twist immediately, and palmar dots that disappear into the held object expose penetration visually. Keep `hand_contact.py` (full-mesh SDF) as the numerical source of truth for contact and penetration limits.

| Seen on the screen | Look first at |
|---|---|
| All fingers crooked, seen from the front | Forearm twist and palm direction |
| Fingers bend sideways | Fold axis: it has to be local -Z |
| Finger looks slightly twisted or pad floats/clips in close-up | Turn on `fingerMarkers`: a spiralling midline shows axial twist; buried palmar dots show penetration |
| A relaxed hand looks like a claw | The rest pose is curled: open with a negative bend |
| Thin or pinched wrist | The twist is all in the hand and not shared with the forearm twist bones |
| Fingers right standing and wrong crouched | The wrist changed, not the fingers |

## Into the game

The loot gesture is the example: [BakeCollect.mjs](../../../../Tools/Atelier/BakeCollect.mjs) and [PryorsLootGesture.cpp](../../../../Source/Pryors/Visuals/Characters/PryorsLootGesture.cpp).

- Record **rotations only**, each one the turn of the bone since its rest pose in component space. The live skeleton gives the lengths, so one clip fits every body.
- Record one closed cycle at full weight. The game makes the entry and the exit by weight, over the pose of the moment, and lets the end settle instead of stopping dead.
- Blend each bone **in the space of its parent**. Blending positions or component rotations shortens the arm halfway in.
- The trunk has its own weight, a little ahead of the arm on the way in and after it on the way out.
- The arm that holds the weapon keeps its live local pose, and the weapon follows its hand. To mirror, swap the sides and negate Y and Z of the quaternion.
- The live hips rarely face where the clip does. Standing, turn them up to 25 degrees with the feet planted. The spine absorbs up to 25 more and the rest turns the whole chest. More than that breaks the waist.
- Before writing the C++, run the same blend outside the engine over idle, walking, running and crouching, and check joint limits, contacts and the distance to the approved pose.

## Comparing with a reference

Only when the player indicates one, and only for the aspect asked.

- Show both with the same phase, camera and field of view. Align the clocks on the furthest reach before judging the speed.
- Read angles and directions with the eye, then build our own pose with our own proportions, bag and weapon. **Never take curves, keys or values from files of another game**, and never name that game in the repository.
- Say what still differs. A small average distance of the wrist does not prove that the body matches.

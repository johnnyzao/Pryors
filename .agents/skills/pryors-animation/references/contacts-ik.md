# Contacts and IK

- Define on the visible surface the point, the normal and the interval of each contact. Measure separation, penetration and tangential sliding separately. The penetration tolerance of the anatomy rule does not prove that there was a touch.
- Define who drives each phase. If the hand carries the object, derive the other hand's targets from it. If the object is fixed, drive the hand to it. In changes of possession preserve the world transform at the instant of the swap. Avoid circular dependencies between characters.
- Check separately the palm, the supporting fingers and the finger that operates the part. Follow the moving target along the whole travel. A stable grip can hide a finger that never reaches the control.
- Resolve reach with support, pelvis, torso and clavicle before forcing the wrist. Keep the direction of the elbow or knee continuous near extension. Inspect the twist bones and the skin after the final blend.
- On the feet, measure displacement relative to the support during the planted phase, even on moving surfaces. Release the target when leaving the support. Check heel and toe separately.
- On failure, record the first frame, the pair of surfaces and the maximum distance. Also inspect the frames immediately before and after. Confirm alerts from geometric approximations on the real mesh.
- Seat the palm first and close the fingers on the real mesh. Follow [Hands and held objects](handcraft.md).

## Edge grips

For a flat object facing out, start with each palm against its edge. Wrap four fingers onto the front and oppose them with the thumb behind. The pad separation must match the solid thickness. Solve the weight through shoulders, elbows and wrists. Fit each hand independently, respecting different finger lengths and flexion at every joint. Verify the bones before fitting skin.

Run [edge_grip.py](../scripts/edge_grip.py) on the final skin in object space for both hands, every body and every frame including blends. Supply the actual solid dimensions and densely sampled segments, tips and palm. For shaped objects use the mesh SDF instead of a box. Reject missing samples, penetration, wrong-side pads, floating grips and lettering overlap. Record the worst distance and first failure. Repeat after any pose or thickness change. Inspect enlarged front, back, side and top views of each hand with the marker and clean-skin checks above. A skeleton or a single front view cannot clear a grip.

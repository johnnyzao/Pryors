# Forward knock and assisted recovery

The player approved option 01 of the recovery study on 26 December 2026. Rebuild from the repository root with Node 24. No npm dependencies or running preview are needed.

```powershell
node Tools/Atelier/BakeDowned.mjs --trial
node Tools/Atelier/BakeDowned.mjs
node Tools/Atelier/BakeDowned.mjs --check
python Tests/syringe.py
```

The trial writes candidate tracks and a report under `output/knock-01-bake`. The normal bake writes the same driver-space tracks to `Assets/Characters/Motion/Downed` and `Content/Pryors/Motion/Downed`. The check rebuilds and compares both sets byte for byte. Keep `SK_Model_F.marker` with the source set so RetargetDriver copies it without converting a second time.

## Inputs

The frozen inputs under `source` come from the approved local study. These are internal project assets. The mesh and driver export supply visible vertex weights, skeleton axes and elbow signs. The original ERGB v2 takes supply the timing, the injection gesture and the two-person pull. The GASP victim shove and standing get-up, GASPALS 948a728 Front get-up and Injured standing and crouched layers supply the collapse and recovery. The procedural four-point brace and alternating diagonal steps are in `support.mjs`.

## Runtime contract

ERGB v3 is little-endian. Keep the v2 header, ordered names and all original frame fields. Each 60 Hz frame has 626 float32 values, in this order.

* Time in seconds and pelvis XYZ in centimetres.
* 88 local XYZW quaternions.
* Component heights of left and right hand, calf and ball joints, in that order.
* 88 local XYZ translation deltas in centimetres relative to the reference skeleton. Only finger chains use nonzero deltas.

The knee-supported syringe lasts 4 seconds. Both syringe names contain the same body take. The separate hand-relative grip remains unchanged. Keep visibility at frames 45–194 and the piston at frames 112–139. The wrist regression uses driver-space swing and twist for v3. During injection the right wrist keeps the tighter 25° flexion and 15° deviation limits. The supporting left hand uses the standard anatomical limits.

The collapse reaches support at 0.68 seconds and holds through 1.4 seconds. The breathing cycle lasts 6.4 seconds. A crawl cycle covers 40 cm in 1.05 seconds at native rate. Advance phase by actual ground distance divided by 40 cm. The unaided rise lasts 3.5 seconds.

The two-person action uses a 5-second assist and a 1.95-second pull. Place the helper at (-60, -7.7, 0) cm with yaw -90°. The helper braces the shoulder and back, takes the right hand, then draws the patient up with the existing paired gesture. The helper is converted back to its own local frame before encoding. The solver checks the closest vertices of the two right-hand meshes for the first 91 lift frames, with a 0.5 cm maximum gap. This check alone does not detect every possible penetration or validate alternate outfits.

The bake tests elbows, wrists, forearm twist, knees and spine and neck pitch and yaw on every frame. Final placement, game transitions, stow and draw, networking and the other character body require the Unreal checks.

Run the down pose test with -DownSyringeOnly -DownMoving to exercise the stationary grip, forward injection and player camera in sequence. Check for nonzero speed in the three profile shots. The support hand and both legs use the distance-driven crawl. The right wrist follows the injected thigh during contact. Check the original take independently of the output buffer when sampling across the withdrawal.

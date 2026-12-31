# VX-9 · ZINGUT

The approved reactive Collection study in `output/vx9-zingut-reactive/` supplies the original PRYORS artwork and behaviour. This directory holds the paint sheets, source art, chamber shader and pendant. The separate Unreal packages live under `/Game/Pryors/Equipment/Weapons/VX9/Zingut/`.

## Original paint before thinning

`M_Zingut` uses the 2048 px sRGB colour and linear ORM (occlusion, roughness, metallic) sheets. It samples the existing `T_VX9_Normal` directly. The artwork follows the frozen VX-9 UVs, retaining the hardware, wear and engraving. The two sheets match the approved study byte for byte.

- `T_Zingut.png` SHA-256 `97da14147ff4876e0f6c6f96da9ec1179802880f6003169dee41c79ea30511e9`
- `T_ZingutORM.png` SHA-256 `0289d846f68f38a4ead1368d24edd2587099fd7201dfc2b107e68129f6ec9bb0`
- `Base/export/SM_VX9.glb` SHA-256 `f9c816ba7f0fe5b77caf3b84aa0dd8185cb8f2c3171f1ac35874f4e722536ff4`

To regenerate the sheets in a disposable working directory, copy `Base` there as `VX9` and run `python -B <path-to-Zingut>/paint_zingut.py` from that directory. The script reads the two approved side drawings and uses the weapon baking tools.

## Magazine

Apply `M_ZingutGlass` to `SM_VX9_Piece`. The unlit translucent shader uses the existing front faces and computes the nearest finite cylinder through each window. It converts local centimetres to chamber millimetres using the same sloped axes as the study. No per-frame textures are needed.

- `Slice0` through `Slice15` carry the centre and radius as XYZW. A zero radius hides a slice.
- `Spin0` through `Spin3` contain four consecutive angles in radians each.
- `ReloadPhase` controls the sweep and the seating pulse. A value of 1 represents the idle state.
- `slices.json` stores the original centre, radius, axis slopes and flavour in study order.

## Pendant

`SM_ZingutCharm` uses one material, `M_ZingutCharm`, with vertex colour and metal coverage. The pivot sits at weapon coordinates (-1.35, 3.4, 8.62) cm. The eye is centred at local (0, -0.6, 0), and the candy at (0, 0, -3.6). No collision or Nanite. Four levels contain 1728, 944, 520 and 364 triangles. Run `blender -b -P charm.py` in the source directory to rebuild the FBX files and the editable Blender file.

## Import

Use the project test queue with UnrealEditor-Cmd 5.9 and `-ExecutePythonScript=<path to import_zingut.py> -RenderOffscreen -sm5`. Material compilation requires a renderer and the accessory requires the Static Mesh Editor subsystem. Pass `-ZingutCharm` for the accessory alone. The import checks the two sheet sizes, magazine parameters, pendant bounds, material and level count. Check the actual material and both profiles in a rendered Development session.

## Runtime

Collection stores the choice under `PRYORS.WeaponSkins/VX9Zingut`. The default is Original. The private TestZone K catalogue can toggle the finish under Weapons. The street appearance request also sends the selected flag. The owner uses the actual magazine count. Observers estimate depletion from visible shots and see a full load after a reload.

`FPryorsReloadView` reuses the original body and magazine. The chamber resolves the two eight-slice rows at 120 Hz, rests after quiet contact and stops residual contact work after 1.5 seconds without input. The shader uses fixed face slopes and live position and spin. The discarded magazine keeps a snapshot of its load. Beyond nine metres remote weapons use the painted full model at rest. The charm is a separate component with no collision.

Run `-GalleryTest -ZingutTest -GalleryShots=<folder>` on Menu and `-PryorsAimPoseTest -ZingutPlayTest -AimShots=<folder>` on the standalone `TestZone?Admin?Parque?Profile=1?Kit` through the test queue. Use a fresh directory under output for each run. Both flags keep test selections out of the player's saved settings.

## Thin VX9

Use the refitted wrap and glass shader together. Bind the refitted NormalDX from the PRYORS folder to M_Zingut for the shared engraving. Retain the existing moving contents and charm.

- T_Zingut.png SHA-256 d3b3ba056c2f4e9334e8b77aaa78cf882c0df38022dd8a38d964b33bbeaf8d72

- T_ZingutORM.png SHA-256 a57ebd5c14205718f7211ff707a42080fb10ffcd63736b6ed8e1bdaf7038fae0

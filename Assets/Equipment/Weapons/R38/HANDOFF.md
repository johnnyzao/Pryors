# R-38 | Approved 3D source

The player approved this exact second detail pass for implementation on 27 December 2026. This is the first R-38 game model. The [approved profile](../../../../Docs/Identity/Reference/R-38.png) sets the full-size silhouette, blued steel, exposed hammer and checked walnut. The second pass adds the stepped side plate, contact polish, fastener relief and recessed R-38 stamp in the existing atlas. Keep the approved geometry, UVs, scale, axes and split frozen.

## Frozen revision

| File in Base | MD5 | SHA-256 |
| --- | --- | --- |
| [uv.json](Base/uv.json) | `ad7e4ce8b72f110027557bf8f01cbc6a` | `303c46cbb0573097671a247fa90ad83d9b972386407de64a3e67e830cb35f0c4` |
| [levels.npz](Base/levels.npz) | `e20ad6044f4dc31c0de2c245ddf73da1` | `dbccbd485368dc99c968ff2bf35d9d6088b8fe4521dae8ae8e9016b2a1454521` |

- [SHA256.json](Base/SHA256.json) lists all 25 approved files with relative paths. [SM_R38.glb](Base/export/SM_R38.glb) SHA-256 is `179755e2578ab79d34eea5370646d7dda25e3fa299a031bcdd5f6e6845e7271b`.
- [final.blend](Base/final.blend) is the editable source with three packed maps, eight meshes and L0 visible. `levels.npz` holds the four authored levels, indexed part tags, corner positions, normals and UVs. `uv.json` holds 48 shared charts. `box.json` records L0 bounds.
- [export/](Base/export/) holds the two-mesh GLB and 12 FBXs named `SM_R38{,_Fixed,_Piece}_LOD{0..3}.fbx`. Use the complete prop or the fixed body and separate cylinder pair. Both parts share the palm origin. `_Piece` is the closed cylinder shell. There is no detachable magazine.
- [textures/](Base/textures/) holds eight 2048 × 2048 PNGs prefixed `T_R38_`. BaseColor is sRGB. ORM is linear occlusion, roughness and metal in RGB. Use Normal with one green flip for Unreal, or NormalDX without another flip. Zones assigns the cylinder to the family mag channel. Mask stores wear and dirt in RG. TestSkin and TestSkinORM are diagnostic only.
- [r38.py](Base/r38.py) reads the frozen source, checks it and can create a working copy. `paint.py` supplies the checkering boundary and diagnostic layout. `finish.py` retains the second-pass layer recipe. `orm.py` binds occlusion after a scratch GLB export.

| LOD | Fixed body | Cylinder | Whole |
| --- | ---: | ---: | ---: |
| 0 | 6,020 | 2,492 | 8,512 |
| 1 | 3,120 | 1,148 | 4,268 |
| 2 | 964 | 380 | 1,344 |
| 3 | 476 | 92 | 568 |

## Fit references

L0 mesh measurements in game-local centimetres from the palm origin. X points forward, Y right and Z up. Negate Blender Y. Bounds run from (−4.544, −2.412, −6.128) to (21.897, 2.412, 9.141). These are exterior reference points. No previous in-game R-38 exists for a fit delta.

| Landmark | XYZ or section | Interpretation |
| --- | --- | --- |
| Palm | (0, 0, 0) | Walnut spans X −2.969 to 1.779 through the origin and Y −1.571 to 1.571 across it. |
| Support | (−0.800, −1.560, −1.250) | Measured left grip surface. Candidate for hand fitting only. No separate foregrip. |
| Trigger | (6.380, 0, 1.000) | Forward surface of the curved trigger at Z 1.000. Guard inner front at X 9.099 on that section. |
| Muzzle | (21.897, 0, 7.000) | Centre of the front rim, facing +X. |
| Cylinder | (7.471, 0, 5.603) | Centre of the cylinder bounds, X 4.838 to 10.103. Mesh origin stays at the palm. |
| Top | (7.500, 0, 8.662) | Frame crown above the cylinder. Front rib at (16.000, 0, 8.412). No dedicated mount. |
| Charm | No authored socket | Right grip fastener centre projects to X −1.382, Z −1.691, outer face Y 1.597. Reference only. |

## Checks and reuse

The approved Blender 4.5.15 review covered six matched views and both diagnostic sides. All levels were closed with no UV crossover. The packed file, GLB and twelve FBXs reopened successfully. Khronos reported zero errors and warnings. The staged files match the approval hashes. The GLB has one material and three images matching the supplied sheets. The far level simplifies small fasteners and the guard. Hand contact, imported axes, LOD transitions and runtime performance need engine confirmation.

Run `python -B Assets/Equipment/Weapons/R38/Base/r38.py` with NumPy from the project root to verify. Add `--copy output/<new-run>/R38` for a new scratch copy. Work only there. The complete model and maps require no bake or repack. Never run `make.py` on this base. Restore by recopying the verified master. The optional layer recipe needs separate unlayered inputs, project weapon tools and Barlow Condensed Bold. Those earlier inputs are deliberately outside the frozen package. Avoid applying the layers to the final maps.

Unreal import, placement and game validation belong in the integration owner's subsequent section.

## Installed Unreal base

The player approved the second detail pass and requested the 3D base only. This section records the production import after the source checks above. See the [approved surfaces](../../../../Docs/Identity/Reference/WeaponBases.png).

The seven packages under [the weapon folder](../../../../Content/Pryors/Equipment/Weapons/R38/) were saved and reopened in an isolated Unreal 5.9 SM5 editor. SHA-256 checks confirmed the same bytes in the project. Each of the three meshes uses one UV channel and one material slot. Simple and convex collision counts are zero. Nanite is disabled. The screen thresholds use the MK4-A radius adjustment for approximate handovers at 6, 15 and 40 metres at 94 degrees.

| Mesh | LOD triangles | Screen fractions |
| --- | --- | --- |
| SM_R38 | 8512 / 4268 / 1344 / 568 | 1.00000 / 0.04300 / 0.01720 / 0.00654 |
| SM_R38_Fixed | 6020 / 3120 / 964 / 476 | 1.00000 / 0.04300 / 0.01720 / 0.00654 |
| SM_R38_Piece | 2492 / 1148 / 380 / 92 | 1.00000 / 0.01024 / 0.00410 / 0.00156 |

M_R38 uses T_R38_BaseColor in sRGB, T_R38_Normal with the green channel flipped once on import, and linear T_R38_RM with occlusion in R, roughness in G and metallic in B. Each map is 2048 × 2048. Both material ranges are 0 to 1. The source diagnostics stay outside Content.

This is a new base with no prior asset to replace or measure a fit delta against. For recovery, restore this set together with its frozen source. Before first gameplay use, verify hand contacts, reload, accessories, live distance changes and frame time. Equipment and inventory registration, sound, game balance and rarities remain separate.

## Opening parts

The model now has the parts to open for the approved reload. See Reload movement for the code. `SM_R38`, `SM_R38_Piece` and the three sheets in the game come from [Opening](Opening/README.md), with two new meshes, `SM_R38_Rounds` and `SM_R38_Case`. Its table replaces the counts above for `SM_R38` and `SM_R38_Piece` at levels 0 and 1. `SM_R38_Fixed` and `M_R38` did not change. To go back, import `SM_R38`, `SM_R38_Piece` and the sheets from Base.

## Reload movement

"Cápsulas e seis", 1.05 s, in the source since 28 December 2026. The arms, the parts and the cases are drawn over the finished pose of the frame, on every machine, from the server's `ReloadUntil`. The code is `PryorsCylinderReload`, with `PryorsCylinderMotion.inl` (the approved motion) and `PryorsCylinderHands.inl` (its table), called once by `PryorsBodyMesh.cpp`.

- The cylinder is open from 0.06 to 0.71 of the reload. The six cases fall and the six rounds are in the hand from 0.25. The rounds count at 0.73, 0.7665 s.
- Six cases always fall, however many rounds were fired.
- Swapping the weapon cancels it. A shot does not. A swap after the rounds count keeps them.
- `SettleArm` must read `FPryorsCylinder::Under`, the pose underneath. With the pose shown last, the arms chase the gesture and return late.
- Measured in a separate copy, with both bodies, both shoulders, standing and crouched, and with two players. The player has not seen it in the game. High lag was not tested.

## Levels you can see (30 December 2026)

The player saw the three levels in the game on 30 December 2026 and approved them.

The player approved the drawing "A, cano longo" and the three icons: Standard bare, Enhanced and Masterwork with parts. The approved mesh, UV and sheets are only read, never changed. Sources in `Levels/`.

| Level | Shows | LOD0 to LOD3 triangles |
| --- | --- | --- |
| Standard `_L0` | the approved gun, a copy of `SM_R38` | 9 582 / 4 912 / 1 344 / 568 |
| Enhanced `_L1` | sight and a weight under the barrel | 11 304 / 5 606 / 1 436 / 628 |
| Masterwork `_L2` | sight, long barrel with windows and rib, wide catch | 15 266 / 7 040 / 1 904 / 736 |

- Six rounds at every level and no silencer. The cylinder, its rounds, the gesture and the sounds are the approved ones. The level parts were tested against the cylinder in 184 poses of its movement and never touch it.
- Each level has its own `_Fixed`. All of them use the approved `SM_R38_Piece`.
- Slot 0 keeps the approved sheet, so finishes still cover the gun. Slot 1, `M_R38_Parts`, holds the new parts, with a second UV, `Skin`, and its places in `Levels/skin.json`.
- `PryorsWeaponLevels.h` chooses the mesh, only in the TestZone.
- Make: `python Levels/paint.py`, `blender -b --factory-startup -P Levels/build.py`, then `Levels/import.py` in an isolated project.
- Icons `T_Hotbar_R38_L0` to `_L2`. The gun is about 13% smaller on its tile than before, because the long barrel must fit the same frame.
- Photographed in an isolated Unreal 5.9: colours and finish match the approved gun, no holes.
- A plain blued tube runs inside the long barrel (approved 30 December 2026). It covers the name that the PRYORS finish prints on the gun's own barrel, so no cut letters show in the windows, and leaves "R-38" in sight. It is there with or without a finish, on LOD0 and LOD1, where the windows are open. No finish paints it: it has its own strip of the sheet, `plain`.
- The PRYORS finish paints the new parts (approved 30 December 2026). `Skins/Pryors/parts.py` draws `T_R38_Parts_Skin.png` and the mask. The whole name goes once on the lower block of the long barrel, both sides. The catch, buttons and screws stay steel. In the project: `T_R38_Pryors_Parts`, `T_R38_Parts_SkinMask`, `MI_R38_Pryors_Parts`. The sheets of the gun did not change.
- The Standard has one slot and no Skin UV, so the shared `skin_import.py` runs without its check of `_L0` (`output/r38-skin/skin_import.py`). An isolated project also needs the three MK4A sheets that `M_PryorsFinish` shows by default, or the body comes out as a grey checker.
- Not seen in the game: putting the finish on and taking it off, the hand by the wide catch, aiming through the new sight, reload, carry, the size of the icons on the bar, the change of level by distance and the network.

## Thin R38

The approved model replaces the production meshes. Four holds and the matching reload records use the new grip space. Gameplay timings are unchanged.

To regenerate, place the Slim scripts in output/armas-finas/R38 in a clean tree of b72365d4 with the original exports. Run build.py in Blender background mode, then threshold.py with a jogo subfolder for the two L2 LOD0 files. Use export as the source for the production FBX files.

The production packages were reopened in Unreal. All 40 mesh levels match the approved thin study in triangle count and retain the original material slots and screen thresholds. Raven aim and reload were compared across 197 frames in Development. The arm check reports the same ten excesses for Hush as the accepted study. Import Rounds with Z translation -0.67236 cm to match the cylinder axis. Use the L0 exports for the base body and fixed body as well.

The wrist check flags both sprint sides for Hush and Raven, as in the accepted recordings.

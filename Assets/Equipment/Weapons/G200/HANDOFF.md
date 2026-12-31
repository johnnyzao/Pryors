# G-200 · approved 3D base

The player approved the **second detail pass for implementation on 27 December 2026**. This is the first G-200 base. The [approved profile](../../../../Docs/Identity/Reference/G-200.png) fixes the stock, carrying handle and separate khaki canvas box. The MK4-A and KA-47 guided the subdued steel, polymer and local contact wear. The second pass added pressed metal and overlapping fittings through the existing maps. The original stitched canvas, webbing, buckle and carrying handle remain unchanged.

## Frozen revision

Never repack the 296 UV charts, regenerate levels or run a writer in this archive. Keep the two object cuts, scale, axes and shared palm pivot. Check these hashes before starting a copy.

| File in Base | MD5 | SHA-256 |
|---|---|---|
| `uv.json` | `f9d253ccd404ae9a93ae4a58c74129a5` | `0eb7dcf206b770154c79900943965c957b993a949056b3f3b956abd50cc0aad7` |
| `levels.npz` | `fe5a960597fc83bf70a1c60b80f1c648` | `8b6f9f7c12c8aa1283970aebe76a28c2a8057e834fef83eccf7881fd63238562` |

- [Packed master](Base/final.blend) SHA-256 `43d5be64ae6b81d07f17ff8b3afa1f5a2b0f7cc7fce740070d0b5bccb62d9b42`
- [Standalone LOD 0](Base/export/SM_G200.glb) SHA-256 `bb2d67a38e8b37aa68ab4a119101301e2e0f99671f0104bf0fecb887d1e39bda`

## Source inventory

[Base](Base/) contains 29 files. The packed Blender master has eight meshes across four authored levels. `g200.py` describes the geometry, `paint.py` supplies the base surface recipe and UV test settings, `relief.py` supplies the approved second pass and `publish.py` records the packed export procedure. `box.json` holds the LOD 0 bounds in the same coordinates as `levels.npz`.

[Base/export](Base/export/) holds the GLB and twelve FBXs named with suffixes `_LOD0` through `_LOD3`. Use the whole assembly or the two aligned pieces. Both pieces retain the same origin.

| FBX stem | Role | LOD 0 | LOD 1 | LOD 2 | LOD 3 |
|---|---|---:|---:|---:|---:|
| SM_G200 | Whole | 14,768 | 7,424 | 2,762 | 604 |
| SM_G200_Fixed | Body including stock, handle and folded supports | 12,300 | 6,044 | 1,966 | 560 |
| SM_G200_Piece | Separate mag object including box, binding and fastening | 2,468 | 1,380 | 796 | 44 |

[Base/textures](Base/textures/) holds eight 2048 × 2048 RGB sheets prefixed `T_G200_`. BaseColor is sRGB. ORM packs occlusion, roughness and metallic in RGB. Normal is OpenGL. The family importer flips its green channel once. NormalDX already has that inversion. Zones has six regions and Mask stores wear in red and dirt in green. TestSkin and TestSkinORM are the family UV diagnostics only.

## Fit references

Measured on the frozen LOD 0 exterior in local game centimetres. X forward, Y right, Z up. The full bounds run from (−33.43, −6.19, −9.91) to (77.06, 6.19, 21.73). Their centre is (21.82, 0, 5.91). All coordinates below are relative to the **palm origin**. The chosen section planes are measurement samples. Socket placement and hand contacts still require character validation.

| Landmark | Local XYZ in cm | Meaning |
|---|---|---|
| Palm | (0, 0, 0) | Shared pivot. Grip at Z 0 spans X −3.14 to 2.66 and Y ±1.80. |
| Trigger | (8.16, 0, 3.80) | Forward face of the static crescent at Z 3.80. The rear face is X 7.10. |
| Shoulder pad | (−33.10, 0, 5.00) | Rear surface at Z 5.00. |
| Support | (43.00, 0, 5.77) | Lower handguard underside, Y ±2.86. At this station the folded supports extend to Z 3.82 at absolute Y 1.50–2.77. Check finger clearance. |
| Muzzle | (77.06, 0, 11.14) | Centre of the closed front cap. |
| Magazine | (23.82, 0, −0.91) | Whole piece bounds centre. X 13.73–33.91, Y ±6.19, Z −9.91–8.09. The top binding face centres at (22.93, 0, 8.09). |
| Top | (7.00, 0, 16.05) | Lid surface ahead of the rear sight. The carrying arch starts at X 12.00 and the handle reaches Z 21.73. No dedicated optic mount. |
| Charm | Unassigned | No authored charm or charm socket. |

There was no earlier in-game G-200 or fit baseline. Depth, reverse face and pivot were inferred from the single profile and fixed in this approved mesh. No previous-fit delta is available.

## Checks and reuse

The approved study passed Blender reimport, contact and UV checks. The GLB validator reported zero errors and warnings. The isolated Unreal lab read four levels, one UV channel and one material slot per asset with Nanite disabled. LOD 3 omits the raised straps and buckle. Staging verified all 29 source files against the approved revision, all 19 lab inputs and the three embedded maps against their PNGs. Production import, character fit, reload, accessories, transitions and in-game performance belong to the subsequent integration record.

For reuse copy the contents of Base to a fresh `output/<run>/DetailPass/G200/` in this repository. Open the copied master in Blender 4.5 or use the frozen arrays and sheets directly. The Python sources use the [shared weapon tools](../../../../.agents/skills/pryors-weapons/scripts/), NumPy, OpenCV, SciPy and the [Dock 07 library](../../../Shared/Materials/README.md). Keep the four local scripts together. Use the existing maps for exact reproduction. The historical full painter also needs a clean pre-material scene, the original contact bake, the first-pass control manifest and its sibling atlas. These working intermediates are excluded. Running `paint.py` alone recreates only the earlier surface recipe. Restore a scratch copy from the frozen files if any hash changes.

## Installed Unreal base

The player approved the second detail pass and requested the 3D base only. This section records the production import after the source checks above. See the [approved surfaces](../../../../Docs/Identity/Reference/WeaponBases.png).

The seven packages under [the weapon folder](../../../../Content/Pryors/Equipment/Weapons/G200/) were saved and reopened in an isolated Unreal 5.9 SM5 editor. SHA-256 checks confirmed the same bytes in the project. Each of the three meshes uses one UV channel and one material slot. Simple and convex collision counts are zero. Nanite is disabled. The screen thresholds use the MK4-A radius adjustment for approximate handovers at 6, 15 and 40 metres at 94 degrees.

| Mesh | LOD triangles | Screen fractions |
| --- | --- | --- |
| SM_G200 | 14768 / 7424 / 2762 / 604 | 1.00000 / 0.16209 / 0.06484 / 0.02464 |
| SM_G200_Fixed | 12300 / 6044 / 1966 / 560 | 1.00000 / 0.16183 / 0.06473 / 0.02460 |
| SM_G200_Piece | 2468 / 1380 / 796 / 44 | 1.00000 / 0.04223 / 0.01689 / 0.00642 |

M_G200 uses T_G200_BaseColor in sRGB, T_G200_Normal with the green channel flipped once on import, and linear T_G200_RM with occlusion in R, roughness in G and metallic in B. Each map is 2048 × 2048. Both material ranges are 0 to 1. The source diagnostics stay outside Content.

This is a new base with no prior asset to replace or measure a fit delta against. For recovery, restore this set together with its frozen source. Before first gameplay use, verify hand contacts, reload, accessories, live distance changes and frame time. Equipment and inventory registration, sound, game balance and rarities remain separate.

## Levels you can see (29 December 2026)

The player saw the three levels in the game on 30 December 2026 and approved them.

The player approved the drawing ("Aço, sem silenciador": steel box, no silencer) and the three icons. The approved mesh, UV, sheets, sounds, hands and reload are only read, never changed. Sources in [Levels](Levels/).

| Level | Shows | Number it stands for | LOD0 to LOD3 triangles |
| --- | --- | --- | --- |
| Standard `_L0` | barrel 6.6 cm shorter with a plain end, no brake, no bipod, canvas bag | the base | 13 842 / 6 954 / 2 546 / 552 |
| Enhanced `_L1` | short barrel with the gun's own brake and bipod | climb 10% less, sideways recoil 8% less | 14 768 / 7 424 / 2 762 / 604 |
| Masterwork `_L2` | the approved long barrel in a vented jacket, bipod, steel box with a lever | range 45 to 52 m, reload 5 to 4.25 s | 19 004 / 8 848 / 2 602 / 616 |

- It holds 200 rounds at every level and Enhanced gives no quicker aim, so nothing on the gun suggests either.
- No silencer: the shot of the Masterwork is open and heard to 150 m. The row in `PryorsWeaponLevels.h` is `{true,false,4}`.
- Each level is one mesh with its own `_Fixed`. Only the Masterwork has its own `_Piece`. The others reload with the approved bag.
- The steel box keeps the size of the bag, because the support hand rests under it. Only the lever is wider, Y ±6.62 instead of ±6.19.
- Slot 0 keeps the approved sheet. Slot 1, `M_G200_Parts`, holds the new parts. Enhanced has only approved parts, so its two meshes have slot 0 alone.
- The second UV, `Skin`, and `Levels/skin.json` are for skins that also paint the new parts. All 28 meshes were equal point by point before and after adding it.
- Icons `T_Hotbar_G200_L0` to `_L2`, drawn over the vector of the approved icon. `T_Weapon_G200_Trial` is unchanged.
- Make: `python Levels/paint.py <Levels>`, `blender -b --factory-startup -P Levels/build.py -- <Levels> <Base>`, then `Levels/import.py` in an isolated project with a copy of the weapon folder.
- PRYORS finish on the steel box and the vented jacket, approved by the player on 29 December 2026 ("Aprovo a skin"). `Skins/Pryors/parts.py` paints `T_G200_Parts_Skin.png` and `T_G200_Parts_SkinMask.png`, and slot 1 wears `MI_G200_Pryors_Parts`. The breach of the receiver comes down into the box and both breaks fold round the corners. Latch, button, lever, rings and brake stay steel. The approved sheets of the gun did not change. Its parent `M_PryorsPartsFinish` belongs to the VX-9 work and has to be in the project first.
- Only in the TestZone. The reload time belongs to the sound work and was not touched.
- Not seen or heard in the game: hands on the steel box, reload, carry, sights, sound by level, the PRYORS finish on the new parts (putting it on, taking it off, during the reload), the other finishes beside them, frame time and network.

## Thin G200

The approved shortened model replaces the production meshes. Four holds and the matching reload records use the new grip space. Gameplay timings are unchanged.

To regenerate, place the Slim scripts in output/armas-finas/G200 in a clean tree of b72365d4 with the original exports. Run build.py in Blender background mode, then length.py. Use export_short as the source for the production FBX files.

The production packages were reopened in Unreal. All 40 mesh levels match the approved thin study in triangle count and retain the original material slots and screen thresholds. Raven aim and reload were compared across 272 frames in Development. The arm check passed for both bodies. The box uses its own hand offset to preserve the fit from before the drum grip changed.

The wrist check flags both sprint sides for Hush, as in the accepted recordings.

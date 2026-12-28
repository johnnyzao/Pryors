# PRYORS · LB-6

## Approved 3D base · 27 December 2026

The player approved this exact second detail pass for implementation on 27 December 2026. The [approved profile](../../../../Docs/Identity/Reference/LB-6.png) sets the olive body, rear magazine, compact optic and folded support. The [MK4-A method](../../../../.agents/skills/pryors-weapons/SKILL.md) keeps the layered relief and local wear in the maps. This is a new exterior game prop. There is no earlier in-game LB-6 or fit delta. This section covers the frozen source only.

## Frozen files

Never repack the UVs or regenerate the four meshes in place. All finishes depend on these 479 charts.

| File in Base | MD5 | SHA-256 |
|---|---|---|
| `uv.json` | `f987695270f39ea14aafcffdbc7dff53` | `3989b2abf82fef073e0c808cfb02a728a41e4e0e4a6ce2009822a575f469a3a2` |
| `levels.npz` | `5e597003018403243ad12bc2a02e3b23` | `4eb5f550e99d5b46ed43429712508a78b1d4d54480a3a362069ee9d1a4b205fa` |

- [Base](Base/) contains the two frozen files, `box.json` in cm, `lb6.py`, `paint.py`, `relief.py`, `layers.py`, `finish.py` and [final.blend](Base/final.blend) with eight objects and three packed maps. Blender SHA-256 `3fa6c488fa3d33b4b836f9b81bc78a9fee8b4a139434728bc22ce2154f88a420`.
- [Base/export](Base/export/) contains [SM_LB6.glb](Base/export/SM_LB6.glb) with both LOD 0 parts and one `M_LB6`. SHA-256 `b9e2b437895cb2291d40b6d84ae6adb024ca0f85c9a9f8acedb2fc18fa0c7977`. Each FBX name below takes the suffix `_LOD0.fbx` through `_LOD3.fbx`. Use the whole mesh or the split pair at the same origin. Fixed includes the optic and folded support. Piece is the closed rear magazine.
- [Base/textures](Base/textures/) contains eight 2048 × 2048 PNGs prefixed `T_LB6_`. BaseColor is sRGB. ORM stores linear occlusion, roughness and metallic. Normal is tangent OpenGL. NormalDX already has green inverted. Convert only once. Zones has six regions and Mask stores wear in red and dirt in green. TestSkin and TestSkinORM are source diagnostics only.

| Triangles | LOD 0 | LOD 1 | LOD 2 | LOD 3 |
|---|---:|---:|---:|---:|
| SM_LB6 | 14,932 | 7,496 | 2,556 | 692 |
| SM_LB6_Fixed | 13,876 | 6,864 | 2,468 | 656 |
| SM_LB6_Piece | 1,056 | 632 | 88 | 36 |

## Static fit

Measured from LOD 0 in weapon-local game centimetres. X forward, Y lateral, Z up. Bounds run from (−36.68, −3.42, −8.81) to (55.23, 3.42, 23.66). Values describe the visible mesh and provisional contact landmarks. Hand alignment and animated sockets require runtime checks.

| Landmark | X, Y, Z in cm | Meaning |
|---|---|---|
| Palm | 0, 0, 0 | Common pivot inside grip. Side faces at Y ±1.94 |
| Trigger | 6.77, 0, 5.50 | Front surface of the fixed crescent |
| Support | 24.00, ±3.14, 8.00 | Outer lower fore-end faces. Folded arms extend below them to Z 3.93 and 4.57 at the same X and absolute Y 1 |
| Muzzle | 55.23, 0, 10.81 | Front lip centre. Closed disc face at X 55.15 |
| Magazine | −14.15, 0, −1.45 | Piece box centre. Upper edge centre at (−15.94, 0, 5.91) |
| Top mount | −3.34, 0, 16.94 | Rail crest under the fixed bridge. Optic axis at Z 20.47 |
| Shoulder | −36.54, 0, 10.00 | Rear face on the centre plane |

No dedicated charm socket or separate sight is authored. The back face, thickness and scale were inferred from the approved single profile and the weapon family. Preserve the pivot and verify both hands, rear magazine clearance and any attachments on the imported mesh.

## Verification and reuse

All 30 files in Base matched the approved source byte for byte. The independent package check decoded all 12 FBX triangle lists, verified winding against normals and positive UV areas in each frozen level, and matched the three embedded GLB maps to the PNG pixels. The original Blender reimport matched 91,960 triangles across 26 comparisons, including repeats. All 16 end rays faced outwards. Static contacts formed one connected group per level. Khronos reported zero errors and warnings. Level 3 simplifies the fore-end ribs and upper openings. Check the transition at distance. Production import, in-game fit and frame time are separate checks.

Work only on a fresh copy of the contents of Base under `output/weapon-base/<run>/LB6/`. Keep that depth for Dock07 steel and rubber, create `qa/` there and use the [shared scripts](../../../../.agents/skills/pryors-weapons/scripts/). Use the frozen files directly for finishes. For a scratch reconstruction only, use Blender 4.5.15, Python with NumPy, OpenCV, SciPy and Pillow, and the project VTD tools.

1. Bake the copied scene's `LB6_body_L0` and `LB6_mag_L0` through `gpu.py -- blender` with VTD `blender/bake_mesh_maps.py`. Use `maps/`, 2048, 8 samples, no material ID, curvature distance 0.0015, AO distance 0.024 and bevel radius 0.00065.
2. Run `layers.py <VTD tools>` for the recipe, then shared `textures.py <copy> paint`. The paint imports `relief.py`. For diagnostics only, run `skin.py <copy> Assets/Interface/Brand/LogoDark.png`.
3. If a separate export is needed, use a clean copy of the frozen scene with its material slots and unused material and image data cleared. Run shared `export.py -- <copy> LB6` in background Blender, then local `finish.py` on the resulting scratch blend to embed occlusion. Preserve the approved originals as the recovery source. Rebuilding with `make.py` can change the layout.

## Installed Unreal base

The player approved the second detail pass and requested the 3D base only. This section records the production import after the source checks above. See the [approved surfaces](../../../../Docs/Identity/Reference/WeaponBases.png).

The seven packages under [the weapon folder](../../../../Content/Pryors/Equipment/Weapons/LB6/) were saved and reopened in an isolated Unreal 5.9 SM5 editor. SHA-256 checks confirmed the same bytes in the project. Each of the three meshes uses one UV channel and one material slot. Simple and convex collision counts are zero. Nanite is disabled. The screen thresholds use the MK4-A radius adjustment for approximate handovers at 6, 15 and 40 metres at 94 degrees.

| Mesh | LOD triangles | Screen fractions |
| --- | --- | --- |
| SM_LB6 | 14932 / 7496 / 2556 / 692 | 1.00000 / 0.13561 / 0.05424 / 0.02061 |
| SM_LB6_Fixed | 13876 / 6864 / 2468 / 656 | 1.00000 / 0.13523 / 0.05409 / 0.02055 |
| SM_LB6_Piece | 1056 / 632 / 88 / 36 | 1.00000 / 0.02786 / 0.01115 / 0.00424 |

M_LB6 uses T_LB6_BaseColor in sRGB, T_LB6_Normal with the green channel flipped once on import, and linear T_LB6_RM with occlusion in R, roughness in G and metallic in B. Each map is 2048 × 2048. Both material ranges are 0 to 1. The source diagnostics stay outside Content.

This is a new base with no prior asset to replace or measure a fit delta against. For recovery, restore this set together with its frozen source. Before first gameplay use, verify hand contacts, reload, accessories, live distance changes and frame time. Equipment and inventory registration, sound, game balance and rarities remain separate.

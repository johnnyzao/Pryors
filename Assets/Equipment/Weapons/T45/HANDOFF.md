# PRYORS | T-45

The player approved the **second 3D detail pass for implementation on 27 December 2026**. The [T-45 v2 profile](../../../../Docs/Identity/Reference/T-45.png) fixes the silhouette, walnut stock, two wooden grips and round drum. The approved finish has blued steel, stamped panels, uneven rim wear and the short tab inside the drum hub. This is the first T-45 base. There is no previous in-game fit or replacement delta.

## Frozen source

Preserve the mesh, UVs, pivot, split and maps. Work only on a separate copy of [Base](Base/) under a scratch directory named `T45`. Never repack or run `make.py` on this base.

| File in Base | MD5 | SHA-256 |
|---|---|---|
| `uv.json` | `efc295e87ce0b95607cd800fb4e6b002` | `8350a6ef8e2d536d7dc511044b87cdf9b9f2168ca48857b087583149dc8308c1` |
| `levels.npz` | `77ef3524d9088570e82c50117614aed2` | `424b370b19e5e6db37d0d3d5a08da02bc3b474d603458849a7c4a07d8f848afb` |

- [final.blend](Base/final.blend) is the editable Blender 4.5 source with eight objects and three packed PBR maps. L0 is visible by default. SHA-256 `a00785401345a497beb577c3ac87f5517347de26a932b410131667f19afcfc29`.
- [t45.py](Base/t45.py) reads the exact authored triangles from `levels.npz` with the names, split and charts in `uv.json`. Run `python -B t45.py` with NumPy on a copy to verify the two frozen inputs and print counts. This read-only source adapter replaces any need to regenerate the layout. `box.json` records L0 bounds.
- `paint.py`, `frame.py` and `layers.py` hold the surface recipe and local dependencies. Keep the approved sheets for exact reproduction. A new texture experiment requires the family bake inputs and shared texture scripts in a scratch copy. Intermediate bakes are excluded.
- [export/SM_T45.glb](Base/export/SM_T45.glb) contains the complete L0 with two meshes and one material. SHA-256 `186a7ed6cb04581d2daa6a6999c24398dea57577041474e1e188c989390bd29f`.
- [export](Base/export/) also contains `SM_T45_LOD0…3.fbx` for the whole prop, `SM_T45_Fixed_LOD0…3.fbx` for the body and `SM_T45_Piece_LOD0…3.fbx` for the separate drum. Use the same origin for both pieces. Display the whole or the split pair.
- [textures](Base/textures/) holds eight 2048 × 2048 PNGs prefixed `T_T45_`. BaseColor is sRGB. ORM stores linear occlusion, roughness and metallic. Use Normal with one green flip on Unreal import, or the preflipped NormalDX with no further inversion. Mask stores wear and dirt. Zones preserves six paint regions. TestSkin and TestSkinORM are diagnostic only.

| Source triangles | Whole | Fixed · body | Piece · drum |
|---|---:|---:|---:|
| L0 | 14,524 | 10,108 | 4,416 |
| L1 | 6,720 | 4,560 | 2,160 |
| L2 | 3,336 | 2,552 | 784 |
| L3 | 656 | 576 | 80 |

## Local fit references

Measured on the frozen L0 in game centimetres, **X forward, Y right, Z up**. All points below are on the centre plane. The common palm pivot is the origin. Grip centres use the bounding midpoint of the mesh section at Z = 0. Depth and the unseen side originated from a single drawing. These measurements are visual registration aids. Character contacts and sockets still require an engine check.

| Landmark | Local XYZ | Evidence or limitation |
|---|---|---|
| Palm pivot | (0, 0, 0) | Rear grip section centre (−0.18, 0, 0), half-width 1.66 |
| Support grip | (35.06, 0, 0) | Walnut front grip section, half-width 1.64 |
| Trigger face | (6.54, 0, 2.00) | Forward surface at Z = 2.00. Whole trigger bounds centre (6.40, 0, 1.88) |
| Muzzle | (51.36, 0, 7.70) | Centre of the outer end plane |
| Drum | (19.32, 0, −2.40) | Bounds centre. Upper extent Z = 5.72. Both face centres at Y = ±3.92 |
| Upper case | (8.84, 0, 10.32) | Midpoint of the flat top between X = −6.88 and 24.56. No dedicated top mount |
| Butt | (−33.60, 0, −1.80) | Heel bounds centre. Rear extent X = −34.72 |
| Charm | Unassigned | No dedicated anchor on the approved model |

## Source validation

The staged production files match the approved second pass byte for byte. The GLB passed Khronos with zero errors and warnings. Its embedded colour, normal and ORM match the PNGs pixel for pixel. All 12 FBX and the GLB were reimported during review. All four levels passed winding, UV and part contact checks. One UV layout has 96 charts. The profile overlaps the drawing by 97.10% at L0. The lighter levels soften the smallest highlights.

The source checks cover the model and maps only. Production import, socket alignment, both characters, reload, equipment clearance, in-game level transitions and performance remain for the integration pass. Keep the asset names and authored levels, with Nanite off.

## Installed Unreal base

The player approved the second detail pass and requested the 3D base only. This section records the production import after the source checks above. See the [approved surfaces](../../../../Docs/Identity/Reference/WeaponBases.png).

The seven packages under [the weapon folder](../../../../Content/Pryors/Equipment/Weapons/T45/) were saved and reopened in an isolated Unreal 5.9 SM5 editor. SHA-256 checks confirmed the same bytes in the project. Each of the three meshes uses one UV channel and one material slot. Simple and convex collision counts are zero. Nanite is disabled. The screen thresholds use the MK4-A radius adjustment for approximate handovers at 6, 15 and 40 metres at 94 degrees.

| Mesh | LOD triangles | Screen fractions |
| --- | --- | --- |
| SM_T45 | 14524 / 6720 / 3336 / 656 | 1.00000 / 0.12743 / 0.05097 / 0.01937 |
| SM_T45_Fixed | 10108 / 4560 / 2552 / 576 | 1.00000 / 0.12701 / 0.05080 / 0.01931 |
| SM_T45_Piece | 4416 / 2160 / 784 / 80 | 1.00000 / 0.02547 / 0.01019 / 0.00387 |

M_T45 uses T_T45_BaseColor in sRGB, T_T45_Normal with the green channel flipped once on import, and linear T_T45_RM with occlusion in R, roughness in G and metallic in B. Each map is 2048 × 2048. Both material ranges are 0 to 1. The source diagnostics stay outside Content.

This is a new base with no prior asset to replace or measure a fit delta against. For recovery, restore this set together with its frozen source. Before first gameplay use, verify hand contacts, reload, accessories, live distance changes and frame time. Equipment and inventory registration, sound, game balance and rarities remain separate.

## Levels you can see (30 December 2026)

The player approved the drawing of the three levels, the drum of the Masterwork and the three icons. The approved mesh, UV and sheets are only read, never changed. Sources in `Levels/`.

| Level | Shows | LOD0 to LOD3 triangles |
| --- | --- | --- |
| Standard `_L0` | thin barrel with crown, plain walnut stock, approved drum of fifty | 15 082 / 7 296 / 3 456 / 670 |
| Enhanced `_L1` | approved wide muzzle with four slanted slots on each side, laced leather on the stock | 16 099 / 7 548 / 3 512 / 768 |
| Masterwork `_L2` | thick silencer, drum of sixty-five, steel guides at the seat, the same leather | 18 090 / 8 728 / 3 572 / 942 |

- The drum of sixty-five is the model of the VX-9 at 1.25, in blued steel with a winding key. The player wants one drum for the whole game. The details may differ.
- The fore grip stays on all three and the gun ends at X = 51.36 on every level. Enhanced has no sight, because it gives no quicker aim.
- Each level is one mesh with its own `_Fixed`. Only the Masterwork has its own `_Piece`. The others reload with the approved drum.
- Slot 0 keeps the approved sheet, slot 1 is `M_T45_Parts`. The new drum has only new parts, so `Levels/import.py` keeps an empty slot 0 on `_L2_Piece`: the game copies the finish by slot number.
- `PryorsWeaponLevels.h` chooses the mesh, only in the TestZone.
- Make: `python Levels/paint.py`, `blender -b --factory-startup -P Levels/build.py`, then `Levels/import.py` in an isolated project.
- Measured outside the game: the drum clears the guides in the whole reload by 3.5 mm at the closest. On 400 poses of carry, jump, aim and gestures it touches the body only in jumps, 1.1 cm at most.
- Icons `T_Hotbar_T45_L0` to `_L2` are in the project, imported and read again in a fresh process.
- Photographed in an isolated Unreal project, the three levels match the approved drawing.
- PRYORS finish on the new parts, approved 30 December 2026: `Skins/Pryors/parts.py` draws `T_T45_Parts_Skin` on the second UV, `Skin`, and `MI_T45_Pryors_Parts` goes on slot 1. The leather and its cord take the drawing of the wood under them, so the name stays whole. The two thinner muzzles, the collar and end cap of the silencer, the middle band, the button and the winding key stay in metal. The sheets of the gun did not change. Photographed in an isolated Unreal project, it matches the approved picture.
- Not seen or heard in the game: hands on the new drum, reload, carry, shots by level, putting on and taking off the finish, network and frame time.

## Thin T45

To regenerate from the wide inputs at d49b2601, place the Slim scripts in output/armas-finas/T45/. Use Blender in background mode through gate.py. Run build.py then shorten.py with -- build. Use export_short/ only. The stock is shortened behind the grip.

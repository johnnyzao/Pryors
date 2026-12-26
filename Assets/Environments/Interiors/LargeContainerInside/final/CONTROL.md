# Inside of the large container

Asked by the player on 25 December 2026, through the main session: the details inside at the level of the approved outside. **Look of the inside approved by the player on 25 December 2026 ("Sim").** The lift was approved later the same day. All shapes, textures, texts and numbers are our own. No paid generation.

Two pieces, same axes and pivot as the approved container:

| Piece | Folder | Triangles near / mid / far | Sheet |
|---|---|---:|---|
| `SM_LargeContainerInside`, **new** | here | 226 / 112 / 38 | new `ContainerInside`, 1024 x 1024 |
| `SM_LargeContainer_Body`, `_Left`, `_Right` | `casca/` | 1806 / 334 / 152 (was 1830 / 358 / 160) | `ContainerProps`, **unchanged** |

Calculated texture memory: 2.8 MB for the new sheet and 0.1 MB for the light. A container that is shut needs no inside, so the street gets slightly lighter than today; an open one goes from 1830 to 2032 triangles and one more draw call.

## What is new
- Walls: cleaner waves with sheet feet, scuffs of loads, steel skirting, two rails for load straps. The lower rail is in line with the handrail of the lift.
- Ceiling: crosswise bows with welds and bolts, two real lamps, their pipe and a switch by the doors. Today the light comes from nowhere.
- Floor: worn planks with screws and gouges; checker plate with a yellow edge at the doors and before the lift.
- Back of the doors: the pressed sheet seen from behind, with a hazard strip. It reuses the `door` region.
- Two signs, BASEMENT and ATTENTION, and a fire bottle.
- The lift itself is in `../elevador-novo`, also approved.

## Kept
Size, pivot, hinges, shaft hole x -595..-285 and y -160..160, mesh names, collision boxes. `casca/prop.json` is the approved one. The inside has **no collision**: the boxes of the shell remain. The rails stand 1.4 cm, the skirting 1.6, the switch 7 and the bottle 17 cm off the wall.

## Import, after approval
1. `import_prop.py` for this folder and for `casca/`.
2. `material.py` with `PRYORS_INSIDE` set to this folder. It adds the light, as in the lift: base colour x `T_ContainerInsideLight` (second UV channel) x `LampLevel`, 1.6 to start. **Written, not run.** Do not generate lightmap UVs over channel 1.
3. In `ContainerBox`, place `LargeContainerInside` at `ContainerAt(H)` only when `bInside`, without collision. The shell no longer has inner walls, ceiling or floor, so both must change together.
4. The lamp of the container: today 8 cd at height 2.5, which burns a patch on the ceiling. Try 2 to 3 cd at 1.75, colour (1, .94, .86): it is only for people and weapons.

Regions `inner` and `floor` of `ContainerProps` are no longer used.

## Checked
`check_prop.py` ALL OK on both. `detail.py`: 229 texels a metre, relief 10.4 degrees, nothing LOW. Three levels seen side by side. Second UV channel present. Page seen from the doors, from the lift, close to the wall and beside the doors, new and current, no console errors.

## Not checked
Unreal, the material script, frame time, real memory, light by day and night in the game.

Build: `panels.py` in Blender, `height.py -- maps`, `sheet.py`, `build.py` in Blender here and in `casca/`, `light.py` in Blender, `light.py`, `check_prop.py`, `export_prop.py`.

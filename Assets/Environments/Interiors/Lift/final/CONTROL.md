# Lift, worked textures and its own light

Asked by the player on 25 December 2026: the lift at the level of detail of the new container, with great care for the light. **Look approved by the player on 25 December 2026 ("Aprovo"), with the second round of detail.** Shapes, textures, texts and numbers are our own. The approved first version stays in `Assets/Environments/Interiors/Lift/final`.

| | First version | This one |
|---|---:|---:|
| Triangles near / mid / far | 1422 / 686 / 387 | 1514 / 726 / 405 |
| Shaft, each 90 cm | plain cubes | 150 / 50 / 18, new piece `LiftShaft` |
| Sheet `LiftProps` | 1024 x 1024 | 1024 x 2048 |
| Texture memory, calculated | 2.8 MB | 5.6 MB, and 0.35 MB for the light |
| Relief, texels a metre | 0.7 degrees, 135 | 5.9 degrees, 201 |

Kept: size, pivot, mesh names, door travel, collisions, three levels, `M_LiftGlow`, `M_LiftGlass`, the number shift of 158/1024. New: every mesh carries a second UV channel, `Light`.

## Second round, more detail inside
The player saw the inside and asked for more detail ("Quero mais detalhe"). Same sheet size and memory, 98 more triangles near and 18 at mid distance. The round before is kept in `../elevador-antes`.
- Button plate: speaker holes and the words STREET, BASEMENT and ALARM. **To confirm in the game:** the words must match what each button does; no button is an alarm in the code as far as this design knows.
- Emergency telephone under the notice, decoration only: a 5 cm deep box at y 113..133, z 84..112, part of `Cabin`, **no collision**.
- Low walls: fluted sheets, a service hatch in the middle, vents in the skirting and the upper band. Jambs with louvres.
- Ceiling: way out through the roof with hinges and two handles.
- Window posts with rubber and screws, steel frame round the rubber floor, plates behind the feet of the rail, maker's plate above the buttons.
- `T_LiftLight` is unchanged. Shaft rebuilt because places on the sheet moved: import both again together.

## The light
The game has no bounced light and the lit strips light nothing, so the old cabin had one lamp that burnt a patch on the ceiling and left the brass black. Now the light of the strips, with its bounces, is worked out once in Blender and kept in `T_LiftLight.png`. The material adds `BaseColor x T_LiftLight(UV1) x LampLevel`. It costs one small texture read, no extra lamp, and moves with the cabin.

Values to start with in the game, **not tried in Unreal**:
- `LampLevel` 1.6.
- Keep one lamp in the cabin, only for people and weapons: 2 to 3 cd instead of 8, at z 165 instead of 194, colour (1, .93, .82) instead of (1, .8, .55), which turned the pale paint green.
- Metal is held near .3 with the colour of brass or steel in the paint. Real metal goes black indoors here.

## Import, after approval
1. `material.py` with `PRYORS_LIFT` set to this folder: new textures, `T_LiftLight`, `M_LiftProps` rebuilt with the light. `import_prop.py` never redoes an existing material, so this comes first. **Written, not run.** `M_LiftGlow`, `M_LiftGlass`, `M_LiftNumber` and `M_LiftLine` stay; they read the new sheet, where `zero`, `minus`, `lamp` and the buttons have moved, so look at each.
2. `import_prop.py` for this folder and for `poco/`. Both `fbx/` are ready. The second UV channel must survive: do not generate lightmap UVs over channel 1.
3. Shaft: place `LiftShaft` at z = 90k - 45, so its line falls on every multiple of 90 as today. `Walls` and `Line` everywhere, `Front` only where there is no landing. They replace the plain cubes and lines.

## Recipe
| Part | How |
|---|---|
| Panels | 31, modelled in `panels.py`, placed on one sheet by `packsheet.py` |
| Wear | few chips and little rust: it is indoors and used every day. `apart` so opposite borders differ, `streak` .55 on paint and near 0 on concrete, rubber and ceiling |
| Colour | teal .205 .325 .322, pale .42 .52 .48, brass .52 .385 .20, in sRGB |
| Light picture | 512, one rectangle per wall, floor and ceiling (`lightmap.py`); places follow position and direction, so all levels share it |

Build: `panels.py` in Blender, `height.py`, `sheet.py`, `build.py` here and in `poco/`, `light.py` for cabin, front and shaft in Blender, `light.py`, `check_prop.py`, `export_prop.py`.

## Checked
`check_prop.py` ALL OK on both pieces. `detail.py`: nothing LOW on `LiftProps`; the lit strips and the glass are plain on purpose. FBX of near and far cabin reopened with both UV channels. Three levels seen side by side. Page seen at the door, in the cabin half way and cut open, new and current, no console errors.

## Not checked
Unreal, the material script, frame time, real memory, light in the game, change of levels while moving.

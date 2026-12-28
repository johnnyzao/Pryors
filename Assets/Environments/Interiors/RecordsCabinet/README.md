# Police archive

The cabinet of the Police Station that keeps each player's own file until they steal it. Approved by the player on 24 December 2026 from a playable preview, without a concept image. W × D × H 92 × 63 × 137 cm, pivot on the floor, front −X in Blender and +X in Unreal.

| Mesh in `/Game/Pryors/Environments/Interiors` | Triangles near / mid / far |
|---|---|
| `SM_RecordsCabinet` | 632 / 252 / 80 |
| `SM_RecordsCabinet_Body` | 436 / 164 / 68 |
| `SM_RecordsCabinet_Drawer` | 182 / 74 / 8 |
| `SM_RecordsCabinet_File` | 14 / 14 / 4 |

**Opening:** One drawer, right column, third from the floor. Holding the key 1.5 s opens it, the file rises, turns to show its stamp and goes to the hand. Letting go, shooting, damage or opening the backpack, map or settings cancels it. The drawer stays open until the next player tries.

**Sound:** `Drawer_Records`, proposal Calha, from the [furniture bank](../../../Shared/Audio/Furniture/README.md). It starts when the drawer opens and is heard up to 14 m.

**Who sees what:** The name on the drawer and the caption appear only to whoever has a complete file at the station. Everybody sees the drawer open and the stolen file.

It is not a loot container, so it is outside the block kit and `PryorsFurnitureMeshes.h`. The code is [PryorsRecords.cpp](../../../../Source/Pryors/Gameplay/Heists/PryorsRecords.cpp). It stands in the evidence room of site 35 and, as a trial that gives nothing, in the warehouse of the TestZone.

Sheet `T_SteelProps`, 1024, borrowed from [SteelProps](../../Shared/SteelProps/). From `final/`: `blender -b --factory-startup --python-exit-code 1 -P build.py`, then `export_prop.py` of the [decoration skill](../../../../.agents/skills/pryors-decor/references/game.md). Details in [CONTROL.md](final/CONTROL.md).

Not checked in the game: look, light, opening, sound, network and frame cost.

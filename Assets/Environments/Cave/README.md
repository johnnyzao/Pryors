# Basement on foot

Room, door and furniture approved by the player on 25 December 2026, in Blender pictures. Seen in the game and accepted the same day. The lamps of the pages were approved and added after it, not yet seen in the game. Do not change the look or the places unasked, and never brighten it.

- `sheets/`: four texture sheets and `T_CaveRoomLight.png`, the light of the room worked out beforehand.
- `models/`: 36 meshes in three levels, with `models.json` (triangles and size).
- `source/`: the scripts that made them, a copy of the study in `output/cave`.
- `export.py` turns the GLB of the study into FBX. `import_cave.py` brings all of it into `/Game/Pryors/Environments/Cave`; the command is at its top, with a way to bring only some of them.
- `source/candeeiros.py` holds the lamps of the pages and `source/sala/pages.py` adds their light to the picture without changing the rest.
- Places, lamps and boxes: `Source/Pryors/UI/PryorsCave.cpp`. Check: `python Tests/cave_page.py`.

The room shines with colour x light x `Glow`, so the lamps of the game do not light it again. The game sets `Glow` from the lamp over the money and draws the shadow under the body in the same material.

To take the lamps of the pages away, empty the loop over `PageLamps` in `APryorsCave::Corner`, copy `sheets/T_CaveRoomLight_before_lamps.png` over `sheets/T_CaveRoomLight.png` and import with `CAVE_ONLY=T_CaveRoomLight`.

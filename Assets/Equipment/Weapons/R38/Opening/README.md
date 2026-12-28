# R-38 opening parts

Approved by the player on 27 December 2026 with the reload "Cápsulas e seis", 1.05 s. The closed gun keeps the look of [Base](../Base/), which stays frozen and is still the source of the body, the outer cylinder, the UV and levels 2 and 3.

- `SM_R38_Piece`: cylinder with six through chambers, extractor star, crane and rod, around the palm origin. It turns 85 degrees about X at game Y -0.45, Z 2.35, top to the left. Only its two flat ends differ from Base, at levels 0 and 1.
- `SM_R38_Rounds`: six rounds and their clip. Origin on the cylinder axis at the rear face, game (4.838, 0, 5.603) when closed.
- `SM_R38_Case`: one empty case. Origin on the axis of its chamber at the rear face. Chambers sit 1.5 cm from the cylinder axis, at 30 degrees and every 60.
- One sheet and one material. New texels fill the ends and one empty square. Every other texel equals Base. A new skin starts from the sheets here.
- The thumb latch is relief already in Base, on both sides.
- The crane and rod leave through solid steel of the frame, which has no slot.

| Triangles | Level 0 | Level 1 | Level 2 | Level 3 |
| --- | ---: | ---: | ---: | ---: |
| SM_R38 | 9,582 | 4,912 | 1,344 | 568 |
| SM_R38_Piece | 3,562 | 1,792 | 380 | 92 |
| SM_R38_Rounds | 1,728 | 984 | | |
| SM_R38_Case | 224 | 128 | | |

Work on a copy of the whole R38 folder: `python -B build.py`, `measure.py`, `paint.py`, then `make.py -- none` and `reopen.py` in Blender 4.5. The diagnostic skin sheets were not redrawn.

Imported in an isolated Unreal 5.9 project and read back in a second run: triangles, box, screens, one slot, no Nanite, no collision, texture settings unchanged. The movement is in [the handoff](../HANDOFF.md#reload-movement). Open: level changes and frame time.

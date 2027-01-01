# Betting tables

State: look approved by the player on 30 December 2026. In the yard of Pipas.

The [hill decision](../Hill/CONTROL.md) of 1 January 2027 keeps all three tables and their prompts in the same places. The fight table serves the same book as the three papers on the hill. Both stand variants reuse the existing table atlas.

| Table | Size, W x D x H | Triangles, LOD0 / 1 / 2 |
| --- | --- | --- |
| Roulette | 300 x 140 x 248 cm | 4316 / 2278 / 868 |
| Paper (blackjack, fight bets) | 200 x 140 x 248 cm | 2152 / 1000 / 318 |

One 2048 sheet for both: `T_BettingTable_BaseColor`, `_Normal`, `_ORM`. 682 texels per metre.

Order: `panels.py` (Blender), `height.py`, `sheet.py`, `build.py` with `TABLE=Roulette` or `TABLE=Paper`, then `check_prop.py` and `detail.py`. Both tables pass.

Moving part: the rotor of the wheel. The hanging plates show the last eight numbers.

`Pieces/` holds the three papers, the chips, the cards and the numbers, all drawn by the approved page (`bake.js`), built by `meshes.py` and imported by `import_pieces.py`. The tables come in with `import_prop.py`. Everything is in `/Game/Pryors/Environments/Pipas/Tables`.

| Piece | Triangles, LOD0 / 1 / 2 |
| --- | --- |
| Paper with nails, pencil and cash | 1872 / 384 / 76 |
| Chip | 92 / 44 / 24 |
| Card | 12 / 4 / 4 |
| Number of a plate | 2 |

Inferred, not measured from a real piece: every size.

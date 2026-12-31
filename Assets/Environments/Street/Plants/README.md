# Street plants

Tree, cypress and hedge of the [neighbourhood street](../../../../Docs/Plantation.md). The player chose look A, smooth crowns, on 24 December 2026 from [proposals.png](proposals.png). Imported in Unreal the same day, not seen in the game yet.

| Mesh in `/Game/Pryors/Environments/Plants` | Size in m | Triangles near / mid / far |
|---|---|---|
| `SM_Tree` | 3.9 × 3.9 × 4.6 | 386 / 110 / 59 |
| `SM_Cypress` | 1.7 × 1.7 × 7 | 184 / 74 / 37 |
| `SM_Hedge` | 8 × 0.8 × 2.1 | 236 / 58 / 10 |

- Solid crowns with painted leaves, no cut-out leaves. Textures of 512, three materials, and each plant a little lighter or darker than the next.
- Only the trunk and the hedge stop people, shots and the camera. The crowns let them through.
- The hedge lies along X. Wide hedges are rows side by side.

To rebuild: `python textures.py`, then `blender -b --factory-startup --python-exit-code 1 -P build.py`, then `import_plants.py` through `Tools/RunTest.py`, with the command in [import_prop.py](../../../../.agents/skills/pryors-decor/scripts/import_prop.py).

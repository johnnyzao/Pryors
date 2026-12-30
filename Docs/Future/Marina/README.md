# Future · Marina

On standby since 25 December 2026 by decision of the player: the focus is Porto/Gaia. Nothing was deleted. The level, the plan, the heist places, the chart, the tests and the tools stay where they were, and the city still compiles.

## What standby means

- The menu map does not show it: no round, name, light or key. The keys of the other places did not change, so `2` does nothing.
- The Windows package leaves its level out.
- `bMarinaOpen` in [PryorsMaps.h](../../../Source/Pryors/Gameplay/PryorsMaps.h) is the switch.

| Piece | Where |
|---|---|
| Level | [Marina.umap](../../../Content/Pryors/Maps/Marina.umap) |
| Plan | [plan.json](../../../Assets/Maps/Marina/plan.json) |
| Chart and minimap | `Content/Pryors/Art/HUD/MarinaChart` and `MarinaMini` |

## What only existed there

The yacht (site 34), the captain's safe job, one theme charge of Ghost and one charge of the first sheet of the police file, and the objects of the shelf that come out of the yacht. **While the Marina is closed the 24 charges cannot all be proven**, so nobody can finish the file in Porto/Gaia. To be settled together with the wipe.

## Bringing it back

1. Set `bMarinaOpen` to `true`.
2. After approval, retire the standby guard in `Tools/Get-PryorsMaps.ps1` and update the required maps and fixtures in `Tests/package_maps.py`. Restore the level in `Config/DefaultGame.ini` under `MapsToCook`. The Package action derives its map argument from that list. Check the resolved list with `python -B Tests/package_maps.py`.
3. Recover the round on the paper chart: `T_MapPaper.png` of commit `fe7dacd4`, imported again. The current one has no round there and its dashed route goes to Porto/Gaia.
4. Compile, build the package and see it in the game.

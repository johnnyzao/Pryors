# Matine props

Approved by the player on 25 December 2026. Linked in `PryorsMatine.cpp`, which keeps plain shapes while the assets are missing. Imported into `/Game/Pryors/Environments/Matine/` on the same day, eleven of eleven, triangles and sizes as exported. Not seen in the game yet.

| Piece | Near | Middle | Far |
|---|---|---|---|
| SnackBar | 982 | 444 | 324 |
| MovieScreen | 1866 | 854 | 304 |
| MarqueeSign | 334 | 94 | 28 |
| TicketBooth | 294 | 150 | 62 |
| SpeakerPost | 270 | 64 | 42 |
| Popcorn | 264 | 108 | 32 |
| PlasticChair, PlasticChairRed | 162 | 90 | 34 |
| PlasticTable | 144 | 86 | 38 |
| FilmCan, FilmCanRust | 72 | 34 | 15 |

One shared 2048 x 2048 sheet (`T_MatineProps_BaseColor/Normal/ORM`), one material for every piece.

- In the texture: joints, planks, corrugation, rivets, lids, grilles, windows, vents, chips, rust, stains.
- In the mesh: silhouettes, openings, counter, awning, fixed lettering and frames. The SnackBar roof name is runtime text so its sign follows the current lobby name.
- As game text, translated: names on the cans, reels sign, ticket and police plates, chalk board, screen words, marquee lines. The plates are blank.

## Checks

- `make.sh`: TicketBooth and PlasticTable pass everything. The rest only miss the equal-size rule between levels, because small parts and round sides are dropped far away. After removing the baked SnackBar title, its 982 / 444 / 324 triangles meet the LOD1 reduction target; LOD2 remains at 73 % of LOD1, and its LOD1/LOD2 depth is 2.8 cm short of LOD0.
- `detail.py`: texel density below the bar on MovieScreen and MarqueeSign, which are read from afar, and on SnackBar, where the roof pulls the median down. Relief slightly below the bar on MarqueeSign and PlasticTable.
- Seen in Blender from the front and from behind, because players can leave in every direction.
- FilmCan and Popcorn are open at the back: they stand against a shelf and on the counter.

## Not verified

Look, light, collisions, level switching, memory and frame time in Unreal.

## Import

1. Run `import_prop.py` of the `pryors-decor` skill, with `PRYORS_PROP` set to the eleven piece folders separated by `;`.
2. Still to do. Look at the yard: light, collisions, level switching, and names and signs against their plates.
3. Still to do. Measure frame time and memory with people and cars, then without them.

## Rebuild

`blender.sh -b --factory-startup -P panels.py`, then `height.py` of the `pryors-3d-assets` skill into `maps/` (copy `plastic` to `plasticr` and `can` to `canr`), `python sheet.py` and `make.sh`. Then `export_prop.py` of `pryors-decor` on each `.blend`. The `.blend` and `.glb` files are not kept here, because they are remade in seconds.
